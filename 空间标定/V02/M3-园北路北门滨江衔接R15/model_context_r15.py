"""Append the local campus terrain and the accepted Scholars' Hall model."""

import bpy
import numpy as np
from mathutils import Vector

from project_r15 import REVIEW, V02, digest, read
from model_city_r15 import group, mesh, planar


HALL=V02/"全校高精度白模/批次18/000049_中大学人馆/model.blend"
HALL_SHA="19218f609c5789dc769c8af8f380a41fd1b84d0b6d439b187b10c94b96a4445f"
GEO=V02/"全校高精度白模/九栋本批收口-2026-12-03/白模/389/000289_地环大楼/model.blend"


def append_collection(path,name):
    with bpy.data.libraries.load(str(path),link=False) as (source,dest):
        if name not in source.collections:
            raise ValueError((path,name))
        dest.collections=[name]
    return dest.collections[0]


def close_ground(col):
    with np.load(REVIEW/"R15邻接原地表.npz") as source:
        xyz=source["xyz"]
        original=source["source_code"]
        parent=source["parent"]
    # The TIN is intentionally open along the declared patch boundary.
    water=(original==129)&(xyz[:,:,0].mean(axis=1)<191.)
    lake=planar(col,"北湖 · R09 原水平水面",xyz[water],"CAMPUS/NORTH-LAKE","river",0)
    lake["component_id"]="R15/CONTEXT/NORTH-LAKE"
    lake["r15_role"]="north_lake"
    lake["source_record_id"]="way/291549766"
    lake["source_grid_display_z_m"]=float(np.median(xyz[water,:,2]))
    xyz,original,parent=xyz[~water],original[~water],parent[~water]
    v,i=np.unique(np.round(xyz.reshape(-1,3),6),axis=0,return_inverse=True)
    tri=i.reshape(-1,3)
    area=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])[:,2]
    good=(abs(area)>1.e-9)&(tri[:,0]!=tri[:,1])&(tri[:,1]!=tri[:,2])&(tri[:,2]!=tri[:,0])
    tri[area<0]=tri[area<0][:,[0,2,1]]
    obj=mesh(col,"校园原连续地表 · R15 余域",v.tolist(),tri[good].tolist(),"CAMPUS/NATIVE","soft",0,"model_reused")
    obj["component_id"]="R15/CONTEXT/GROUND"
    source=obj.data.attributes.new("source_surface_code","INT","FACE")
    source.data.foreach_set("value",original[good])
    source=obj.data.attributes.new("r15_r09_parent_face","INT","FACE")
    source.data.foreach_set("value",parent[good])
    return obj,len(v),int(good.sum()),lake


def add_hall(scene,col):
    if digest(HALL)!=HALL_SHA:
        raise ValueError("中大学人馆的已验白模指纹与台账不符。")
    stamp=read(HALL.with_name("model.json"))
    assert stamp["part_id"]=="SYSU-SC-DRAFT-PART-000049"
    hall=append_collection(HALL,"Campus_Model")
    hall.name="R15 · 中大学人馆 · 已验完整白模"
    col.children.link(hall)
    bpy.context.view_layer.update()
    obs=[o for o in hall.all_objects if o.type=="MESH"]
    assert obs
    exterior=[]
    for o in obs:
        cid=o.get("component_id")
        if cid:
            o["r15_hall_source"]=HALL_SHA[:12]
        if o.get("role") in {"exterior","structure","roof"}:
            exterior.append(o)
    p=np.asarray([list(o.matrix_world@Vector(x)) for o in (exterior or obs) for x in o.bound_box])
    bounds=[p.min(axis=0).tolist(),p.max(axis=0).tolist()]
    assert 80.<bounds[0][0]<100. and 500.<bounds[0][1]<525. and 619.<bounds[1][1]<660.,bounds
    return {"file":str(HALL.relative_to(V02)),"sha256":HALL_SHA,
            "part_id":stamp["part_id"],"geometry_revision":stamp["geometry_revision"],
            "meshes":len(obs),"declared_levels":len(stamp["levels"]),
            "room_entries":len(stamp["rooms"]),"extent_world":bounds,
            "site_contacts":stamp["site_contacts"]}


def add_geosciences(scene,col):
    part="SYSU-SC-DRAFT-PART-000289"
    existing=[o for o in scene.objects if o.type=="MESH" and not o.hide_render and o.get("part_id")==part]
    if existing:
        return {"part_id":part,"reused_from_R14":len(existing)}
    row=next(x for x in read(V02/"M3-核心区步行接合R09/建筑装配清单.json")["detailed"] if x["part_id"]==part)
    assert digest(GEO)==row["source_sha256"] and row["state"]=="accepted_white_model"
    ref=read(GEO.with_name("model.json"))
    objects=append_collection(GEO,"Campus_Model")
    objects.name="R15 · 地环大楼 · 已验完整白模"
    col.children.link(objects)
    bpy.context.view_layer.update()
    for obj in objects.all_objects:
        if obj.type=="MESH":
            obj["r15_context_source"]=row["source_sha256"][:12]
            if obj.get("component_id")=="SITE-graded-surface" and (REVIEW/"地环场地显示裁切.npz").exists():
                trim_site_copy(obj)
    return {"part_id":part,"model_sha256":row["source_sha256"],"file":row["source"],
            "mesh_objects":sum(o.type=="MESH" for o in objects.all_objects),
            "room_entries":len(ref.get("rooms",[]))}


def trim_site_copy(o):
    old=o.data
    with np.load(REVIEW/"地环场地显示裁切.npz") as data:
        xyz=data["xyz"].astype(np.float64)
        parent=data["parent_face"]
    normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])[:,2]
    xyz[normal<0]=xyz[normal<0][:,[0,2,1]]
    ids=abs(normal)>1.e-9
    world,ix=np.unique(np.round(xyz[ids].reshape(-1,3),6),axis=0,return_inverse=True)
    derived=bpy.data.meshes.new(old.name+" · R15 现场接续")
    inverse=np.array(o.matrix_world.inverted())
    local=world@inverse[:3,:3].T+inverse[:3,3]
    derived.from_pydata(local.tolist(),[],ix.reshape(-1,3).tolist())
    derived.update()
    for m in old.materials:
        derived.materials.append(m)
    raw=np.empty(len(old.polygons),np.int32)
    old.polygons.foreach_get("material_index",raw)
    derived.polygons.foreach_set("material_index",np.asarray(raw[parent[ids]],dtype=np.int32))
    a=derived.attributes.new("r15_original_polygon","INT","FACE")
    a.data.foreach_set("value",parent[ids].astype(np.int32))
    o.data=derived
    o["r15_site_display_trim"]="exact R14 duplicate projection removed on the R15 copy"


def apply(scene):
    top=group(scene.collection,"R15 · 北片校园邻接")
    ground,npnt,nface,lake=close_ground(top)
    result=add_hall(scene,top)
    return {"terrain":ground["component_id"],"vertices":npnt,"faces":nface,
            "hall":result,"context_geosciences":add_geosciences(scene,top),"native_water_object":lake["component_id"],
            "north_lake_display_z_m":lake["source_grid_display_z_m"]}
