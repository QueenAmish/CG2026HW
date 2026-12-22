"""Append only local actual environment objects from signed inputs and export their triangles."""

import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_shore_data import (ALONG, ASSEMBLY, BUILDING, BUILDING_SHA, DATA, EINDEX, GARDEN,
    GROUND_ID, LAKE, LAND, NEW_SHA, OLD_SHA, ORIGIN, PRIMARY, ROI, TABLE, WORK, cid, read, sha, write)


def intersect(bounds):
    a,b,c,d=ROI
    low,high=bounds
    return low[0]<c and high[0]>a and low[1]<d and high[1]>b


def named():
    allow=("CAMPUS/TERRAIN/","CAMPUS/R17/BRIDGE/WESTLAKE/","CAMPUS/R05/","CAMPUS/R06/")
    return {r["name"] for r in read(EINDEX) if r["kind"]=="MESH" and r["visible"] and intersect(r["bounds"])
            and r["id"].startswith(allow)}


def load_site(scene,path):
    scopes=("园西湖石拱桥","餐厅林缘","餐厅临湖","609-LAKE")
    with bpy.data.libraries.load(str(path),link=False) as (incoming,loaded):
        names=set(incoming.objects)
        add={n for n in names if any(v in n for v in scopes) and "参考" not in n}
        loaded.objects=sorted((names&named())|add)
    group=bpy.data.collections.new("609 · 签名湖岸地表选读")
    scene.collection.children.link(group)
    for obj in loaded.objects:
        if obj is not None and cid(obj)!="SYSU-SC/DISPLAY_TERRAIN":
            group.objects.link(obj)
    scene.view_layers[0].update()
    return group


def appearance(scene,interior=False):
    if sha(BUILDING)!=BUILDING_SHA:
        raise ValueError("609 已签外观版本发生变化")
    with bpy.data.libraries.load(str(BUILDING),link=False) as (source,loaded):
        names=["R17_Out_000218","R17_In_000218"] if interior else ["R17_Out_000218"]
        loaded.collections=[n for n in names if n in source.collections]
    if len(loaded.collections)!=len(names):
        raise ValueError("找不到 609 的实际分栋展示集合")
    for group in loaded.collections:
        scene.collection.children.link(group)
    scene.view_layers[0].update()
    return loaded.collections


def array(seq,key,shape,dtype):
    values=np.empty(shape,dtype)
    seq.foreach_get(key,values.ravel())
    return values


def world(obj):
    xyz=array(obj.data.vertices,"co",(len(obj.data.vertices),3),"f4").astype(float)
    matrix=np.asarray(obj.matrix_world,dtype=float)
    return xyz@matrix[:3,:3].T+matrix[:3,3]


def select_triangles(group):
    archive={}
    entries=[]
    a,b,c,d=ROI
    for obj in group.objects:
        if obj.type!="MESH" or obj.hide_render or not len(obj.data.polygons):
            continue
        m=obj.data
        xyz=world(obj)
        m.calc_loop_triangles()
        triangles=array(m.loop_triangles,"vertices",(len(m.loop_triangles),3),"i4")
        faces=array(m.loop_triangles,"polygon_index",len(triangles),"i4")
        mats=array(m.polygons,"material_index",len(m.polygons),"i4")
        if (attribute:=m.attributes.get("source_surface_code")) and attribute.domain=="FACE" and attribute.data_type=="INT":
            classes=array(attribute.data,"value",len(m.polygons),"i4")
        else:
            classes=np.full(len(m.polygons),-1,dtype="i4")
        loc=xyz[triangles]
        lo,hi=loc.min(1),loc.max(1)
        okay=(lo[:,0]<c)&(hi[:,0]>a)&(lo[:,1]<d)&(hi[:,1]>b)&(lo[:,2]<15.7)
        if not okay.any():
            continue
        local=(xyz[:,:2]-ORIGIN)@np.asarray([ALONG,LAKE]).T
        token=f"m{len(entries):03d}"
        archive[token]=np.column_stack((local,xyz[:,2]))[triangles[okay]]
        archive[token+"_face"]=faces[okay]
        archive[token+"_vertex"]=triangles[okay]
        archive[token+"_mat"]=mats[faces[okay]]
        archive[token+"_code"]=classes[faces[okay]]
        entries.append({"id":cid(obj),"name":obj.name,"key":token,
                        "attrs":[{"name":x.name,"type":x.data_type,"domain":x.domain} for x in m.attributes],
                        "mats":[s.material.name if s.material else "" for s in obj.material_slots],
                        "triangle_samples":int(okay.sum()),"faces":len(m.polygons)})
    if len([r for r in entries if r["id"]==GROUND_ID])!=1:
        raise ValueError("本岸原地表不唯一")
    return archive,entries


def capture():
    old,new=sha(LAND),sha(ASSEMBLY)
    if old!=OLD_SHA or new!=NEW_SHA:
        raise ValueError("609 临时库签名更改，请同步新旧检验来源")
    WORK.mkdir(exist_ok=True,parents=True)
    target=[]
    basis={}
    labels=[]
    bpy.context.preferences.filepaths.save_version=0
    for source,tosave in ((LAND,PRIMARY),(ASSEMBLY,GARDEN)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene
        group=load_site(scene,source)
        archive,entries=select_triangles(group)
        key=next(p["key"] for p in entries if p["id"]==GROUND_ID)
        target.append(tuple(archive[key+s] for s in ("","_face","_vertex","_mat","_code")))
        if source==LAND:
            basis=archive
            labels=entries
        scene["r171_609_source"]=old if source==LAND else new
        bpy.ops.wm.save_as_mainfile(filepath=str(tosave),compress=True)
    if not all(np.array_equal(a,b) for a,b in zip(*target)):
        raise ValueError("两个环境库的 609 原地表局部不一致")
    np.savez_compressed(DATA,**basis)
    write(TABLE,{"source":old,"garden_source":new,"identical_native_shore_triangles":True,"records":labels})
    print("609_SHORE_CAPTURE",[(r["id"],r["triangle_samples"]) for r in labels],flush=True)


if __name__=="__main__":
    capture()
