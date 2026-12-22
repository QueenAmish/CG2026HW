"""Extract the active paving meshes and surrounding entry components from the saved R08 scene."""

from collections import defaultdict
from pathlib import Path
import gzip
import json
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from 准备基线 import BASE, ROOT, SOURCE_NAME, read, sha


def vertices(obj):
    coords = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", coords)
    matrix = np.asarray(obj.matrix_world, dtype=np.float64)
    return coords.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]


def ground_mesh(obj):
    obj.data.calc_loop_triangles()
    triangles = obj.data.loop_triangles
    faces = np.empty(len(triangles) * 3, dtype=np.int32)
    materials = np.empty(len(triangles), dtype=np.int32)
    triangles.foreach_get("vertices", faces)
    triangles.foreach_get("material_index", materials)
    points = vertices(obj)
    return {
        "vertices": points.tolist(), "faces": np.column_stack((faces.reshape(-1, 3), materials)).tolist(),
        "materials": [{"name": slot.name, "rgba_linear": list(slot.diffuse_color)} for slot in obj.data.materials],
    }


def bounds(obj):
    matrix = np.asarray(obj.matrix_world, dtype=np.float64)
    w = np.asarray(obj.bound_box, dtype=float) @ matrix[:3, :3].T + matrix[:3, 3]
    return [w.min(axis=0).tolist(), w.max(axis=0).tolist()]


def main():
    filename = BASE / SOURCE_NAME
    source_hash = sha(filename)
    if source_hash != read(BASE / "M3.1交付位置.json")["scene_sha256"]:
        raise ValueError("待提取场景与 R08 交付结果不符")
    bpy.ops.wm.open_mainfile(filepath=str(filename), load_ui=False, use_scripts=False)
    detail = bpy.data.collections["现有白模 · 高精度外观"]
    active = {c["part_id"][-6:]: c for c in detail.children_recursive if c.get("integration_scope") == "exterior"}
    context = defaultdict(list)
    selected = []
    for case in read(ROOT / "接合对象.json"):
        part, cid = case["part"], case["component"]
        objects = [o for o in active[part].all_objects if o.type == "MESH"]
        match = [obj for obj in objects if obj.get("component_id") == cid]
        if len(match) != 1 or match[0].modifiers:
            raise ValueError(f"无法唯一定位可读场地构件 {part} {cid}")
        selected.append({**case, **ground_mesh(match[0]), "bounds_xyz": bounds(match[0]),
                         "collection": active[part].name, "part_id": active[part]["part_id"],
                         "geometry_revision": match[0].get("geometry_revision", active[part].get("geometry_revision"))})
        if context[part]:
            continue
        for obj in objects:
            if obj.get("component_id") is None:
                continue
            role = obj.get("role", "")
            walk = obj.get("walk_role", "")
            label = obj["component_id"].lower()
            if walk or any(key in role.lower() or key in label for key in
                           ("site", "door", "stair", "entry", "plaza", "foundation", "threshold", "step", "ramp", "apron")):
                context[part].append({"id": obj["component_id"], "bounds_xyz": bounds(obj), "role": role, "walk_role": walk})
    output = ROOT / "R08目标场地保存网格.json.gz"
    neighbor = next(o for o in active["000040"].all_objects if o.get("component_id") == "site-native-cut")
    with gzip.open(output, "wt", encoding="utf-8", compresslevel=7) as writer:
        json.dump({"r08_scene_sha256": source_hash, "mesh": selected, "context": context,
                   "adjacent_display_surface": {"part": "000040", "component": "site-native-cut",
                                                **ground_mesh(neighbor)}}, writer,
                  ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    print("EXTRACTED", [(row["part"], row["component"], len(row["faces"])) for row in selected], flush=True)


if __name__ == "__main__":
    main()
