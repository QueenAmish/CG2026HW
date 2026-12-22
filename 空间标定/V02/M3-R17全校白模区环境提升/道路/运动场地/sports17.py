"""R17 sports interface. The receiving shapes, original material slots and IDs are retained."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from sports_common import GROUP, HERE, INDEX, MODS, ORIGINAL_SLOT, PATCH, PLAN, read, put
from sports_mesh17 import PALETTE, fixture_payload


RECEIPT=HERE/"运动场地接合校验索引.json"
GROUND_MATERIAL="R17 运动场 · 按实地分区及磨损"
LEGACY={
    "CAMPUS/OPEN/way/1100873669","CAMPUS/OPEN/way/613244308",
    "CAMPUS/OPEN/way/1100873670","CAMPUS/OPEN/relation/9086264",
}
WHITE_FINISH={
    "chalk":(.46,.46,.46),"court_chalk":(.42,.42,.42),
    "coated_steel":(.24,.26,.24),"fixture_metal":(.36,.38,.35),"board_face":(.78,.77,.71),
    "board_edge":(.12,.12,.12),"rim":(.39,.28,.24),"net":(.43,.43,.41),
    "net_tape":(.76,.75,.71),"bearing_concrete":(.37,.36,.32)
}


def cid(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id")


def source_rows():
    if RECEIPT.exists():
        return read(RECEIPT)["source"]
    return [r for r in read(INDEX)["records"] if ORIGINAL_SLOT in r["slots"] or r["id"] in LEGACY]


def populations(scene):
    records={r["id"]:r for r in source_rows()}
    source={}
    collisions=[]
    for obj in scene.objects:
        identity=cid(obj)
        if identity in records:
            if identity in source:
                collisions.append(identity)
            source[identity]=obj
    if collisions:
        raise ValueError(f"运动场原组件重复 {collisions}")
    return source,records


def sample_source_objs(source):
    verts=[];faces=[];face_refs=[]
    for key,obj in source.items():
        offset=len(verts)
        matrix=obj.matrix_world
        mesh=obj.data
        verts.extend(matrix@v.co for v in mesh.vertices)
        for face in mesh.polygons:
            faces.append([i+offset for i in face.vertices])
            face_refs.append((key,face.index))
    return BVHTree.FromPolygons(verts,faces,epsilon=0.0),face_refs


def build_query(source):
    tile,_=sample_source_objs({identity:o for identity,o in source.items() if identity not in LEGACY})
    def support(x,y):
        point,*_=tile.ray_cast(Vector((x,y,80)),Vector((0,0,-1)),170)
        return None if point is None else float(point.z)
    return support


def geometry_digest(obj):
    m=obj.data
    points=np.empty(len(m.vertices)*3,dtype="<f4")
    m.vertices.foreach_get("co",points)
    matrix=np.asarray(obj.matrix_world,dtype="<f8")
    indices=np.empty(len(m.loops),dtype="<i4")
    m.loops.foreach_get("vertex_index",indices)
    offsets=np.empty(len(m.polygons),dtype="<i4")
    m.polygons.foreach_get("loop_start",offsets)
    slots=np.empty(len(m.polygons),dtype="<i4")
    m.polygons.foreach_get("material_index",slots)
    h=sha256()
    for array in (points,matrix,indices,offsets,slots):
        h.update(array.tobytes())
    attr=m.attributes.get("source_surface_code")
    if attr is not None:
        codes=np.empty(len(attr.data),dtype="<i4")
        attr.data.foreach_get("value",codes)
        h.update(codes.tobytes())
    return h.hexdigest()


def slot_name(slot):
    return slot.material.name if slot.material else ""


def check_original(source,records):
    missing=sorted(set(records)-set(source))
    warnings=[]
    for identity,obj in source.items():
        reference=records[identity]
        if obj.type!="MESH" or len(obj.data.polygons)!=reference["faces"]:
            warnings.append(f"{identity} 面序或对象类型变化")
            continue
        slots=[slot_name(s) for s in obj.material_slots]
        if not all(new==old or (new==GROUND_MATERIAL and old==ORIGINAL_SLOT)
                   for new,old in zip(slots,reference["slots"],strict=False)) or len(slots)!=len(reference["slots"]):
            warnings.append(f"{identity} 原槽或顺序不符")
        if reference.get("geometry_sha256") and geometry_digest(obj)!=reference["geometry_sha256"]:
            warnings.append(f"{identity} world 坐标、索引或源面标签不符")
    if missing or warnings:
        raise ValueError(f"运动场接收底图自检失败 {missing}; {warnings}")


def display_material(finish):
    name="R17 运动场白模 · "+finish
    existing=bpy.data.materials.get(name)
    if existing is not None:
        return existing
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*WHITE_FINISH[finish],1)
    return m


def new_mesh(collection,record,points,faces,slots,materials,role):
    identity=record["id"]
    data=bpy.data.meshes.new(identity)
    data.from_pydata(points,[],faces)
    data.update()
    obj=bpy.data.objects.new(identity,data)
    collection.objects.link(obj)
    for m in materials:
        data.materials.append(m)
    if slots:
        data.polygons.foreach_set("material_index",slots)
    obj["component_id"]=identity
    obj["r17_sport_field"]=record["field"]
    obj["r17_sport_role"]=role
    obj["evidence_level"]=record["confidence"]
    return obj


def root_group(scene):
    return next((c for c in scene.collection.children if c.get("r17_sports_patch")==1),None)


def legacy_display(source,active):
    count=0
    for identity in LEGACY:
        obj=source[identity]
        key="r17_sports_original_visibility"
        if active:
            if key not in obj:
                obj[key]=[int(obj.hide_render),int(obj.hide_viewport)]
                count+=1
            obj.hide_render=True
            obj.hide_viewport=True
        elif key in obj:
            obj.hide_render,obj.hide_viewport=map(bool,obj[key])
            del obj[key]
            count+=1
    return count


def geometry_build(scene,source):
    plan=read(MODS)
    scene.view_layers[0].update()
    actual=build_query(source)
    group=bpy.data.collections.new(GROUP)
    group["r17_sports_patch"]=1
    scene.collection.children.link(group)
    result={"source":source_rows(),"new":[],"withheld_fixtures":[]}
    for row in result["source"]:
        row["geometry_sha256"]=geometry_digest(source[row["id"]])
    for entry in plan["markings"]:
        obj=new_mesh(group,entry,entry["vertices"],entry["faces"],None,[display_material(entry["finish"])],"marking")
        obj["r17_sport_finish"]=entry["finish"]
        obj["r17_sport_offset_m"]=entry["offset_m"]
        obj["r17_sport_source_confidences"]=json.dumps(entry["source_confidences"])
        result["new"].append({"id":entry["id"],"field":entry["field"],"role":"marking",
                              "faces":len(obj.data.polygons),"vertices":len(obj.data.vertices)})
    for entry in plan["fixtures"]:
        try:
            verts,faces,slots,contacts=fixture_payload(entry,actual)
        except ValueError as failure:
            result["withheld_fixtures"].append({"id":entry["id"],"reason":str(failure)})
            continue
        obj=new_mesh(group,entry,verts,faces,slots,[display_material(x) for x in PALETTE],entry["kind"])
        obj["r17_sport_contacts"]=json.dumps(contacts)
        result["new"].append({"id":entry["id"],"field":entry["field"],"role":entry["kind"],
                              "faces":len(obj.data.polygons),"vertices":len(obj.data.vertices),
                              "feet":len(contacts)})
    scene.view_layers[0].update()
    for obj in group.objects:
        next(x for x in result["new"] if x["id"]==cid(obj))["geometry_sha256"]=geometry_digest(obj)
    result["baseline_sha256"]=read(PLAN)["signed_sha256"]
    put(RECEIPT,result)
    legacy_display(source,True)
    return group


def append_assets(scene,include_group):
    if not PATCH.is_file():
        raise FileNotFoundError(PATCH)
    material=bpy.data.materials.get(GROUND_MATERIAL)
    group=bpy.data.collections.get(GROUP) if include_group else None
    if group is not None and group.get("r17_sports_patch")!=1:
        raise ValueError(f"其他集合占用了运动场集合名 {GROUP}")
    if material is None or (include_group and group is None):
        with bpy.data.libraries.load(str(PATCH),link=False) as (saved,loaded):
            loaded.collections=[GROUP] if include_group and group is None and GROUP in saved.collections else []
            loaded.materials=[GROUND_MATERIAL] if material is None and GROUND_MATERIAL in saved.materials else []
        if loaded.collections:
            group=loaded.collections[0]
        if loaded.materials:
            material=loaded.materials[0]
    if include_group:
        if group is None:
            raise ValueError("运动场馆独立附加库缺少已检查的集合")
        scene.collection.children.link(group)
    if material is None:
        raise ValueError("运动场馆独立附加库缺少分区材料")
    return material


def apply_geometry(scene):
    """Install verified geometry as one reversible collection."""
    source,records=populations(scene)
    check_original(source,records)
    if root_group(scene) is not None:
        return {"applied":False,"new":len(root_group(scene).objects)}
    if PATCH.exists():
        append_assets(scene,True)
    else:
        geometry_build(scene,source)
    legacy_display(source,True)
    return {"applied":True,"new":len(root_group(scene).objects)}


def apply_floor_material(source,records,material):
    changed=0
    for identity,obj in source.items():
        origin=records[identity]["slots"]
        for idx,slot in enumerate(obj.material_slots):
            if origin[idx]==ORIGINAL_SLOT and slot.material!=material:
                slot.material.use_fake_user=True
                slot.material=material
                changed+=1
                obj["r17_sport_previous_slots"]=json.dumps(origin,ensure_ascii=False)
    return changed


def apply(scene):
    """Install the signed patch and change only the 13 original sports ground slot links."""
    scene.view_layers[0].update()
    source,records=populations(scene)
    check_original(source,records)
    include=root_group(scene) is None
    ground=append_assets(scene,include)
    current=root_group(scene)
    expected=read(RECEIPT)["new"]
    if not current or {cid(o) for o in current.objects}!={r["id"] for r in expected}:
        raise ValueError("接收场景的运动器材层与已复验库不一致")
    for obj in current.objects:
        for i,slot in enumerate(obj.material_slots):
            if slot_name(slot).startswith("R17 运动场白模 · "):
                from sports_pbr17 import detail_material
                obj.material_slots[i].material=detail_material(slot_name(slot).split(" · ",1)[1])
    return {"applied_geometry":include,"new_objects":len(current.objects),
            "archived_sport_reference_overlays":legacy_display(source,True),
            "changed_original_slot_links":apply_floor_material(source,records,ground)}


def rollback(scene):
    """Unlink the sports collection and restore the captured original slot pointers."""
    source,records=populations(scene)
    changes=0
    for identity,obj in source.items():
        for i,name in enumerate(records[identity]["slots"]):
            if slot_name(obj.material_slots[i])==GROUND_MATERIAL:
                material=bpy.data.materials.get(name)
                if material is None:
                    raise ValueError(f"缺少用于复位的原材质 {name}")
                obj.material_slots[i].material=material
                changes+=1
        if "r17_sport_previous_slots" in obj:
            del obj["r17_sport_previous_slots"]
    group=root_group(scene)
    if group is not None:
        scene.collection.children.unlink(group)
    return {"unlinked_patch":group is not None,"restored_original_slot_links":changes,
            "restored_sport_reference_overlays":legacy_display(source,False)}


def review_geometry(scene):
    scene.view_layers[0].update()
    source,records=populations(scene)
    check_original(source,records)
    expected={r["id"]:r for r in read(RECEIPT)["new"]}
    collection=root_group(scene)
    if collection is None:
        return {"passed":False,"reason":"场景未附加运动场地几何"}
    support=build_query(source)
    overlays=[identity for identity in sorted(LEGACY)
              if source[identity].hide_render and source[identity].hide_viewport
              and "r17_sports_original_visibility" in source[identity]]
    changed=[];problems=[];counts={"marking_faces":0,"fixture_feet":0}
    clearances=[100.,-100.]
    fixture_errors=[]
    actual=set()
    for obj in collection.objects:
        identity=cid(obj)
        actual.add(identity)
        ref=expected.get(identity)
        if not ref or geometry_digest(obj)!=ref["geometry_sha256"]:
            changed.append(identity)
            continue
        if ref["role"]=="marking":
            matrix=obj.matrix_world
            for face in obj.data.polygons:
                point=matrix@face.center
                ground=support(point.x,point.y)
                counts["marking_faces"]+=1
                delta=None if ground is None else point.z-ground
                if delta is not None:
                    clearances[0]=min(clearances[0],delta)
                    clearances[1]=max(clearances[1],delta)
                if (delta is None or not (.001<delta<.008)) and len(problems)<100:
                    problems.append([identity,face.index,[round(x,4) for x in point],delta])
        else:
            for x,y,z in json.loads(obj["r17_sport_contacts"]):
                counts["fixture_feet"]+=1
                actual_z=support(x,y)
                delta=abs(z-actual_z) if actual_z is not None else None
                if delta is None or delta>.003:
                    problems.append([identity,[x,y,z],delta])
                if delta is not None:
                    fixture_errors.append(delta)
    missing=sorted(set(expected)-actual)
    repeats=len(actual)!=len(collection.objects)
    return {"passed":not (changed or problems or missing or repeats) and len(overlays)==len(LEGACY),
            "original_sources":len(source),"preserved_hidden_sport_reference_overlays":overlays,
            "checked":counts,"line_clearance_m":clearances,"fixture_max_support_error_m":max(fixture_errors,default=0),
            "modified":changed,"missing":missing,"duplicate_component_ids":repeats,"errors":problems,
            "new_components":len(collection.objects)}


def review(scene):
    result=review_geometry(scene)
    original,records=populations(scene)
    ground=bpy.data.materials.get(GROUND_MATERIAL)
    passes=0
    problems=[]
    for identity,obj in original.items():
        for index,reference in enumerate(records[identity]["slots"]):
            if reference==ORIGINAL_SLOT:
                if obj.material_slots[index].material==ground:
                    passes+=1
                else:
                    problems.append([identity,index,slot_name(obj.material_slots[index])])
    packed={node.image.name:sha256(node.image.packed_file.data).hexdigest()
            for node in ground.node_tree.nodes if node.type=="TEX_IMAGE" and node.image
            and node.image.packed_file is not None} if ground and ground.node_tree else {}
    expected_rasters=json.loads(ground.get("r17_sport_map_signatures","{}")) if ground else {}
    map_hash_match=len(packed)==2 and packed==expected_rasters
    group=root_group(scene)
    details=sorted({slot_name(slot) for obj in group.objects for slot in obj.material_slots}) if group else []
    bad_finish=[n for n in details if not n.startswith("R17 运动场 PBR · ")]
    result.update({"passed":result["passed"] and not problems and not bad_finish and map_hash_match,
                   "floor_slot_links":passes,"issues_with_slots":problems,"packed_maps":packed,
                   "packed_map_signatures_match":map_hash_match,
                   "detail_materials":details,"bad_finish":bad_finish})
    return result
