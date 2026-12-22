"""Reopen R16 and verify its actual routes, interiors and terrain junctions."""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import BASE,BASE_SHA,FINAL,REVIEW,WHITE,digest,read,write


def ground_tree(scene,older):
    vv,ff=[],[]
    offset=0
    for o in scene.objects:
        if o.type!="MESH" or o.hide_render or not len(o.data.polygons):
            continue
        key=o.get("component_id","")
        if older:
            included=((key.startswith(("R15/CONTEXT/","R11/SITE/GROUND/","R12/SITE/GROUND/","R15/ROAD/"))
                       and o.data.attributes.get("source_surface_code") is not None)
                      or key=="local-frozen-land-display-contact-and-entry-transition"
                      or (key=="SITE-graded-surface" and o.get("part_id","").endswith("289"))
                      or key=="R15/CONTEXT/NORTH-LAKE")
        else:
            included=(key=="R16/SITE/NATIVE" or key.startswith("R16/ROAD/BED/")
                      or "r16_site_plan" in o or key.startswith("R16/BUILDING/000011/ENTRY/SUPPORT-"))
        if not included:
            continue
        raw=np.empty(len(o.data.vertices)*3,np.float32)
        o.data.vertices.foreach_get("co",raw)
        t=np.asarray(o.matrix_world)
        p=raw.reshape(-1,3)@t[:3,:3].T+t[:3,3]
        o.data.calc_loop_triangles()
        inds=np.empty(len(o.data.loop_triangles)*3,np.int32)
        o.data.loop_triangles.foreach_get("vertices",inds)
        vv.append(p)
        ff.append(inds.reshape(-1,3)+offset)
        offset+=len(p)
    assert ff,older
    return BVHTree.FromPolygons(np.concatenate(vv).tolist(),np.concatenate(ff).tolist(),all_triangles=True)


def hit(tree,xy):
    p=tree.ray_cast((*xy,38.),(0,0,-1),65.)[0]
    return None if p is None else float(p.z)


def site_seams(scene):
    before=ground_tree(scene,True)
    after=ground_tree(scene,False)
    data=read(REVIEW/"R16场地装配记录.json")
    result=[]
    for row in data["handoff_probe_groups"]:
        v=hit(before,row["old_xy_m"])
        u=hit(after,row["new_xy_m"])
        result.append({**row,"older_display_m":v,"new_display_m":u,
                       "height_difference_m":abs(v-u) if v is not None and u is not None else None})
    good=[x for x in result if x["height_difference_m"] is not None]
    assert len(good)>=25,len(good)
    road_side=[r for r in good if 116.<r["old_xy_m"][0]<126. and 480.<r["old_xy_m"][1]<506.]
    overview={"seam_samples":len(result),"both_surfaces_support":len(good),
              "largest_paired_difference_m":max(r["height_difference_m"] for r in good),
              "north_lake_road_edge_pairs":len(road_side),
              "largest_north_lake_road_edge_difference_m":max(r["height_difference_m"] for r in road_side) if road_side else None,
              "first_differences_over_3cm":sorted((r for r in good if r["height_difference_m"]>.03),
                                                 key=lambda r:r["height_difference_m"],reverse=True)[:60]}
    return overview


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--final",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    white=read(REVIEW/"白模装配记录.json")
    assert digest(BASE)==BASE_SHA and digest(WHITE)==white["sha256"]
    current=FINAL if args.final else WHITE
    stamp=digest(current)
    bpy.ops.wm.open_mainfile(filepath=str(current),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert scene.unit_settings.scale_length==1. and not bpy.data.libraries
    assert not any(i.type=="IMAGE" and i.source=="FILE" and not i.packed_file for i in bpy.data.images)
    import building_r16
    import road_r16
    road=road_r16.review_final(scene)
    b=building_r16.review_final(scene)
    report={"sha256":stamp,"white_sha256":white["sha256"],"road":road,"building":b,"site":site_seams(scene)}
    if args.final:
        from finish_r16 import review_finish
        report["materials_and_planting"]=review_finish(scene)
    report["passed"]=True
    write(REVIEW/("精修保存件验收.json" if args.final else "白模保存件验收.json"),report)
    print("R16 REOPEN PASS",stamp,"site",report["site"]["both_surfaces_support"],flush=True)


if __name__=="__main__":
    main()
