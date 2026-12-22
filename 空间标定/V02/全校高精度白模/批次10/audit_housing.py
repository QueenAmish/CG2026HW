"""Independently reopen the dorms and verify documented occupancy, fittings and lift presentation."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bpy
from mathutils import Vector


OCCUPANCY = {"000020": 6, "000021": 6, "000026": 4, "000027": 4}
SOURCE_FLOORS = {"000021": 6, "000027": 8}
SEAT_FITTINGS = ("bed", "desk", "wardrobe", "chair")
COMMUNAL = {"public_toilet", "public_shower"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def approach_distance(point, path):
    distances = []
    for start, end in zip(path, path[1:]):
        axis = end - start
        along = (point - start).dot(axis) / axis.length_squared if axis.length_squared else 0
        distances.append((point - start - min(1, max(0, along)) * axis).length)
    return min(distances)


def sample_feet(obj, support):
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    low = min(point.z for point in points)
    bottom = [p for p in points if p.z - low <= .001]
    samples = {tuple(extreme(bottom, key=lambda p: p[axis])) for axis in (0, 1) for extreme in (min, max)}
    errors = []
    for coords in samples:
        xyz = Vector(coords)
        hit = support.ray_cast(xyz + Vector((0,0,.06)), Vector((0,0,-1)), .13)[0]
        require(hit is not None and abs(xyz.z - hit.z) <= .005, f"家具脚底未与楼板接合 {obj.get('component_id')}")
        errors.append(abs(xyz.z - hit.z))
    return sum(points, Vector((0,0,0))) / len(points), errors


def independent_rooms(main, rooms, objects, paths):
    ids = []
    home = paths[main["id"]+"-entry-from-hall"]
    for key, least in (("private_bathroom_id", 3), ("balcony_id", 1)):
        part = main[key]
        child = rooms[part]
        actual = objects[part]
        fixtures = {o["component_id"] for o in actual}
        require(child["level"] == main["level"] and len(fixtures.intersection(child["fixture_ids"])) >= least,
                f"附属房间与真实配置不符 {main['id']} {part}")
        branch = paths[part+"-entry-from-suite"]
        require(approach_distance(branch[0], home) <= .025, f"附属房间无法接入寝室路线 {part}")
        ids.append(part)
    return ids


def check_lift_display(document, suffix, meshes, paths, levels):
    if suffix == "000021":
        meta = document["elevator_attachment"]
        require(meta["documented_gfa_m2"] == 92.94 and meta["documented_addition_and_primary_floor_count"] == 6,
                "132 原主体和加建应按核实资料登记")
        require({"D132-LIFT","D132-PLAN"} <= set(meta["source_record_ids"]), "132 加建缺官方出处")
        for field, expected_depth in (("gallery_local_uv_bounds_m",2.84), ("shaft_local_uv_bounds_m",2.86)):
            x0,y0,x1,y1 = meta[field]
            require(abs(x1-x0-3.62) < .02 and abs(y1-y0-expected_depth) < .02, "132 加建平面与核实图量读不符")
        require({row["level"] for row in meta["landings"]} == levels, "132 缺一层或多个候梯层")
        for row in meta["landings"]:
            geometry = {row[field] for field in ("gallery_slab","shaft_segment","landing_door","call_station")}
            require(geometry <= meshes.keys() and row["hall_access_route_id"] in paths, "132 翼部井道、连廊或厅门缺少网格")
        cabins = [obj for obj in meshes.values() if obj.get("fixture_kind") == "single_static_elevator_car"]
        require(meta["static_open_cabin_on_level"] == "L1" and len(cabins) == 1, "132 只允许一台试显静态轿厢")
        return {"landing_levels": len(levels), "demo_cabins": 1, "documented_attachment_area_m2": 92.94}
    if suffix not in {"000026","000027"}:
        return None
    meta = document["elevator_display"]
    require(meta["documentation_levels_start_at"] == 3 and meta["documented_stop_levels"] is None and
            meta["demonstration_open_at"] == "L3", "电梯设施的公示范围与试显停层需要分别登记")
    for level in levels:
        require(all(f"{level}-lift-door-{detail}" in meshes for detail in ("frame","leaves")),
                f"保存版缺电梯厅门 {level}")
        require(f"{level}-lift-shaft" in meshes, f"保存版缺电梯井道段 {level}")
        require(f"{level}-lift-corridor-to-landing" in paths, f"缺电梯厅通路 {level}")
    platforms = [key for key in meshes if key.endswith("-lift-car-platform")]
    require(platforms == ["L3-lift-car-platform"] and "L3-lift-open-car" in paths,
            "电梯仅须建一个独立轿厢及其展示层入内路线")
    return {"landing_levels": len(levels), "demo_cabins": len(platforms), "actual_stop_levels": None}


def audit(folder):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "共享"))
    from check_model import make_tree, read

    specs = read(folder / "model.json")
    suffix = specs["part_id"][-6:]
    occupants = OCCUPANCY[suffix]
    levels = {row["id"] for row in specs["levels"]}
    if suffix in SOURCE_FLOORS:
        require(len(levels) == SOURCE_FLOORS[suffix], f"模型层数与已有资料不符 {specs['part_id']}")
    bpy.ops.wm.open_mainfile(filepath=str(folder / "model.blend"), load_ui=False)
    objects = [o for o in bpy.data.collections["Campus_Model"].all_objects if o.type == "MESH"]
    meshes = {o["component_id"]: o for o in objects}
    by_room = defaultdict(list)
    for obj in objects:
        if obj.get("room_id"):
            by_room[obj["room_id"]].append(obj)
    support = make_tree([o for o in objects if o.get("role") == "floor" and
                         o.get("walk_role") in {"support","both"}], bpy.context.evaluated_depsgraph_get())
    rooms = {r["id"]:r for r in specs["rooms"]}
    paths = {r["id"]:[Vector(p) for p in r["points"]] for r in specs["paths"]}
    count, wettype = Counter(), defaultdict(set)
    errors, attached = [], []
    seat_group_points, stall_paths = 0, 0
    for rid, row in rooms.items():
        use, level = row["use"], row["level"]
        actual = by_room[rid]
        if use == "dormitory":
            require(row["beds"] == occupants, f"房间容量不符校方口径 {rid}")
            count[level] += 1
            require(rid+"-entry-from-hall" in paths, f"缺少寝室通路 {rid}")
            for kind in SEAT_FITTINGS:
                fits = [o for o in actual if o.get("fixture_kind") == kind]
                require(sorted(o.get("bed_slot",0) for o in fits) == list(range(1,occupants+1)),
                        f"未保存足够的寝室物件 {rid} {kind}")
                positions = []
                for obj in fits:
                    mean, deltas = sample_feet(obj, support)
                    positions.append(mean)
                    errors.extend(deltas)
                require(all((a-b).length > .25 for i,a in enumerate(positions) for b in positions[i+1:]),
                        f"多件家具在同一位置 {rid} {kind}")
                seat_group_points += len(fits)
            if occupants == 4:
                attached.extend(independent_rooms(row, rooms, by_room, paths))
        if use in COMMUNAL:
            facilities = {"privacy_partitions", "cubicle_doors", "wash_basin_bank",
                          "toilet_bank" if use == "public_toilet" else "shower_bank"}
            require(facilities <= {o.get("fixture_kind") for o in actual}, f"公卫缺实物 {rid}")
            wettype[level].add(use)
            routes = [route for key,route in paths.items() if key.startswith(rid+"-stall-")]
            require(len(routes) >= 3, f"公卫隔间缺通路 {rid}")
            stall_paths += len(routes)
    expected_excluded = {"L1"} if suffix == "000026" else set()
    require(set(count) == levels - expected_excluded, "实际保存的住宿层配置与方案不符")
    if occupants == 4:
        require(len(attached) == len(set(attached)) == 2*sum(count.values()), "独卫或阳台被多个寝室复用")
    else:
        require(set(wettype) == levels and all(data == COMMUNAL for data in wettype.values()), "某层公卫配套缺失")
    lift = check_lift_display(specs, suffix, meshes, paths, levels)
    return {"passed": True, "part_id": specs["part_id"], "levels": len(levels), "suites_by_level": dict(count),
            "beds_per_suite": occupants, "actual_beds": occupants*sum(count.values()),
            "furniture_objects_checked": seat_group_points, "furniture_foot_rays": len(errors),
            "max_foot_error_m": max(errors), "attached_room_routes": len(attached), "communal_stall_routes": stall_paths,
            "elevator": lift}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    report = json.dumps(audit(args.building.resolve()), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    print(report)
