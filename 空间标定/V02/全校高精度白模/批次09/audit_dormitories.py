"""Check fixtures, shared or en-suite washrooms, and published capacity in the saved campus dorms."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bpy
from mathutils import Vector


FURNITURE = ("bed", "desk", "wardrobe", "chair")
COMMUNAL = {"public_toilet", "public_shower"}
PRIVATE_EQUIPMENT = {"wash-basin-and-mirror", "toilet-and-cistern", "shower-and-drain", "bathroom-exhaust"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def route_distance(point, route):
    results = []
    for start, end in zip(route, route[1:]):
        length = end - start
        fraction = (point - start).dot(length) / length.length_squared if length.length_squared else 0
        results.append((point - start - max(0, min(1, fraction)) * length).length)
    return min(results)


def feet(obj, floor_tree):
    world = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    low = min(v.z for v in world)
    samples = [vertex for vertex in world if vertex.z - low <= .001]
    contacts = {tuple(extreme(samples, key=lambda point: point[axis]))
                for axis in (0, 1) for extreme in (min, max)}
    errors = []
    for coords in contacts:
        point = Vector(coords)
        hit = floor_tree.ray_cast(point + Vector((0, 0, .06)), Vector((0, 0, -1)), .13)[0]
        require(hit is not None and abs(point.z - hit.z) <= .005,
                f"家具脚与楼面不接合 {obj.get('component_id')}")
        errors.append(abs(point.z - hit.z))
    return world, errors


def check_dorm(folder):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "共享"))
    from check_model import make_tree, read

    document = read(folder / "model.json")
    inputs = read(folder / "campus_input.json")
    part_id = document["part_id"]
    suffix = part_id.rsplit("-", 1)[-1]
    rooms = {room["id"]: room for room in document["rooms"]}
    paths = {path["id"]: [Vector(point) for point in path["points"]] for path in document["paths"]}
    floors = {level["id"] for level in document["levels"]}
    bpy.ops.wm.open_mainfile(filepath=str(folder / "model.blend"), load_ui=False)
    objects = [o for o in bpy.data.collections["Campus_Model"].all_objects if o.type == "MESH"]
    by_room = defaultdict(list)
    for obj in objects:
        if obj.get("room_id"):
            by_room[obj["room_id"]].append(obj)
    floor = make_tree([o for o in objects if o.get("role") == "floor" and o.get("walk_role") in {"support", "both"}],
                      bpy.context.evaluated_depsgraph_get())
    ring = [Vector(point) for point in inputs["frozen_plan"]["coordinates"][0]]
    axis = max((b - a for a, b in zip(ring, ring[1:])), key=lambda v: v.length).normalized()
    normal = Vector((-axis.y, axis.x))

    suite_counts, use_counts = Counter(), Counter(room["use"] for room in rooms.values())
    errors, bed_sizes, fitting_count, public_routes = [], [], 0, 0
    private_ids = set()
    communal_by_floor = defaultdict(set)
    for rid, room in rooms.items():
        level, use = room["level"], room["use"]
        saved = by_room[rid]
        if use == "dormitory":
            suite_counts[level] += 1
            require(room.get("beds") == 6, f"公示六人寝室配置错误 {rid}")
            access = paths[rid+"-entry-from-hall"]
            corridor = paths[level+"-corridor-run"]
            require(route_distance(access[0], corridor) < .024, f"寝室未接走廊 {rid}")
            for kind in FURNITURE:
                matches = [o for o in saved if o.get("fixture_kind") == kind]
                require(sorted(o.get("bed_slot", 0) for o in matches) == list(range(1, 7)),
                        f"实际构件没有六套 {rid} {kind}")
                positions = []
                fitting_count += len(matches)
                for obj in matches:
                    world, deltas = feet(obj, floor)
                    errors.extend(deltas)
                    positions.append(sum(world, Vector((0,0,0))) / len(world))
                    if kind == "bed":
                        a = [v.xy.dot(axis) for v in world]
                        b = [v.xy.dot(normal) for v in world]
                        z = [v.z for v in world]
                        dims = (max(b)-min(b), max(a)-min(a), max(z)-min(z))
                        bed_sizes.append(dims)
                        if suffix == "000016":
                            require(max(abs(x-y) for x,y in zip(dims,(2.05,1.,2.25),strict=True)) <= .015,
                                    f"136 采购床尺寸超出复核容差 {rid} {dims}")
                require(all((a-b).length > .25 for i,a in enumerate(positions) for b in positions[i+1:]),
                        f"家具套件在平面重复落位 {rid} {kind}")
            if suffix == "000022":
                bath = room["private_bathroom_id"]
                private_ids.add(bath)
                partner = rooms[bath]
                require(partner["use"] == "private_bath" and partner["level"] == level and partner["en_suite_for"] == rid,
                        f"独卫与寝室对应错误 {rid}")
                branch = paths[bath+"-entry-from-suite"]
                require(route_distance(branch[0], access) < .024, f"寝室独卫通路断开 {rid}")
                equipment = {f"{bath}-{key}" for key in PRIVATE_EQUIPMENT}
                actual = {o["component_id"] for o in by_room[bath] if o.get("role") == "equipment"}
                require(equipment <= actual and equipment <= set(partner["fixture_ids"]),
                        f"独卫缺少台盆、坐便、淋浴排水或通风设备 {bath}")
        if use in COMMUNAL:
            communal_by_floor[level].add(use)
            facilities = {"privacy_partitions", "cubicle_doors", "wash_basin_bank",
                          "toilet_bank" if use == "public_toilet" else "shower_bank"}
            require(facilities <= {o.get("fixture_kind") for o in saved}, f"公共卫浴设施未落到几何 {rid}")
            corridor = paths[level+"-corridor-run"]
            stalls = [route for code, route in paths.items() if code.startswith(rid+"-stall-")]
            require(len(stalls) >= 3 and all(route_distance(route[0], corridor) < .024 for route in stalls),
                    f"公共卫浴未连接到走廊 {rid}")
            public_routes += len(stalls)
        if use == "electrical":
            require({"closed-equipment-cabinets", "maintenance-bench"} <= {o.get("fixture_kind") for o in saved},
                    f"电房缺用途构件 {rid}")
            require(rid+"-maintenance-entry" in paths, f"电房缺检修路线 {rid}")
    require(set(suite_counts) == floors, "某个建模层未配置寝室")
    beds = len(bed_sizes)
    if suffix == "000022":
        require(len(private_ids) == sum(suite_counts.values()) == use_counts["private_bath"],
                "123 缺少逐一对应的独卫")
    else:
        require(set(communal_by_floor) == floors and all(group == COMMUNAL for group in communal_by_floor.values()),
                "公卫层位或设施类型不全")
    if suffix == "000023":
        require((len(floors), sum(suite_counts.values()), beds,
                 use_counts["public_toilet"]+use_counts["public_shower"], use_counts["electrical"]) == (5,49,294,10,1),
                "121 公告的楼层、寝室、床位、公卫或电房数量不符")
    return {"passed": True, "part_id": part_id, "levels": len(floors), "dormitories_by_floor": dict(suite_counts),
            "actual_beds": beds, "fixtures_checked": fitting_count, "tested_fixture_feet": len(errors),
            "max_fixture_support_difference_m": max(errors), "bathrooms_private": len(private_ids),
            "bathrooms_communal": sum(use_counts[key] for key in COMMUNAL), "stall_route_checks": public_routes,
            "electrical_rooms": use_counts["electrical"],
            "bed_lwh_bounds_m": [[min(v[i] for v in bed_sizes), max(v[i] for v in bed_sizes)] for i in range(3)]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    report = json.dumps(check_dorm(args.building.resolve()), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    print(report)
