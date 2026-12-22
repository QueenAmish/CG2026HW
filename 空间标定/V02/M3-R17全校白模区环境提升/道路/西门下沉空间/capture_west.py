"""Read the exact West Gate signed environment and selected building meshes."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from west_common import BASE, INDEX, NPZ, PARTS, PICKS, R17, RAW, REGION, SCREEN, SIGNED, TILES, WORK, archive, read, sha, write


def id_of(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def arr(owner,key,shape,kind):
    a=np.empty(shape,kind)
    owner.foreach_get(key,a.ravel())
    return a


def world(obj):
    original=arr(obj.data.vertices,"co",(len(obj.data.vertices),3),"f4").astype(float)
    matrix=np.array(obj.matrix_world,dtype=float)
    return original@matrix[:3,:3].T+matrix[:3,3]


def triangles(obj):
    m=obj.data
    m.calc_loop_triangles()
    face=arr(m.loop_triangles,"vertices",(len(m.loop_triangles),3),"i4")
    parent=arr(m.loop_triangles,"polygon_index",len(face),"i4")
    return face,parent


def native(scene,path,names,group_name):
    with bpy.data.libraries.load(str(path),link=False) as (archive,target):
        pool=set(archive.objects)
        missed=sorted(set(names)-pool)
        if missed:
            raise ValueError(f"读取来源 {path.name} 缺少 {missed}")
        target.objects=names
    result=bpy.data.collections.new(group_name)
    scene.collection.children.link(result)
    for o in target.objects:
        chain=[o]
        while chain[-1].parent is not None:
            chain.append(chain[-1].parent)
        for obj in reversed(chain):
            if obj.name not in result.objects:
                result.objects.link(obj)
    scene.view_layers[0].update()
    if len(bpy.data.scenes)!=1:
        raise ValueError(f"选择读取 {path.name} 产生了额外场景依赖")
    return [obj for obj in target.objects if obj.type=="MESH"]


def permitted(name,part):
    if name.startswith(("R17 ·", "diag", "CAM", "Camera", "camera")):
        return False
    if part=="000102":
        return name.startswith(("L1-", "B1-", "site-", "S-L1", "E-L1", "s-L1", "e-L1")) or any(x in name.lower() for x in ("metro","entry","garage"))
    return name.startswith(("L01-", "B1-", "B2-", "SITE-", "S-L01", "N-L01")) or any(x in name.lower() for x in ("garage","soffit","entry"))


def select_source(scene,part):
    source=R17/"预审白模库"/(part+".blend")
    with bpy.data.libraries.load(str(source),link=False) as (items,_):
        available=items.objects
    exterior=read(R17/"工作"/"外观构件索引.json.gz")[part]
    edges=(-643.,-476.,-568.,-445.) if part=="000102" else (-752.,-465.,-713.,-417.)
    adjacent=set()
    for row in exterior:
        lo,hi=row["bounds"]
        if lo[0]<edges[2] and hi[0]>edges[0] and lo[1]<edges[3] and hi[1]>edges[1] and lo[2]<26. and hi[2]>10.:
            adjacent.add(row["name"])
    chosen=sorted({name for name in available if permitted(name,part) or name in adjacent})
    return source,native(scene,source,chosen,part+" · 单栋核对选件")


def crop(q):
    lo=q[:,:,:2].min(axis=1);hi=q[:,:,:2].max(axis=1)
    x,y,u,v=REGION
    return (lo[:,0]<u)&(hi[:,0]>x)&(lo[:,1]<v)&(hi[:,1]>y)


def register(items,phase,rows,values):
    for obj in items:
        if obj.hide_render:
            continue
        xyz=world(obj)
        faces,owners=triangles(obj)
        if not len(faces):
            continue
        stream=xyz[faces]
        positions=crop(stream)
        if phase!="environment":
            # Near-ground upper covers remain in the proof. Distant levels remain in the visual scene only.
            positions&=(stream[:,:,2].min(axis=1)<26.)&(stream[:,:,2].max(axis=1)>7.3)
        if not positions.any():
            continue
        token=f"m{len(rows):04d}"
        mesh=obj.data
        codes=mesh.attributes.get("source_surface_code")
        src=arr(codes.data,"value",len(mesh.polygons),"i4") if codes and codes.domain=="FACE" and codes.data_type=="INT" else np.full(len(mesh.polygons),-1,"i4")
        indices=arr(mesh.polygons,"material_index",len(mesh.polygons),"i4")
        values[token]=stream[positions]
        values[token+"_parent"]=owners[positions]
        values[token+"_slot"]=indices[owners[positions]]
        values[token+"_source"]=src[owners[positions]]
        keys={key:obj.get(key) for key in ("part_id","entity_id","role","component_id","feature_id","walk","feature","evidence_state") if key in obj}
        rows.append({"part":phase,"id":id_of(obj),"name":obj.name,"token":token,"face_count":len(mesh.polygons),
                     "sampled_triangles":int(positions.sum()),"world_bounds":[xyz.min(axis=0).tolist(),xyz.max(axis=0).tolist()],
                     "matrix":[list(r) for r in obj.matrix_world],"slots":[s.material.name if s.material else "" for s in obj.material_slots],
                     "uv":[u.name for u in mesh.uv_layers],"custom_normals":mesh.has_custom_normals,"properties":keys})


def gather(scene):
    WORK.mkdir(exist_ok=True)
    original=sha(BASE)
    if original!=read(SIGNED)["sha256"] or original!=read(SCREEN)["scene"]:
        raise ValueError("西门专项读取的公共场地指纹和首轮筛查／签名不一致")
    rows=[];values={};parts={}
    env=native(scene,BASE,list(TILES.values()),"R17 公共场地真实瓦片")
    if set(map(id_of,env))!=TILES.keys():
        raise ValueError("公共瓦片稳定组件校验失败")
    register(env,"environment",rows,values)
    for part in PARTS:
        source,objects=select_source(scene,part)
        register(objects,part,rows,values)
        actual={id_of(o) for o in objects}
        if lost:=set(PICKS[part])-actual:
            raise ValueError(f"{part} 同址阶段对象身份变化 {lost}")
        parts[part]={"path":str(source.relative_to(R17)),"sha256":sha(source),"accepted_original_sha256":sha(archive(part)/"model.blend"),
                     "selected_meshes":len(objects)}
    accepted=archive("000102")/"model.blend"
    original_site=native(scene,accepted,["site-grade-apron-derived-from-frozen-tin"],"628 原单栋场地，仅用于核对")
    register(original_site,"000102_archived_support",rows,values)
    for obj in original_site:
        obj.hide_render=True
        obj.hide_viewport=True
    np.savez_compressed(NPZ,**values)
    write(INDEX,{"source_public_sha256":original,"selected_v01_bounds":REGION,"selected_buildings":parts,"records":rows})
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(RAW),compress=True)
    print("West gate compact capture",len(rows),RAW.stat().st_size,[r["id"] for r in rows if r["part"]=="environment"],flush=True)


if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    gather(bpy.context.scene)
