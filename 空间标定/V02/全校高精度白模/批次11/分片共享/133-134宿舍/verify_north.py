"""Open the delivered Blender file and verify the lift doors and derived footprint."""

import argparse
import hashlib
import json
from pathlib import Path
from struct import pack
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import convex_hull_2d

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "批八构件基准"))
from frame import BuildingFrame
from yard_layout import YardPlan
from verify_saved_details import tree, vertices


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def bounds(frame, item):
    points = [frame.uv(p.x, p.y) for p in vertices(item)]
    return [min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points)]


def hit(mesh, point, direction=(0, 0, -1), distance=.11):
    return mesh.ray_cast(Vector(point), Vector(direction), distance)[0]


def projection(item):
    points = [p.xy for p in vertices(item)]
    exterior = [list(points[i]) for i in convex_hull_2d(points)]
    return [*exterior, exterior[0]]


def mesh_fingerprint(objects):
    fingerprint = hashlib.sha256()
    for key, mesh in sorted(objects.items()):
        fingerprint.update(key.encode("utf-8"))
        fingerprint.update(pack("<II", len(mesh.data.vertices), len(mesh.data.polygons)))
        for p in vertices(mesh):
            fingerprint.update(pack("<3f", *p))
        for poly in mesh.data.polygons:
            fingerprint.update(pack("<I", len(poly.vertices)))
            fingerprint.update(pack("<" + "I" * len(poly.vertices), *poly.vertices))
    return fingerprint.hexdigest()


def verify_suite_meshes(model, objects, route):
    rooms = {r["id"]: r for r in model["rooms"]}
    beds, tested, error = 0, 0, 0.
    kinds = {"bed", "desk", "wardrobe", "chair"}
    floors = {r["id"]: tree([objects[r["id"] + "-continuous-slab"]]) for r in model["levels"]}
    for room in [r for r in rooms.values() if r["use"] == "dormitory"]:
        identity = room["id"]
        fixtures = [objects[key] for key in room["fixture_ids"] if objects[key].get("fixture_kind") in kinds]
        labels = {(item["fixture_kind"], item["bed_slot"]) for item in fixtures}
        require(len(fixtures) == 24 and labels == {(kind, i) for kind in kinds for i in range(1, 7)},
                f"{identity} 实体床桌柜椅少于六套")
        bath = rooms[room["private_bathroom_id"]]
        balcony = rooms[room["balcony_id"]]
        required = {"wash-basin-and-mirror", "toilet-and-cistern", "shower-and-drain"}
        require(required <= {objects[key]["fixture_kind"] for key in bath["fixture_ids"]}, f"{identity} 独卫缺设施")
        require(balcony["fixture_ids"], f"{identity} 阳台缺真实设备")
        for name in (bath["id"] + "-entry-from-suite", balcony["id"] + "-entry-from-suite", identity + "-entry-from-hall"):
            require(name in route, f"{identity} 缺房间衔接路线 {name}")
        for obj in fixtures:
            points = vertices(obj)
            low = min(p.z for p in points)
            for p in points:
                if p.z > low + .00002:
                    continue
                found = hit(floors[room["level"]], (p.x, p.y, p.z + .05))
                require(found is not None and abs(p.z - found.z) <= .005, f"{identity} 陈设脚点无同层支承")
                tested += 1
                error = max(error, abs(p.z - found.z))
        beds += 6
    services = {}
    for id_, year in (("001", 2019), ("003", 2019), ("004", 2019), ("005", 2024),
                      ("006", 2024), ("print", 2023)):
        key = "L1-service-" + id_
        room = rooms[key]
        require(room["source_year"] == year and room["fixture_ids"] and key + "-access" in route,
                f"{key} 缺通道、实体或来源年代")
        services[id_] = {"source_year": year, "documented_area_m2": room["documented_area_m2"],
                         "fixture_kind": objects[room["fixture_ids"][0]]["fixture_kind"]}
    return {"dormitory_rooms": beds // 6, "fitted_bed_slots": beds,
            "verified_furniture_feet": tested, "maximum_furniture_z_difference_m": error,
            "private_bathrooms_and_balconies": beds // 6, "campus_services": services}


def verify_bicycle(frame, rooms, objects, first):
    room = next(r for r in rooms if r["id"] == "L1-service-004")
    left, near, right, _ = room["local_bounds_m"]
    required = {"repair_bicycle", "bicycle_repair_stand", "workbench_and_repair_tools", "bicycle_floor_pump"}
    parts = {objects[k]["fixture_kind"]: objects[k] for k in room["fixture_ids"]}
    require(required <= parts.keys(), "004 缺单车、维修支座、桌面工具或打气筒的独立实物")
    bike = tree([parts["repair_bicycle"]])
    floor = tree([objects["L1-continuous-slab"]])
    stand = tree([parts["bicycle_repair_stand"]])
    contacts = []
    for u, v, use in [(left + .70, near + 1.191, "rear_wheel"), (left + .70, near + 2.405, "front_wheel"),
                      (right - .51, near + 3.91, "pump_support")]:
        x, y = frame.xy(u, v)
        if use == "pump_support":
            body = tree([parts["bicycle_floor_pump"]])
        else:
            body = bike
        base = hit(body, (x, y, first - .043), direction=(0, 0, 1), distance=.106)
        deck = hit(floor, (x, y, first + .064))
        require(base is not None and deck is not None and abs(base.z - deck.z) < .009,
                f"单车服务网格实际支承 {use}")
        contacts.append({"item": use, "support_difference_m": abs(base.z - deck.z)})
    for du in (-.113, .112):
        x, y = frame.xy(left + .70 + du, near + 1.191)
        anchored = hit(stand, (x, y, first - .033), direction=(0, 0, 1), distance=.10)
        require(anchored is not None and abs(anchored.z - first) < .005, "维修支架脚离开首层楼板")
        contacts.append({"item": "rear_wheel_stand_foot", "support_difference_m": abs(anchored.z - first)})
    return contacts


def verify(folder):
    model_path = folder / "model.blend"
    require(model_path.is_file(), "验收缺少实际保存的宿舍 Blender 网格")
    model = read(folder / "model.json")
    source = read(folder / "campus_input.json")
    is_133 = source["part_id"].endswith("000019")
    frame = (YardPlan if is_133 else BuildingFrame)(source["frozen_plan"])
    lift = model["elevator_attachment"]
    level_count, area = (6, 96.3) if is_133 else (8, 143.)
    require(len(lift["landings"]) == len(model["levels"]) == level_count and
            lift["documented_gfa_m2"] == area, "附体层数及核实建筑面积")
    bpy.ops.wm.open_mainfile(filepath=str(model_path), load_ui=False)
    bpy.context.view_layer.update()
    objects = {o["component_id"]: o for o in bpy.data.collections["Campus_Model"].all_objects if o.type == "MESH"}
    route = {p["id"]: p for p in model["paths"]}
    left, front, right, rear = lift["shaft_local_uv_bounds_m"]
    if is_133:
        require(abs(left - 8.59) < .001 and abs(right - 12.19) < .001 and
                abs(rear - 15.2332) < .001 and abs(front - 12.3782) < .001,
                "133 井道应由原图西翼内缘而非原冻结内缘定位")
    else:
        require(abs(frame.length - right - 9.17) < .001 and abs(right - left - 3.605) < .001 and
                abs(front - frame.depth) < .001 and abs(rear - front - 3.715) < .001,
                "134 北外挂井道与核实图的东端尺寸不一致")
    middle = (left + right) / 2
    shaft_probes = []
    for level, landing in zip(model["levels"], lift["landings"]):
        z = level["floor_z_m"]
        placed = bounds(frame, objects[landing["shaft_segment"]])
        error = max(abs(a - b) for a, b in zip(placed, [left, front, right, rear]))
        require(error < .005, f"井道保存坐标 {level['id']}: {placed}")
        opened = level["id"] == lift["static_open_cabin_on_level"]
        door = tree([objects[landing["landing_door"]]])
        # The cross axis faces north. Probe the panels from the hallway.
        probes = [hit(door, frame.xyz((middle + u, front - .10, z + h)), (*frame.cross, 0), .47)
                  for u in (-.31, 0, .31) for h in (.70, 1.49)]
        blocked = sum(p is not None for p in probes)
        require(blocked == (0 if opened else 6), f"厅门姿态 {level['id']}: {blocked} 条受阻")
        components = [landing["gallery_slab"], landing["threshold"]]
        if opened:
            components.append(landing["parked_car_floor"])
        support = tree([objects[key] for key in components])
        end = route[landing["hall_access_route_id"]]["points"][-1]
        require(Vector(end) == Vector(landing["landing_xyz_m"]), "候梯路线应抵达登记候梯点")
        stations = [end]
        if opened:
            stations.extend(route[landing["parked_car_route_id"]]["points"])
        for x, y, z_station in stations:
            found = hit(support, (x, y, z_station + .05))
            require(found is not None and abs(found.z - z_station) < .005, "连廊与轿厢缺同层支承")
        require(all(landing[name] in objects for name in ("call_station", "walkway_guard")), "缺按钮或连廊栏杆")
        shaft_probes.append({"level": level["id"], "uv_bounds_m": placed,
                             "max_uv_error_m": error, "blocked_door_rays": blocked,
                             "support_probes": len(stations)})
    require(sum(o.get("fixture_kind") == "single_static_elevator_car" for o in objects.values()) == 1,
            "交付恰好一个可进入的实际首层静置轿厢")

    wet = [r for r in model["rooms"] if r["use"] in {"public_toilet", "public_shower"}]
    repair = []
    wing_checks, suites, bicycle = [], {}, []
    if is_133:
        require(len(wet) == 12, "133 每层独立公厕及淋浴")
        first = model["levels"][0]["floor_z_m"]
        wall = tree([objects["L1-exterior-wall"]])
        for v in (11.0, 12.7, 14.75):
            impact = hit(wall, frame.xyz((7.0, v, first + .44)), (*(-x for x in frame.long), 0), .70)
            require(impact is not None and abs(frame.uv(impact.x, impact.y)[0] - 6.66) < .011,
                    "修订西翼内墙缺面或错位")
            repair.append(list(impact))
        require("lift-roof-edge-and-downpipe" in objects, "井廊雨缘和接墙雨水管缺失")
    else:
        first = model["levels"][0]["floor_z_m"]
        wings = lift["first_floor_only_link_wings"]
        require(len(wings) == 2 and all(w["floor_count"] == 1 for w in wings), "134 缺两个首层连接翼")
        for wing, source_width in zip(wings, (1.38, 1.83)):
            deck = objects[wing["floor_mesh"]]
            local = bounds(frame, deck)
            require(abs((local[2] - local[0]) - source_width) < .005 and
                    abs(local[3] - local[1] - 3.615) < .005, "134 首层连接翼的保存网格宽深不符")
            end = route[wing["approach_route_id"]]["points"][-1]
            p = hit(tree([deck]), (end[0], end[1], first + .05))
            require(p is not None and abs(p.z - first) < .005, "134 首层连接翼路径缺独立板支承")
            wing_checks.append({"side": wing["side"], "world_xy_projection": projection(deck), "bounds_m": local})
        suites = verify_suite_meshes(model, objects, route)
        bicycle = verify_bicycle(frame, model["rooms"], objects, first)

    ground = tree([objects["display-ground"]])
    footing = tree([objects["site-support-plinth"]])
    first = model["levels"][0]["floor_z_m"]
    foundation_mates = []
    for u, v in [(left + .088, (front + rear) / 2), (right - .088, (front + rear) / 2),
                 ((left + right) / 2, rear - .088)]:
        x, y, _ = frame.xyz((u, v, first))
        terrain = hit(ground, (x, y, first + 1.), distance=8.)
        require(terrain is not None, "井道脚点缺本栋显示地面")
        below = hit(footing, (x, y, terrain.z - .80), direction=(0, 0, 1), distance=1.55)
        require(below is not None and -.09 <= below.z - terrain.z <= .015, "井道基础与地面脚点未落座")
        foundation_mates.append({"ground_xyz_m": list(terrain), "footing_minus_ground_m": below.z - terrain.z})
    roof = objects["lift-capping-overrun"]
    highest = max(v.z for v in vertices(roof))
    require(abs(highest - model["design_display_elevations_m"]["highest_roof"]) < .005,
            "井道压顶最高点与保存网格不相符")
    added = lift["landings"][0]
    saved_projection = {kind: projection(objects[added[key]]) for kind, key in
                        (("shaft", "shaft_segment"), ("gallery", "gallery_slab"))}
    return {"passed": True, "part_id": model["part_id"], "blend_sha256": digest(model_path),
            "saved_world_mesh_sha256": mesh_fingerprint(objects),
            "documented_lift_gfa_m2": area, "lift_landing_probes": shaft_probes,
            "west_inner_wall_rays_xyz_m": repair, "public_wet_rooms": len(wet),
            "site_foundation_mates": foundation_mates, "saved_lift_xy_projection_m": saved_projection,
            "lift_top_actual_z_m": highest, "first_floor_only_link_wings": wing_checks,
            "private_suite_and_service_audit": suites, "bicycle_and_workshop_support": bicycle}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    report = json.dumps(verify(args.folder.resolve()), ensure_ascii=False, indent=2) + "\n"
    print(report, end="")
    if args.output:
        args.output.write_text(report, encoding="utf-8")
