"""Read the locked R14 western road edge and standing R09 paving pieces."""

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
R14=V02/"M3-松园湖样板R14/松园湖_道路与植被样板R14.blend"
R09_DIR=V02/"M3-核心区步行接合R09"
R09=R09_DIR/"中山大学南校园_全校园环境R09.blend"
R14_COPY=WORK/"R14道路输入副本.blend"
R14_PIN="c439cf36bfda48da5f68baac1b4799f7df0e447c0f82a79e9a021a6ac182ed83"
ARCHIVE=WORK/"R14接头与R09原铺面.npz"
INDEX=WORK/"R14接头与R09原铺面索引.json"
EDGE=(353.,501.,385.,530.)
REGION=(156.,501.,378.,649.)


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def take(collection,prop,n,dtype):
    value=np.empty(n,dtype=dtype)
    collection.foreach_get(prop,value)
    return value


def key(o):
    return str(o.get("component_id",o.name))


def visible(o):
    return o.type=="MESH" and not o.hide_render and any(not c.hide_render for c in o.users_collection)


def xyz(o):
    x=take(o.data.vertices,"co",len(o.data.vertices)*3,np.float32).reshape(-1,3)
    m=np.asarray(o.matrix_world,dtype=float)
    return x@m[:3,:3].T+m[:3,3]


def triangles(o):
    o.data.calc_loop_triangles()
    t=o.data.loop_triangles
    n=len(t)
    return take(t,"vertices",3*n,np.int32).reshape(-1,3),take(t,"polygon_index",n,np.int32)


def overlaps(tri,rect):
    x,y,e,n=rect
    a,b=tri[:,:,:2].min(1),tri[:,:,:2].max(1)
    return (a[:,0]<e)&(a[:,1]<n)&(b[:,0]>x)&(b[:,1]>y)


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    s.frame_set(1)
    return s


def open_r14():
    if digest(R14)!=R14_PIN:
        raise ValueError("R15 的 R14 已封样板与记录不符。")
    if not R14_COPY.exists():
        WORK.mkdir(exist_ok=True)
        copyfile(R14,R14_COPY)
    if digest(R14_COPY)!=R14_PIN:
        raise ValueError("西接头独立道路副本指纹不符。")
    return load(R14_COPY)


def capture():
    store={}
    north=[]
    oids=[]
    for o in open_r14().objects:
        if not visible(o) or "source_surface_code" not in o.data.attributes:
            continue
        p=xyz(o)
        f,origin=triangles(o)
        t=p[f]
        include=overlaps(t,EDGE)
        if include.any():
            code=take(o.data.attributes["source_surface_code"].data,"value",len(o.data.polygons),np.int32)
            north.append(t[include])
            oids.append(key(o))
            store[f"r14_code_{len(north)-1}"]=code[origin][include]
    store["r14_edge"]=np.concatenate(north)
    matched=[]
    source=load(R09)
    bounds=np.array(REGION)
    for o in source.objects:
        if not visible(o) or "source_surface_code" in o.data.attributes:
            continue
        f=str(o.get("feature_id",""))
        feature=key(o)
        if not (f.startswith("CAMPUS/PAVE/") or "北门" in feature or feature.startswith(("R05/","R06/","R09/SITE/"))):
            continue
        m=np.asarray(o.matrix_world)
        world=np.asarray(o.bound_box)@m[:3,:3].T+m[:3,3]
        if np.any(world[:,:2].max(axis=0)<bounds[:2]) or np.any(world[:,:2].min(axis=0)>bounds[2:]):
            continue
        p=xyz(o)
        fs,parents=triangles(o)
        triangle=p[fs]
        include=overlaps(triangle,REGION)
        if include.any():
            name=f"r09_hard_{len(matched)}"
            store[name]=triangle[include]
            matched.append({"key":feature,"feature_id":f,"array":name,"bounds":[p.min(0).tolist(),p.max(0).tolist()],
                            "triangles":int(include.sum()),"mesh_name":o.name})
    np.savez_compressed(ARCHIVE,**store)
    result={"source_R14_sha256":R14_PIN,"source_R09_scene_sha256":digest(R09),"west_seam_carriers":oids,"R09_existing_active_pavers":matched}
    write(INDEX,result)
    print("R15 PINNED INPUT",oids,[(r["feature_id"],r["triangles"]) for r in matched],flush=True)


if __name__=="__main__":
    capture()
