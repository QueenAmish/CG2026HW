"""Sample the saved entry and site in four reproducible section planes."""

import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from check_336 import mesh_tree,cast


def readback(root):
    meta=json.loads((root/"model.json").read_text(encoding="utf-8"))
    top=root/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(top),load_ui=False)
    bpy.context.view_layer.update()
    objs={o["component_id"]:o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"}
    frozen_data=json.loads(gzip.decompress((root/"terrain_input.json.gz").read_bytes()))
    frozen=BVHTree.FromPolygons([Vector(p) for p in frozen_data["vertices"]],frozen_data["faces"])
    display=mesh_tree([objs["336-site-display"]])
    steps=mesh_tree([o for name,o in objs.items() if name.startswith("336-entry-step-")
                    or name=="336-entry-upper-landing"])
    roof_objects=[o for key,o in objs.items() if key.endswith("-deck")]
    roof=mesh_tree(roof_objects)
    O=Vector(meta["local_origin_xy_m"])
    U=Vector(meta["local_x_axis_world"])
    V=Vector(meta["local_y_axis_world"])
    w,d=meta["frozen_perimeter_local_m"][1],meta["frozen_perimeter_local_m"][3]
    cx,cy=w/2,d/2
    def world(x,y,z):
        p=O+x*U+y*V
        return Vector((p.x,p.y,z))
    def local(pt):
        f=Vector(pt[:2])-O
        return f.dot(U),f.dot(V),pt[2]
    def sample(x,y):
        xyz=world(x,y,65)
        result=[]
        for t in (frozen,display,steps,roof):
            hit=cast(t,xyz,(0,0,-1),58)
            result.append(None if hit is None else float(hit.z))
        return result
    def trace(along,start,end,at,num=251):
        a=[]
        for i in range(num):
            pos=start+(end-start)*i/(num-1)
            x,y=(pos,at) if along=="x" else (at,pos)
            a.append([pos,*sample(x,y)])
        return a
    roof_projection={}
    for obj in roof_objects:
        world_pts=[obj.matrix_world@q.co for q in obj.data.vertices]
        top_points=world_pts[len(world_pts)//2:]
        roof_projection[obj["component_id"]]=[local(p) for p in top_points]
    wall_objs=[objs[f"336-{side}-L1-wall"] for side in ("south","east","north","west")]
    wall_verts=[local(obj.matrix_world@p.co) for obj in wall_objs for p in obj.data.vertices]
    wall_bounds=[min(p[0] for p in wall_verts),max(p[0] for p in wall_verts),
                 min(p[1] for p in wall_verts),max(p[1] for p in wall_verts)]
    stations={
        "entry_cross_lower":{"axis":"x","at_local_m":-2.48,"data":trace("x",cx-7.2,cx+7.2,-2.48)},
        "entry_cross_upper":{"axis":"x","at_local_m":-1.42,"data":trace("x",cx-7.2,cx+7.2,-1.42)},
        "entry_from_road":{"axis":"y","at_local_m":cx,"data":trace("y",-7.1,4.6,cx)},
        "terrain_and_roof":{"axis":"x","at_local_m":cy,"data":trace("x",-7.55,w+7.0,cy,310)},
    }
    result={"display_revision":meta["display_revision"],
            "columns":["local_station_m","frozen_terrain_z_m","saved_display_surface_z_m",
                       "saved_entry_support_z_m","saved_roof_deck_z_m"],
            "wall_bounds_saved_m":wall_bounds,"roof_deck_upper_vertices_local_m":roof_projection,
            "sections":stations}
    (root/"地形与屋面保存版剖线.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    readback(Path(sys.argv[-1]).resolve() if "--" in sys.argv else ROOT)

