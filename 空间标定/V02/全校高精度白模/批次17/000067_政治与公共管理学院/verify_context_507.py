"""Compare the saved 507 terrain and envelope to the frozen campus and its adjoining 505."""

import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry import PLAN, world


def tree(obj):
    points=[obj.matrix_world @ p.co for p in obj.data.vertices]
    return BVHTree.FromPolygons(points,[tuple(face.vertices) for face in obj.data.polygons])


def silhouette(obj):
    pts=[(obj.matrix_world @ p.co).to_2d() for p in obj.data.vertices]
    return [pts[index] for index in geometry.convex_hull_2d(pts)]


def distance_outline(a,b):
    cases=[(a,b),(b,a)]
    best=math.inf
    for points,segments in cases:
        for p in points:
            for q0,q1 in zip(segments,segments[1:]+segments[:1]):
                nearest,t=geometry.intersect_point_line(p,q0,q1)
                if not 0<=t<=1:
                    nearest=q0 if t<0 else q1
                best=min(best,(p-nearest).length)
    return best


def zhit(mesh,x,y):
    p=mesh.ray_cast((x,y,38),(0,0,-1),40)[0]
    if p is None:
        raise ValueError(f"Unknown saved terrain height at {x:.5f}, {y:.5f}")
    return p.z


def main():
    campus=Path(sys.argv[sys.argv.index("--")+1]).resolve()
    if not campus.is_file():
        raise ValueError("Pass the frozen campus massing blend after --")
    building=ROOT/"model.blend"
    model=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
    digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(building),load_ui=False)
    with bpy.data.libraries.load(str(campus),link=False) as (source,target):
        names=[name for name in source.objects if name=="法学院" or name.startswith("校园连续地表")]
        if len(names)!=2:
            raise ValueError(f"Unexpected frozen context object names: {names}")
        target.objects=names
    parent=bpy.data.collections.new("Temporary context for independent check")
    bpy.context.scene.collection.children.link(parent)
    for obj in target.objects:
        parent.objects.link(obj)
    bpy.context.view_layer.update()
    near=next(obj for obj in target.objects if str(obj.get("part_id","")).endswith("000098"))
    context_terrain=next(obj for obj in target.objects if obj!=near)
    ramp=bpy.data.objects["507-SITE-TERRAIN-PATCH"]
    current_tree=tree(ramp)
    original=tree(context_terrain)
    shell_names=("507-S-FULL-HEIGHT-BRICK-PIER-1","507-S-FULL-HEIGHT-BRICK-PIER-2",
                 "507-E-END-WALL-L1","507-W-END-WALL-L1","507-N-PROJECTING-PORTAL-WALL-L1")
    planar=[point for name in shell_names for point in silhouette(bpy.data.objects[name])]
    footprint=[planar[i] for i in geometry.convex_hull_2d(planar)]
    adjacent=silhouette(near)
    gap=distance_outline(footprint,adjacent)
    patchgap=distance_outline(silhouette(ramp),adjacent)
    if gap<5 or patchgap<2:
        raise ValueError(f"507 display too close to frozen 505: {gap}, patch {patchgap}")
    left,right,start,end=model["site_model"]["display_extent_uv_m"]
    rows=[]
    for k in range(13):
        t=k/12
        a,b=left+t*(right-left),start+t*(end-start)
        for u,v,du,dv in [(a,start,0,.012),(a,end,0,-.012),
                          (left,b,.012,0),(right,b,-.012,0)]:
            # Pull corners a fraction inside the display triangles to avoid edge-precision ambiguity.
            uu=max(left+.012,min(right-.012,u+du))
            vv=max(start+.012,min(end-.012,v+dv))
            x,y,_=world(uu,vv,0)
            f0=zhit(original,x,y)
            f1=zhit(current_tree,x,y)
            rows.append({"uv_m":[uu,vv],"frozen_z_m":f0,"saved_patch_z_m":f1,
                         "difference_m":f1-f0})
    edge=max(abs(row["difference_m"]) for row in rows)
    if edge>.030:
        raise ValueError(f"Edge exceeds project terrain limit: {edge}")
    all_world=[near.matrix_world @ v.co for v in near.data.vertices]
    lower=min(v.z for v in all_world)
    around=[]
    center=sum((p.to_2d() for p in all_world),Vector((0.,0.)))/len(all_world)
    for p in all_world:
        if abs(p.z-lower)>.004:
            continue
        base=p.to_2d().lerp(center,.007)
        surface=zhit(original,base.x,base.y)
        around.append({"adjacent_xy":[base.x,base.y],"base_z_m":p.z,
                       "frozen_surface_z_m":surface,"base_minus_surface_m":p.z-surface})
    out={"passed":True,"model_sha256":digest(building),"frozen_context_sha256":digest(campus),
         "frozen_context_filename":campus.name,"adjacent_part_id":near["part_id"],
         "adjacent_mesh_vertices":len(near.data.vertices),
         "adjacent_mesh_state":near["role"],"display_gap_to_505_m":gap,"site_patch_gap_to_505_m":patchgap,
         "terrain_edge_profile_count":len(rows),"max_terrain_edge_error_m":edge,
         "terrain_edge_details":rows,"adjacent_505_frozen_foot_points":around}
    (ROOT/"context_check.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in out.items() if k!="terrain_edge_details"},ensure_ascii=False))


if __name__=="__main__":
    main()
