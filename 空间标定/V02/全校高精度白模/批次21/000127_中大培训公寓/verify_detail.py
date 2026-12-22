"""Saved-model exterior opening, enrolment and roof support verification."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from envelope import FACADES, THICKNESS, openings
from geometry import edge_transform
from layout import LEVELS, PLAN, ROOF


def verify(root):
    model=root/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(model.resolve()),load_ui=False)
    manifest=json.loads((root/"model.json").read_text(encoding="utf-8"))
    objects={ob["component_id"]:ob for ob in bpy.data.collections["Campus_Model"].all_objects if ob.type=="MESH"}
    deps=bpy.context.evaluated_depsgraph_get()
    caches={}
    def cache(key):
        if key in caches:
            return caches[key]
        obj=objects[key].evaluated_get(deps)
        g=obj.to_mesh()
        tree=BVHTree.FromPolygons([obj.matrix_world@v.co for v in g.vertices],[tuple(f.vertices) for f in g.polygons])
        obj.to_mesh_clear()
        caches[key]=tree
        return tree
    origin=Vector((*PLAN["axis"]["xy_origin"],0.))
    ua=Vector((*PLAN["axis"]["u_xy"],0.))
    va=Vector((*PLAN["axis"]["v_xy"],0.))
    zaxis=Vector((0.,0.,1.))
    def world(uvz):
        u,v,z=uvz
        return origin+ua*u+va*v+zaxis*z
    def ray(key,local1,local2):
        a,b=world(local1),world(local2)
        v=b-a
        _,_,_,d=cache(key).ray_cast(a,v.normalized(),v.length)
        return d

    walls=[]
    clear_count=0
    frame_count=0
    glass_count=0
    ranged_doors=[]
    depth_saved=[]
    for edge in FACADES:
        _,at=edge_transform(edge.start,edge.end)
        wid="EX."+edge.id+".skin"
        first=.38
        z=LEVELS[3]+.31
        # Sill-independent checks make sure both faces exist as wall planes.
        top_inside=ray(wid,at(first,.367,z),at(first,-.175,z))
        top_outside=ray(wid,at(first,-.191,z),at(first,.358,z))
        if top_inside is None or top_outside is None:
            raise AssertionError((edge.id,"wall faces",top_inside,top_outside))
        thick=.367-top_inside-(-.191+top_outside)
        if abs(thick-THICKNESS)>.016 and edge.id not in ("WR","ER"):
            raise AssertionError((edge.id,"wall thickness",thick))
        walls.append({"direction":edge.id,"thickness_m":round(thick,5)})
        for obj in openings(edge):
            l,r,b,t=obj.cut
            d=r-l
            h=(t+b)*.5
            sid="EX."+edge.id+"."+obj.id
            for q in (.21,.48,.72):
                cut=ray(wid,at(l+q*d,-.11,h),at(l+q*d,.390,h))
                if cut is not None:
                    raise AssertionError((sid,"unexpected wall in opening",q,cut))
                clear_count+=1
            face=ray(sid+".frame",at(l+.024,-.105,h),at(l+.024,.34,h))
            if face is None or not .155<face<.31:
                raise AssertionError((sid,"missing depth in frame",face))
            frame_count+=1
            if obj.kind in ("single","double"):
                edge_pos=l+.5*d
                open_line=ray(sid+".opened",at(edge_pos,-.12,b+1.06),at(edge_pos,.54,b+1.06))
                if open_line is not None:
                    raise AssertionError((sid,"open door leaf blocks axial clear area",open_line))
                ranged_doors.append(sid)
            else:
                margin=.06 if obj.kind=="store" else .044
                glass_pos=l+margin+(d-2*margin)/obj.divisions*.39
                sheet=ray(sid+".glass",at(glass_pos,-.12,h),at(glass_pos,.36,h))
                if sheet is None or not .21<sheet<.35:
                    raise AssertionError((sid,"no inward glass pane",sheet))
                depth_saved.append(sheet-.12)
                glass_count+=1

    function_rooms=[r for r in manifest["rooms"] if r["use"]=="dormitory_room"]
    by_story=Counter()
    for one in function_rooms:
        expected=2 if one["level"]!="L7" else 1
        beds=sum(".bed-" in x for x in one["fixture_ids"])
        if beds!=expected:
            raise AssertionError((one["id"],"bed provision",beds,expected))
        for suffix in (".wardrobe",".desk-window",".chair-window",".ac",".data"):
            if one["id"]+suffix not in one["fixture_ids"]:
                raise AssertionError((one["id"],"missing",suffix))
        by_story[one["level"]]+=1
    baths=[r for r in manifest["rooms"] if r["use"]=="private_bath"]
    for bath in baths:
        keys={s.split(".")[-1] for s in bath["fixture_ids"]}
        if keys!={"basin","wc","shower"}:
            raise AssertionError((bath["id"],keys))
    if len(baths)!=len(function_rooms):
        raise AssertionError("Bathroom count does not agree with suites")

    roof_support=[]
    for label,u,v in (("NW-parapet",6.0,10.62),("NC-parapet",22.08,14.37),("S-parapet",25.9,.162),
                      ("rooftop-cases",23.15,10.22),("core-upstand",18.45,12.83)):
        support=ray("RF.plate",(u,v,ROOF+.12),(u,v,ROOF-.21))
        if support is None or abs(support-.12)>.015:
            raise AssertionError((label,"missing physical deck",support))
        roof_support.append({"location":label,"at_working_z_m":ROOF,"readback_error_m":round(abs(support-.12),6)})
    return {"passed":True,"model_sha256":digest(model),"wall_samples":walls,"wall_opening_clear_rays":clear_count,
            "real_frames_checked":frame_count,"pane_samples":glass_count,
            "pane_recess_m":[round(min(depth_saved),4),round(max(depth_saved),4)],"outside_doors_clear":ranged_doors,
            "bedrooms_by_story":dict(by_story),"suite_baths_complete":len(baths),"roof_support":roof_support}


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=ROOT/"构造独立回读.json")
    opts=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    report=verify(ROOT)
    opts.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
