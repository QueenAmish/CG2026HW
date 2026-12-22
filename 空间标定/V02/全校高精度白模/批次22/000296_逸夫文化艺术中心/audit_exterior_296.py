"""Reopen R03, check roof noses and recesses, and compare protected geometry to R02."""

from array import array
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
OLD=Path(sys.argv[sys.argv.index("--")+1]).resolve()


def digest(file):
    with file.open("rb") as source:
        return hashlib.file_digest(source,"sha256").hexdigest()


def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    bpy.context.view_layer.update()
    mesh={obj["component_id"]:obj for obj in bpy.data.collections["Campus_Model"].all_objects if obj.type=="MESH"}
    signatures={}
    for name,obj in mesh.items():
        parts=[array("f",[0.])*(len(obj.data.vertices)*3),array("i",[0])*len(obj.data.loops),
               array("i",[0])*len(obj.data.polygons),array("i",[0])*len(obj.data.polygons)]
        for collection,field,buf in zip((obj.data.vertices,obj.data.loops,obj.data.polygons,obj.data.polygons),
                                         ("co","vertex_index","loop_total","material_index"),parts):
            collection.foreach_get(field,buf)
        parts.append(array("f",(v for row in obj.matrix_world for v in row)))
        hasher=hashlib.sha256()
        for buf in parts:
            hasher.update(buf)
        hasher.update(json.dumps([(slot.material.name,list(slot.material.diffuse_color)) for slot in obj.material_slots if slot.material],
                                 sort_keys=True).encode("utf-8"))
        signatures[name]=hasher.hexdigest()
    return signatures,mesh


def tree(obj):
    return BVHTree.FromPolygons([obj.matrix_world@v.co for v in obj.data.vertices],
                                [tuple(poly.vertices) for poly in obj.data.polygons])


def soffit_probe(surface,xyz):
    point=Vector(xyz)
    got,normal,_,_=surface.ray_cast(point-Vector((0.,0.,.108)),Vector((0.,0.,1.)),.224)
    diff=abs(got.z-point.z) if got is not None else None
    return {"passed":diff is not None and diff<.011 and normal.z<-.97,"error_m":diff,
            "underside_normal_z":normal.z if normal is not None else None}


before,_=snapshot(OLD)
after,meshes=snapshot(ROOT/"model.blend")
old_model=read(OLD.parent/"model.json")
new_model=read(ROOT/"model.json")
qa=read(ROOT/"构造定位与路径.json")
hip_names="NorthLongHip|SouthLongHip|East08Hip|WestRaisedStairPavilion"
allowed=re.compile(rf"494\.Roof\.(?:{hip_names})\.(?:CapSoffitAndDrip|EaveExtensionDeck|ContinuousUnderside|SoffitSeamsAndBrackets)$|"
                   r"494\.L[12]\.Annex\.(?:RoundHallRegisteredArc.*|CurveOrReturn(?:0[3-9]|1[01]).*|LayeredCurveBand.*|ContinuousCurvedEaves)$|"
                   r"494\.L[12]\.FloorRingAndEastWing$|494\.(?:L1\.(?:FootingAndBase|PlasterSkirtCap)|Entry\.ArcadeRoundColumns)$|"
                   r"494\.Roof\.LowRoundVolumeCap(?:\.RadialSoffitGutter)?$")
changed=sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
unexpected=[k for k in changed if not allowed.fullmatch(k)]
critical=[*[("494.Roof."+name) for name in qa["hip_eaves"]],"494.Site.Grade","494.Entry.01.RealSteps","494.Entry.08.CurvedEntryBridge",
          "494.L2.EastMainDoorAndNameWall","494.L1.Annex.CurveOrReturn08.frame","494.L1.Annex.CurveOrReturn08.leaf_glass"]
protected={k:k in before and before[k]==after.get(k) for k in critical}
identical_rooms=old_model["rooms"]==new_model["rooms"]
identical_routes=old_model["paths"]==new_model["paths"]

hip_tests={}
for key,roof in qa["hip_eaves"].items():
    obj=meshes[roof["soffit_id"]]
    soffit=tree(obj)
    probes=[{"station":p["id"],"projecting_from_wall_m":p["normal_to_wall_m"],**soffit_probe(soffit,p["soffit_xyz"])} for p in roof["probes"]]
    fascia=meshes[roof["roof_id"]+".CapSoffitAndDrip"]
    actual=[min(v.co[a] for v in fascia.data.vertices) for a in (0,1)]+[max(v.co[a] for v in fascia.data.vertices) for a in (0,1)]
    err=max(abs(a-b) for a,b in zip(actual,roof["r03_eaves_uv_m"]))
    hip_tests[key]={"profile_boundary_error_m":err,"stations":probes,"passed":err<.001 and all(p["passed"] for p in probes)}

round_meta=qa["round_hall"]
round_fascia=tree(meshes["494.Roof.LowRoundVolumeCap.RadialSoffitGutter"])
round_soffit=[soffit_probe(round_fascia,p) for p in round_meta["soffit_probes"]]
glass={}
for level,samples in round_meta["glass_probes"].items():
    surface=tree(meshes[f"494.{level}.Annex.RoundHallRegisteredArc.CurvedGlass"])
    crossed=0
    for row in samples:
        start,end=Vector(row["outside"]),Vector(row["inside"])
        ray=end-start
        if surface.ray_cast(start,ray.normalized(),ray.length)[0] is not None:
            crossed+=1
    glass[level]={"glass_hits":crossed,"tested_bays":len(samples),"passed":crossed==len(samples)}
curve=round_meta["wall_arc_xy"]
max_chord=max(math.dist(a,b) for a,b in zip(curve,curve[1:]))

out={"passed":not unexpected and all(protected.values()) and identical_rooms and identical_routes and all(row["passed"] for row in hip_tests.values())
     and all(p["passed"] for p in round_soffit) and all(row["passed"] for row in glass.values()) and max_chord<.18,
    "old_sha256":digest(OLD),"r03_sha256":digest(ROOT/"model.blend"),"identical_meshes":sum(before.get(key)==value for key,value in after.items()),
    "changed_component_ids":changed,"unexpected_component_ids":unexpected,"protected_actual_meshes_equal":protected,
    "room_door_furniture_manifests_equal":identical_rooms,"registered_routes_equal":identical_routes,
    "hip_soffits":hip_tests,"round_hall":{"largest_shell_chord_m":max_chord,"shell_segments":round_meta["arc_mesh_segments"],
        "soffit_samples":round_soffit,"actual_radial_glass_hits":glass}}
(ROOT/"R03檐口弧墙专项回读.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({k:v for k,v in out.items() if k not in {"changed_component_ids","hip_soffits"}},ensure_ascii=False))
if not out["passed"]:
    for key,val in hip_tests.items():
        if not val["passed"]:
            print(key,json.dumps(val,ensure_ascii=False))
    raise SystemExit("Exterior geometry checks need attention.")
