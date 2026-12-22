"""Append small local road details without changing the signed receiving terrain."""

from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
from hashlib import sha256

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from road_detail_data import DETAIL,GROUP,PLAN,RECEIPT,cid,read,write


PREFIX="R17.1 校道 · "
ROLE="r171_road_detail"
DRAIN_ID="R04/road/drain"
DRAIN_MATERIAL=PREFIX+"旧排水格栅铸铁 1"


def layer(scene):
    return next((c for c in scene.collection.children if c.get(ROLE)==1),None)


def signed_objects(scene,needed):
    wanted={}
    repeated=[]
    for obj in scene.objects:
        identity=cid(obj)
        if identity in needed:
            if identity in wanted:
                repeated.append(identity)
            wanted[identity]=obj
    missing=set(needed)-set(wanted)
    if missing or repeated:
        raise ValueError(["校道接收面发生变化",sorted(missing),repeated])
    return wanted


def digest(obj):
    return sha256(json.dumps({
        "v":[[round(x,6) for x in obj.matrix_world@v.co] for v in obj.data.vertices],
        "f":[list(f.vertices) for f in obj.data.polygons]
    },separators=(",",":")).encode("utf-8")).hexdigest()


def solidify(points,faces):
    points=list(points)
    faces=[list(f) for f in faces]
    edges=Counter()
    directed={}
    for f in faces:
        for a,b in zip(f,(*f[1:],f[0])):
            key=tuple(sorted((a,b)))
            edges[key]+=1
            directed[key]=(a,b)
    border=Counter(v for edge,n in edges.items() if n==1 for v in edge)
    for corner,count in border.items():
        if count<4:
            continue
        # A clipped stone can meet itself at one corner. Give each incident fan its own sidewall.
        incident={i for i,f in enumerate(faces) if corner in f}
        first=True
        while incident:
            seed=incident.pop()
            fan=[seed]
            neighbors=set(faces[seed])-{corner}
            while True:
                reached={i for i in incident if any(v in neighbors for v in faces[i])}
                if not reached:
                    break
                fan.extend(reached)
                incident-=reached
                neighbors.update(v for i in reached for v in faces[i] if v!=corner)
            if first:
                first=False
                continue
            new=len(points)
            points.append(points[corner])
            for i in fan:
                faces[i][faces[i].index(corner)]=new
    if any(n>=4 for n in border.values()):
        edges.clear()
        directed.clear()
        for f in faces:
            for a,b in zip(f,(*f[1:],f[0])):
                key=tuple(sorted((a,b)))
                edges[key]+=1
                directed[key]=(a,b)
    limit=len(points)
    both=list(points)+[(x,y,z-.016) for x,y,z in points]
    both_faces=list(faces)+[tuple(i+limit for i in reversed(f)) for f in faces]
    for key,use in edges.items():
        if use==1:
            a,b=directed[key]
            both_faces.append((b,a,a+limit,b+limit))
    return both,both_faces


def white_material(name,index):
    label="白模 · "+name+f" {index}"
    material=bpy.data.materials.get(label)
    if material:
        return material
    material=bpy.data.materials.new(label)
    gray=(.30 if "asphalt" in name or "bitumen" in name else .57)+index*.019
    material.diffuse_color=(gray,gray,gray,1.)
    mat=material.node_tree.nodes.get("Principled BSDF") if material.node_tree else None
    if mat:
        mat.inputs["Base Color"].default_value=material.diffuse_color
    return material


def combine(scene):
    plan=read(PLAN)
    checks=defaultdict(list)
    case_sources=set()
    blocks=defaultdict(list)
    for item in plan["solids"]:
        blocks[item["case"]].append(item)
    for item in plan["solids"]:
        case_sources.update(item["support"])
        case_sources.update(row[3] for row in item["checks"])
    original=signed_objects(scene,case_sources|{DRAIN_ID})
    drain=original[DRAIN_ID]
    original_m=drain.material_slots[0].material.name
    group=bpy.data.collections.new(GROUP)
    group[ROLE]=1
    scene.collection.children.link(group)
    items=[]
    for case,volume in blocks.items():
        rep=volume[0]["points"][0]
        origin=Vector((int(rep[0]),int(rep[1]),int(rep[2])))
        vertices=[];faces=[];slots=[];used={}
        for item in volume:
            points,solid=solidify(item["points"],item["faces"])
            off=len(vertices)
            vertices.extend(Vector(v)-origin for v in points)
            faces.extend([tuple(i+off for i in f) for f in solid])
            kind=(item["finish"],item["variant"])
            if kind not in used:
                used[kind]=len(used)
            slots.extend([used[kind]]*len(solid))
            for support in item["checks"]:
                case_sources.add(support[3])
                checks[case].append(support)
        identity=f"R171/ROAD/{case}/CONTACT-FINISH"
        data=bpy.data.meshes.new(identity)
        data.from_pydata(vertices,[],faces)
        data.update()
        for role,num in used:
            data.materials.append(white_material(role,num))
        data.polygons.foreach_set("material_index",slots)
        obj=bpy.data.objects.new(identity,data)
        group.objects.link(obj)
        obj.location=origin
        obj["component_id"]=identity
        obj[ROLE]=1
        obj["r171_road_case"]=case
        obj["r171_road_repair_count"]=len(volume)
        obj["r171_slot_specs"]=json.dumps(list(used))
        obj["evidence_level"]="photo_estimated" if case.startswith("YX") or case=="LN-E" else "inferred"
        items.append((obj,{"id":identity,"case":case,"controls":checks[case],"patches":len(volume)}))
    scene.view_layers[0].update()
    for obj,entry in items:
        entry["geometry_hash"]=digest(obj)
        entry["faces"]=len(obj.data.polygons)
    receipt={"source_sha":plan["source_sha"],"new":[r for _,r in items],"support_ids":sorted(case_sources),
             "drain":{"id":DRAIN_ID,"geometry_hash":digest(drain),"original_slot":original_m}}
    write(RECEIPT,receipt)
    return group


def cast_table(objects):
    result={}
    for identity,obj in objects.items():
        mat=obj.matrix_world
        mesh=obj.data
        result[identity]=BVHTree.FromPolygons([mat@v.co for v in mesh.vertices],
                                              [tuple(p.vertices) for p in mesh.polygons],epsilon=0)
    return result


def review_geometry(scene):
    scene.view_layers[0].update()
    info=read(RECEIPT)
    group=layer(scene)
    if group is None:
        return {"passed":False,"reason":"未接入校道增量"}
    received={cid(o):o for o in group.objects if o.type=="MESH"}
    terrain=cast_table(signed_objects(scene,info["support_ids"]))
    checks=0;errors=[];maxerr=0.
    for row in info["new"]:
        obj=received.get(row["id"])
        if obj is None or digest(obj)!=row["geometry_hash"]:
            errors.append([row["id"],"保存的增量网格不一致"])
            continue
        edges=Counter()
        for poly in obj.data.polygons:
            for a,b in poly.edge_keys:
                edges[tuple(sorted((a,b)))]+=1
        nonmanifold=sum(n!=2 for n in edges.values())
        if nonmanifold:
            errors.append([row["id"],"实体边不闭合",nonmanifold])
        for x,y,z,source,expected in row["controls"]:
            start=Vector((x,y,z+.1))
            position,*_=terrain[source].ray_cast(start,Vector((0,0,-1)),.21)
            checks+=1
            if position is None:
                errors.append([row["id"],source,x,y,"未命中承托"])
                continue
            error=abs(z-position.z-expected)
            maxerr=max(maxerr,error)
            if error>.0025:
                errors.append([row["id"],source,x,y,error])
    same=len(received)==len(info["new"])==len(group.objects)
    return {"passed":same and not errors,"geometry_count":len(received),"supports":len(terrain),
            "contact_controls":checks,"max_support_error_m":maxerr,"errors":errors}


def apply(scene):
    """Attach the locally tested road detail collection once."""
    target=read(RECEIPT)
    signed=signed_objects(scene,set(target["support_ids"])|{DRAIN_ID})
    drain=signed[DRAIN_ID]
    if digest(drain)!=target["drain"]["geometry_hash"]:
        raise ValueError("逸仙路原格栅的签名网格已变")
    if drain.material_slots[0].material.name not in {target["drain"]["original_slot"],DRAIN_MATERIAL}:
        raise ValueError("逸仙路已有排水格栅的材质槽已换")
    installed=layer(scene)
    group=installed or bpy.data.collections.get(GROUP)
    shader=bpy.data.materials.get(DRAIN_MATERIAL)
    if group is None or shader is None:
        with bpy.data.libraries.load(str(DETAIL),link=False) as (source,loaded):
            loaded.collections=[GROUP] if group is None and GROUP in source.collections else []
            loaded.materials=[DRAIN_MATERIAL] if shader is None and DRAIN_MATERIAL in source.materials else []
        if loaded.collections:
            group=loaded.collections[0]
        if loaded.materials:
            shader=loaded.materials[0]
    if group is None or group.get(ROLE)!=1 or shader is None:
        raise ValueError("附加集合不是校道签版")
    if not installed:
        scene.collection.children.link(group)
    changed=finish_drain(drain,shader)
    return {"applied":not bool(installed),"components":len(group.objects),"drain_slot_changed":changed}


def finish_drain(drain,material):
    slot=drain.material_slots[0]
    if slot.material==material:
        return False
    drain["r171_drain_old_material"]=slot.material.name
    drain["r171_drain_old_link"]=slot.link
    slot.material.use_fake_user=True
    slot.link="OBJECT"
    slot.material=material
    return True


def rollback(scene):
    group=layer(scene)
    if group is not None:
        scene.collection.children.unlink(group)
    drain=signed_objects(scene,{DRAIN_ID})[DRAIN_ID]
    old=drain.get("r171_drain_old_material")
    if old:
        slot=drain.material_slots[0]
        slot.link=drain["r171_drain_old_link"]
        slot.material=bpy.data.materials[old]
        del drain["r171_drain_old_material"]
        del drain["r171_drain_old_link"]
    return {"unlinked":bool(group),"restored_drain_slot":bool(old)}


def review(scene):
    out=review_geometry(scene)
    group=layer(scene)
    slots=sorted({slot.material.name if slot.material else "" for obj in group.objects
                  for slot in obj.material_slots}) if group else []
    out["material_names"]=slots
    drain=signed_objects(scene,{DRAIN_ID})[DRAIN_ID]
    out["retained_drain_geometry"]=digest(drain)==read(RECEIPT)["drain"]["geometry_hash"]
    out["drain_finish"]=drain.material_slots[0].material.name
    out["passed"]=(out["passed"] and bool(slots) and all(name.startswith(PREFIX) for name in slots)
                   and out["retained_drain_geometry"] and out["drain_finish"]==DRAIN_MATERIAL)
    return out
