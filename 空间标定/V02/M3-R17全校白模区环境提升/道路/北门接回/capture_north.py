"""Selectively read the signed North Gate sources and the two R17 interfaces in Blender."""

from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from north_common import (RAW, RAW_MESH, RAW_NOTE, ROOT_COLLECTION, SELECTION, SOURCE, SOURCE_SHA, TAG, R15, CITY,
                          GATE_WHITE, GATE_WHITE_SHA,
                          TARGET_PBR, TARGET_PBR_SHA, TARGET_WHITE, TARGET_WHITE_SHA, WORK, fingerprint,
                          local_relative, put, read)


def component(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def import_objects(scene,path,names):
    with bpy.data.libraries.load(str(path),link=False) as (source,selected):
        keys=set(source.objects)
        missing=sorted(set(names)-keys)
        if missing:
            raise ValueError(f"旧保存件缺少计划原对象 {path.name} {missing}")
        selected.objects=list(names)
    group=bpy.data.collections.new(ROOT_COLLECTION)
    scene.collection.children.link(group)
    values=[]
    for obj in selected.objects:
        if obj is None:
            raise ValueError(f"原库对象未读入 {path.name}")
        parent=obj.parent
        while parent is not None:
            if parent.name not in group.objects:
                group.objects.link(parent)
            parent=parent.parent
        if obj.name not in group.objects:
            group.objects.link(obj)
        values.append(obj)
    scene.view_layers[0].update()
    if len(bpy.data.scenes)!=1:
        raise ValueError(f"选件产生额外场景依赖，停止加载 {path.name}")
    return group, values


def foreach(items, name, shape, dtype):
    data=np.empty(shape,dtype=dtype)
    items.foreach_get(name,data.ravel())
    return data


def signature(data):
    return sha256(np.ascontiguousarray(data).tobytes()).hexdigest()


def capture_geo(obj):
    mesh=obj.data
    pos=foreach(mesh.vertices,"co",(len(mesh.vertices),3),"f4").astype(float)
    matrix=np.asarray(obj.matrix_world,dtype=float)
    world=pos@matrix[:3,:3].T+matrix[:3,3]
    mesh.calc_loop_triangles()
    tris=foreach(mesh.loop_triangles,"vertices",(len(mesh.loop_triangles),3),"i4")
    loop_ids=foreach(mesh.loop_triangles,"loops",(len(tris),3),"i4")
    parent=foreach(mesh.loop_triangles,"polygon_index",len(tris),"i4")
    indices=foreach(mesh.polygons,"material_index",len(mesh.polygons),"i4")[parent]
    source=mesh.attributes.get("source_surface_code")
    source_ids=(foreach(source.data,"value",len(mesh.polygons),"i4")[parent]
                if source is not None and source.domain=="FACE" and source.data_type=="INT" else np.full(len(tris),-1,"i4"))
    uv=[]
    for layer in mesh.uv_layers:
        points=foreach(layer.uv,"vector",(len(mesh.loops),2),"f4")
        uv.append(points[loop_ids])
    layers=np.stack(uv) if uv else np.empty((0,len(tris),3,2),dtype="f4")
    return dict(world=world,tri=tris,parent=parent,mat=indices,source=source_ids,uv=layers)


def purge(scene, group):
    for ob in list(group.objects):
        bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.collections.remove(group)
    bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
    scene.view_layers[0].update()


def interfaces(scene, plan):
    records=[]
    base_arrays={}
    wanted=[r["name"] for r in plan["matching_target_names"]]
    for title,path,sha in (("white",TARGET_WHITE,TARGET_WHITE_SHA),("materials",TARGET_PBR,TARGET_PBR_SHA)):
        if fingerprint(path)!=sha:
            raise ValueError(f"R17 共边目标指纹不符：{path.name}")
        group,obs=import_objects(scene,path,wanted)
        receipt={}
        for index,(obj,wanted_row) in enumerate(zip(obs,plan["matching_target_names"],strict=True)):
            if component(obj)!=wanted_row["id"]:
                raise ValueError(f"共边原对象身份变化：{obj.name}")
            data=capture_geo(obj)
            key=f"t{index}"
            xy=data["world"][data["tri"],:]
            # Keep a narrow attached interface. Terrain below north-lake responsibility stays outside this archive.
            active=(xy[:,:,1].max(axis=1)>=628.)&(xy[:,:,0].max(axis=1)>=-68.)&(xy[:,:,0].min(axis=1)<=412.)
            if title=="white":
                base_arrays[key+"_xyz"]=xy[active]
                base_arrays[key+"_source"]=data["source"][active]
            else:
                if not np.array_equal(base_arrays[key+"_xyz"],xy[active]):
                    raise ValueError(f"R17 白模与材质基准的实际接界三角不同：{obj.name}")
            receipt[obj.name]={"id":component(obj),"interface_triangles":int(active.sum()),"world_sha256":signature(data["world"]),
                               "triangle_indices_sha256":signature(data["tri"])}
        records.append({"file":local_relative(path),"sha256":sha,"targets":receipt})
        purge(scene,group)
    return records,base_arrays


def capture(scene):
    plan=read(SELECTION)
    records,arrays=interfaces(scene,plan)
    print("North capture interfaces",[(row["file"],len(row["targets"])) for row in records],flush=True)
    if fingerprint(GATE_WHITE)!=GATE_WHITE_SHA:
        raise ValueError("已归档的北门独立白模指纹不符")
    gate_rows=[r for r in plan["objects"] if r["id"].startswith("CAMPUS/R07/NORTH/PAIFANG/") or
               r["id"].startswith("R15/NORTH/")]
    group,obs=import_objects(scene,GATE_WHITE,[r["name"] for r in gate_rows])
    group.name=ROOT_COLLECTION
    sys.path[:0]=[str(p) for p in (R15,R15/"市政道路",R15/"道路")]
    import model_city_r15 as city
    import road_r15 as road
    print("North capture arch",len(obs),flush=True)
    city.apply(scene)
    recipe=road.recipe()
    ground_mesh,_=road.base_mesh(recipe)
    ground=bpy.data.objects.new(ground_mesh.name,ground_mesh)
    ground["component_id"]=road.GROUND
    ground["part_id"]="SYSU-SC-R15-CAMPUS-ROAD"
    ground["geometry_revision"]=road.REVISION
    group.objects.link(ground)
    scene.view_layers[0].update()
    road.tongue_mesh(group,road.Bed([ground]),recipe)
    keys={component(o):o for o in scene.objects if o.type=="MESH"}
    selected=[r for r in plan["objects"] if r["group"]!="planting"]
    unavailable=[r["id"] for r in selected if r["id"] not in keys]
    if unavailable:
        raise ValueError(f"R15 白模实物与市政归档未产生稳定组件 {unavailable}")
    result_objects=[keys[r["id"]] for r in selected]
    for obj in result_objects:
        for owner in list(obj.users_collection):
            if owner!=group:
                owner.objects.unlink(obj)
        if obj.name not in group.objects:
            group.objects.link(obj)
    data_rows=[]
    scene.view_layers[0].update()
    for index,(obj,record) in enumerate(zip(result_objects,selected,strict=True)):
        if component(obj)!=record["id"]:
            raise ValueError(f"旧北门稳定身份变化 {obj.name}: {component(obj)}")
        data=capture_geo(obj)
        key=f"m{index:04d}"
        data_rows.append(record|{"archived_name":obj.name,"token":key,"world_sha256":signature(data["world"]),
                                 "triangle_indices_sha256":signature(data["tri"]),
                                 "uv_names":[u.name for u in obj.data.uv_layers],
                                 "actual_faces":len(obj.data.polygons),"actual_vertices":len(obj.data.vertices),
                                 "slots":[s.material.name if s.material else "" for s in obj.material_slots],
                                 "properties":{k:str(obj[k]) for k in ("role","network_layer","reading_order","roof_polygons_first","root_position") if k in obj}})
        if record["cut"] or record["id"]==CITY+"STRUCT/BOX/ROOF":
            arrays.update({f"{key}_{name}":value for name,value in data.items()})
        obj[TAG]=record["group"]
        obj.hide_render=False
        obj.hide_viewport=False
    np.savez_compressed(RAW_MESH,**arrays)
    scene["r17_gate_source_sha256"]=SOURCE_SHA
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(RAW),compress=True)
    put(RAW_NOTE,{"source":local_relative(GATE_WHITE),"source_sha256":GATE_WHITE_SHA,"white_and_material_R17_interfaces":records,
                  "source_records":[{"path":local_relative(p),"sha256":fingerprint(p)} for p in
                                    (R15/"市政道路"/"市政分层铺面.npz",R15/"市政道路"/"市政道路装配.json",road.PLAN)],
                  "later_appearance_reference":local_relative(SOURCE),"later_appearance_reference_sha256":SOURCE_SHA,
                  "scene_sha256":fingerprint(RAW),"objects":data_rows,"object_count":len(data_rows),
                  "packed":sum(bool(im.packed_file) for im in bpy.data.images),"linked_libraries":len(bpy.data.libraries)})
    print("North capture",len(data_rows),RAW.stat().st_size,flush=True)


if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    capture(bpy.context.scene)
