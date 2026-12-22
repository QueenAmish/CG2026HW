"""Read the locked R11 walking surfaces and the mesh projections that must remain visible."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
R11=V02/"M3-松园湖白模复核R11"
MASTER=R11/"松园湖_建筑与场地复核R11.blend"
WORK=HERE/"取证暂存"
COPY=WORK/"R11路面输入副本.blend"
LOCK="5e0dcf37e5111f809549be6382dc8a084b479544c30c968790c48c679b48fa54"


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def native(block,name,k,dtype):
    data=np.empty(k,dtype=dtype)
    block.foreach_get(name,data)
    return data


def world(obj):
    p=native(obj.data.vertices,"co",len(obj.data.vertices)*3,np.float32).reshape(-1,3)
    mat=np.asarray(obj.matrix_world,dtype=float)
    return p@mat[:3,:3].T+mat[:3,3]


def triangles(obj):
    obj.data.calc_loop_triangles()
    loop=obj.data.loop_triangles
    f=native(loop,"vertices",len(loop)*3,np.int32).reshape(-1,3)
    origin=native(loop,"polygon_index",len(loop),np.int32)
    m=native(loop,"material_index",len(loop),np.int32)
    return f,origin,m


def visible(obj):
    return obj.type=="MESH" and not obj.hide_render and any(not x.hide_render for x in obj.users_collection)


def keys(obj):
    key=str(obj.get("component_id",obj.name))
    return key,str(obj.get("feature_id",key)),str(obj.get("part_id",""))


def shape_role(obj):
    key,id_,part=keys(obj)
    lower=(key+" "+obj.name).lower()
    if key.startswith("R11/PAVING/") or id_.startswith("CAMPUS/PAVE/"):
        return "old_units"
    if "drain" in lower or "检修盖" in lower or "雨水箅" in lower:
        return "drain"
    if key.startswith("R11.STREET.MARK") or any(x in lower for x in ("parking-visible","zebra","crosswalk","停车线","横道")):
        return "mark"
    if key.startswith(("R11.STREET.CURB","R10.GARDEN.road.","R10.GARDEN.alumni.west.flush.")) or "缘石" in lower:
        return "edging"
    if key.startswith("R10.GARDEN.songtao.south.lamp."):
        return "pole"
    if part.endswith(("000277","000278","000287","000002","000274")) and not obj.get("room_id"):
        if any(x in lower for x in ("step","stair","threshold","ground","forecourt","plaza","walk","ramp","landing","paving","踏步","门槛","平台","台阶","院坪","基座")):
            return "entrance"
    return None


def open_copy():
    if digest(COPY)!=LOCK or digest(MASTER)!=LOCK:
        raise ValueError("R12 路面输入要求锁定 5e0dcf37 的 R11 保存副本。")
    bpy.ops.wm.open_mainfile(filepath=str(COPY),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    return scene


def survey(scene):
    ground_tri,ground_codes,ground_finish=[],[],[]
    raw,finish,features,trees={},{},[],[]
    old_units=0
    ground_source=[]
    for obj in scene.objects:
        key,id_,part=keys(obj)
        if obj.type=="EMPTY" and obj.parent is None and part.startswith(("R10-TREES","R10-UNDERSTORY","R10-BUFFER")) and not obj.hide_render:
            trees.append({"id":key,"xyz":list(obj.matrix_world.translation)})
        if not visible(obj) or not len(obj.data.polygons):
            continue
        if "source_surface_code" in obj.data.attributes:
            p=world(obj)
            f,parent,m=triangles(obj)
            slots=[s.material.name if s.material else "" for s in obj.material_slots]
            m_ids=np.array([finish.setdefault(n,len(finish)) for n in slots],dtype=int)
            codes=native(obj.data.attributes["source_surface_code"].data,"value",len(obj.data.polygons),np.int32)
            ground_tri.append(p[f]); ground_codes.append(codes[parent]); ground_finish.append(m_ids[m])
            ground_source.append({"id":key,"triangles":len(f),"material_names":slots})
            continue
        role=shape_role(obj)
        if role is None:
            continue
        p=world(obj)
        f,again,mat=triangles(obj)
        selected=p[f]
        if role=="entrance" and p[:,2].min()>25.:
            continue
        label=f"f_{len(features)}"
        raw[label]=selected
        raw[label+"_mat"]=mat
        count=int(obj.get("units",0))
        if key.startswith("R11/PAVING/"):
            old_units+=count
        features.append({"id":key,"feature_id":id_,"name":obj.name,"part":part,"role":role,"record":label,
                         "bounds":[*p.min(0).tolist(),*p.max(0).tolist()],"triangles":len(selected),"units":count,
                         "materials":[s.material.name if s.material else "" for s in obj.material_slots]})
    raw["ground_triangles"]=np.concatenate(ground_tri)
    raw["ground_codes"]=np.concatenate(ground_codes)
    raw["ground_finish"]=np.concatenate(ground_finish)
    if old_units!=4410:
        raise ValueError(f"保存版原4410块铺石数量不符 {old_units}")
    result={"scene_sha256":LOCK,"visible_ground":ground_source,"ground_material_index":finish,"features":features,
            "old_R11_closed_units":old_units,"trees":trees,"roles":dict(Counter(f["role"] for f in features))}
    np.savez_compressed(WORK/"R11路面与旧构件保存网格.npz",**raw)
    (WORK/"R11路面实体库存.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return result


if __name__=="__main__":
    d=survey(open_copy())
    print("R12 ROAD INVENTORY",d["old_R11_closed_units"],d["roles"],d["ground_material_index"],flush=True)
