"""Read a saved single-room dorm and verify the room fixtures and access geometry."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


QA_NAME = "单人间与通行专项自检.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def floor_tree(objects):
    vertices, faces = [], []
    for obj in objects:
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(offset+j for j in polygon.vertices) for polygon in obj.data.polygons)
    return BVHTree.FromPolygons(vertices, faces)


def supported_footprint(obj, floor, expected_z):
    world = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    bottom = min(point.z for point in world)
    points = [point for point in world if point.z < bottom+.004]
    require(len(points) >= 8, f"陈设底座不足 {obj.name}")
    for point in points:
        hit = floor.ray_cast(point+Vector((0.,0.,.08)), Vector((0.,0.,-1.)), .17)[0]
        require(hit is not None and abs(hit.z-expected_z) <= .004 and abs(point.z-hit.z) <= .004,
                f"陈设底座没有实际接触楼板 {obj.name}")
    return len(points)


def verify(folder):
    require((folder / "model.blend").is_file(), "专项检查需要本栋保存的 model.blend")
    model = json.loads((folder / "model.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(folder / "model.blend"), load_ui=False)
    objects = bpy.data.collections[model["collection"]].all_objects
    physical = {o["component_id"]: o for o in objects if o.type == "MESH"}
    rooms = model["rooms"]
    routes = {path["id"]: path for path in model["paths"]}
    counts = Counter()
    levels = model["levels"]
    floor = floor_tree(o for o in physical.values() if o.get("role") == "floor" and o.get("walk_role") == "both")
    storey_z = {level["id"]:level["floor_z_m"] for level in levels}
    contacts = Counter()
    use_index = {room["id"]:room for room in rooms}
    suite_type = model["dorm_capacity_basis"]["public_gross_area_per_student_m2"]

    for room in rooms:
        key = room["id"]
        if room["use"] == "dormitory":
            fixtures = [physical[component] for component in room["fixture_ids"]]
            kinds = Counter(obj.get("fixture_kind") for obj in fixtures)
            require(all(kinds[expected] == 1 for expected in ("bed", "desk", "wardrobe", "chair", "room_ac_unit", "ceiling_fan_and_lights", "network_outlet")), f"单人间陈设数量异常 {key} {kinds}")
            require(all(o.get("room_id") == key and len(o.data.polygons) >= 6 for o in fixtures), f"陈设无独立实物网格 {key}")
            bed = next(o for o in fixtures if o.get("fixture_kind") == "bed")
            require(.85 < min(bed.dimensions.x, bed.dimensions.y) < 1.35 and 1.85 < max(bed.dimensions.x, bed.dimensions.y) < 2.4, f"单床尺度异常 {key}")
            contacts["single_bed"] += supported_footprint(bed,floor,storey_z[room["level"]])
            require(key+"-enter" in routes, f"没有从走廊入单人间的通行路线 {key}")
            if suite_type == 19:
                for field,kind in (("bathroom_id","private_bath"),("balcony_id","balcony")):
                    annex = use_index[room[field]]
                    require(annex["level"] == room["level"] and annex["use"] == kind and annex["serves_room_id"] == key,
                            f"套间设施缺少相符的独立房间 {key}")
                    require(annex["id"]+"-enter" in routes, f"套间设施缺少对应的净空和支承路线 {key}")
            counts[room["level"]] += 1
        elif room["use"] == "public_bath":
            kinds = {physical[component].get("fixture_kind") for component in room["fixture_ids"]}
            require({"toilet_bank", "shower_bank", "wash_basin_bank", "shared_hot_water", "privacy_partitions"} <= kinds, f"缺公卫实体设施 {key}")
            for component in ("toilet-1", "toilet-2", "shower-1", "shower-2"):
                require(key+"-"+component in routes, f"缺厕浴隔间通行 {key}-{component}")
            contacts["public_basin_pedestal"] += supported_footprint(physical[key+"-wash_basin_bank"],floor,storey_z[room["level"]])
        elif room["use"] == "private_bath":
            items = {physical[component].get("fixture_kind"):physical[component] for component in room["fixture_ids"]}
            require({"wash-basin-and-mirror","toilet-and-cistern","shower-and-drain","bathroom-exhaust"} <= set(items), f"独用卫生间缺实物 {key}")
            contacts["private_basin_pedestal"] += supported_footprint(items["wash-basin-and-mirror"],floor,storey_z[room["level"]])
            contacts["private_toilet_base"] += supported_footprint(items["toilet-and-cistern"],floor,storey_z[room["level"]])
        elif room["use"] == "balcony":
            require({"balcony_guard","balcony_laundry_and_ac"} <= {physical[c].get("fixture_kind") for c in room["fixture_ids"]},
                    f"阳台缺防护或日用设施 {key}")

    require(set(counts) == {level["id"] for level in levels}, "每个住宿层均须有单人间")
    for level in levels[1:]:
        require(any(path["level"] == level["id"] and "-to-" in path["id"] and "stair" in path["id"] for path in routes.values()), f"楼梯没有接通 {level['id']}")
    if suite_type == 16.8:
        require(len(levels) == 5, "118 展示层数应为 5 层")
        require(sum(room["use"] == "public_bath" for room in rooms) == len(levels), "118 每个住宿层须有公共卫浴")
        require(all(room["use"] not in {"private_bath", "balcony", "lift_lobby"} for room in rooms), "118 房型应采用单窗、楼梯及公共卫浴")
        roof = physical["hip-roof-shell"]
        xyz = [roof.matrix_world @ Vector(v.co) for v in roof.data.vertices]
        top = model["design_display_elevations_m"]["highest_roof"]
        eave = model["design_display_elevations_m"]["main_roof"]
        require(len(roof.data.polygons) == 12 and 1.2 < top-eave < 1.65 and abs(max(v.z for v in xyz)-top) < .12, "118 缺四面封闭有脊屋面")
    if suite_type == 19:
        require(len(levels) == 6, "119 展示层数应为 6 层")
        for kind in ("private_bath","balcony"):
            require(sum(room["use"] == kind for room in rooms) == counts.total(), f"每间单人房应对应独立 {kind}")
        lift = model["elevator_display"]
        require(len(lift["landings"]) == len(levels) and sum(row["display_car_docked"] for row in lift["landings"]) == 1,
                "119 需有各层厅门和一个停靠展示舱")
        require(all(row["door_component_id"] in physical and row["route_id"] in routes for row in lift["landings"]), "119 电梯厅设施或到达路线缺失")
        require(lift["car_platform_component_id"] in physical and lift["car_open_route_id"] in routes, "119 未建立可进入示范轿厢")
        require("flat-roof-membrane" in physical and "parapet-with-coping" in physical, "119 缺主平屋面构造")

    return {
        "passed": True,
        "building": model["display_name"],
        "single_rooms_by_level": dict(sorted(counts.items())),
        "total_single_beds": counts.total(),
        "public_baths": sum(room["use"] == "public_bath" for room in rooms),
        "private_baths": sum(room["use"] == "private_bath" for room in rooms),
        "private_balconies": sum(room["use"] == "balcony" for room in rooms),
        "supporting_routes": len(routes),
        "floor_contact_samples": dict(contacts),
        "roof_roster": sorted(key for key, item in physical.items() if item.get("role") == "roof"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    result = verify(args.building.resolve())
    out = args.output or args.building / QA_NAME
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, ensure_ascii=False))
