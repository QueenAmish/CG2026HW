"""在后台 Blender 中一次只读取一栋 R09 建筑库，列出实用材质槽和构件。"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
R09 = HERE.parents[1] / "M3-核心区步行接合R09"


def references(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def fingerprint(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def material_data(material):
    tree = material.node_tree
    return {
        "material": material.name,
        "data_users": material.users,
        "default_viewport_rgba": list(material.diffuse_color),
        "shader_types": sorted({node.bl_idname for node in tree.nodes}) if tree else [],
        "image_names": sorted({
            node.image.name for node in tree.nodes
            if node.type == "TEX_IMAGE" and node.image is not None
        }) if tree else [],
    }


def component_data(obj):
    used = Counter(poly.material_index for poly in obj.data.polygons)
    slots = []
    for index, slot in enumerate(obj.material_slots):
        slots.append({
            "index": index,
            "link": slot.link,
            "faces": used[index],
            "material": slot.material.name if slot.material else None,
        })
    corners = [obj.matrix_world @ Vector(co) for co in obj.bound_box]
    limits = [[round(reduce(p[axis] for p in corners), 4) for axis in range(3)]
              for reduce in (min, max)]
    return {
        "object": obj.name,
        "mesh": obj.data.name,
        "mesh_users": obj.data.users,
        "collections": sorted(c.name for c in obj.users_collection),
        "ids": {key: str(obj[key]) for key in (
            "part_id", "entity_id", "geometry_revision", "component_id", "role", "room_id",
            "level_id", "level", "source_record_id", "evidence_state"
        ) if key in obj},
        "world_bounds_m": limits,
        "vertices": len(obj.data.vertices),
        "polygons": len(obj.data.polygons),
        "slots": slots,
    }


def read(part):
    relative = f"建筑库/{part}.blend"
    asset = R09 / relative
    declared = references(R09 / "建筑库指纹.json")[relative]
    actual = fingerprint(asset)
    if actual != declared:
        raise ValueError(f"R09 建筑库指纹不符 {asset}")
    layers = (f"Exterior_{part}", f"Interior_{part}")
    with bpy.data.libraries.load(str(asset), link=False) as (available, selected):
        absent = set(layers).difference(available.collections)
        if absent:
            raise ValueError(f"R09 建筑库缺少集合 {sorted(absent)}")
        selected.collections = list(layers)
    scene = bpy.context.scene
    for coll in selected.collections:
        scene.collection.children.link(coll)
    bpy.context.view_layer.update()

    material_by_name = {}
    collections = {}
    for coll in selected.collections:
        objects = sorted(coll.all_objects, key=lambda o: o.name)
        meshes = [obj for obj in objects if obj.type == "MESH"]
        for obj in meshes:
            for slot in obj.material_slots:
                if slot.material:
                    material_by_name[slot.material.name] = slot.material
        component_ids = Counter(str(obj.get("component_id", "")) for obj in meshes)
        collections[coll.name] = {
            "objects": len(objects),
            "mesh_objects": len(meshes),
            "other_objects": [obj.name for obj in objects if obj.type != "MESH"],
            "by_role": dict(Counter(str(obj.get("role", "")) for obj in meshes)),
            "with_component_id": len(meshes) - component_ids.get("", 0),
            "duplicate_component_ids": sorted(k for k, v in component_ids.items() if k and v > 1),
            "components": [component_data(obj) for obj in meshes],
        }
    return {
        "part": part,
        "source": f"{R09.name}/{relative}",
        "source_sha256": actual,
        "blender": bpy.app.version_string,
        "types": collections,
        "materials": [material_data(material) for _, material in sorted(material_by_name.items())],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part", help="R09 建筑库文件名的六位编号")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if not re.fullmatch(r"[0-9]{6}", args.part):
        parser.error("建筑部件尾号须为六位数字")
    result = read(args.part)
    output = HERE / "工作" / "R09小库回读" / f"{args.part}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"已记录 {args.part}，原材质 {len(result['materials'])} 种。", flush=True)


if __name__ == "__main__":
    main()
