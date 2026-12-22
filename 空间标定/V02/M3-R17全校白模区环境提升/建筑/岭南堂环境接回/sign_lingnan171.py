"""Restore the two existing north-door letter slots to their saved R16.2 optical family."""

from pathlib import Path
import gzip
import json

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
NAME = "R17.1 · 577 北门深色金属字"
COLOR = (.114435, .109462, .084376, 1.)
IDS = {"lettering.north_cn/letter": 6447,"lettering.north_en/letter": 5632}
STAMP = "r171_lingnan_north_letters"


def cid(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or "")


def known_material():
    m = bpy.data.materials.get(NAME)
    if not m:
        m = bpy.data.materials.new(NAME)
        m.diffuse_color = COLOR
        m.use_nodes = True
        root = m.node_tree.nodes.get("Principled BSDF")
        root.inputs["Base Color"].default_value = COLOR
        root.inputs["Metallic"].default_value = .96
        root.inputs["IOR"].default_value = 1.47
        root.inputs["Roughness"].default_value = .58
        m[STAMP] = "R16 · 000038 · dark_letter"
    if m.get(STAMP) != "R16 · 000038 · dark_letter":
        raise ValueError("577门字深色金属材质重名")
    return m


def raw_signs(scene):
    return {cid(o):o for o in scene.objects if o.type=="MESH" and cid(o) in IDS}


def apply(scene):
    signs = raw_signs(scene)
    if signs.keys() != IDS.keys():
        raise ValueError("577 门字需在两块原单件本地追加后、合批前执行")
    m = known_material()
    for key,obj in signs.items():
        if obj.library or len(obj.data.polygons)!=IDS[key] or len(obj.material_slots)!=1:
            raise ValueError(f"577 门字原构件结构不符。{key}")
        slot = obj.material_slots[0]
        if slot.material is not m and not slot.material.name.startswith("letter"):
            raise ValueError(f"577 门字原槽不符。{key}")
    for obj in signs.values():
        slot = obj.material_slots[0]
        slot.link = "OBJECT"
        slot.material = m
    return review(scene)


def cached_records(where):
    with gzip.open(where,"rt",encoding="utf8") as f:
        source = json.load(f)
    raw = [r for r in source["parts"]["R17_Out_000038"] if r[0] in IDS]
    result = {item[0]:dict(zip(source["columns"],item,strict=True)) for item in raw}
    if result.keys()!=IDS.keys():
        raise ValueError("实网格索引缺少两条原门字")
    return result


def apply_cached(scene, where=None):
    # Optional for isolated, locally appended inspection or an independent rebuilt cache.
    path = where or STAGE/"实景精修/装配/构件定位/000038.json.gz"
    records = cached_records(path)
    material = known_material()
    plans = []
    for key,a in records.items():
        obj = scene.objects.get(a["mesh"])
        if obj is None or obj.library or obj.data.library:
            raise ValueError(f"未追加可编辑的 577 缓存。{key}")
        first,count = a["face_start"],a["face_count"]
        if count != IDS[key]:
            raise ValueError(f"577 门字聚合后不匹配。{key}")
        original = obj.data.polygons[first:first+count]
        slots = {p.material_index for p in original}
        if len(slots)!=1 or not slots:
            raise ValueError(f"577 门字聚合材料范围不符。{key}")
        current = obj.material_slots[next(iter(slots))].material
        if current is not material and not current.name.startswith("letter"):
            raise ValueError(f"577 门字当前缓存语义不符。{key} {current.name}")
        world_z = [(obj.matrix_world@obj.data.vertices[i].co).z
                   for i in range(a["vertex_start"],a["vertex_start"]+a["vertex_count"])]
        if min(world_z)<14.995 or max(world_z)>15.398:
            raise ValueError(f"577 门字的缓存定位门楣不符。{key}")
        plans.append((obj,first,count))
    for obj,first,count in plans:
        if obj.data.users>1:
            obj.data = obj.data.copy()
        i = next((j for j,s in enumerate(obj.material_slots) if s.material is material),None)
        if i is None:
            obj.data.materials.append(material)
            i = len(obj.material_slots)-1
        indices = np.empty(len(obj.data.polygons),np.int32)
        obj.data.polygons.foreach_get("material_index",indices)
        indices[first:first+count] = i
        obj.data.polygons.foreach_set("material_index",indices)
        obj.data.update()
    return review_cached(scene, path)


def review_cached(scene, where):
    out = {}
    for key,a in cached_records(where).items():
        obj = scene.objects.get(a["mesh"])
        first,count = a["face_start"],a["face_count"]
        out[key] = sum(obj.material_slots[p.material_index].material.name==NAME
                       for p in obj.data.polygons[first:first+count]) if obj else 0
    return {"passed":out==IDS,"faces":out,"material":NAME}


def review(scene):
    actual = raw_signs(scene)
    out = {key:sum(obj.material_slots[p.material_index].material.name==NAME for p in obj.data.polygons)
           for key,obj in actual.items()}
    return {"passed":out==IDS,"faces":out,"material":NAME}
