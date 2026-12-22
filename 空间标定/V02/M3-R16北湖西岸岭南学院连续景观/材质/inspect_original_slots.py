"""Reopen the four signed Lingnan buildings and export their saved material slots."""

from collections import Counter, defaultdict
from hashlib import file_digest
import json
from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
PARTS = ("000010", "000011", "000037", "000038")


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def tag(obj, key):
    return obj.get(key, "")


def values(row):
    return [round(value, 6) for value in row]


def describe_material(material):
    tree = material.node_tree
    nodes = list(tree.nodes) if tree else []
    shader_settings = []
    images = []
    for node in nodes:
        if node.type == "BSDF_PRINCIPLED":
            sockets = {}
            for name in ("Base Color", "Metallic", "Roughness", "IOR", "Alpha", "Transmission Weight"):
                socket = node.inputs.get(name)
                if socket is None:
                    continue
                default = socket.default_value
                if isinstance(default, float):
                    default = round(default, 6)
                else:
                    default = values(default)
                sockets[name] = {"default": default, "linked": socket.is_linked}
            shader_settings.append(sockets)
        if node.type == "TEX_IMAGE" and node.image:
            image = node.image
            images.append({"name": image.name, "source": image.source, "packed": bool(image.packed_file)})
    return {
        "viewport_color": values(material.diffuse_color),
        "node_types": dict(Counter(node.type for node in nodes)),
        "principled": shader_settings,
        "images": images,
    }


def describe_object(obj):
    mesh = obj.data if obj.type == "MESH" else None
    used_slots = Counter(face.material_index for face in mesh.polygons) if mesh is not None else None
    bbox = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return {
        "component_id": tag(obj, "component_id"),
        "object": obj.name,
        "type": obj.type,
        "role": tag(obj, "role"),
        "level_id": obj.get("level_id", obj.get("level", "")),
        "room_id": tag(obj, "room_id"),
        "walk_role": tag(obj, "walk_role"),
        "hide_render": obj.hide_render,
        "mesh_face_count": len(mesh.polygons) if mesh is not None else None,
        "world_bounds_m": [values(fn(corner[axis] for corner in bbox) for axis in range(3)) for fn in (min, max)],
        "uv_layers": [layer.name for layer in mesh.uv_layers] if mesh is not None else [],
        "slots": [
            {
                "index": index,
                "link": slot.link,
                "material": slot.material.name if slot.material else None,
                "mesh_face_count": used_slots[index] if used_slots is not None else None,
            }
            for index, slot in enumerate(obj.material_slots)
        ],
    }


def inspect(part, record):
    model = V02 / record["model_path"]
    manifest = V02 / record["manifest_path"]
    if record["registry_state"] != "accepted_white_model":
        raise ValueError(f"The registered model has not been accepted: {part}")
    for path, expected in ((model, record["model_sha256"]), (manifest, record["manifest_sha256"])):
        if digest(path) != expected:
            raise ValueError(f"Signed input digest does not match: {path}")
    config = read(manifest)
    if any(config[key] != record[key] for key in ("part_id", "entity_id", "geometry_revision")):
        raise ValueError(f"Signed input identity does not match: {part}")
    bpy.ops.wm.open_mainfile(filepath=str(model), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    collection = bpy.data.collections[record["collection"]]
    components = [
        describe_object(obj)
        for obj in collection.all_objects
        if obj.type in {"MESH", "FONT", "CURVE"} and tag(obj, "part_id") == record["part_id"]
    ]
    components.sort(key=lambda row: (row["component_id"], row["object"]))
    roles = Counter(row["role"] for row in components)
    if len(components) != record["scope_actual_component_count"] or roles != record["roles"]:
        raise ValueError(f"Saved component scope does not match the signed scope: {part}")
    identifiers = [row["component_id"] for row in components]
    if "" in identifiers or len(set(identifiers)) != len(identifiers):
        raise ValueError(f"Missing or repeated saved component ID: {part}")

    by_material = defaultdict(lambda: {"object_roles": Counter(), "mesh_faces": 0})
    for row in components:
        object_materials = set()
        for slot in row["slots"]:
            material = slot["material"]
            if material is None:
                continue
            object_materials.add(material)
            by_material[material]["mesh_faces"] += slot["mesh_face_count"] or 0
        for material in object_materials:
            by_material[material]["object_roles"][row["role"]] += 1

    print(f"{part}: {len(components)} components, {len(by_material)} material names", flush=True)
    return {
        "signed_source": {
            key: record[key]
            for key in (
                "name", "part_id", "entity_id", "geometry_revision", "registry_state", "collection",
                "model_path", "model_sha256", "manifest_path", "manifest_sha256",
            )
        },
        "component_count": len(components),
        "roles": dict(roles),
        "meshes_with_uv_layers": sum(bool(row["uv_layers"]) for row in components),
        "components_without_slots": [row["component_id"] for row in components if not row["slots"]],
        "material_roles": {
            name: {**summary, **describe_material(bpy.data.materials[name])}
            for name, summary in sorted(by_material.items())
        },
        "components": components,
    }


def main():
    register = read(HERE.parent / "建筑" / "完模输入验签.json")
    result = {
        "scope": "Signed Campus_Model source files reopened with automation scripts disabled",
        "blender": bpy.app.version_string,
        "parts": {part: inspect(part, register[part]) for part in PARTS},
    }
    output = HERE / "原材质槽与构件回读.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
