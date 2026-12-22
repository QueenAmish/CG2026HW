"""Check Building 104 against saved adjacent campus massing and the frozen terrain seam."""
import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry import CAMPUS, world


def mesh_tree(objects):
    points,faces=[],[]
    for obj in objects:
        offset=len(points)
        points.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend([offset+j for j in f.vertices] for f in obj.data.polygons)
    return BVHTree.FromPolygons(points,faces)


def z_at(tree,xy):
    hit,_,_,_=tree.ray_cast(world(*xy,75),(0,0,-1),80)
    return None if hit is None else hit.z


def verify(frozen):
    bpy.ops.wm.open_mainfile(filepath=str(frozen),load_ui=False)
    baseline=bpy.data.collections["Building_Massing"]
    terrain=next(o for o in bpy.context.scene.objects if o.get("stable_id")=="SYSU-SC/DISPLAY_TERRAIN")
    known={o["part_id"]:o for o in baseline.objects if o.get("part_id")}
    selection=[(r["part_id"],r["name"]) for r in CAMPUS["nearby_buildings"]]
    neighbor_trees={part:mesh_tree([known[part]]) for part,_ in selection if part in known}
    terrain_index=mesh_tree([terrain])
    with bpy.data.libraries.load(str(ROOT/"model.blend"),link=False) as (src,dst):
        dst.collections=["Campus_Model"]
    art=dst.collections[0]
    bpy.context.scene.collection.children.link(art)
    bpy.context.view_layer.update()
    chosen={"wall","foundation","eave","roof","roof_ridge","canopy","stringcourse","pilaster"}
    own=[o for o in art.all_objects if o.get("role") in chosen]
    own_tree=mesh_tree(own)
    own_site=mesh_tree([o for o in art.all_objects if o.get("component_id")=="SITE-V01-ADJUSTED-TERRAIN"])
    overlap=[{"part_id":part,"name":name,
              "saved_mesh_surface_intersections":len(own_tree.overlap(neighbor_trees[part]))}
             for part,name in selection if part in neighbor_trees]
    sides=[(x,-16.14) for x in (-26,-20,-10,0,10,20,30,38)]+[
            (x,46.72) for x in (-26,-20,-10,0,10,20,30,38)]+[
            (edge,y) for edge in (-26.87,38.91) for y in (-12,0,9,17,25,33,41)]
    seams=[]
    for xy in sides:
        old,new=z_at(terrain_index,xy),z_at(own_site,xy)
        seams.append({"axes_xy_m":xy,"frozen_ground_m":old,"art_ground_m":new,
                      "difference_m":None if old is None or new is None else abs(old-new)})
    max_gap=max((sample["difference_m"] for sample in seams if sample["difference_m"] is not None),default=None)
    return {"passed":len(overlap)==len(selection) and all(r["saved_mesh_surface_intersections"]==0 for r in overlap)
            and max_gap is not None and max_gap<=.03 and all(s["difference_m"] is not None for s in seams),
            "part_id":CAMPUS["part_id"],"frozen_context_file":frozen.name,
            "context_scope":"saved adjacent preview massing and saved V01-aligned continuous campus terrain",
            "nearby_meshes":overlap,"site_seam_samples":seams,"max_seam_difference_m":max_gap}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frozen",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    result=verify(args.frozen.resolve())
    content=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    print(content)
    if args.output:
        args.output.write_text(content,encoding="utf-8")
    if not result["passed"]:
        raise ValueError("Frozen context overlaps or terrain seam require review.")
