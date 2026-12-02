"""Create the calibration scene or verify its persisted data in Blender."""

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion


LAYERS = {
    "boundary": ("校界｜OSM", (0.82, 0.31, 0.12, 1.0), 2.2, False),
    "terrain": ("参考地形｜FABDEM", (0.37, 0.46, 0.36, 1.0), 0.0, False),
    "buildings": ("建筑轮廓｜OSM", (0.82, 0.77, 0.65, 1.0), 0.0, False),
    "roads": ("道路中心线｜OSM", (0.13, 0.22, 0.28, 1.0), 0.68, False),
    "water": ("水面轮廓｜OSM", (0.19, 0.55, 0.69, 1.0), 0.0, False),
    "overture": ("待核补充轮廓｜Overture", (0.67, 0.42, 0.24, 1.0), 0.0, True),
    "gba": ("楼高估算底图｜GBA", (0.54, 0.40, 0.59, 1.0), 0.0, True),
}
POINTS = "坐标数值检查点"


def add_collection(scene, name, hidden=False):
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    collection.hide_viewport = hidden
    collection.hide_render = hidden
    return collection


def add_feature(collection, item, material, line_radius, terrain):
    name = item["name"]
    if item["geometry_type"] == "mesh":
        data = bpy.data.meshes.new(name)
        data.from_pydata(item["vertices"], [], item["faces"])
        if data.validate(verbose=False):
            raise ValueError(f"Unexpected invalid mesh: {name}")
    else:
        data = bpy.data.curves.new(name, type="CURVE")
        data.dimensions = "3D"
        data.bevel_depth = line_radius
        data.bevel_resolution = 2
        for path in item["paths"]:
            spline = data.splines.new("POLY")
            spline.points.add(len(path) - 1)
            for point, position in zip(spline.points, path):
                point.co = (*position, 1.0)

    data.materials.append(material)
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = item["anchor"]
    obj.show_in_front = not terrain
    for prop, value in item["properties"].items():
        if value is not None:
            obj[prop] = value
    if line_radius:
        obj["symbol_radius_m"] = line_radius
    return obj


def setup_view(scene, vertices):
    width = max(v[0] for v in vertices) - min(v[0] for v in vertices)
    height = max(v[1] for v in vertices) - min(v[1] for v in vertices)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            space = area.spaces.active
            space.region_3d.view_perspective = "ORTHO"
            space.region_3d.view_rotation = Quaternion((1.0, 0.0, 0.0, 0.0))
            space.region_3d.view_location = (0.0, 0.0, 0.0)
            space.region_3d.view_distance = max(width, height) * 1.10
            space.clip_end = 10_000.0
            space.shading.type = "SOLID"
            space.shading.light = "FLAT"
            space.shading.color_type = "MATERIAL"
            space.shading.background_type = "VIEWPORT"
            space.shading.background_color = (0.15, 0.17, 0.19)
            space.overlay.show_floor = False
            space.overlay.show_axis_x = False
            space.overlay.show_axis_y = False
            space.overlay.show_cursor = False
    scene.cursor.location = (0.0, 0.0, 0.0)


def build(payload, output):
    scene = bpy.context.scene
    scene.name = "中大南校园｜坐标标定 V01"
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)

    unit = scene.unit_settings
    unit.system = "METRIC"
    unit.length_unit = "METERS"
    unit.scale_length = 1.0
    reference = payload["reference"]
    origin = reference["origin"]
    scene["project_crs"] = reference["projected_crs"]
    scene["project_crs_name"] = reference["projected_name"]
    scene["axis_description"] = "X 投影东向，Y 投影北向，Z 向上"
    scene["origin_longitude"] = origin["longitude"]
    scene["origin_latitude"] = origin["latitude"]
    scene["origin_easting_m"] = origin["easting_m"]
    scene["origin_northing_m"] = origin["northing_m"]
    scene["origin_reference_height_m"] = origin["reference_height_m"]
    scene["terrain_vertical_reference"] = reference["vertical_preview_reference"]
    scene["field_control_status"] = reference["status"]
    scene["plan_z_note"] = reference["plan_vertical_status"]

    for key, (name, color, radius, hidden) in LAYERS.items():
        collection = add_collection(scene, name, hidden)
        material = bpy.data.materials.new(name)
        material.diffuse_color = color
        for feature in payload["layers"][key]:
            add_feature(collection, feature, material, radius, key == "terrain")

    points = add_collection(scene, POINTS)
    for i, point in enumerate(payload["checks"], 1):
        marker = bpy.data.objects.new(point["name"], None)
        points.objects.link(marker)
        marker.location = point["expected_xyz_m"]
        marker.empty_display_type = "PLAIN_AXES"
        marker.empty_display_size = 12.0 if i == 1 else 6.0
        marker.show_in_front = True
        marker.show_name = point["source_id"] != "clip-bbox"
        marker["index"] = i
        marker["source_id"] = point["source_id"]
        marker["source"] = point["source"]
        marker["longitude"] = point["lon_lat"][0]
        marker["latitude"] = point["lon_lat"][1]
        marker["location_status"] = "坐标换算检查点，现场实测待核"

    text = bpy.data.texts.new("坐标标定说明")
    text.write("中大南校园 · 坐标标定底稿 V01\n\n")
    text.write(f"{reference['projected_crs']} · 1 Blender 单位 = 1 米\n")
    text.write(f"原点 E0={origin['easting_m']:.6f} m, N0={origin['northing_m']:.6f} m\n")
    text.write("FABDEM 地形采用 EGM2008，平面要素显示在 Z=0。\n")
    text.write("OSM 校界、道路中心线和建筑轮廓用于位置核对，道路线宽为显示线宽。\n")
    text.write("可在大纲视图切换 Overture 补充轮廓和 GBA 楼高估算底图。\n")
    text.write("各检查点为公开数据的换算检查点。现场控制点和高程配准待核。\n")
    text.write("来源、许可和校验结果随坐标基准 JSON 提供。\n")
    setup_view(scene, payload["layers"]["terrain"][0]["vertices"])
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)


def verify(payload, path, destination):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    if scene.unit_settings.system != "METRIC" or scene.unit_settings.scale_length != 1.0:
        raise ValueError("Saved scene must use one metre per Blender unit")
    if scene.get("project_crs") != payload["reference"]["projected_crs"]:
        raise ValueError("Saved scene CRS differs from the reference")

    counts = {}
    max_anchor = 0.0
    max_vertex = 0.0
    for key, (name, _color, _radius, hidden) in LAYERS.items():
        collection = bpy.data.collections[name]
        items = payload["layers"][key]
        objects = list(collection.objects)
        counts[name] = len(objects)
        if len(objects) != len(items) or collection.hide_viewport != hidden:
            raise ValueError(f"Saved layer differs from prepared layer: {name}")
        for obj, item in zip(objects, items):
            expected = item["anchor"]
            error = math.dist(obj.location, expected)
            max_anchor = max(max_anchor, error)
            if error > 0.001 or tuple(obj.scale) != (1.0, 1.0, 1.0):
                raise ValueError(f"Saved object position or scale differs: {obj.name}")
            if "source_id" in item["properties"] and obj.get("source_id") != item["properties"]["source_id"]:
                raise ValueError(f"Saved object source differs: {obj.name}")
            if "faces" in item:
                if len(obj.data.vertices) != len(item["vertices"]) or len(obj.data.polygons) != len(item["faces"]):
                    raise ValueError(f"Saved topology differs: {obj.name}")
                for vertex, source_position in zip(obj.data.vertices, item["vertices"]):
                    max_vertex = max(max_vertex, math.dist(vertex.co, source_position))
            if "paths" in item:
                if [len(s.points) for s in obj.data.splines] != [len(p) for p in item["paths"]]:
                    raise ValueError(f"Saved centerline topology differs: {obj.name}")
                for spline, source_path in zip(obj.data.splines, item["paths"]):
                    for point, source_position in zip(spline.points, source_path):
                        max_vertex = max(max_vertex, math.dist(point.co[:3], source_position))
    if max_vertex > 0.001:
        raise ValueError("Saved mesh or centerline coordinates differ by more than one millimetre")

    markers = sorted(bpy.data.collections[POINTS].objects, key=lambda m: m["index"])
    if len(markers) != len(payload["checks"]):
        raise ValueError("Saved numerical check points are incomplete")
    records = []
    for marker, check in zip(markers, payload["checks"]):
        actual = list(marker.matrix_world.translation)
        records.append({**check, "actual_xyz_m": actual, "numeric_delta_m": math.dist(actual, check["expected_xyz_m"])})
    a = next(point for point in records if point["name"] == "怀士堂")
    b = next(point for point in records if point["name"] == "格兰堂")
    expected = math.dist(a["expected_xyz_m"][:2], b["expected_xyz_m"][:2])
    observed = math.dist(a["actual_xyz_m"][:2], b["actual_xyz_m"][:2])
    if abs(observed - expected) > 0.001:
        raise ValueError("Saved distance differs from projected distance")
    terrain = bpy.data.collections[LAYERS["terrain"][0]].objects[0]
    elevations = [v.co.z for v in terrain.data.vertices]
    result = {
        "blender_version": bpy.app.version_string,
        "metres_per_unit": scene.unit_settings.scale_length,
        "layer_object_counts": counts,
        "field_survey_control_count": 0,
        "max_object_anchor_delta_m": max_anchor,
        "max_local_geometry_coordinate_delta_m": max_vertex,
        "max_checkpoint_delta_m": max(p["numeric_delta_m"] for p in records),
        "example_baseline": {"point_a": a["name"], "point_b": b["name"], "projected_m": expected, "blender_m": observed, "numeric_delta_m": abs(observed - expected)},
        "terrain": {"vertices": len(terrain.data.vertices), "faces": len(terrain.data.polygons), "estimated_h_range_m_egm2008": [min(elevations), max(elevations)]},
        "points": records,
    }
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Coordinate calibration saved scene verified")


if __name__ == "__main__":
    mode, source, target, *remaining = sys.argv[sys.argv.index("--") + 1 :]
    contents = json.loads(Path(source).read_text(encoding="utf-8"))
    if mode == "build":
        build(contents, Path(target))
    elif mode == "verify":
        verify(contents, Path(target), Path(remaining[0]))
    else:
        raise ValueError(f"Unknown command {mode}")
