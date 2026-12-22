"""Reopen the saved library and test access from both exterior approaches."""

import argparse
from collections import Counter, defaultdict, deque
from functools import lru_cache
from hashlib import file_digest, sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from math import ceil, floor, hypot
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
SHARED = next(path for path in (HERE.parents[2] / "共享" / "check_model.py",
                                HERE.parents[1] / "复核工具" / "check_model.py") if path.is_file())
EXPECTED_LEVELS = {"B1", "L1", "K2", "L2", "K4", "L3", "K6", "L4", "K8", "L5"}
ROOM_EXEMPT = {"circulation", "stair", "stairwell", "corridor"}
GRID = 0.44
SHOULDER = 0.22
HEADROOM = 1.65
FOOT_TOLERANCE = 0.03
FLIGHT_SAMPLE = 0.12
MAX_RISE = 0.24
Z = Vector((0, 0, 1))
NEIGHBORS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))


def shared_reader():
    spec = spec_from_file_location("campus_shared_readback", SHARED)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, sha256).hexdigest()


def coords(point):
    return [round(v, 5) for v in point]


class Frame:
    def __init__(self, data):
        self.origin = Vector((*data["origin_xy"], 0))
        self.east, self.north = [Vector((*axis, 0)) for axis in data["axes"]]

    def world(self, u, v, z):
        return self.origin + self.east * u + self.north * v + Z * z

    def local(self, point):
        ray = point - self.origin
        return self.east.dot(ray), self.north.dot(ray), point.z


def floor_hit(tree, point, above=0.075, below=0.08):
    hit, normal, _, _ = tree.ray_cast(point + Z * above, -Z, above + below)
    if hit is None or normal.z < 0.35:
        return None
    return hit


def first_collision(tree, first, last, half_width, heights):
    vector = last - first
    length = vector.length
    if length < 1e-6:
        return None
    direction = vector / length
    across = Vector((-vector.y, vector.x, 0))
    if across.length > 1e-6:
        across.normalize()
    offsets = (0.0, half_width, -half_width) if half_width else (0.0,)
    for shift in offsets:
        for height in heights:
            hit = tree.ray_cast(first + across * shift + Z * height,
                                direction, length)[0]
            if hit is not None:
                return hit
    return None


class FloorGrid:
    def __init__(self, height, extent, frame, support, obstacles):
        self.height = height
        self.extent = extent
        self.frame = frame
        self.support = support
        self.obstacles = obstacles
        self.components = {}
        self.component_sizes = []

    def point(self, cell):
        return self.frame.world(cell[0] * GRID, cell[1] * GRID, self.height)

    def has_floor(self, point):
        hit = floor_hit(self.support, point)
        return hit is not None and abs(point.z - hit.z) <= FOOT_TOLERANCE

    def has_headroom(self, point):
        return self.obstacles.ray_cast(point + Z * 0.04, Z, HEADROOM - 0.04)[0] is None

    @lru_cache(maxsize=None)
    def station(self, cell):
        u, v = cell[0] * GRID, cell[1] * GRID
        west, south, east, north = self.extent
        if not (west <= u <= east and south <= v <= north):
            return None
        point = self.point(cell)
        if self.has_floor(point) and self.has_headroom(point):
            return point
        return None

    def flat_edge(self, first, last, width=SHOULDER):
        if first_collision(self.obstacles, first, last, width, (0.06, 0.64, 1.52)) is not None:
            return False
        across = Vector((first.y - last.y, last.x - first.x, 0))
        if across.length > 1e-6:
            across.normalize()
        for t in (0.25, 0.5, 0.75):
            mid = first.lerp(last, t)
            for shift in (0.0, -width * 0.66, width * 0.66):
                if not self.has_floor(mid + across * shift):
                    return False
        return True

    def nearby(self, point, radius=0.91):
        u, v, _ = self.frame.local(point)
        offsets = range(-ceil(radius / GRID), ceil(radius / GRID) + 1)
        cells = [(round(u / GRID) + a, round(v / GRID) + b) for a in offsets for b in offsets]
        for cell in sorted(cells, key=lambda c: hypot(c[0] * GRID - u, c[1] * GRID - v)):
            if (self.point(cell) - point).length > radius:
                break
            station = self.station(cell)
            if station is not None:
                yield cell, station

    def attach(self, point):
        if not self.has_floor(point) or not self.has_headroom(point):
            return None
        for cell, nearby in self.nearby(point):
            if self.flat_edge(point, nearby):
                return self.component(cell)
        return None

    def component(self, seed):
        if seed in self.components:
            return self.components[seed]
        number = len(self.component_sizes)
        self.components[seed] = number
        queue = deque([seed])
        size = 0
        while queue:
            cell = queue.popleft()
            size += 1
            point = self.station(cell)
            for di, dj in NEIGHBORS:
                other = cell[0] + di, cell[1] + dj
                if other in self.components:
                    continue
                candidate = self.station(other)
                if candidate is not None and self.flat_edge(point, candidate):
                    self.components[other] = number
                    queue.append(other)
        self.component_sizes.append(size)
        return number


def local_extent(objects, frame):
    bars = [frame.local(obj.matrix_world @ Vector(corner))
            for obj in objects for corner in obj.bound_box]
    values = tuple(zip(*bars))
    return min(values[0]), min(values[1]), max(values[0]), max(values[1])


class TrailReader:
    def __init__(self, supports, obstacles):
        self.supports = supports
        self.obstacles = obstacles

    @lru_cache(maxsize=None)
    def segment(self, start, end, half_width):
        a, b = Vector(start), Vector(end)
        diff = b - a
        length_xy = hypot(diff.x, diff.y)
        if diff.length < 1e-6:
            return None, 0
        if length_xy < 1e-5:
            return {"condition": "vertical_jump", "from": coords(a), "to": coords(b)}, 0
        hit = first_collision(self.obstacles, a, b, half_width, (0.27, 0.64, 1.52))
        if hit is not None:
            return {"condition": "body_clearance", "xyz": coords(hit)}, 0
        previous = None
        count = max(1, ceil(length_xy / FLIGHT_SAMPLE))
        across = Vector((-diff.y, diff.x, 0)).normalized()
        for k in range(count + 1):
            pos = a.lerp(b, k / count)
            center = floor_hit(self.supports, pos, 0.185, 0.185)
            if center is None:
                return {"condition": "between_station_no_tread", "xyz": coords(pos)}, k
            if previous is not None and abs(center.z - previous) > MAX_RISE:
                return {"condition": "surface_rise", "xyz": coords(center),
                        "rise_m": round(abs(center.z - previous), 5)}, k
            previous = center.z
            for offset in (-0.72 * half_width, 0.72 * half_width):
                if floor_hit(self.supports, center + across * offset, 0.09, 0.09) is None:
                    return {"condition": "tread_side_no_support", "xyz": coords(center + across * offset)}, k
            head_hit = self.obstacles.ray_cast(center + Z * 0.195, Z, HEADROOM - 0.195)[0]
            if head_hit is not None:
                return {"condition": "low_headroom", "xyz": coords(head_hit)}, k
        return None, count + 1

    def route(self, row):
        points = [Vector(p) for p in row["points"]]
        errors = []
        maximal_error = 0.0
        for i, point in enumerate(points):
            hit = floor_hit(self.supports, point)
            if hit is None or abs(point.z - hit.z) > FOOT_TOLERANCE:
                errors.append({"station": i, "condition": "station_no_level_support",
                               "xyz": coords(point), "support_xyz": None if hit is None else coords(hit)})
            elif hit is not None:
                maximal_error = max(maximal_error, abs(point.z - hit.z))
        tested = 0
        n_failures = len(errors)
        for i, (a, b) in enumerate(zip(points, points[1:])):
            error, n = self.segment(tuple(a), tuple(b), min(float(row.get("clearance_m", SHOULDER)), SHOULDER))
            tested += n
            if error:
                n_failures += 1
                if len(errors) < 10:
                    errors.append({"segment": i, **error})
        return {"passed": len(points) >= 2 and not n_failures, "point_count": len(points),
                "foot_samples": tested, "maximum_station_error_m": round(maximal_error, 6),
                "failed_checks": n_failures, "sample_failures": errors[:10]}


def try_attach(floors, level, point):
    if level not in floors:
        return None
    component = floors[level].attach(point)
    return None if component is None else (level, component)


def add_edge(graph, a, b):
    if a is not None and b is not None:
        graph[a].add(b)
        graph[b].add(a)


def reachable(graph, root):
    if root is None:
        return set()
    todo = deque([root])
    seen = {root}
    while todo:
        for next_node in graph[todo.popleft()]:
            if next_node not in seen:
                seen.add(next_node)
                todo.append(next_node)
    return seen


def door_readback(door, floors, frame, graph):
    level = door["level"]
    if level not in floors or not door.get("centre_uvz") or not door.get("tangent"):
        return {"passed": False, "reason": "geometry_search_origin_unavailable"}
    u, v, z = door["centre_uvz"]
    tangent = Vector((*door["tangent"][:2], 0))
    tangent = (frame.east * tangent.x + frame.north * tangent.y).normalized()
    normal = Vector((-tangent.y, tangent.x, 0))
    center = frame.world(u, v, z)
    width = float(door["width_m"])
    attempts = (0, -0.16, 0.16, -0.32, 0.32)
    for shift in attempts:
        if abs(shift) + SHOULDER > width / 2:
            continue
        first = center + tangent * shift - normal * 0.63
        last = center + tangent * shift + normal * 0.63
        level_grid = floors[level]
        if not level_grid.flat_edge(first, last):
            continue
        a, b = try_attach(floors, level, first), try_attach(floors, level, last)
        if a is not None and b is not None:
            add_edge(graph, a, b)
            return {"passed": True, "mesh_crossing_xyz": coords(center + tangent * shift),
                    "floor_components": [a, b], "clearance_center_offset_m": shift}
    return {"passed": False, "reason": "no_clear_supported_door_crossing", "center_xyz": coords(center)}


def fixture_contacts(obj, frame, height):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.data
    vertices = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", vertices)
    transform = np.asarray(evaluated.matrix_world, dtype=np.float64)
    world = vertices.reshape((-1, 3)) @ transform[:3, :3].T + transform[:3, 3]
    axes = np.array((frame.east, frame.north), dtype=np.float64)
    uv = (world - np.asarray(frame.origin)) @ axes.T
    west, south = map(float, uv.min(axis=0))
    east, north = map(float, uv.max(axis=0))
    bottom = float(world[:, 2].min())
    top = float(world[:, 2].max())
    sample_surface = world[:, 2] >= top - 0.035 if obj.get("role") == "floor" else world[:, 2] <= bottom + 0.035
    # Probe nine bins around a fixture so grouped desks and bookcases are
    # sampled along their span instead of at an empty bounding-box midpoint.
    cells = {}
    for u, v in uv[sample_surface]:
        key = (min(2, floor(3 * (u - west) / max(0.001, east - west))),
               min(2, floor(3 * (v - south) / max(0.001, north - south))))
        cells.setdefault(key, (u, v))
    return (west, south, east, north), (bottom, top), [frame.world(*uv, height) for uv in cells.values()]


def within(bounds, u, v, allowance=0.06):
    west, south, east, north = bounds
    return west - allowance <= u <= east + allowance and south - allowance <= v <= north + allowance


def fixture_floor_probe(grid, place, role):
    if grid.has_floor(place):
        return place
    if role == "railing":
        # Rails can be fixed to the slab edge, with their vertices slightly
        # outboard. Prove an immediately adjacent slab before probing its aisle.
        axes = (grid.frame.east, -grid.frame.east, grid.frame.north, -grid.frame.north)
        for distance in (0.06, 0.12, 0.18):
            for axis in axes:
                candidate = place + axis * distance
                if grid.has_floor(candidate):
                    return candidate
    return None


def check_fixture(room, obj, grid, target, component, frame, partitions):
    span, (bottom, top), samples = fixture_contacts(obj, frame, grid.height)
    role = obj["role"]
    bounds = room.get("assigned_uv_m")
    issue = []
    if obj.get("room_id") != room["id"]:
        issue.append("room_id_mismatch")
    bad_height = abs(top - grid.height) > FOOT_TOLERANCE if role == "floor" else bottom < grid.height - 0.06
    if obj.get("group") != room["level"] or bad_height:
        issue.append("unexpected_fixture_height_or_level")
    if bounds and len(bounds) == 4:
        if not all(within(bounds, u, v) for u in (span[0], span[2]) for v in (span[1], span[3])):
            issue.append("fixture_overhangs_assigned_room")
        domain = "declared_bounds_and_mesh"
    else:
        bounds = None
        domain = "mesh_visibility_from_room_target"

    supported = 0
    room_side = 0
    serviceable = 0
    for place in samples:
        floor_point = fixture_floor_probe(grid, place, role)
        if floor_point is None:
            continue
        supported += 1
        connected_by_partition_test = bounds is not None or first_collision(
            partitions, target, place, 0, (0.66, 1.22)) is None
        if not connected_by_partition_test:
            continue
        room_side += 1
        for node, nearby in grid.nearby(floor_point, 1.15):
            u, v, _ = frame.local(nearby)
            if bounds and not within(bounds, u, v):
                continue
            if grid.components.get(node) != component:
                continue
            if first_collision(partitions, nearby, place, 0, (0.64, 1.22)) is None:
                serviceable += 1
                break
    if not supported:
        issue.append("fixture_has_no_room_floor_under_samples")
    if not room_side:
        issue.append("fixture_partitions_unconfirmed")
    if not serviceable:
        issue.append("fixture_aisle_unconfirmed")
    return {"id": obj["component_id"], "role": role, "passed": not issue, "extent_uv_m": coords(span),
            "mesh_bottom_z_m": round(bottom, 5), "mesh_bottom_above_floor_m": round(bottom - grid.height, 5),
            "mesh_top_z_m": round(top, 5),
            "domain_test": domain,
            "fixture_foot_samples": len(samples), "room_floor_samples": supported,
            "same_room_samples": room_side, "nearby_aisle_samples": serviceable, "issues": issue}


def room_target(room, route, frame, level_z):
    if room.get("target_uv_m"):
        return frame.world(*room["target_uv_m"][:2], level_z)
    if route and route["points"]:
        return Vector(route["points"][-1])
    if room.get("entry_xyz"):
        return Vector(room["entry_xyz"][-1])
    bounds = room.get("assigned_uv_m")
    if bounds and len(bounds) == 4:
        west, south, east, north = bounds
        return frame.world((west + east) / 2, (south + north) / 2, level_z)
    return None


def audit(root, include_preview=False):
    inputs = [root / "model.json", root / "model.blend"]
    before = [digest(path) for path in inputs]
    model = json.loads(inputs[0].read_text(encoding="utf-8"))
    result = {"design_revision": model.get("design_revision"), "manifest_sha256": before[0],
              "model_sha256": before[1], "passed": False, "blender": bpy.app.version_string}
    if inputs[1].stat().st_mtime_ns < inputs[0].stat().st_mtime_ns:
        return {**result, "status": "pending_mesh_save"}
    preview = bool(model.get("preview"))
    if (preview and not include_preview) or not model.get("rooms") or not model.get("paths"):
        return {**result, "status": "pending_full_model",
                "registered_rooms": len(model.get("rooms", [])),
                "registered_routes": len(model.get("paths", []))}
    shared = shared_reader()
    bpy.ops.wm.open_mainfile(filepath=str(inputs[1]), load_ui=False)
    scene = bpy.data.scenes.get(model["scene"])
    if scene is None:
        raise ValueError("The saved library scene is missing")
    bpy.context.window.scene = scene
    bpy.context.view_layer.update()
    collection = bpy.data.collections[model["collection"]]
    if collection.get("part_id") != model["part_id"] or collection.get("design_revision") != model["design_revision"]:
        raise ValueError("The saved building and manifest identities differ")
    all_meshes = [item for item in collection.all_objects if item.type == "MESH"]
    objects = {item["component_id"]: item for item in all_meshes}
    if len(objects) != len(all_meshes):
        raise ValueError("Duplicate mesh component IDs")
    evaluated = bpy.context.evaluated_depsgraph_get()
    supports = shared.make_tree([o for o in objects.values() if o.get("walk_role") in {"support", "both"}], evaluated)
    obstacles = shared.make_tree([o for o in objects.values() if o.get("walk_role") in {"obstacle", "both"}], evaluated)
    partitions = shared.make_tree([o for o in objects.values() if o.get("role") in {"wall", "door", "window"}], evaluated)
    treads = shared.make_tree([o for o in objects.values() if o.get("role") == "stair"], evaluated)
    frame = Frame(model["frame"])
    levels = {layer["id"]: layer["floor_z_m"] for layer in model["levels"]}
    slab_meshes = defaultdict(list)
    for obj in objects.values():
        level = obj.get("group")
        if level in levels and obj.get("role") == "floor":
            heights = [float((obj.matrix_world @ Vector(corner)).z) for corner in obj.bound_box]
            if min(heights) <= levels[level] + 0.04 and max(heights) >= levels[level] - 0.04:
                slab_meshes[level].append(obj)
    floors = {level: FloorGrid(levels[level], local_extent(slabs, frame), frame,
                               shared.make_tree(slabs, evaluated), obstacles)
              for level, slabs in slab_meshes.items()}

    graph = defaultdict(set)
    trail = TrailReader(supports, obstacles)
    approach_checks = {}
    room_route_rows = {}
    route_checks = {}
    approach_roots = {}
    for row in model["paths"]:
        route_id = row["id"]
        is_approach = route_id.startswith("APPROACH-")
        cross_level = row.get("connection")
        room_id = row.get("room_id") or (route_id[3:] if route_id.startswith("TO-") else None)
        if is_approach or cross_level or room_id or route_id.startswith(("READERS-", "WEST-LANDING-")):
            readback = trail.route(row)
            route_checks[route_id] = readback
        if cross_level or (is_approach and route_id != "APPROACH-ramp"):
            independent_tread_count = sum(
                floor_hit(treads, Vector(point), FOOT_TOLERANCE, FOOT_TOLERANCE) is not None
                for point in row["points"])
            readback["saved_tread_station_count"] = independent_tread_count
            if independent_tread_count < 2:
                readback["passed"] = False
                readback["saved_treads_unconfirmed"] = True
        if room_id:
            room_route_rows[room_id] = row
        if is_approach:
            starts = row["points"][0]
            level = row["level"]
            source = route_id.removeprefix("APPROACH-")
            entry = try_attach(floors, level, Vector(row["points"][-1])) if readback["passed"] else None
            approach_roots[source] = entry
            expected_side = "east" if source in {"east", "ramp"} else "west"
            local = frame.local(Vector(starts))
            exterior_component = objects.get("E-APPROACH" if expected_side == "east" else "W-APPROACH")
            road_hit = None
            if exterior_component is not None:
                road = shared.make_tree([exterior_component], evaluated)
                road_hit = floor_hit(road, Vector(starts))
                if road_hit is None and len(row["points"]) > 1:
                    first_step = Vector(row["points"][1]) - Vector(starts)
                    road_hit = floor_hit(road, Vector(starts) + first_step.normalized() * 0.04)
            approach_checks[source] = {"trail": route_id, "campus_start_xyz": coords(starts),
                                       "campus_start_uvz": coords(local), "start_over_approach_mesh": road_hit is not None,
                                       "first_indoor_floor_component": entry}
            if road_hit is None:
                approach_roots[source] = None
        if cross_level and readback["passed"] and len(cross_level) == 2:
            first = try_attach(floors, cross_level[0], Vector(row["points"][0]))
            last = try_attach(floors, cross_level[-1], Vector(row["points"][-1]))
            readback["connected_floor_components"] = [first, last]
            if first is None or last is None:
                readback["passed"] = False
                readback["attachment_failed"] = True
            add_edge(graph, first, last)

    inside_doors = [door for door in model.get("doorways", []) if door.get("kind") == "inside"]
    door_checks = {door["id"]: door_readback(door, floors, frame, graph) for door in inside_doors}
    source_sets = {side: reachable(graph, approach_roots.get(side)) for side in ("west", "east")}
    if not source_sets["east"]:
        source_sets["east"] = reachable(graph, approach_roots.get("ramp"))

    rooms = {}
    failures = []
    mesh_fixture_rooms = defaultdict(list)
    for obj in objects.values():
        if obj.get("room_id"):
            mesh_fixture_rooms[obj["room_id"]].append(obj["component_id"])
    room_ids = {room["id"] for room in model["rooms"]}
    room_ids_sorted = sorted(room_ids, key=len, reverse=True)
    door_room_ids = defaultdict(list)
    for door in inside_doors:
        owner = door.get("room_id") or next((key for key in room_ids_sorted if door["id"].startswith(key + "-")), None)
        if owner:
            door_room_ids[owner].append(door["id"])

    for room in model["rooms"]:
        key, level = room["id"], room["level"]
        row = room_route_rows.get(key)
        level_grid = floors.get(level)
        target = room_target(room, row, frame, levels[level])
        node = None if target is None else try_attach(floors, level, target)
        target_probe = None if target is None or level_grid is None else {
            "floor": level_grid.has_floor(target), "headroom": level_grid.has_headroom(target),
            "nearby_clear_grid_cells": sum(1 for _ in level_grid.nearby(target)),
        }
        reach = {side: node in visit for side, visit in source_sets.items()}
        doors = door_room_ids[key]
        owned = set(room.get("fixture_ids", []))
        actual = set(mesh_fixture_rooms[key])
        room_errors = []
        bounds = room.get("assigned_uv_m")
        if target is not None and bounds and len(bounds) == 4:
            u, v, _ = frame.local(target)
            if not within(bounds, u, v, FOOT_TOLERANCE):
                room_errors.append("target_is_outside_assigned_room")
        if not all(reach.values()):
            room_errors.append("not_reachable_from_both_entrances")
        if doors and not any(door_checks[item]["passed"] and node in map(tuple, door_checks[item]["floor_components"])
                             for item in doors):
            room_errors.append("associated_physical_door_unconfirmed")
        if owned != actual or (not actual and room["use"] not in ROOM_EXEMPT):
            room_errors.append("fixture_manifest_and_saved_mesh_differ_or_empty")
        fixture_checks = []
        if target is not None and node is not None and level_grid is not None:
            fixture_checks = [check_fixture(room, objects[item], level_grid, target, node[1], frame, partitions)
                              for item in sorted(actual)]
        if actual and (len(fixture_checks) != len(actual) or any(not item["passed"] for item in fixture_checks)):
            room_errors.append("one_or_more_fixture_placements_unconfirmed")
        if row is not None and not route_checks[row["id"]]["passed"]:
            room_errors.append("declared_room_route_failed_mesh_samples")
        proved = not room_errors
        rooms[key] = {"name": room["name"], "level": level, "passed": proved,
                      "target_xyz": None if target is None else coords(target), "component": node,
                      "target_probe": target_probe,
                      "reachable": reach, "door_ids": doors, "fixture_checks": fixture_checks,
                      "declared_only_fixtures": sorted(owned - actual), "saved_only_fixtures": sorted(actual - owned),
                      "route_id": None if row is None else row["id"], "issues": room_errors}
        if not proved:
            failures.append(key)

    lost_levels = {side: sorted(set(levels).difference(level for level, _ in visit))
                   for side, visit in source_sets.items()}
    old_hash = before == [digest(path) for path in inputs]
    status = ("preview_reviewed" if preview else "reviewed") if old_hash else "changed_during_readback"
    source_ok = all(source_sets.values()) and not any(lost_levels.values())
    missing_levels = sorted(EXPECTED_LEVELS - set(floors))
    bad_routes = [key for key, row in route_checks.items() if not row["passed"]]
    total_fixtures = [item for room in rooms.values() for item in room["fixture_checks"]]
    result.update(status=status,
                  passed=not preview and old_hash and source_ok and not failures and not missing_levels and not bad_routes,
                  grid_step_m=GRID, headroom_m=HEADROOM, side_clearance_m=SHOULDER,
                  flight_step_sample_m=FLIGHT_SAMPLE, maximum_sampled_rise_m=MAX_RISE,
                  support_tolerance_m=FOOT_TOLERANCE, missing_level_slabs=missing_levels,
                  unconnected_levels_by_entrance=lost_levels, room_failure_ids=failures,
                  route_failure_ids=bad_routes, fixture_group_count=len(total_fixtures),
                  fixture_failures=dict(Counter(reason for item in total_fixtures for reason in item["issues"])),
                  levels={key: {"floor_meshes": len(slab_meshes[key]), "component_sizes": grid.component_sizes}
                          for key, grid in floors.items()},
                  approaches=approach_checks, rooms=rooms, doors=door_checks, routes=route_checks,
                  scope_limits=[
                      "Static saved mesh, discrete grid, shoulders probed at signed offsets and three body heights.",
                      "Short lips below 0.06 m and very small holes between samples require manual inspection.",
                      "Stair and exterior station support checked within 0.03 m. The between-station tests permit real discrete risers.",
                      "Each fixture group is sampled at low mesh vertices in up to nine bins, with nearby room floor and aisle probes.",
                      "Room-scoped floor structures use their walking top. Edge rails can probe an adjacent slab within 0.18 m.",
                      "When a room has no assigned boundary, fixture-domain checks use structural visibility from its room target.",
                      "The grid does not infer permissions, wheelchair access, moving doors, or movement beneath furniture."
                  ])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=HERE.parent)
    parser.add_argument("--output", type=Path, default=HERE.parent / "335室内独立回读.json")
    parser.add_argument("--include-preview", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    result = audit(args.model.resolve(), args.include_preview)
    temporary = args.output.with_suffix(args.output.suffix + ".tmp")
    temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(args.output)
    print(json.dumps({key: result[key] for key in (
        "status", "passed", "room_failure_ids", "unconnected_levels_by_entrance", "route_failure_ids"
    ) if key in result}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
