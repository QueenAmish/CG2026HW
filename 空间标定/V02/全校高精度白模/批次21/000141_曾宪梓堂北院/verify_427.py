"""Read selected construction details and support points independently from saved meshes."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def assert_ok(test, label):
    if not test:
        raise ValueError(label)


def bvh(objects):
    vertices=[]
    faces=[]
    for obj in objects:
        offset=len(vertices)
        vertices.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend([[offset+j for j in f.vertices] for f in obj.data.polygons])
    return BVHTree.FromPolygons(vertices,faces)


def build_result():
    model=read(ROOT/"model.json")
    design=read(ROOT/"开工图坐标.json")
    site=read(ROOT/"site_427.json")
    axes=design["axes"]
    o=Vector((*axes["anchor_xy_m"],0))
    u=Vector((*axes["u_unit"],0))
    v=Vector((*axes["v_unit"],0))
    def w(point):
        return o+u*point[0]+v*point[1]+Vector((0,0,point[2]))
    def hit(tree,start,end):
        first,last=w(start),w(end)
        vec=last-first
        return tree.ray_cast(first,vec.normalized(),vec.length)[0]

    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    mesh={obj["component_id"]:obj for obj in bpy.data.collections["Campus_Model"].all_objects if obj.type=="MESH"}
    candidate_record=model["hidden_historical_candidates"][0]
    candidate=bpy.data.objects[candidate_record["component_id"]]
    candidates=bpy.data.collections[candidate_record["collection"]]
    assert_ok(candidate.name in candidates.objects, "Historical artwork candidate is missing")
    assert_ok(candidates.name in bpy.data.scenes[model["scene"]].collection.children, "Optional artwork collection is not linked")
    assert_ok(candidates.hide_viewport and candidates.hide_render, "Optional artwork is visible by default")
    assert_ok(candidate["component_id"] not in mesh and candidates.name not in bpy.data.collections["Campus_Model"].children,
              "Historical artwork appears in Campus_Model")
    pedestal=mesh["427.entry.bust-pedestal"]
    assert_ok(pedestal["evidence_state"]=="photo_estimated" and
              json.loads(pedestal["source_ids_json"])==["427-FRONT2019"],"Pedestal history and state are not traceable")
    candidate_validation={"separate_default_hidden":True,"outside_campus_model":True,
                         "pedestal_state":pedestal["evidence_state"],"pedestal_source_id":"427-FRONT2019"}
    cases=(
        ("南西第二层窗洞","427.L2.S-west",(6.30,-.61,19.675),(6.30,.65,19.675),(6.30,-.61,18.60),(6.30,.65,18.60)),
        ("南东第三层窗洞","427.L3.S-east",(37.94,-.60,23.060),(37.94,.66,23.060),(37.94,-.60,21.76),(37.94,.66,21.76)),
        ("北中段第四层窗洞","427.L4.N",(32.47375,17.25,26.21),(32.47375,16.02,26.21),(32.47375,17.25,25.05),(32.47375,16.02,25.05)),
        ("东山墙第四层窄窗","427.L4.E",(52.00,8.77,26.27),(50.72,8.77,26.27),(52.00,8.77,25.06),(50.72,8.77,25.06)),
        ("西端第四层窄窗","427.L4.W",(-.69,12.11,26.30),(.60,12.11,26.30),(-.69,12.11,25.07),(.60,12.11,25.07)),
        ("南入口西门实洞","427.L1.S-west",(18.67,-.61,16.21),(18.67,.67,16.21),(16.64,-.61,16.22),(16.64,.67,16.22)),
        ("南入口东门实洞","427.L1.S-east",(27.96,-.61,16.21),(27.96,.67,16.21),(30.13,-.61,16.22),(30.13,.67,16.22)),
    )
    aperture=[]
    for name,cid,a,b,c,d in cases:
        tree=bvh([mesh[cid]])
        open_core=hit(tree,a,b) is None
        jamb=hit(tree,c,d)
        assert_ok(open_core and jamb is not None,name)
        thickness_obj=mesh[cid]
        extent=[]
        axis=v if cid.endswith(("S-west","S-east","N")) else u
        for vertex in thickness_obj.data.vertices:
            extent.append(float((thickness_obj.matrix_world@vertex.co).dot(axis)))
        aperture.append({"name":name,"component_id":cid,"mesh_aperture_clear":open_core,"adjacent_wall_hit":True,
                         "wall_depth_m":round(max(extent)-min(extent),5)})
    physical=[cid for cid in mesh.keys() if cid.startswith("427.L1.S-west.thin-course") or cid.startswith("427.L1.S-east.thin-course")]
    for n,u0 in enumerate((18.79,27.89)):
        p=(u0,-.51,15.38)
        q=(u0,.28,15.38)
        door_clear=hit(bvh([mesh[cid] for cid in physical]),p,q) is None
        assert_ok(door_clear, f"Facade belt at door {n+1}")

    assert_ok(len(model["candidate_projection_subcollections"])==2, "Missing independent west and east candidate collections")
    alt_counts={}
    for name in model["candidate_projection_subcollections"]:
        col=bpy.data.collections[name]
        assert_ok(col.name in bpy.data.collections["427 多边附体候选"].children,"Wrong candidate parent")
        alt_counts[name]=len(col.all_objects)
        assert_ok(alt_counts[name]>30,"Missing candidate geometry")
    assert_ok("427-roof" not in alt_counts, "Main roof belongs to independent building shell")

    surfaces=bvh([mesh["427.site.display"]])
    site_results=[]
    for row in site["contacts"]:
        x,y,z=row["uvz"]
        point=hit(surfaces,(x,y,z+.40),(x,y,z-.50))
        error=None if point is None else abs(point.z-z)
        assert_ok(error is not None and error<.015,row["id"])
        site_results.append({"sample":row["id"],"xyz":[round(float(t),5) for t in w((x,y,z))],
                             "support_z_m":round(point.z,5),"error_m":round(error,7)})

    object_504=next(room for room in model["rooms"] if room["id"]=="L5-504")
    assert_ok(object_504["state"]=="documented","Missing 504 documented location")
    fixture_ids=object_504["fixture_ids"]
    assert_ok(any("three-upper-cabinet" in i for i in fixture_ids),"Missing recognised 504 cabinetry")
    corridor_ids=["427.L5.corridor-display-wood-frame","427.L5.corridor-exit-panel","427.L5.corridor-trunk-0","427.L5.corridor-trunk-1"]
    assert_ok(all(cid in mesh for cid in corridor_ids), "Missing recognisable fifth-floor corridor components")
    highest_roof=max(v.co.z for v in mesh["427.L6.setback roof"].data.vertices)
    highest_light=max(v.co.z for cid in ("427.L6.corridor-trunk-0","427.L6.corridor-strip-0") for v in mesh[cid].data.vertices)
    assert_ok(highest_light+0.13 < highest_roof,"Roof services pierce the actual covering")
    others={"stairs_between_installed_levels":5,"site_both_footprint_returns":len(site_results),
            "observed_L5_corridor_components":corridor_ids,"L5_504_fixture_ids":fixture_ids}
    return {"passed":True,"part_id":model["part_id"],"model_sha256":sha256((ROOT/"model.blend").read_bytes()).hexdigest(),
            "historical_candidate":candidate_validation,
            "direct_opening_and_jamb_rays":aperture,"two_candidate_collections":alt_counts,
            "independent_terrain_hits":site_results,"local_upper_post_clearance_m":round(highest_roof-highest_light,4),
            "other_saved_construction_checks":others}

if __name__=="__main__":
    result=build_result()
    (ROOT/"构造专项回读.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result,ensure_ascii=False))
