"""Inventory accepted material slots from saved files without writing a Blender scene."""

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
ACADEMIC = V02 / "全校高精度白模"
SOURCES = {
    "000049": ACADEMIC / "批次18/000049_中大学人馆/model.blend",
    "000289": ACADEMIC / "九栋本批收口-2026-12-03/白模/389/000289_地环大楼/model.blend",
    "north": HERE / "北门广场与牌坊_R15白模.blend",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def component(obj):
    return str(obj.get("component_id", obj.name))


def material_details(mat):
    simple = {"name": mat.name, "material_id": mat.get("material_id"),
              "viewport_linear_rgba": list(mat.diffuse_color), "node_based": bool(mat.use_nodes),
              "mesh_users": int(mat.users)}
    if mat.node_tree is None:
        return simple
    shader = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if shader:
        colors = ("Base Color", "Emission Color")
        simple["principled"] = {k: list(shader.inputs[k].default_value) if k in colors else shader.inputs[k].default_value
                                for k in (*colors, "Metallic", "Roughness", "Transmission Weight", "Emission Strength")}
    simple["texture_nodes"] = [n.image.name for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
    simple["bump_and_normal_nodes"] = sum(n.type in {"BUMP", "NORMAL_MAP"} for n in mat.node_tree.nodes)
    return simple


def extent(obj):
    p = np.array([list(obj.matrix_world @ Vector(v)) for v in obj.bound_box])
    return np.round(np.row_stack((p.min(0), p.max(0))), 5).tolist()


def classify(obj):
    cid = component(obj)
    byroom = str(obj.get("room_id", ""))
    names = " ".join(c.name for c in obj.users_collection)
    face_counts = Counter(f.material_index for f in obj.data.polygons) if obj.type == "MESH" else Counter()
    mats = [(s.material, i, s.link, int(face_counts[i])) for i, s in enumerate(obj.material_slots)]
    return {
        "id": cid,
        "type": obj.type,
        "example_name": obj.name,
        "role": obj.get("role", ""),
        "level": obj.get("level_id", obj.get("level", "")),
        "room": byroom,
        "collection_names": names,
        "slots": [{"name": m.name if m else None, "id": m.get("material_id") if m else None,
                  "slot": i, "binding": binding, "faces": n} for m,i,binding,n in mats],
        "object_material_id": obj.get("material_id"),
        "mesh_has_uv": bool(obj.data.uv_layers) if obj.type == "MESH" else False,
    }


def arc_direction_diagnostics(objects):
    across = np.array([.9808, -.1952])
    across /= np.linalg.norm(across)
    normal = np.array([-across[1], across[0]])
    out = {}
    for obj in objects:
        if not component(obj).endswith("/inscription"):
            continue
        sign = 1. if "珠江" in component(obj) else -1.
        points = np.array([list(obj.matrix_world @ v.co) for v in obj.data.vertices])
        u = (points[:, :2]-[187.9, 714.65]) @ across
        v = sign*((points[:, :2]-[187.9, 714.65]) @ normal)
        out[component(obj)] = {
            "extent_local_across_m": [float(u.min()), float(u.max())],
            "front_outer_skin_m": float(v.max()), "vertex_count": len(points),
            "front_face_vertices_2mm_m": int((v>v.max()-.002).sum()),
            "cavity_depth_bins_m": dict(Counter(f"{k:.3f}" for k in np.round(v.max()-v, 3)).most_common(20)),
            "principal_text": obj.get("reading_order"), "polygon_count": len(obj.data.polygons),
        }
    return out


def read_source(part, path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    objects = [o for o in scene.objects if o.type in {"MESH", "FONT", "CURVE"}
               and ((part == "north" and o.get("part_id") == "SYSU-SC-R15-PART-NORTH-GATE")
                    or (part != "north" and str(o.get("part_id", "")).endswith("PART-" + part)))]
    o_rows = [classify(o) for o in objects]
    mats = {s.material.name: s.material for o in objects for s in o.material_slots if s.material}
    use = defaultdict(lambda: {"roles": Counter(), "room_slots": Counter(), "faces": 0, "sample_components": []})
    for o in o_rows:
        for slot in o["slots"]:
            item = use[slot["name"] or "(empty)"]
            item["roles"][o["role"]] += 1
            item["room_slots"][o["room"] or "(unassigned)"] += 1
            item["faces"] += slot["faces"]
            if len(item["sample_components"]) < 10:
                item["sample_components"].append(o["id"])
    return {"source_file": str(path.relative_to(V02)), "source_sha256": digest(path),
            "scene_name": scene.name, "object_count": len(objects),
            "geometry_types": dict(Counter(o.type for o in objects)),
            "neutral_materials": {n: {**material_details(m), **use[n]} for n,m in mats.items()},
            "face_counts": sum(len(o.data.polygons) for o in objects if o.type == "MESH"),
            "unique_roles": dict(Counter(row["role"] for row in o_rows)),
            "number_of_source_meshes_with_uv": sum(row["mesh_has_uv"] for row in o_rows),
            "object_world_control_bounds": {component(o): extent(o) for o in objects
                                            if (str(o.get("role")) in {"inscription", "sign"} or o.type == "FONT")},
            "inscriptions": arc_direction_diagnostics(objects) if part == "north" else {},
            "objects": o_rows}


if __name__ == "__main__":
    inventory = {}
    for part,path in SOURCES.items():
        values = inventory[part] = read_source(part,path)
        print("R15 MATERIAL INPUT",part,values["object_count"],len(values["neutral_materials"]),
              values["number_of_source_meshes_with_uv"],list(values["neutral_materials"]),flush=True)
    (HERE / "材质原槽与组件回读.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=1), encoding="utf-8")
