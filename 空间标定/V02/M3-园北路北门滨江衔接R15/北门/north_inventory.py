"""Inventory the north gate and nearby R09 archive assets without modifying it."""

import gzip
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
R09=V02/"M3-核心区步行接合R09"
R07=V02/"M3-北门广场精修R07"
BASE=R09/"中山大学南校园_全校园环境R09.blend"
PIN="ee5da2e3c856a352941a8fb85f146f6985798cca50dc60814dff9df57b327338"
LIMIT=(105.,575.,270.,758.)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def key(o):
    return o.get("component_id") or o.get("feature_id") or o.name


def bounds(o):
    points=[o.matrix_world@Vector(p) for p in o.bound_box]
    return [float(fn(p[i] for p in points)) for fn in (min,max) for i in range(3)]


def overlap(box, limit=LIMIT):
    return box[0]<=limit[2] and box[3]>=limit[0] and box[1]<=limit[3] and box[4]>=limit[1]


def shape_points(shape):
    return [p for polygon in (shape["coordinates"] if shape["type"]=="MultiPolygon" else [shape["coordinates"]])
            for ring in polygon for p in ring]


def spatial_index():
    index=read(R09/"冻结空间索引.json")
    details={r["part_id"]:r for r in read(R09/"建筑装配清单.json")["detailed"]}
    result=[]
    for item in index["mass_outlines"]:
        points=shape_points(item["shape"])
        box=[fn(p[i] for p in points) for fn in (min,max) for i in range(2)]
        if not (box[0]<=LIMIT[2] and box[2]>=LIMIT[0] and box[1]<=LIMIT[3] and box[3]>=LIMIT[1]):
            continue
        label=item["part_id"]
        model=details.get(label)
        result.append({"part_id":label,"name":item["name"],"bounds_xy":box,"source_asset":model["asset"] if model else None,
                       "exterior_collection":"Exterior_"+label[-6:] if model else None,
                       "source_state":model["state"] if model else "outline_only"})
    return result,index


def triangulated(objs):
    vertices,faces=[],[]
    labels=[]
    for o in objs:
        m=o.data
        of=len(vertices)
        m.calc_loop_triangles()
        tr=o.matrix_world
        vertices.extend(tuple(tr@p.co) for p in m.vertices)
        faces.extend(tuple(of+i for i in f.vertices) for f in m.loop_triangles)
        labels.extend(key(o) for _ in m.loop_triangles)
    return BVHTree.FromPolygons(vertices,faces,all_triangles=True),labels


def ray(tree,labels,xy):
    p,_,i,_=tree.ray_cast((*xy,40),(0,0,-1),70)
    return {"z":float(p.z),"surface":labels[i]} if p is not None else None


def main():
    actual=digest(BASE)
    if actual!=PIN:
        raise RuntimeError(f"Unexpected archived R09 source: {actual}")
    detailed,index=spatial_index()
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    around=[]
    terrains=[]
    shape_meshes=[]
    for o in scene.objects:
        if o.type!="MESH" or not len(o.data.vertices):
            continue
        box=bounds(o)
        if not overlap(box):
            continue
        tag=key(o)
        role=o.get("environment_role",o.get("role"))
        entry={"key":tag,"object":o.name,"bounds":box,"role":role,"vertex_count":len(o.data.vertices),
               "collections":[c.name for c in o.users_collection],"visible":not o.hide_render}
        if role=="continuous_surface":
            terrains.append(o)
        if "北" in o.name or "NORTH" in tag or "301035491" in tag or "999069195" in tag:
            around.append(entry)
        if role in {"continuous_surface","granite_slabs","local_grade","seam_terrain"} or (
            "广场" in o.name and not o.get("part_id")
        ):
            if not o.hide_render:
                shape_meshes.append(o)
    raw,raw_labels=triangulated(terrains)
    paved,paved_labels=triangulated(shape_meshes)
    plan=read(R07/"北门广场地形与铺装.json")
    probes={"road_connector":[(178.5448846,632.4160237),(177.2925144,634.6943703),(180.6428203,633.7389371),
                             (179.7344867,645.0947209),(181.4456679,644.7704487),(183.1396013,644.3727180)],
            "arch_bases":[r[:2] for r in plan["base_foot_checks"]],
            "plaza_link":[(186.0,666.0),(187.3,683.0),(186.5,696.5),(187.9,714.65),(192.5,738.),(194.8,750.)]}
    evidence={}
    for label,items in probes.items():
        evidence[label]=[{"xy":xy,"R09_TIN":ray(raw,raw_labels,xy),"R09_visible_hardscape":ray(paved,paved_labels,xy)} for xy in items]
    descriptions=[{"name":c.name,"objects":len(c.objects),"linked_from":c.library.filepath if c.library else None}
                  for c in bpy.data.collections if any(k in c.name for k in ("北门","R07","Exterior_")) and (
                      "Exterior_" not in c.name or any(c.name==m["exterior_collection"] for m in detailed)
                  )]
    entry={"R09_sha256":actual,"candidates":detailed,"nearby_saved_objects":around,"collections":descriptions,
           "terrain_count":len(terrains),"north_control_height_readback":evidence}
    (HERE/"北门R09资产与承托盘点.json").write_text(json.dumps(entry,ensure_ascii=False,indent=2),encoding="utf-8")
    print("R15 full R09 read-only",actual,flush=True)
    print("Near buildings",[(o["part_id"][-6:],o["name"],o["source_asset"]) for o in detailed],flush=True)
    print("Gate collections",[r for r in descriptions if "北门" in r["name"] or "R07" in r["name"]],flush=True)
    print("Gate entries",[(r["key"],r["object"],r["visible"]) for r in around],flush=True)
    print("Approach",evidence["road_connector"],flush=True)
    print("Column base",evidence["arch_bases"],flush=True)


if __name__=="__main__":
    main()
