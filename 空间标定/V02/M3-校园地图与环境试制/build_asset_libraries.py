"""Package each accepted model as shared exterior, interior, and source collections."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from math import isfinite
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
SITE_HINTS = ("terrain", "ground", "grade", "site", "场地", "接地", "地形", "过渡", "补片", "土面")
SITE_EXCLUSIONS = ("skirt", "slice", "foundation", "border", "curb", "sample", "proxy", "剖边", "外框", "托底", "挡土")
ROOM_ROLES = {"furniture", "equipment", "fixture", "stage", "exhibit", "lighting", "ceiling", "book", "bookshelf"}
OUTDOOR_HINTS = ("exterior", "envelope", "facade", "shell", "roof", "tower", "porch", "outdoor", "entrance", "site",
                 "屋面", "檐", "外围", "围护", "外壳", "外部", "外墙", "立面", "门廊", "场地", "入口", "室外")
INDOOR_HINTS = ("interior", "interior-fixed", "partitions", "rooms", "furniture", "ceilings", "basement", "室内", "家具", "设备")


def canonical_text(obj):
    return " ".join(filter(None, (obj.name, obj.get("component_id"), obj.get("stable_id")))).casefold()


def open_source(row, project):
    path = project / row["source"]
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != row["source_sha256"]:
            raise ValueError(f"准备期间源文件变化 {path}")
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    if row["source_collection"]:
        scene = bpy.data.scenes[row["source_scene"]]
        root = bpy.data.collections[row["source_collection"]]
        manifest = json.loads((project / row["manifest"]).read_text(encoding="utf-8-sig"))
    else:
        scene = next(s for s in bpy.data.scenes if "格兰堂" in s.name and "建筑外部" in s.name)
        root = bpy.data.collections.new("Campus_Model")
        for child in list(scene.collection.children):
            if any(obj.type in {"MESH", "CURVE", "FONT"} and obj.get("stable_id") for obj in child.all_objects):
                root.children.link(child)
        for obj in list(scene.collection.objects):
            if obj.type in {"MESH", "CURVE", "FONT"} and obj.get("stable_id"):
                root.objects.link(obj)
        scene.collection.children.link(root)
        manifest = None
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    return root, manifest


def find_site(objects, depsgraph):
    candidates = []
    for obj in objects:
        if obj.type != "MESH" or obj.get("room_id"):
            continue
        name = canonical_text(obj)
        if not any(word in name for word in SITE_HINTS) or any(word in name for word in SITE_EXCLUSIONS):
            continue
        role = obj.get("role")
        if role not in {"site", "site_ground", "terrain", "ground", "landscape", None}:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            vertices = [evaluated.matrix_world @ v.co for v in mesh.vertices]
            faces = []
            area = 0.0
            for triangle in mesh.loop_triangles:
                a, b, c = (vertices[i] for i in triangle.vertices)
                projected = (b - a).cross(c - a)
                if projected.z > 1e-7 and projected.z / projected.length >= .40:
                    slot = mesh.polygons[triangle.polygon_index].material_index
                    faces.append([*triangle.vertices, slot])
                    area += projected.z / 2
            if area > 15.0:
                colors = [{"name": mat.name, "rgba_linear": [float(value) for value in mat.diffuse_color]}
                          if mat else {"name": "接地", "rgba_linear": [.45,.47,.43,1.]} for mat in mesh.materials]
                used = sorted({i for face in faces for i in face[:3]})
                mapping = {index: j for j, index in enumerate(used)}
                data = {"vertices": [[round(x, 5) for x in vertices[i]] for i in used],
                        "faces": [[*(mapping[i] for i in face[:3]), face[3]] for face in faces], "materials": colors}
                candidates.append((area, obj, data))
        finally:
            evaluated.to_mesh_clear()
    candidates.sort(key=lambda x: (-x[0], x[1].name))
    if not candidates:
        return []
    largest, main, _ = candidates[0]
    # 333 stored the three materials of a single surface in separate objects.
    if "局部挖填与接地过渡" in main.name:
        return [item for item in candidates if "局部挖填与接地过渡" in item[1].name]
    return [(largest, main, candidates[0][2])]


def exterior_component(obj):
    role = str(obj.get("role") or "").casefold()
    collections = " ".join(col.name for col in obj.users_collection).casefold()
    name = canonical_text(obj)
    group = str(obj.get("group", "")).casefold()
    names = collections + " " + group
    if any(hint in names for hint in OUTDOOR_HINTS) and not obj.get("room_id"):
        return True
    if any(phrase in name for phrase in ("outdoor", "terrace", "plinth", "exterior", "facade", "外墙", "室外", "外窗")):
        return True
    if role in ROOM_ROLES or bool(obj.get("room_id")):
        return False
    if any(hint in collections for hint in INDOOR_HINTS) or re.search(r"(?:^|[/ \-·])b1(?:$|[/ \-·])", names):
        return False
    if not role:
        return False
    return True


def asset(working, row, project):
    part = row["part_id"]
    suffix = part[-6:]
    root, manifest = open_source(row, project)
    if bpy.data.libraries:
        raise ValueError(f"源模型 {part} 需要额外的外链数据")
    objects = [obj for obj in root.all_objects if obj.type in {"MESH", "CURVE", "FONT", "EMPTY", "SURFACE", "META"}]
    meshes = [obj for obj in objects if obj.type == "MESH"]
    if not meshes:
        raise ValueError(f"没有可调用的保存网格 {part}")
    campus_mesh = {}
    for obj in meshes:
        if manifest and obj.get("part_id") != part:
            raise ValueError(f"楼栋 ID 不符 {part} {obj.name}")
        key = obj.get("component_id") or obj.get("stable_id")
        if key and key in campus_mesh:
            raise ValueError(f"保存模型内构件标识重复 {part} {key}")
        if not manifest:
            obj["part_id"] = part
            obj["geometry_revision"] = row["geometry_revision"]
            obj["component_id"] = key or obj.name
        if key:
            campus_mesh[key] = obj

    anchors = []
    for anchor in manifest.get("control_points", []) if manifest else []:
        item = campus_mesh[anchor["component_id"]]
        actual = item.matrix_world @ item.data.vertices[anchor["vertex_index"]].co
        error = (actual - Vector(anchor["expected_xyz"])).length
        if error > .01 or not isfinite(error):
            raise ValueError(f"来源控制点不符 {part} {item.name}: {error:.5f}")
        anchors.append({"component_id": anchor["component_id"], "vertex_index": anchor["vertex_index"],
                        "world_xyz": list(actual)})

    ground = find_site(objects, bpy.context.evaluated_depsgraph_get())
    replaced = {obj for _, obj, _ in ground}
    historical = {obj for obj in objects if part.endswith("000051") and
                  any(col.name == "Historical_2021_Courtyard" for col in obj.users_collection)}
    exterior = bpy.data.collections.new(f"Exterior_{suffix}")
    inside = bpy.data.collections.new(f"Interior_{suffix}")
    for obj in objects:
        if obj not in replaced and obj not in historical:
            (exterior if exterior_component(obj) else inside).objects.link(obj)
    outer_meshes = [o for o in exterior.all_objects if o.type == "MESH"]
    if not outer_meshes:
        raise ValueError(f"外部集合为空 {part}")
    for collection, scope in ((exterior, "exterior"), (inside, "interior"), (root, "source_model")):
        collection["part_id"] = part
        collection["entity_id"] = row["entity_id"]
        collection["geometry_revision"] = row["geometry_revision"]
        collection["source_sha256"] = row["source_sha256"]
        collection["integration_scope"] = scope

    points = [obj.matrix_world @ Vector(point) for obj in outer_meshes if not obj.get("room_id") for point in obj.bound_box]
    bounds = [[float(min(point[i] for point in points)) for i in range(3)],
              [float(max(point[i] for point in points)) for i in range(3)]]
    if not anchors:
        chosen = [o for o in outer_meshes if o.data.vertices and canonical_text(o).startswith("屋")]
        for item in (chosen or outer_meshes)[:4]:
            v = item.matrix_world @ item.data.vertices[0].co
            anchors.append({"component_id": item["component_id"], "vertex_index": 0, "world_xyz": list(v)})

    output = working / row["asset"]
    output.parent.mkdir(exist_ok=True)
    bpy.data.libraries.write(str(output), {root, exterior, inside}, path_remap="RELATIVE_ALL", fake_user=True, compress=True)
    report = {"part_id": part, "asset": row["asset"], "exterior": exterior.name, "interior": inside.name,
              "source_collection": root.name, "source_sha256": row["source_sha256"],
              "exterior_mesh_objects": len(outer_meshes), "total_mesh_objects": len(meshes),
              "interior_objects": len(inside.objects), "source_room_count": len(manifest.get("rooms", [])) if manifest else 44,
              "exterior_vertex_count": sum(len(obj.data.vertices) for obj in outer_meshes),
              "full_vertex_count": sum(len(obj.data.vertices) for obj in meshes), "bounds_xyz": bounds,
              "historical_variant_objects_in_source_only": len(historical),
              "site_components": [{"component": obj.get("component_id", obj.name), "projected_triangles_area_m2": area}
                                  for area, obj, _ in ground],
              "site_contacts": manifest.get("site_contacts", []) if manifest else [],
              "anchors": anchors, "source_role_counts": dict(Counter(str(o.get("role")) for o in meshes))}
    with output.open("rb") as stream:
        report["asset_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
    records = working / "装配记录"
    records.mkdir(exist_ok=True)
    (records / f"{suffix}.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with gzip.open(records / f"{suffix}.site.json.gz", "wt", encoding="utf-8", compresslevel=4) as stream:
        json.dump([data for _, _, data in ground], stream, separators=(",", ":"))
    print("ASSET", suffix, len(outer_meshes), report["exterior_vertex_count"],
          sum(area for area, _, _ in ground), output.stat().st_size, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=PROJECT)
    parser.add_argument("--root", type=Path, default=HERE)
    parser.add_argument("--parts", nargs="*")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    entries = json.loads((args.root / "地图输入清单.json").read_text("utf-8"))["detailed"]
    for row in entries:
        suffix = row["part_id"][-6:]
        if args.parts and suffix not in args.parts:
            continue
        report = args.root / "装配记录" / f"{suffix}.json"
        if args.resume and report.exists() and (args.root / row["asset"]).is_file():
            if json.loads(report.read_text("utf-8"))["source_sha256"] == row["source_sha256"]:
                continue
        asset(args.root, row, args.project)
