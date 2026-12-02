"""Independently reopen and check the shared campus white-model contract in Blender."""

import argparse
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


EVIDENCE_STATES = {"measured", "documented", "photo_estimated", "inferred"}
REQUIRED_VIEWS = ("south", "east", "north", "west", "exterior", "wall_site", "section", "interior")
ROOM_EXEMPT = {"circulation", "stair", "stairwell", "corridor"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def mesh_index(objects, expected_part, sources):
    index = {}
    for obj in objects:
        if obj.type != "MESH":
            continue
        component = obj.get("component_id")
        check(isinstance(component, str) and component and component not in index,
              f"构件缺少唯一 ID {obj.name}")
        check(obj.get("part_id") == expected_part, f"楼栋 ID 不符 {component}")
        check(obj.get("role") and obj.get("evidence_state") in EVIDENCE_STATES,
              f"构件功能或证据状态缺失 {component}")
        ids = json.loads(obj.get("source_ids_json", "[]"))
        check(isinstance(ids, list) and ids and set(ids).issubset(sources), f"构件来源无法定位 {component} {ids}")
        check(len(obj.data.vertices) >= 3 and len(obj.data.polygons), f"构件网格为空 {component}")
        check(all(math.isfinite(value) for ident in obj.matrix_world for value in ident), f"构件变换值异常 {component}")
        for slot in obj.material_slots:
            mat = slot.material
            if mat and mat.node_tree:
                check(not any(node.type == "TEX_IMAGE" for node in mat.node_tree.nodes), f"白模包含图像贴图 {component}")
        index[component] = obj
    return index


def make_tree(objects, depsgraph):
    vertices, faces = [], []
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            offset = len(vertices)
            vertices.extend(evaluated.matrix_world @ vertex.co for vertex in mesh.vertices)
            faces.extend([offset + j for j in poly.vertices] for poly in mesh.polygons)
        finally:
            evaluated.to_mesh_clear()
    check(bool(faces), "导览没有可以检验的支承或障碍网格")
    return BVHTree.FromPolygons(vertices, faces)


def point_z_error(surface, point):
    result = surface.ray_cast(point + Vector((0, 0, .08)), Vector((0, 0, -1)), .25)[0]
    return None if result is None else abs(point.z - result.z)


def valid_point(xyz):
    check(len(xyz) == 3 and all(isinstance(v, (int, float)) and math.isfinite(v) for v in xyz), f"测点无效 {xyz}")
    return Vector(xyz)


def validate_routes(model, mesh, depsgraph):
    support = make_tree([obj for obj in mesh.values() if obj.get("walk_role") in {"support", "both"}], depsgraph)
    obstacles = make_tree([obj for obj in mesh.values() if obj.get("walk_role") in {"obstacle", "both"}], depsgraph)
    floor_ids = {level["id"] for level in model["levels"]}
    check(floor_ids.issubset({path.get("level") for path in model["paths"]}), "导览缺一层或多层")
    contacts = model["site_contacts"]
    check(len(contacts) >= 5 and len({item["id"] for item in contacts}) == len(contacts),
          "至少需要四边代表接地点与主入口测点")
    for row in contacts:
        error = point_z_error(support, valid_point(row["xyz"]))
        check(error is not None and error <= .030, f"接地点无支承或高度差过大 {row['id']} {error}")

    max_error, samples, segments = 0.0, 0, 0
    for route in model["paths"]:
        coords = [valid_point(row) for row in route["points"]]
        buffer = float(route.get("clearance_m", .20))
        check(len(coords) >= 2 and .0 <= buffer <= .45, f"无效路线 {route['id']}")
        for j, loc in enumerate(coords):
            error = point_z_error(support, loc)
            check(error is not None and error <= .030, f"导览点无地面支承 {route['id']} 第 {j+1} 点 {error}")
            max_error = max(max_error, error)
            samples += 1
        for j, (a, b) in enumerate(zip(coords, coords[1:])):
            diff = b - a
            if diff.length <= 1e-5:
                continue
            side = Vector((-diff.y, diff.x, 0))
            if side.length:
                side.normalize()
            for shoulder in (0., buffer, -buffer):
                for h in (.64, 1.48):
                    hit = obstacles.ray_cast(a + shoulder * side + Vector((0, 0, h)), diff.normalized(), diff.length)[0]
                    check(hit is None, f"导览路线碰到实体 {route['id']} 第 {j+1} 段，侧距 {shoulder:.2f} m，高度 {h:.2f} m")
            segments += 1
    return {"site_contact_checks":len(contacts), "path_stations":samples, "path_segments":segments,
            "path_clearance_rays":segments*6, "max_support_difference_m":max_error}


def validate_views(folder, level_ids):
    photos = folder / "visual"
    choices = [photos / f"{name}.png" for name in REQUIRED_VIEWS]
    choices.extend(photos / f"floor_{level}.png" for level in sorted(level_ids))
    for path in choices:
        check(path.is_file(), f"缺少验收视图 {path}")
        with path.open("rb") as stream:
            header = stream.read(24)
        check(len(header) == 24 and header[:8] == b"\x89PNG\r\n\x1a\n", f"视图格式错误 {path.name}")
        w, h = struct.unpack(">II", header[16:24])
        check(w >= 700 and h >= 480, f"视图过小 {path.name} {w}×{h}")
    return len(choices)


def validate(root, skip_images=False):
    model = read(root / "model.json")
    campus = read(root / "campus_input.json")
    evidence = read(root / "evidence.json")
    for key in ("part_id", "entity_id", "geometry_revision"):
        check(model[key] == campus[key], f"模型身份与冻结输入不一致 {key}")
    check(evidence["part_id"] == campus["part_id"], "证据与楼栋不符")
    sources = {record["id"] for record in evidence["records"]}
    check(len(sources) == len(evidence["records"]), "证据 ID 重复")
    sources.update(campus["frozen_source_ids"])
    bpy.ops.wm.open_mainfile(filepath=str(root / "model.blend"), load_ui=False)
    scene = bpy.data.scenes.get(model["scene"])
    check(scene is not None, "缺少交付场景")
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    check(scene.unit_settings.system == "METRIC" and abs(scene.unit_settings.scale_length - 1.) < 1e-7,
          "场景需采用 1 Blender Unit 等于 1 米")
    collection = bpy.data.collections.get(model["collection"])
    check(model["collection"] == "Campus_Model" and collection and bool(collection.all_objects), "缺少校园可链接集合")
    check(all(obj.name in scene.objects for obj in collection.all_objects), "校园集合与交付场景未链接")
    mesh = mesh_index(collection.all_objects, campus["part_id"], sources)
    counts = Counter(obj["role"] for obj in mesh.values())
    check(counts.get("wall", 0) and counts.get("floor", 0) and counts.get("site", 0), "外墙、楼板或接地面缺失")

    levels = model["levels"]
    level_ids = {row["id"] for row in levels}
    check(levels and len(level_ids) == len(levels) and all(math.isfinite(row["floor_z_m"]) and
          row["state"] in EVIDENCE_STATES for row in levels), "楼层记录无效或缺少依据状态")
    fixtures = 0
    room_ids = set()
    for room in model["rooms"]:
        key = room["id"]
        check(key not in room_ids and room["level"] in level_ids and room["state"] in EVIDENCE_STATES,
              f"房间登记异常 {key}")
        room_ids.add(key)
        items = room["fixture_ids"]
        check(items or room["use"] in ROOM_EXEMPT, f"功能房缺家具、设备或固定设施 {key}")
        for component in items:
            check(component in mesh and mesh[component].get("room_id") == key,
                  f"陈设未对到实际房间网格 {key} {component}")
            fixtures += 1
    check({row["level"] for row in model["rooms"]} == level_ids, "有楼层没有房间或工作空间")

    errors = []
    expected = []
    for anchor in model["control_points"]:
        obj = mesh[anchor["component_id"]]
        index = anchor["vertex_index"]
        check(0 <= index < len(obj.data.vertices), "控制点指向无效网格顶点")
        point = valid_point(anchor["expected_xyz"])
        expected.append(tuple(point))
        errors.append((obj.matrix_world @ obj.data.vertices[index].co - point).length)
    check(len(set(expected)) >= 3 and max(errors) <= .010, "实际顶点坐标回读超出 0.01 m 或空间控制点不齐")
    result = {"passed":True, "part_id":campus["part_id"], "blender_version":bpy.app.version_string,
              "components":len(mesh), "geometry_roles":dict(counts), "levels":len(levels), "rooms":len(room_ids),
              "physical_room_fixtures":fixtures, "control_point_count":len(expected), "maximum_world_roundtrip_m":max(errors)}
    result.update(validate_routes(model,mesh,bpy.context.evaluated_depsgraph_get()))
    result["required_views_verified"] = None if skip_images else validate_views(root, level_ids)
    print(json.dumps(result,ensure_ascii=False))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--skip-images", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    result = validate(args.building.resolve(), args.skip_images)
    if args.output:
        args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
