"""Restore photographed carrier surfaces without moving the saved terrain vertices."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r13 import PIN, get, local_xyz, log_key, visible, world_xyz


PLAN=HERE/"道路裁面与接入.json.gz"
REVISION="R14-SONGYUAN-ROADS-01"
ZONE="r14_road_zone"
CODE="source_surface_code"
FIELDS={"BOOLEAN":("value",bool,1),"INT":("value",np.int32,1),"FLOAT":("value",np.float32,1),
        "FLOAT_VECTOR":("vector",np.float32,3),"FLOAT_COLOR":("color",np.float32,4),
        "BYTE_COLOR":("color",np.float32,4),"FLOAT2":("vector",np.float32,2)}


def recipe():
    with gzip.open(PLAN,"rt",encoding="utf-8") as f:
        value=json.load(f)
    if value["input_R13_sha256"]!=PIN or value["revision"]!=REVISION:
        raise ValueError("R14 道路载入的冻结方案指纹不符。")
    return value


def faces(data):
    if len(data.loops)!=len(data.polygons)*3:
        raise ValueError("R14 道路需要保存的三角地表。")
    return get(data.loops,"vertex_index",len(data.loops),np.int32).reshape(-1,3)


def area_xy(xy):
    a=xy[1]-xy[0]
    b=xy[2]-xy[0]
    return .5*(a[0]*b[1]-a[1]*b[0])


def interpolate(values,indices,weights,dtype):
    if dtype in {np.int32,bool}:
        return values[indices[np.arange(len(indices)),np.argmax(weights,axis=1)]]
    return np.einsum("ij,ijk->ik",weights,values[indices])


def copy_fields(old,new,parents,new_sources,new_weights,corner_weights,smooth):
    new.polygons.foreach_set("use_smooth",np.ascontiguousarray(smooth[parents]))
    for field in old.attributes:
        key=field.name
        kind=FIELDS.get(field.data_type)
        if key.startswith(".") or key in {CODE,"position","material_index","sharp_face"} or not kind:
            continue
        prop,dtype,components=kind
        if field.domain=="FACE":
            data=get(field.data,prop,len(field.data)*components,dtype).reshape(-1,components)[parents]
        elif field.domain=="POINT":
            values=get(field.data,prop,len(field.data)*components,dtype).reshape(-1,components)
            incoming=interpolate(values,new_sources,new_weights,dtype)
            data=np.concatenate([values,incoming],axis=0)
        else:
            continue
        fresh=new.attributes.new(key,field.data_type,field.domain)
        fresh.data.foreach_set(prop,np.ascontiguousarray(np.asarray(data,dtype=dtype).ravel()))

    for layer in old.uv_layers:
        texture=get(layer.uv,"vector",len(old.loops)*2,np.float32).reshape(-1,3,2)
        values=np.einsum("fij,fjk->fik",corner_weights,texture[parents])
        uv=new.uv_layers.new(name=layer.name,do_init=False)
        uv.uv.foreach_set("vector",np.ascontiguousarray(values.ravel(),dtype=np.float32))
    if old.has_custom_normals:
        prior=get(old.corner_normals,"vector",len(old.loops)*3,np.float32).reshape(-1,3,3)
        calculated=np.einsum("fij,fjk->fik",corner_weights,prior[parents]).reshape(-1,3)
        optimized=calculated/np.maximum(np.linalg.norm(calculated,axis=1)[:,None],1.e-7)
        new.normals_split_custom_set(optimized.tolist())


def form(obj,description,zones):
    old=obj.data
    tri=faces(old)
    points=local_xyz(obj)
    p_world=world_xyz(obj)
    old_tri_xyz=p_world[tri]
    if len(tri)!=description["source_triangle_count"] or sha256(old_tri_xyz.astype("<f4").tobytes()).hexdigest()!=description["source_world_triangles_sha256"]:
        raise ValueError(f"R14 道路输入承托已经变更 {description['id']}")
    source_code=get(old.attributes[CODE].data,"value",len(tri),np.int32)
    mat_index=get(old.polygons,"material_index",len(tri),np.int32)
    smooth=get(old.polygons,"use_smooth",len(tri),bool)
    mats=[s.material for s in obj.material_slots]
    slot={}
    for i,r in zones.items():
        name=r["destination_material"]
        material=bpy.data.materials.get(name)
        if material is None:
            raise ValueError(f"当前场景缺既有相邻路面材质 {name}")
        if material not in mats:
            mats.append(material)
        slot[i]=mats.index(material)

    vert=points.tolist()
    extra_source=[]
    extra_weights=[]
    previous=len(vert)
    known={tuple(p):i for i,p in enumerate(points)}
    others=[]
    current=[]
    reference={}
    reported={k:{"after_faces":0,"mesh_area_m2":0.,"max_roundtrip_plane_error_m":0.} for k in zones}
    matrix=np.asarray(obj.matrix_world)

    for k,new_faces in description["faces"].items():
        fi=int(k)
        f=tri[fi]
        w=old_tri_xyz[fi]
        frame=(w[1:,:2]-w[:1,:2]).T
        facing=area_xy(w[:,:2])
        issued=set()
        subdivided=[]
        for zone,vertices in new_faces:
            xy=np.asarray(vertices,dtype=float)
            if area_xy(xy)*facing<0.:
                xy=xy[[0,2,1]]
            beta=np.linalg.solve(frame,(xy-w[0,:2]).T).T
            weights=np.column_stack([1.-beta.sum(axis=1),beta])
            values=weights@points[f]
            coordinate=values.astype(np.float32)
            ids=[]
            for p,weight in zip(coordinate,weights,strict=True):
                key=tuple(p)
                n=known.get(key)
                if n is None:
                    n=len(vert)
                    known[key]=n
                    vert.append(p.tolist())
                    extra_source.append(f)
                    extra_weights.append(weight)
                ids.append(n)
            identity=tuple(sorted(ids))
            if len(set(ids))!=3 or identity in issued:
                continue
            issued.add(identity)
            actual=coordinate@matrix[:3,:3].T+matrix[:3,3]
            actual_area=float(abs(area_xy(actual[:,:2])))
            if actual_area<3.e-9:
                continue
            subdivided.append((ids,fi,zone,weights))
            if zone:
                stats=reported[zone]
                stats["after_faces"]+=1
                stats["mesh_area_m2"]+=actual_area
                stats["max_roundtrip_plane_error_m"]=max(stats["max_roundtrip_plane_error_m"],
                    float(np.max(abs(actual[:,2]-(weights@w)[:,2]))))
        if not subdivided:
            raise ValueError(f"R14 原面失去连续承托 {description['id']} {fi}")
        reference[fi]=subdivided[0]
        others.extend(subdivided[1:])

    ident=np.eye(3)
    listing=[reference.get(i,(f.tolist(),i,0,ident)) for i,f in enumerate(tri)]+others
    chosen=[j[0] for j in listing]
    parents=np.asarray([j[1] for j in listing],dtype=np.int32)
    labels=np.asarray([j[2] for j in listing],dtype=np.int32)
    weight=np.asarray([j[3] for j in listing])
    material_labels=np.array([0]+[slot[i] for i in zones],dtype=np.int32)
    next_codes=np.array([0]+[r["destination_code"] for r in zones.values()],dtype=np.int32)
    code=np.where(labels>0,next_codes[labels],source_code[parents])
    material_ids=np.where(labels>0,material_labels[labels],mat_index[parents])
    result=bpy.data.meshes.new(old.name+" · R14 实景道路分界")
    result.from_pydata(vert,[],chosen)
    result.update()
    if result.validate(verbose=False):
        raise ValueError(f"R14 道路裁分保存拓扑检查失败 {description['id']}")
    for m in mats:
        result.materials.append(m)
    result.polygons.foreach_set("material_index",np.ascontiguousarray(material_ids,dtype=np.int32))
    result.attributes.new(CODE,"INT","FACE").data.foreach_set("value",np.ascontiguousarray(code,dtype=np.int32))
    result.attributes.new(ZONE,"INT","FACE").data.foreach_set("value",np.ascontiguousarray(labels))
    sources=np.asarray(extra_source,dtype=np.int32).reshape(-1,3)
    extras=np.asarray(extra_weights,dtype=float).reshape(-1,3)
    copy_fields(old,result,parents,sources,extras,weight,smooth)
    if not np.array_equal(get(result.vertices,"co",len(vert)*3,np.float32).reshape(-1,3)[:previous],points):
        raise ValueError("R14 道路中原有地表顶点不一致。")
    result.update()
    return result,{"id":log_key(obj),"unchanged_original_vertices":previous,"added_vertices":len(vert)-previous,
                   "old_triangles":len(tri),"new_triangles":len(chosen),"changed_source_faces":len(reference),
                   "zone_stats":{str(k):v for k,v in reported.items() if v["after_faces"]}}


def apply(scene):
    """Apply physical road classes to the original roadbed. Return JSON-safe evidence."""
    if scene.get("r14_road_revision")==REVISION:
        return json.loads(scene["r14_road_receipt"])
    plan=recipe()
    live={log_key(o):o for o in scene.objects if visible(o)}
    zones={r["index"]:r for r in plan["repair_zones"]}
    ready=[]
    for row in plan["ground"]:
        o=live.get(row["id"])
        if o is None:
            raise ValueError(f"R14 道路缺原保存地表 {row['id']}")
        fresh,data=form(o,row,zones)
        ready.append((o,fresh,data))
    by_zone={}
    for i,area in zones.items():
        measured=sum(s["zone_stats"].get(str(i),{}).get("mesh_area_m2",0.) for o,m,s in ready)
        planned=sum(area["changed_area_m2"].values())
        if abs(measured-planned)>.025:
            raise ValueError(f"R14 沿原面分片面积漂移 {area['id']} {measured:.6f}/{planned:.6f}")
        by_zone[area["id"]]=measured
    receipt={"revision":REVISION,"baseline_R13_sha256":PIN,"prepared_areas":by_zone,
             "carriers":[r[2] for r in ready],"repair_zones":plan["repair_zones"],
             "planting_exclusion":plan["planting_exclusion"],"photo_width_station_readback":plan["photo_width_station_readback"],
             "protected_original_features":plan["protected_existing_features"]}
    serialized=json.dumps(receipt,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    for obj,mesh,_ in ready:
        obj.data=mesh
        obj["r14_road_revision"]=REVISION
    scene["r14_road_revision"]=REVISION
    scene["r14_road_receipt"]=serialized
    bpy.context.view_layer.update()
    return receipt
