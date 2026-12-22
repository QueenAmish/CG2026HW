"""由保存瓦面定出四层端墙收口，生成、重开并验收独立的 000136 白模。"""

from bisect import bisect_right
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fabric17 import component_id, local_objects, signature, slot_summary, stable_value
from 应用建筑材质 import digest, reopen_current_library
from 抽查建筑材质 import YONGFANG_REFERENCES, read, yongfang_camera


ROOT = HERE.parent / "预审白模库" / "000136.blend"
OUT = HERE / "局部修订"
NAMES = ("Exterior_000136", "Interior_000136")
ROOF = "porch_roof.east/tiles_dark"
END_WALLS = {"partition.L4.425.end/wall_white", "partition.L4.457.end/wall_white"}
# The two towers enclose the adjoining full-height wall portions beyond these seams.
SIDE_LIMITS = (-10.90, 8.60)
ENGAGEMENT = .018
UP = Vector((0., 0., 1.))


class Frame:
    def __init__(self):
        points = read(YONGFANG_REFERENCES / "campus_input.json")["frozen_plan"]["coordinates"][0]
        self.origin = Vector((*[sum(p[i] for p in points[1:12]) / 11 for i in range(2)], 0.))
        self.east = Vector((*[points[1][i] - points[4][i] for i in range(2)], 0.)).normalized()
        self.north = Vector((-self.east.y, self.east.x, 0.))

    def local(self, point):
        relative = point - self.origin
        return Vector((relative.dot(self.east), relative.dot(self.north), point.z))

    def world(self, x, y, z):
        return self.origin + x * self.east + y * self.north + z * UP


def roof_profile(obj, frame):
    columns = {}
    for vertex in obj.data.vertices:
        x, _, z = frame.local(obj.matrix_world @ vertex.co)
        columns.setdefault(round(x, 4), []).append(z)
    profile = sorted((x, min(z), max(z)) for x, z in columns.items())
    if len(profile) < 15 or min(high - low for _, low, high in profile) < .13:
        raise ValueError("收口依据需要在保存件上读得连续的实际瓦面上下表面")
    return profile


def limits_at(profile, x):
    i = min(max(bisect_right([row[0] for row in profile], x), 1), len(profile) - 1)
    left, right = profile[i - 1], profile[i]
    f = (x - left[0]) / (right[0] - left[0])
    return tuple((1. - f) * left[j] + f * right[j] for j in (1, 2))


def building_objects():
    return [obj for name in NAMES for obj in local_objects(bpy.data.collections[name])]


def targeted_walls(objects, profile, frame):
    selected = {}
    for obj in objects:
        key = component_id(obj)
        if not key.startswith("partition.L4.") or not key.endswith("/wall_white"):
            continue
        coords = [frame.local(obj.matrix_world @ point.co) for point in obj.data.vertices]
        xx, yy, zz = zip(*coords, strict=True)
        x = min(max(xx), profile[-1][0])
        if x <= profile[0][0] or min(yy) >= SIDE_LIMITS[1] or max(yy) <= SIDE_LIMITS[0]:
            continue
        low, _ = limits_at(profile, x)
        if max(zz) > low + ENGAGEMENT + .01:
            selected[key] = obj
    if not END_WALLS.issubset(selected) or not 2 <= len(selected) <= 6:
        raise ValueError(f"实际穿出构件范围需逐项确认 {sorted(selected)}")
    return selected


def create_cutter(scene, frame, profile):
    cut = [(x, low + ENGAGEMENT) for x, low, _ in profile]
    cap = max(high for _, _, high in profile) + 7.
    polygon = [*cut, (cut[-1][0], cap), (cut[0][0], cap)]
    length = len(polygon)
    faces = [tuple(reversed(range(length))), tuple(range(length, length * 2))]
    faces.extend((i, (i + 1) % length, ((i + 1) % length) + length, i + length) for i in range(length))
    mesh = bpy.data.meshes.new("东檐临时裁切体")
    mesh.from_pydata([frame.world(x, y, z) for y in SIDE_LIMITS for x, z in polygon], [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(mesh.name, mesh)
    scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


def describe_wall(obj, frame, profile):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    coords = sorted(tuple(frame.local(obj.matrix_world @ vert.co)) for vert in bm.verts)
    floor = min(z for x, y, z in coords)
    contact = [z - limits_at(profile, x)[0] for x, y, z in coords if
               profile[0][0] < x < profile[-1][0] and SIDE_LIMITS[0] - .0005 <= y <= SIDE_LIMITS[1] + .0005 and
               abs(z - limits_at(profile, x)[0] - ENGAGEMENT) < .003]
    foot = sorted(set((round(x, 4), round(y, 4), round(z, 4)) for x, y, z in coords if abs(z - floor) < .002))
    result = {"vertices": len(bm.verts), "faces": len(bm.faces), "nonmanifold_edges": sum(not e.is_manifold for e in bm.edges),
              "volume_m3": bm.calc_volume(), "wall_foot": foot, "contact_vertices": len(contact),
              "engagement_m": [min(contact), max(contact)] if contact else None}
    bm.free()
    return result


def subtract(obj, cutter):
    if obj.data.users != 1:
        raise ValueError(f"端墙须有自己的网格数据 {component_id(obj)}")
    original_mesh = obj.data
    original_mesh_name = original_mesh.name
    original_materials = tuple(original_mesh.materials)
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new("东檐实体收口", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if obj.data != original_mesh:
        if original_mesh.users == 0:
            bpy.data.meshes.remove(original_mesh)
        obj.data.name = original_mesh_name
    if tuple(obj.data.materials) != original_materials:
        obj.data.materials.clear()
        for material in original_materials:
            obj.data.materials.append(material)


def first_hit(scene, start, direction, distance=150.):
    evaluated = bpy.context.evaluated_depsgraph_get()
    hit, loc, normal, _, obj, _ = scene.ray_cast(evaluated, start, direction, distance=distance)
    return {"id": component_id(obj), "xyz": list(loc), "normal": list(normal)} if hit else None


def east_checks(scene):
    eye, target, _, extent, _ = yongfang_camera("yongfang_east")
    forward = (target - eye).normalized()
    q = forward.to_track_quat("-Z", "Y")
    right, up = q @ Vector((1., 0., 0.)), q @ Vector((0., 1., 0.))
    rows = {}
    for x in (255, 279, 308, 338, 363, 400, 456, 480, 505, 534, 553):
        for y in (193, 203, 214):
            origin = eye + ((x - 400) * extent / 800) * right + ((302.5 - y) * extent / 800) * up
            rows[f"{x},{y}"] = first_hit(scene, origin, forward, 180.)
    return rows


def indoor_checks(scene, frame):
    results = {}
    # Room entry center and strip through the existing corridor remain open towards each room.
    for room, x, dy in (("425", (27.65 + 35.75) / 2, -1.), ("457", (29.10 + 35.75) / 2, 1.)):
        door_y = -2.71 if dy < 0.0 else 1.77
        rays = []
        for dx in (-.18, 0., .18):
            for z in (27.81, 28.27, 29.05):
                rays.append(first_hit(scene, frame.world(x + dx, door_y - .36 * dy, z), dy * frame.north, .80))
        for coordinate in (x - .22, x, x + .22):
            rays.append(first_hit(scene, frame.world(coordinate, door_y + .91 * dy, 28.25), -UP, 1.25))
        results[room] = rays
    return results


def same_floor(a, b):
    return len(a) == len(b) and all(max(abs(n - m) for n, m in zip(p, q, strict=True)) < .002
                                    for p, q in zip(a, b, strict=True))


def wall_identity(objects):
    return {key: (obj.name, obj.data.name, tuple(map(tuple, obj.matrix_world)), sorted(g.name for g in obj.users_collection),
                 [(item, stable_value(obj[item])) for item in sorted(obj.keys())], slot_summary(obj))
            for key, obj in objects.items()}


def build():
    parent_hash = digest(ROOT)
    scene = reopen_current_library(ROOT, NAMES)
    frame = Frame()
    objects = building_objects()
    roof = next(obj for obj in objects if component_id(obj) == ROOF)
    profile = roof_profile(roof, frame)
    affected = targeted_walls(objects, profile, frame)
    identity = wall_identity(affected)
    unaffected = [obj for obj in objects if component_id(obj) not in affected]
    same_mesh_revision = signature(unaffected)
    baseline_east = east_checks(scene)
    baseline_inside = indoor_checks(scene, frame)
    old = {key: describe_wall(obj, frame, profile) for key, obj in affected.items()}
    cutter = create_cutter(scene, frame, profile)
    for obj in affected.values():
        subtract(obj, cutter)
    mesh = cutter.data
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    bpy.context.view_layer.update()
    after = {key: describe_wall(obj, frame, profile) for key, obj in affected.items()}
    scene["r17_local_white_revision"] = "000136 · 东檐下四层端墙收口"
    scene["r17_local_white_parent_sha256"] = parent_hash
    scene["r17_local_white_components"] = sorted(affected)
    OUT.mkdir(exist_ok=True)
    filename = OUT / "000136.candidate.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(filename), compress=True, relative_remap=False)

    reopened = reopen_current_library(filename, NAMES)
    objects = building_objects()
    preserved = [obj for obj in objects if component_id(obj) not in affected]
    final_objects = {component_id(obj): obj for obj in objects if component_id(obj) in affected}
    final = {key: describe_wall(obj, frame, profile) for key, obj in final_objects.items()}
    east = east_checks(reopened)
    inside = indoor_checks(reopened, frame)
    original_visible = {k: v for k, v in baseline_east.items() if v and v["id"] in affected}
    replaced_by_roof = {k: east[k] for k in original_visible if east[k] and east[k]["id"].startswith("porch_roof.east/")}
    final_identity = wall_identity(final_objects)
    identity_ok = identity == final_identity
    received = {
        "passed": bool(original_visible) and len(replaced_by_roof) == len(original_visible) and
        same_mesh_revision == signature(preserved) and baseline_inside == inside and final == after and identity_ok and digest(ROOT) == parent_hash and
        all(same_floor(old[k]["wall_foot"], v["wall_foot"]) and old[k]["volume_m3"] > v["volume_m3"] > 0.0 and
            v["nonmanifold_edges"] <= old[k]["nonmanifold_edges"] and v["contact_vertices"] >= 4 for k, v in final.items()),
        "white_parent": str(ROOT), "white_parent_sha256": parent_hash, "library_sha256": digest(filename),
        "outside_unchanged_geometry_and_slots": same_mesh_revision, "roof_profile_m": profile,
        "object_and_source_slot_identity_unchanged": identity_ok,
        "identity_differences": {key: [identity[key], final_identity.get(key)] for key in identity if identity[key] != final_identity.get(key)},
        "affected": {key: {"before": old[key], "reopened": final[key]} for key in sorted(final)},
        "east_rays_before": baseline_east, "east_rays_reopened": east,
        "east_recovered_roof_rays": sorted(replaced_by_roof), "room_approach_and_support_before": baseline_inside,
        "room_approach_and_support_reopened": inside,
    }
    record = OUT / "000136回读.json"
    record.write_text(json.dumps(received, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not received["passed"]:
        raise ValueError(f"东檐白模独立回读未通过，详见 {record}")
    filename.replace(OUT / "000136.blend")
    print(sorted(final), len(replaced_by_roof), flush=True)


if __name__ == "__main__":
    build()
