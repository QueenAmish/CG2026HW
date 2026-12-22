"""Reopen a saved dorm and verify furnished suites and actual circulation coverage."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bpy
from mathutils import Vector


EXPECTED_BEDS = {"000065": 4, "000066": 5}
SLOT_KINDS = ("bed", "desk", "wardrobe", "chair")
FIXTURES = {
    "bathroom": {"wash_basin", "toilet", "shower_and_drain"},
    "balcony": {"balcony_rail", "balcony_services"},
    "dormitory": {"fan", "air_conditioner", "utility_outlets"},
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def nearest_line(point, route):
    dist = float("inf")
    for a, b in zip(route, route[1:]):
        delta = b - a
        factor = (point - a).dot(delta) / delta.length_squared if delta.length_squared else 0
        dist = min(dist, (point - a - max(0, min(1, factor)) * delta).length)
    return dist


def audit(folder):
    report = json.loads((folder / "model.json").read_text(encoding="utf-8"))
    part_id = report["part_id"]
    expected = EXPECTED_BEDS[part_id[-6:]]
    bpy.ops.wm.open_mainfile(filepath=str(folder / "model.blend"), load_ui=False)
    parts = bpy.data.collections["Campus_Model"].all_objects
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "共享"))
    from check_model import make_tree

    supports = make_tree([obj for obj in parts if obj.get("role") == "floor" and
                          obj.get("walk_role") in {"support", "both"}],
                         bpy.context.evaluated_depsgraph_get())
    rooms = {row["id"]: row for row in report["rooms"]}
    floors = {row["id"]: row["floor_z_m"] for row in report["levels"]}
    paths = {row["id"]: [Vector(p) for p in row["points"]] for row in report["paths"]}
    require(len(paths) == len(report["paths"]), "路线 ID 重复")
    require(len(floors) == 8, "校方公示有八个住宿层位")
    by_room = defaultdict(list)
    for obj in parts:
        if obj.type == "MESH" and obj.get("room_id"):
            by_room[obj["room_id"]].append(obj)
    suite_counts = Counter()
    checked_slots, checked_supports = 0, 0
    max_furniture_min_z_delta = 0.0
    for rid, room in rooms.items():
        use = room["use"]
        ids = {obj.get("fixture_kind") for obj in by_room[rid]}
        if use in FIXTURES:
            require(FIXTURES[use] <= ids, f"保存几何中缺少 {rid} 的设施 {FIXTURES[use]-ids}")
        if use != "dormitory":
            continue
        level = room["level"]
        suite_counts[level] += 1
        bath, balcony = (room[k] for k in ("bath_id", "balcony_id"))
        for child, kind in ((bath, "bathroom"), (balcony, "balcony")):
            require(rooms[child]["parent_room_id"] == rid and rooms[child]["use"] == kind and
                    rooms[child]["level"] == level, f"{rid} 缺附属空间 {kind}")
        points = paths[rid + "-from-corridor"]
        corridor = paths[level + "-whole-corridor"]
        require(nearest_line(points[0], corridor) < .015, f"对应寝室无法接入楼层走廊 {rid}")
        bath_branch = paths[bath + "-from-suite"]
        require(nearest_line(bath_branch[0], points) < .015, f"独卫路线与寝室不连通 {bath}")
        require(room["beds"] == expected, f"{rid} 记录床位与校方口径不一致")
        for kind in SLOT_KINDS:
            saved = [obj for obj in by_room[rid] if obj.get("fixture_kind") == kind]
            slots = sorted(obj.get("bed_slot", 0) for obj in saved)
            require(slots == list(range(1, expected + 1)), f"{rid} 实际 {kind} 席位 {slots}")
            checked_slots += len(saved)
            positions = []
            for obj in saved:
                bounds = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
                minima = [min(p[d] for p in bounds) for d in range(3)]
                vertices = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
                contact = [point for point in vertices if abs(point.z - minima[2]) <= .001]
                points = {tuple(extreme(contact, key=lambda p: p[axis]))
                          for axis in (0, 1) for extreme in (min, max)}
                for point in points:
                    probe = Vector(point)
                    hit = supports.ray_cast(probe + Vector((0, 0, .06)), Vector((0, 0, -1)), .13)[0]
                    require(hit is not None, f"{rid} 的 {kind} 基座下方没有楼板")
                    delta = abs(hit.z - probe.z)
                    require(delta <= .005, f"{rid} 的 {kind} 基座悬空或穿入楼面 {delta:.4f}")
                    max_furniture_min_z_delta = max(delta, max_furniture_min_z_delta)
                    checked_supports += 1
                positions.append(Vector([(minima[d] + max(p[d] for p in bounds)) / 2 for d in range(2)]))
            require(all((a - b).length > .3 for i, a in enumerate(positions) for b in positions[i+1:]),
                    f"{rid} 的 {kind} 重复占位")
    require(set(suite_counts) == set(floors), "住宿层缺寝室")
    entrance = paths["approach-to-entrance-and-corridor"]
    require(nearest_line(entrance[-1], paths["L1-whole-corridor"]) < .015, "室外入口与首层走廊断开")
    return {"passed": True, "part_id": part_id, "floors": len(floors), "suite_counts_by_floor": dict(suite_counts),
            "beds_per_suite": expected, "beds": expected * sum(suite_counts.values()),
            "bed_desk_wardrobe_chair_checks": checked_slots,
            "physical_fixture_support_points": checked_supports,
            "maximum_furniture_bottom_to_floor_m": max_furniture_min_z_delta,
            "attachment_and_route_checks": sum(suite_counts.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    obj = audit(args.building.resolve())
    text = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    print(text)
