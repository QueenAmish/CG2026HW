"""Verify the R02 east roof change and the photo-based L2 hall changes in the saved mesh."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def digest_file(path):
    return sha256(path.read_bytes()).hexdigest()


def exact_component(obj):
    h=sha256()
    for row in obj.matrix_world:
        h.update(struct.pack("<4f",*row))
    for v in obj.data.vertices:
        h.update(struct.pack("<3f",*v.co))
    for p in obj.data.polygons:
        h.update(struct.pack("<I",len(p.vertices)))
        h.update(struct.pack("<"+"I"*len(p.vertices),*p.vertices))
    return h.hexdigest()


def reopen(filepath):
    bpy.ops.wm.open_mainfile(filepath=str(filepath),load_ui=False)
    return {o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}


def body_tree(obj):
    return BVHTree.FromPolygons([v.co.copy() for v in obj.data.vertices],
                                [tuple(f.vertices) for f in obj.data.polygons])


def ray_height(tree,x,y,top,bottom):
    co,_,_,_=tree.ray_cast(Vector((x,y,top)),Vector((0,0,-1)),top-bottom)
    return None if co is None else round(co.z,5)


def vertical_span(obj):
    arr=[v.co.z for v in obj.data.vertices]
    return min(arr),max(arr)


def audit(root,previous):
    p0=root/"model.blend"
    model=json.loads((root/"model.json").read_text(encoding="utf-8"))
    level={l["id"]:l["floor_z_m"] for l in model["levels"]}
    old=reopen(previous)
    unchanged_keys=sorted(k for k,o in old.items() if o.get("role")=="site" or k.startswith("site-") or
                          k.startswith("B1-") or k.startswith("L1-") or
                          k in ("L2-north-wall","L2-north-frames","L2-north-glazing"))
    ground_before={k:exact_component(old[k]) for k in unchanged_keys}
    new=reopen(p0)
    unchanged={k:exact_component(new[k])==v for k,v in ground_before.items()}

    shortwing=new["L15-east-short-wing-roof-deck"]
    lower_ring_level=ray_height(body_tree(shortwing),60.24,3.37,level["L15"]+.13,level["L15"]-.43)
    tube=new["RF-east-curved-glass-panels"]
    tube_z0,tube_z1=vertical_span(tube)
    full_radius=[v.co.z for v in tube.data.vertices if (v.co.x-60.24)**2+(v.co.y-3.37)**2>2.40**2]
    barrel_top=max(full_radius)
    body_top=vertical_span(new["L15-east-short-wing-wall-and-coping"])[1]
    main_cap=vertical_span(new["RF-long-cast-canopy-soffit"])[1]
    ring=new["RF-east-halo-and-spokes"]
    ringline=[v.co.z for v in ring.data.vertices if (v.co.x-60.03)**2+(v.co.y-3.37)**2>4.0**2]
    recess_wall=body_tree(new["RF-main-roof-recess-back-and-fascia"])
    parapet=body_tree(new["RF-terrace-boundary-caps"])
    y_checks={}
    for x in (30.9,37.9,45.2,51.3,55.02):
        z=level["RF"]+1.65
        loc,_,_,_=recess_wall.ray_cast(Vector((x,-.10,z)),Vector((0,1,0)),8.5)
        above=ray_height(body_tree(new["RF-long-cast-canopy-soffit"]),x,.83,level["RF"]+4.0,level["RF"]+2.1)
        sill=ray_height(parapet,x,.13,level["RF"]+1.36,level["RF"]-.10)
        y_checks[x]={"recess_y_m":round(loc.y,5) if loc else None,"roof_top_m":above,"parapet_top_m":sill}

    src_hall=body_tree(new["L2-N01-soft-corner-ceiling-surround"])
    z=level["L2"]
    slots={}
    for u,v,key in [(15.15,15.52,"window_side_band"),(15.15,25.55,"wall_side_band"),
                    (25.43,20.575,"rounded_end_band"),(15.15,20.575,"center_open")]:
        slots[key]=ray_height(src_hall,u,v,z+3.71,z+2.9)
    rig=new["L2-N01-ceiling-ducts-tracks-and-cassettes"]
    panels=[f for f in rig.data.polygons if (abs(f.area-.55*.53)<.0005 and f.normal.z>.98
                                             and abs(f.center.z-(z+3.403))<.003)]
    devices={}
    stage=body_tree(new["L2-N01-stage-equipment"])
    for key,spots in (("floor-return-screen-and-footing",[(11.64,20.18),(11.64,20.98)]),
                      ("floor-monitor-wedges",[(11.85,17.055),(11.85,24.095)])):
        a,b=vertical_span(new["L2-N01-"+key])
        support=[ray_height(stage,x,y,z+.55,z-.01) for x,y in spots]
        devices[key]={"bounds_m":[round(a,5),round(b,5)],"stage_surface_samples_m":support,
                      "largest_bottom_gap_m":round(max((abs(a-g) for g in support if g is not None),default=99.),6)}

    checks={"prior_ground_and_L2_north_openings_are_byte_identical_in_geometry":all(unchanged.values()),
            "shortwing_deck_bears_tower":abs((lower_ring_level or 0)-level["L15"])<.003,
            "main_roof_above_short_wing_parapet":main_cap-body_top>5.5,
            "east_barrel_exposed_above_main_roof":barrel_top-main_cap>1.9,
            "tilted_ring_vertical_range_above_main":max(ringline)-main_cap>5.5 and max(ringline)-min(ringline)>1.7,
            "clear_recess_behind_south_roof_band":all((a["recess_y_m"] or 0)>4.9 for a in y_checks.values()),
            "ceiling_two_sides_and_rounded_end":all(slots[k] is not None for k in ("window_side_band","wall_side_band","rounded_end_band")),
            "open_middle_of_hall_surround":slots["center_open"] is None,
            "recovered_square_modules":len(panels)==20,
            "return_screen_and_wedges_stand_on_stage":all(d["largest_bottom_gap_m"]<.005 for d in devices.values())}
    vals={"passed":all(checks.values()),"checks":checks,
          "prior_blend_sha256":digest_file(previous),"blend_sha256":digest_file(p0),
          "preserved_component_hash_checks":len(unchanged),"changed_preserved_keys":[k for k,v in unchanged.items() if not v],
          "east_upper":{
              "level_15_m":level["L15"],"short_wing_roof_plane_m":lower_ring_level,"short_wing_parapet_top_m":round(body_top,5),
              "main_canopy_top_m":round(main_cap,5),"main_barrel_cap_m":round(barrel_top,5),
              "vertical_panel_geometry_range_m":[round(tube_z0,5),round(tube_z1,5)],
              "unobstructed_barrel_above_shortwing_m":round(barrel_top-body_top,5),
              "rim_top_m":round(max(ringline),5),"rim_bottom_m":round(min(ringline),5),
              "recess_behind_long_south_band":y_checks},
          "report_hall":{"soft_corner_ceiling_samples_m":slots,"square_light_module_face_count":len(panels),
                         "equipment_contact":devices}}
    (root/"东冠与报告厅专项回读.json").write_text(json.dumps(vals,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(vals,ensure_ascii=False))
    if not vals["passed"]:
        raise ValueError("R02 detail checks failed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=Path(__file__).resolve().parent)
    p.add_argument("--previous",type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    audit(a.root.resolve(),a.previous.resolve())


