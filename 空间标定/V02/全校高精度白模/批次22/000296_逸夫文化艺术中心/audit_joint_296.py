import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


def common_scene(path):
    with bpy.data.libraries.load(str(path/"model.blend"),link=False) as (source,target):
        if "Campus_Model" not in source.collections:
            raise ValueError(f"Missing Campus_Model in {path}")
        target.collections=["Campus_Model"]
    coll=target.collections[0]
    bpy.context.scene.collection.children.link(coll)
    return coll


def saved_site(coll):
    vertices,faces=[],[]
    for obj in coll.all_objects:
        if obj.type!="MESH" or obj.get("role") not in {"site","terrain","site_finish"}:
            continue
        offset=len(vertices)
        vertices.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend(tuple(offset+i for i in p.vertices) for p in obj.data.polygons)
    if not faces:
        raise ValueError(f"Missing terrain mesh {coll.name}")
    return BVHTree.FromPolygons(vertices,faces)


def sample(terrain,xy):
    hit=terrain.ray_cast(Vector((*xy,60.)),Vector((0,0,-1)),58.)[0]
    return None if hit is None else hit.z


parser=argparse.ArgumentParser()
parser.add_argument("neighbour",type=Path)
parser.add_argument("--home",type=Path,default=Path(__file__).resolve().parent)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
home=args.home if (args.home/"model.blend").exists() else args.home/"building"
adjacent=args.neighbour
bpy.ops.wm.read_factory_settings(use_empty=True)
first,second=common_scene(home),common_scene(adjacent)
bpy.context.view_layer.update()
surfaces=[saved_site(collection) for collection in (first,second)]
concept=json.loads((home/"同坐标概念.json").read_text(encoding="utf-8"))
frame=concept["local_building_frame"]
u,v,o=frame["u_unit"],frame["v_unit"],frame["origin_xy_m"]
world=Matrix(((u[0],v[0],0,o[0]),(u[1],v[1],0,o[1]),(0,0,1,0),(0,0,0,1)))
crossings={}
for along in (28,36,44,52,60,68,76,84):
    rows=[]
    for j in range(33):
        cross=-13+j*.5
        xy=(world@Vector((along,cross,0)))[:2]
        z,z_adjacent=[sample(terrain,xy) for terrain in surfaces]
        if z is not None or z_adjacent is not None:
            rows.append({"v_m":cross,"xy_v01_m":list(xy),"494_m":z,"488_m":z_adjacent,"delta_m":None if z is None or z_adjacent is None else z-z_adjacent})
    crossings[str(along)]=rows
values=[r["delta_m"] for rows in crossings.values() for r in rows if r["delta_m"] is not None]


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()


audit={"494_with_488":"V01 saved-site cross sections perpendicular to southern campus lane",
       "source_blend_sha256":{"494":sha(home/"model.blend"),"488":sha(adjacent/"model.blend")},
       "dual_ground_samples":len(values),"max_overlap_surface_difference_m":max(map(abs,values)) if values else None,
       "sections_by_494_u_m":crossings}
(home/"南侧与488保存网格接边.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({k:v for k,v in audit.items() if k!="sections_by_494_u_m"},ensure_ascii=False))
