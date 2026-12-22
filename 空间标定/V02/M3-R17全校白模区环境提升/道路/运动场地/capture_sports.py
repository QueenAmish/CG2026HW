"""Read the signed sports surfaces, existing overlay meshes, and nearby public supports."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sports_common import DUMP, FROZEN, INDEX, LAND, ORIGINAL_SLOT, R17, SIGNED, SMALL, WORK, put, read, sha


def identity(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def matrix(seq,key,shape,dtype):
    raw=np.empty(shape,dtype)
    seq.foreach_get(key,raw.ravel())
    return raw


def world(obj):
    local=matrix(obj.data.vertices,"co",(len(obj.data.vertices),3),"f4").astype(float)
    a=np.asarray(obj.matrix_world,dtype=float)
    return local@a[:3,:3].T+a[:3,3]


def candidates():
    scene_index=read(R17/"工作"/"环境构件索引.json.gz")
    tagged=[r for r in scene_index if r["id"].startswith("CAMPUS/TERRAIN/") and r["id"].endswith("/3")]
    contains=[r for r in scene_index if r["id"].startswith("CAMPUS/OPEN/")]
    in_others=[r for r in scene_index if any(s==ORIGINAL_SLOT for s in r["materials"]) and r["kind"]=="MESH"]
    return sorted({r["name"] for r in (*tagged,*contains,*in_others)})


def extract(scene):
    WORK.mkdir(exist_ok=True)
    baseline=sha(LAND)
    receipt=read(SIGNED)
    if baseline!=receipt["sha"]:
        raise ValueError("运动地表不是地面审计的签名接收底图")
    names=candidates()
    with bpy.data.libraries.load(str(LAND),link=False) as (source,target):
        chosen=set(source.objects)&set(names)
        extra=[n for n in source.objects if n.startswith("E") and n.endswith(" · 运动场")]
        target.objects=sorted(set(extra)|chosen)
    collection=bpy.data.collections.new("R17 · 运动场地真值路面")
    scene.collection.children.link(collection)
    for obj in target.objects:
        collection.objects.link(obj)
    scene.view_layers[0].update()
    if len(bpy.data.scenes)!=1:
        raise ValueError("运动场取样不应引入校园母场景")
    data={};rows=[]
    for obj in target.objects:
        if obj.type!="MESH" or obj.hide_render or not len(obj.data.vertices):
            continue
        record(obj,data,rows)
    physical=[r for r in rows if ORIGINAL_SLOT in r["slots"]]
    if len(physical)!=receipt["mat"][ORIGINAL_SLOT]["objects"]:
        raise ValueError(f"只读已核 运动场对象数量错误 {len(physical)}")
    np.savez_compressed(DUMP,**data)
    put(INDEX,{"sha256":baseline,"slot_audit":receipt["mat"][ORIGINAL_SLOT],"records":rows,
               "unloaded_plan_names":sorted(set(names)-chosen)})
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(SMALL),compress=True)
    print("Sports real terrain sample",[(r["id"],r["faces"],r["slots"].index(ORIGINAL_SLOT)) for r in physical],SMALL.stat().st_size,flush=True)


def record(obj,data,rows):
    m=obj.data
    xyz=world(obj)
    m.calc_loop_triangles()
    t=matrix(m.loop_triangles,"vertices",(len(m.loop_triangles),3),"i4")
    parents=matrix(m.loop_triangles,"polygon_index",len(t),"i4")
    mats=matrix(m.polygons,"material_index",len(m.polygons),"i4")
    if (attribute:=m.attributes.get("source_surface_code")) and attribute.domain=="FACE" and attribute.data_type=="INT":
        code=matrix(attribute.data,"value",len(m.polygons),"i4")
    else:
        code=np.full(len(m.polygons),-1,"i4")
    key=f"t{len(rows):03d}"
    data[key]=xyz[t];data[key+"_face"]=parents;data[key+"_mat"]=mats[parents];data[key+"_code"]=code[parents]
    rows.append({"id":identity(obj),"name":obj.name,"token":key,"faces":len(m.polygons),"triangles":len(t),
                 "min":xyz.min(0).tolist(),"max":xyz.max(0).tolist(),"slots":[s.material.name if s.material else "" for s in obj.material_slots]})


if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    extract(bpy.context.scene)
