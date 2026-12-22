"""Extract the signed R13 carrier, road layers and protected appurtenances."""

from hashlib import file_digest
import json
from pathlib import Path
from shutil import copyfile
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
WORK=HERE/"取证暂存"
SOURCE=V02/"M3-松园湖短草R13/松园湖_短草与林下R13.blend"
COPY=WORK/"R13道路基线.blend"
PIN="2abf0ebdbe6fce027e45db9270f8a99ea5692c21681264b1fb7ea78a80dca538"
STOCK=WORK/"道路保存网格.npz"
SUMMARY=WORK/"道路保存网格索引.json"
BOUNDS=np.array([[134.,267.],[507.,510.]])


def sha(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def get(block,key,count,dtype):
    a=np.empty(count,dtype=dtype)
    block.foreach_get(key,a)
    return a


def log_key(obj):
    return str(obj.get("component_id",obj.name))


def visible(obj):
    return obj.type=="MESH" and not obj.hide_render and any(not c.hide_render for c in obj.users_collection)


def local_xyz(obj):
    return get(obj.data.vertices,"co",len(obj.data.vertices)*3,np.float32).reshape(-1,3)


def world_xyz(obj):
    mat=np.array(obj.matrix_world)
    return local_xyz(obj)@mat[:3,:3].T+mat[:3,3]


def tris(obj):
    obj.data.calc_loop_triangles()
    elements=obj.data.loop_triangles
    n=len(elements)
    vertices=get(elements,"vertices",n*3,np.int32).reshape(-1,3)
    origin=get(elements,"polygon_index",n,np.int32)
    mats=get(elements,"material_index",n,np.int32)
    return vertices,origin,mats


def match_range(obj):
    mt=np.array(obj.matrix_world)
    bounds=np.array(obj.bound_box)@mt[:3,:3].T+mt[:3,3]
    lo,hi=bounds.min(0),bounds.max(0)
    return np.all(lo[:2]<=BOUNDS[1]) and np.all(hi[:2]>=BOUNDS[0]) and hi[2]>4.5 and lo[2]<22.


def capture(scene):
    arrays={}
    carriers=[]
    roads=[]
    plants=[]
    for obj in scene.objects:
        key=log_key(obj)
        if not visible(obj) or not len(obj.data.polygons):
            if obj.type=="EMPTY" and obj.parent is None and key.startswith(("R10.TREE","R12/FOREST/","R12/PLANTS/","R13/SHRUB/")):
                plants.append({"id":key,"xyz":list(obj.matrix_world.translation)})
            continue
        if "source_surface_code" in obj.data.attributes:
            index=f"g_{len(carriers)}"
            p=world_xyz(obj)
            f,parents,mats=tris(obj)
            code=get(obj.data.attributes["source_surface_code"].data,"value",len(obj.data.polygons),np.int32)[parents]
            arrays[index+"_triangles"]=p[f]
            arrays[index+"_faces"]=f
            arrays[index+"_codes"]=code
            arrays[index+"_materials"]=mats
            carriers.append({"id":key,"name":obj.name,"array":index,"triangle_count":len(f),
                             "materials":[s.material.name if s.material else "" for s in obj.material_slots],
                             "coordinates":[p.min(0).tolist(),p.max(0).tolist()]})
            continue
        feature=str(obj.get("feature_id",""))
        part=str(obj.get("part_id",""))
        indexed=key.startswith(("R11.STREET.","R11/GYM369/EDGE/","R11/PAVING/","R12/ROAD/","R11/R09/"))
        local_stone=feature.startswith("CAMPUS/PAVE/")
        existing_crossing=part.endswith(("000277","000278")) and any(s in (key+" "+obj.name).lower() for s in ("step","stair","platform","footing","curb","ramp","门槛","台阶"))
        if not (indexed or local_stone or existing_crossing) or not match_range(obj):
            continue
        index=f"r_{len(roads)}"
        p=world_xyz(obj)
        f,_,mats=tris(obj)
        arrays[index+"_triangles"]=p[f]
        roads.append({"id":key,"feature_id":feature,"name":obj.name,"array":index,"triangle_count":len(f),
                      "materials":[s.material.name if s.material else "" for s in obj.material_slots],
                      "coordinates":[p.min(0).tolist(),p.max(0).tolist()]})
    if len(carriers)<4 or not any(r["id"].startswith("R11.STREET.MARK") for r in roads):
        raise ValueError("R13 道路只读基线缺可见承托或原核定标线。")
    np.savez_compressed(STOCK,**arrays)
    info={"source_sha256":PIN,"ground":carriers,"road_protection":roads,"plants":plants}
    write(SUMMARY,info)
    return info


def open_baseline():
    if sha(SOURCE)!=PIN:
        raise ValueError("R13 源件 SHA 与锁定记录不同。")
    if not COPY.exists():
        WORK.mkdir(exist_ok=True)
        copyfile(SOURCE,COPY)
    if sha(COPY)!=PIN:
        raise ValueError("道路只读副本与 R13 校验值不同。")
    bpy.ops.wm.open_mainfile(filepath=str(COPY),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    return scene


if __name__=="__main__":
    read=capture(open_baseline())
    print("R14 BASE",[(r["id"],r["triangle_count"]) for r in read["ground"]],len(read["road_protection"]),len(read["plants"]),flush=True)
