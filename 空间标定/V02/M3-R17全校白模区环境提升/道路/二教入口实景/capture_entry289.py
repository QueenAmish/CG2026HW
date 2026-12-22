"""Extract the actual N14 building, usable surfaces and component triangles without the campus."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from entry289_data import (BUILDING,BUILDING_SHA256,EINDEX,FILE,INDEX,REGISTRY,ROI,SITE,SITE_SHA256,TRI,WORK,
                           LONG,PORTAL,SIDE,cid,read,sha,write)


def within(bounds):
    a,b,c,d=ROI
    lo,hi=bounds
    return hi[0]>=a and lo[0]<=c and hi[1]>=b and lo[1]<=d


def array(seq,key,shape,dtype):
    out=np.empty(shape,dtype)
    seq.foreach_get(key,out.ravel())
    return out


def add_local_site(scene):
    candidates=[]
    trusted=("CAMPUS/TERRAIN/","CAMPUS/PAVE/","CAMPUS/R17/","R17/NORTH/","R17/N14/","R17/BANK/")
    for row in read(EINDEX):
        if row["kind"]!="MESH" or not row["visible"] or not within(row["bounds"]):
            continue
        if row["id"].startswith(trusted) or any(w in row["name"] for w in (
                "二教","北湖","园北路","学人馆","小北湖","接地","花池")):
            if row["properties"].get("stable_id")!="SYSU-SC/DISPLAY_TERRAIN":
                candidates.append(row["name"])
    with bpy.data.libraries.load(str(SITE),link=False) as (archive,local):
        north_approach={"北湖 · 随坡葱茏草地 P11","北湖 · 铺面基层 P12","第二教学楼西阶与校道接砖"}
        if not north_approach.issubset(archive.objects):
            raise ValueError("二教签名地表缺少原接砖和基层")
        extras=[name for name in archive.objects if any(w in name for w in (
            "000289","二教西","二教门","北湖门坪","北湖接地","N14","西门花池"))]
        local.objects=sorted(north_approach|set(extras)|(set(archive.objects)&set(candidates)))
    group=bpy.data.collections.new("N14 · 原签校园地表选读")
    scene.collection.children.link(group)
    for obj in local.objects:
        if obj and cid(obj)!="SYSU-SC/DISPLAY_TERRAIN":
            group.objects.link(obj)
    return group


def add_building(scene):
    with bpy.data.libraries.load(str(BUILDING),link=False) as (archive,local):
        requested=["R17_Out_000289","R17_In_000289"]
        if not all(n in archive.collections for n in requested):
            raise ValueError("389签名分库缺内外集合")
        local.collections=requested
    for c in local.collections:
        scene.collection.children.link(c)
    return local.collections


def world_uv(obj):
    raw=array(obj.data.vertices,"co",(len(obj.data.vertices),3),"f4").astype(float)
    transform=np.asarray(obj.matrix_world,dtype=float)
    world=raw@transform[:3,:3].T+transform[:3,3]
    coords=(world[:,:2]-PORTAL)@np.array((LONG,SIDE)).T
    return world,np.column_stack((coords,world[:,2]))


def capture(group,components,scene):
    report=[]
    data={}
    entries=read(REGISTRY)["parts"]
    by_object={}
    for vals in entries.values():
        for row in vals:
            by_object.setdefault(row[2],[]).append(row)
    a,b,c,d=ROI
    for obj in [*group.objects,*(o for col in components for o in col.all_objects)]:
        if obj.type!="MESH" or obj.hide_render or not len(obj.data.polygons):
            continue
        mesh=obj.data
        world,coord=world_uv(obj)
        mesh.calc_loop_triangles()
        verts=array(mesh.loop_triangles,"vertices",(len(mesh.loop_triangles),3),"i4")
        parent=array(mesh.loop_triangles,"polygon_index",len(verts),"i4")
        materials=array(mesh.polygons,"material_index",len(mesh.polygons),"i4")
        w=world[verts]
        lo,hi=w.min(1),w.max(1)
        keep=(lo[:,0]<c)&(hi[:,0]>a)&(lo[:,1]<d)&(hi[:,1]>b)&(lo[:,2]<12.20)&(hi[:,2]>6.55)
        if obj.name in by_object:
            groups=np.full(len(mesh.polygons),-1,dtype="i4")
            labels=[]
            for row in by_object[obj.name]:
                groups[row[5]:row[5]+row[6]]=len(labels)
                labels.append(row[0])
        else:
            groups=np.zeros(len(mesh.polygons),dtype="i4")
            labels=[cid(obj)]
        if not keep.any():
            continue
        name=f"v{len(report):04d}"
        data[name]=coord[verts[keep]]
        data[name+"_face"]=parent[keep]
        data[name+"_part"]=groups[parent[keep]]
        data[name+"_material"]=materials[parent[keep]]
        report.append({"name":obj.name,"id":cid(obj),"token":name,"parts":labels,
                       "material_names":[s.material.name if s.material else "" for s in obj.material_slots],
                       "selected_faces":len(data[name]),"mesh_faces":len(mesh.polygons)})
    np.savez_compressed(TRI,**data)
    return report


def main():
    if sha(SITE)!=SITE_SHA256 or sha(BUILDING)!=BUILDING_SHA256:
        raise ValueError("N14 原始签名与读图时不符")
    WORK.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    group=add_local_site(scene)
    components=add_building(scene)
    scene.view_layers[0].update()
    data=capture(group,components,scene)
    write(INDEX,{"site":SITE_SHA256,"building":BUILDING_SHA256,"records":data})
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
    print("N14_CAPTURE", len(data),sum(r["selected_faces"] for r in data),FILE.stat().st_size,flush=True)


if __name__=="__main__":
    main()
