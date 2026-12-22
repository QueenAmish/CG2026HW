"""Install and check the eight archived interior camera poses in R16."""

from collections import Counter, defaultdict
import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
CATALOG = HERE / "室内机位.json"
GROUP = "R16 · 四栋原保存室内机位"
PREFIX = "R16/INTERIOR-CAMERA/"
OPTICS = ("type", "lens", "sensor_fit", "sensor_width", "sensor_height", "shift_x", "shift_y",
          "clip_start", "clip_end", "ortho_scale")
DOWN = (0., 0., -1.)


def catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))["views"]


def install_camera(scene, collection, row):
    name = row["name"]
    token = PREFIX + name[:3]
    obj = scene.objects.get(name)
    if obj is not None and (obj.type != "CAMERA" or obj.get("component_id") != token):
        raise ValueError(f"室内机位名称已被占用 {name}")
    created = obj is None
    if created:
        data = bpy.data.cameras.new(name)
        obj = bpy.data.objects.new(name, data)
        collection.objects.link(obj)
    obj.matrix_world = Matrix(row["matrix_world"])
    for key in OPTICS:
        setattr(obj.data, key, row["optics"][key])
    obj.data.display_size = .39
    obj["component_id"] = token
    obj["role"] = "camera"
    obj["source_part_id"] = row["part_id"]
    obj["source_camera"] = row["source_camera"]
    obj["source_scene"] = row["source_scene"]
    obj["source_model_sha256"] = row["source_model_sha256"]
    obj["source_level"] = row["level"]
    obj["source_resolution"] = row["resolution"]
    if row["source_frame"] is not None:
        obj["source_frame"] = row["source_frame"]
    if row["room_id"] is not None:
        obj["source_room_id"] = row["room_id"]
    return obj, created


def apply(scene, part_ids=None):
    """Add the saved camera poses to their own collection and keep the active view."""
    rows = [row for row in catalog() if part_ids is None or row["part_id"] in part_ids]
    group = scene.collection.children.get(GROUP)
    if group is None:
        group = bpy.data.collections.new(GROUP)
        scene.collection.children.link(group)
    applied = {}
    for row in rows:
        obj, created = install_camera(scene, group, row)
        applied[obj.name] = {"created": created, "source_camera": row["source_camera"],
                             "source_frame": row["source_frame"], "resolution": row["resolution"]}
    scene.view_layers[0].update()
    return {"camera_count": len(applied), "cameras": applied}


class Surfaces:
    def __init__(self, objects, depsgraph):
        points, faces, self.parts = [], [], []
        for obj in objects:
            model = obj.evaluated_get(depsgraph)
            mesh = model.to_mesh()
            try:
                mesh.calc_loop_triangles()
                offset = len(points)
                points.extend(model.matrix_world @ point.co for point in mesh.vertices)
                faces.extend(tuple(i + offset for i in tri.vertices) for tri in mesh.loop_triangles)
                owner = (str(obj.get("component_id") or obj.name), str(obj.get("role") or ""),
                         str(obj.get("room_id") or ""))
                self.parts.extend([owner] * len(mesh.loop_triangles))
            finally:
                model.to_mesh_clear()
        self.tree = BVHTree.FromPolygons(points, faces, all_triangles=True) if faces else None

    def ray(self, origin, direction, max_dist):
        if self.tree:
            at, _, i, distance = self.tree.ray_cast(origin, direction, max_dist)
            if at is not None:
                key, role, room = self.parts[i]
                return {"component_id": key, "role": role, "room_id": room or None,
                        "world_xyz_m": list(at), "distance_m": float(distance)}
        return None


def camera_ray(camera, resolution, u, v):
    data = camera.data
    ratio = resolution[0] / resolution[1]
    if data.sensor_fit == "VERTICAL":
        hh = .5 * data.sensor_height / data.lens
        hw = hh * ratio
        shifts = (2 * hh * data.shift_x, 2 * hh * data.shift_y)
    else:
        hw = .5 * data.sensor_width / data.lens
        hh = hw / ratio
        shifts = (2 * hw * data.shift_x, 2 * hw * data.shift_y)
    world = camera.matrix_world
    return (world.to_3x3() @ Vector((hw * u + shifts[0], hh * v + shifts[1], -1.))).normalized()


def optical_error(camera, row):
    expected = Matrix(row["matrix_world"])
    world = camera.matrix_world
    angle = world.to_quaternion().rotation_difference(expected.to_quaternion()).angle
    if angle > 3.141592653589793:
        angle = 6.283185307179586 - angle
    different = []
    for name in OPTICS:
        got, want = getattr(camera.data, name), row["optics"][name]
        if isinstance(got, float):
            matches = abs(got - want) < .001
        else:
            matches = got == want
        if not matches:
            different.append(name)
    return (world.translation - expected.translation).length, abs(angle), different


def review_camera(camera, row, surfaces, footing):
    eye = camera.matrix_world.translation
    position_error, angle_error, optic_errors = optical_error(camera, row)
    ground = footing.ray(eye, DOWN, 5.)
    supported = ground is not None and .60 <= ground["distance_m"] <= 2.75
    hits, roles, near_blockage, total, empty = Counter(), Counter(), [], 0, 0
    for y in range(-8, 9):
        for x in range(-12, 13):
            u, v = x / 12.5, y / 8.5
            hit = surfaces.ray(eye, camera_ray(camera, row["resolution"], u, v), 78.)
            total += 1
            if hit is None:
                empty += 1
                continue
            hits[hit["component_id"]] += 1
            roles[hit["role"]] += 1
            if abs(u) <= .65 and abs(v) <= .65 and hit["distance_m"] < .55:
                near_blockage.append({"uv": [u, v], **hit})
    center = surfaces.ray(eye, camera_ray(camera, row["resolution"], 0., 0.), 78.)
    subject = {}
    for name, prefixes in row["subject_prefixes"].items():
        members = {key: amount for key, amount in hits.items() if key.startswith(tuple(prefixes))}
        subject[name] = {"ray_hits": sum(members.values()), "components": members}
    passed = supported and position_error <= .01 and angle_error < .0005 and not optic_errors
    passed &= len(near_blockage) <= 5 and (center is None or center["distance_m"] >= .55)
    passed &= all(row["ray_hits"] > 0 for row in subject.values())
    return {"passed": bool(passed), "source_level": row["level"], "source_room_id": row["room_id"],
            "eye_world_m": list(eye), "world_position_error_m": position_error,
            "orientation_error_rad": angle_error, "mismatched_optics": optic_errors,
            "floor_under_eye": ground, "model_story_floor_z_m": row["floor_z_m"],
            "central_ray": center, "frame_rays": total, "background_rays": empty,
            "near_foreground_occlusions": near_blockage, "hit_roles": dict(roles),
            "first_hit_components": dict(hits.most_common(20)), "subjects": subject}


def review(scene, part_ids=None):
    """Check optics, floor support, near obstruction and visible subjects against saved geometry."""
    rows = [row for row in catalog() if part_ids is None or row["part_id"] in part_ids]
    scene.view_layers[0].update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    buildings = defaultdict(list)
    for obj in scene.objects:
        key = obj.get("part_id")
        if key and obj.type == "MESH" and not obj.hide_render:
            buildings[key].append(obj)
    checks = {}
    groups = {}
    for row in rows:
        key, name = row["part_id"], row["name"]
        camera = scene.objects.get(name)
        if camera is None or camera.type != "CAMERA":
            checks[name] = {"passed": False, "missing_camera": True}
            continue
        if key not in groups:
            items = buildings[key]
            floors = [obj for obj in items if obj.get("role") in {"floor", "stair"}
                      or obj.get("walk_role") == "support" and obj.get("role") != "site"]
            groups[key] = (Surfaces(items, depsgraph), Surfaces(floors, depsgraph))
        checks[name] = review_camera(camera, row, *groups[key])
    return {"passed": bool(checks) and all(x["passed"] for x in checks.values()),
            "camera_count": len(checks), "cameras": checks}
