"""Capture the released R14 north carriers and nearby finished building pieces."""

from pathlib import Path
from shutil import copyfile
import sys

import bpy
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_r13 import HERE, WORK, get, log_key, sha, tris, visible, world_xyz, write
from read_road_edges import BASE
from road_r14 import CODE, ZONE, faces
from verify_r14 import load


COPY=WORK/"R14园北路中段输入副本.blend"
NPZ=WORK/"园北路中段活动承托.npz"
RECEIPT=WORK/"园北路中段活动承托.json"
PIN="0205fc1ed8fd53fa365d18d70b56b71a05ed494bb280d6f8c39bd220010e357b"
LOOK_MIN=np.array([373.,496.,5.0])
LOOK_MAX=np.array([490.,523.,24.0])


def capture(scene):
    carriers=[]
    hard=[]
    output={}
    for obj in scene.objects:
        if not visible(obj) or not len(obj.data.polygons):
            continue
        key=log_key(obj)
        if CODE in obj.data.attributes:
            p=world_xyz(obj)
            f=faces(obj.data)
            start=f"g{len(carriers)}"
            output[start+"_tri"]=p[f]
            output[start+"_code"]=get(obj.data.attributes[CODE].data,"value",len(f),np.int32)
            output[start+"_slots"]=get(obj.data.polygons,"material_index",len(f),np.int32)
            role=obj.data.attributes.get(ZONE)
            output[start+"_zone"]=get(role.data,"value",len(f),np.int32) if role else np.zeros(len(f),dtype=np.int32)
            carriers.append({"id":key,"array":start,"materials":[s.material.name if s.material else "" for s in obj.material_slots]})
            continue
        part=str(obj.get("part_id",""))
        if not (part.endswith("000277") or key.startswith(("R14/APPROACH/","R11/GYM369/","R11.STREET."))):
            continue
        m=np.array(obj.matrix_world)
        box=np.asarray(obj.bound_box)@m[:3,:3].T+m[:3,3]
        if not np.all(box.min(axis=0)<LOOK_MAX) or not np.all(box.max(axis=0)>LOOK_MIN):
            continue
        p=world_xyz(obj)
        f,_,_=tris(obj)
        boxes=p[f]
        limited=(boxes.max(axis=1)>LOOK_MIN).all(axis=1)&(boxes.min(axis=1)<LOOK_MAX).all(axis=1)
        if not limited.any():
            continue
        start=f"f{len(hard)}"
        output[start]=boxes[limited]
        hard.append({"id":key,"array":start})
    np.savez_compressed(NPZ,**output)
    result={"source_sha256":sha(COPY),"carriers":carriers,"other_nearby_geometry":hard}
    write(RECEIPT,result)
    return result


if __name__=="__main__":
    if not COPY.exists():
        if sha(BASE)!=PIN:
            raise ValueError("当前 R14 总装已变化，先核已钉的原输入。")
        copyfile(BASE,COPY)
    if sha(COPY)!=PIN:
        raise ValueError("园北路中段副本出错。")
    result=capture(load(COPY))
    print("R14 YUANBEI CAPTURE",result["source_sha256"],[r["id"] for r in result["carriers"]],
          len(result["other_nearby_geometry"]),flush=True)
