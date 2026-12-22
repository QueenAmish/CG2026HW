"""Verify six-seat dorm rooms, shared washrooms, and furniture support from a saved Blender model."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bpy
from mathutils import Vector


FURNITURE = ("bed", "desk", "wardrobe", "chair")
WASHROOM = {"public_toilet": "toilet_bank", "public_shower": "shower_bank"}
ROUTE_TOLERANCE_M = .02


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def route_distance(point, path):
    distances = []
    for start, end in zip(path, path[1:]):
        direction = end - start
        offset = min(1, max(0, (point - start).dot(direction) / direction.length_squared)) if direction.length_squared else 0
        distances.append((point - start - offset * direction).length)
    return min(distances)


def floor_contacts(obj, floor_tree):
    vertices = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lowest = min(v.z for v in vertices)
    near = [v for v in vertices if v.z - lowest < .001]
    samples = {tuple(choose(near, key=lambda v: v[axis])) for axis in (0, 1) for choose in (min, max)}
    errors = []
    for point in samples:
        origin = Vector(point) + Vector((0, 0, .06))
        hit = floor_tree.ray_cast(origin, Vector((0, 0, -1)), .13)[0]
        require(hit is not None, f"家具脚点缺少模型支承 {obj.get('component_id')}")
        delta = abs(hit.z - point[2])
        require(delta <= .005, f"家具与楼板偏差 {obj.get('component_id')} {delta:.5f} m")
        errors.append(delta)
    return errors, vertices


def audit(folder):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "共享"))
    from check_model import make_tree, read

    model = read(folder / "model.json")
    campus = read(folder / "campus_input.json")
    bpy.ops.wm.open_mainfile(filepath=str(folder / "model.blend"), load_ui=False)
    objects = [o for o in bpy.data.collections["Campus_Model"].all_objects if o.type == "MESH"]
    floor_tree = make_tree([obj for obj in objects if obj.get("role") == "floor" and
                            obj.get("walk_role") in {"support", "both"}], bpy.context.evaluated_depsgraph_get())
    rooms = defaultdict(list)
    for obj in objects:
        if obj.get("room_id"):
            rooms[obj["room_id"]].append(obj)
    paths = {p["id"]: [Vector(v) for v in p["points"]] for p in model["paths"]}
    require(len(paths) == len(model["paths"]), "路线 ID 重复")
    ring = [Vector(point) for point in campus["frozen_plan"]["coordinates"][0]]
    axis = max((b - a for a, b in zip(ring, ring[1:])), key=lambda xy: xy.length).normalized()
    normal = Vector((-axis.y, axis.x))
    floors = {r["id"] for r in model["levels"]}
    suites = Counter()
    types_per_level = defaultdict(set)
    reviewed_room_paths, audited_fixtures, audited_stalls, foot_errors, bed_dims = 0, 0, 0, [], []
    for room in model["rooms"]:
        rid, use, level = (room[field] for field in ("id", "use", "level"))
        if use in {"stairwell", "corridor", "circulation"}:
            continue
        fixtures = rooms[rid]
        corridor = paths[level + "-corridor-run"]
        if use in WASHROOM:
            actual = {obj.get("fixture_kind") for obj in fixtures}
            require({"privacy_partitions", "cubicle_doors", "wash_basin_bank", WASHROOM[use]} <= actual,
                    f"缺少公共卫浴实体部件 {rid}")
            ids = [k for k in paths if k.startswith(rid+"-stall-")]
            require(len(ids) >= 3, f"缺少隔间路线 {rid}")
            require(all(route_distance(paths[k][0], corridor) <= ROUTE_TOLERANCE_M for k in ids),
                    f"隔间路线与走廊断开 {rid}")
            audited_stalls += len(ids)
            types_per_level[level].add(use)
            continue
        route = paths[rid + "-entry-from-hall"]
        require(route_distance(route[0], corridor) <= ROUTE_TOLERANCE_M, f"空间缺少连向走廊的路线 {rid}")
        reviewed_room_paths += 1
        if use != "dormitory":
            continue
        require(room["beds"] == 6, f"寝室容量与校方公示不符 {rid}")
        suites[level] += 1
        for kind in FURNITURE:
            chosen = [obj for obj in fixtures if obj.get("fixture_kind") == kind]
            require(sorted(obj.get("bed_slot", 0) for obj in chosen) == list(range(1, 7)),
                    f"寝室实际 {kind} 数量或席位有误 {rid}")
            locations = []
            for obj in chosen:
                errors, vertices = floor_contacts(obj, floor_tree)
                foot_errors.extend(errors)
                locations.append(sum(vertices, Vector((0,0,0))) / len(vertices))
                if kind == "bed":
                    xy = [Vector(v.xy) for v in vertices]
                    width = max(v.dot(axis) for v in xy) - min(v.dot(axis) for v in xy)
                    length = max(v.dot(normal) for v in xy) - min(v.dot(normal) for v in xy)
                    height = max(v.z for v in vertices) - min(v.z for v in vertices)
                    bed_dims.append([round(v, 6) for v in (length, width, height)])
                    if model["part_id"].endswith("000015"):
                        require(max(abs(a-b) for a,b in zip((length,width,height),(2.05,1.,2.25))) <= .015,
                                f"138 床的保存尺寸与采购规格不一致 {rid}")
            require(all((a-b).length > .25 for i, a in enumerate(locations) for b in locations[i+1:]),
                    f"寝室陈设重复落位 {rid} {kind}")
            audited_fixtures += len(chosen)
    require(set(suites) == floors, "某层缺住宿空间")
    require(set(types_per_level) == floors and all(value == WASHROOM.keys() for value in types_per_level.values()),
            "某层缺独立登记的公共厕所或淋浴室")
    require(route_distance(paths["public-road-to-entry"][-1], paths["L1-corridor-run"]) <= ROUTE_TOLERANCE_M,
            "楼外入口与首层走廊断开")
    return {"passed": True, "part_id": model["part_id"], "floors": len(floors), "rooms_per_level": dict(suites),
            "bed_count": len(bed_dims), "fixture_slots_checked": audited_fixtures,
            "bed_nominal_dimensions_lwh_m": [[min(m[i] for m in bed_dims), max(m[i] for m in bed_dims)] for i in range(3)],
            "grounded_fixture_points": len(foot_errors), "maximum_fixture_support_error_m": max(foot_errors),
            "rooms_connected_to_corridor": reviewed_room_paths, "shared_washrooms": 2*len(floors),
            "public_fixture_paths": audited_stalls}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    report = json.dumps(audit(args.building.resolve()), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    print(report)
