"""Assemble, reopen, and render the combined campus map from the delivered libraries."""

import argparse
import gzip
from hashlib import file_digest
import json
from math import floor, isfinite
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
FINAL = "中山大学南校园_校园地图.blend"


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as stream:
        return json.load(stream)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def attach(parent, name):
    collection = bpy.data.collections.new(name)
    parent.children.link(collection)
    return collection


def library_collection(path, name):
    with bpy.data.libraries.load(str(path), link=True, relative=True) as (available, target):
        if name not in available.collections:
            raise ValueError(f"模型 {path.name} 缺少集合 {name}")
        target.collections = [name]
    return target.collections[0]


def rgba(hex_color):
    values = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in values) + (1.,)


def mesh_object(parent, name, points, faces, materials):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], [f[:3] for f in faces])
    for paint in materials:
        material = bpy.data.materials.new(paint["name"])
        material.diffuse_color = rgba(paint["hex"]) if "hex" in paint else paint["rgba_linear"]
        mesh.materials.append(material)
    if len(materials) > 1:
        mesh.polygons.foreach_set("material_index", [int(face[3]) for face in faces])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    parent.objects.link(obj)
    return obj


def camera(parent, name, position, focus, ortho=None, lens=46):
    data = bpy.data.cameras.new(name)
    data.clip_start, data.clip_end, data.lens = .10, 3500., lens
    if ortho:
        data.type, data.ortho_scale = "ORTHO", ortho
    obj = bpy.data.objects.new(name, data)
    parent.objects.link(obj)
    obj.location = Vector(position)
    obj.rotation_mode = "QUATERNION"
    direction = Vector(focus) - obj.location
    if abs(direction.normalized().z) < .999999:
        obj.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    return obj


def guide_pilot(scene, parent, pilot):
    feet = [item["foot_xyz_m"] for item in pilot["stations"]]
    curve = bpy.data.curves.new("园东步行采样中心线", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = .022
    line = curve.splines.new("POLY")
    line.points.add(len(feet) - 1)
    for point, xyz in zip(line.points, feet, strict=True):
        point.co = (*xyz[:2], xyz[2] + .05, 1.)
    marker = bpy.data.objects.new("路线诊断 · 园东湖到亲新广场", curve)
    marker["status"] = "inferred_walkthrough_alignment"
    marker["length_m"] = pilot["route_length_m"]
    layers = attach(parent, "步行路线诊断（默认隐藏）")
    layers.objects.link(marker)
    layers.hide_render, layers.hide_viewport = True, True

    cams = bpy.data.collections["Review_Cameras"]
    walk = camera(cams, "07 园东湖至亲新广场 · 连续步行", (0., 0., 2.), (1., 0., 1.7), lens=26.)
    for item in pilot["stations"]:
        x, y, z = item["foot_xyz_m"]
        ux, uy = item["forward"]
        frame = 1 + round(item["chainage_m"] * 24 / 1.35)
        walk.location = (x, y, z + pilot["eye_height_m"])
        walk.rotation_quaternion = Vector((ux, uy, -.09)).to_track_quat("-Z", "Y")
        walk.keyframe_insert("location", frame=frame)
        walk.keyframe_insert("rotation_quaternion", frame=frame)
    scene.render.fps = 24
    scene.frame_end = 1 + round(pilot["route_length_m"] * 24 / 1.35)

    first = feet[15]
    lake = camera(cams, "08 园东湖岸 · 步行起点", (first[0], first[1], first[2] + 1.65), (550., -54., 14.8), lens=33.)
    plaza = feet[-23]
    entry = camera(cams, "09 亲新广场 · 人眼", (plaza[0], plaza[1], plaza[2] + 1.65), (627., -.7, plaza[2] + 1.35), lens=32.)
    top = camera(cams, "10 园东湖与广场 · 试制局部", (577., -58., 260.), (577., -58., 16.), ortho=196.)
    scene.timeline_markers.new("湖岸起点", frame=1)
    scene.timeline_markers.new("园东路接点", frame=1 + round(scene.frame_end * .41))
    scene.timeline_markers.new("亲新广场", frame=1 + round(scene.frame_end * .88))
    return {"pilot_ortho": top.name, "lakeside": lake.name, "square": entry.name, "walk": walk.name}


def group_tiles(parent, assets, root, original_xy):
    sectors = {}
    included = []
    interiors = attach(parent, "已加载室内")
    for row in assets:
        suffix = row["part_id"][-6:]
        report = read(root / "装配记录" / f"{suffix}.json")
        x, y = original_xy[row["part_id"]]
        tile = floor(x / 250), floor(y / 250)
        if tile not in sectors:
            sectors[tile] = attach(parent, f"区块 E{tile[0]:+03d} N{tile[1]:+03d}")
        selected = library_collection(root / row["asset"], report["exterior"])
        sectors[tile].children.link(selected)
        if len(selected.objects) < report["exterior_mesh_objects"] or selected["part_id"] != row["part_id"]:
            raise ValueError(f"已装配外观数量或身份不同 {suffix}")
        if suffix in ("000280", "000295"):
            interiors.children.link(library_collection(root / row["asset"], report["interior"]))
        included.append(report)
        print("LINK", suffix, len(selected.objects), flush=True)
    return included


def build(root):
    source = read(root / "地图输入清单.json")
    baseline = root / "底图输入.blend"
    if digest(baseline) != source["massing_sha256"]:
        raise ValueError("开工底图指纹异常")
    bpy.ops.wm.open_mainfile(filepath=str(baseline), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.name = "中山大学南校园 · 校园地图"
    scene["stage"] = "M3 校园环境试制"
    scene["selected_region_id"] = "B3A-01"
    scene["active_display_profile"] = "null"
    scene["map_coordinate_contract"] = "V01 / EPSG:32649 / EGM2008 / 1m"
    spaces = scene.collection
    authoritative = {row["part_id"] for row in source["detailed"]}
    massing = bpy.data.collections["Building_Massing"]
    old_view = attach(spaces, "已换白模的体量记录（默认隐藏）")
    old_view.hide_viewport = old_view.hide_render = True
    coords = {}
    for obj in list(massing.objects):
        part = obj.get("part_id")
        if part in authoritative:
            points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
            coords[part] = [sum(point[i] for point in points) / len(points) for i in (0, 1)]
            old_view.objects.link(obj)
            massing.objects.unlink(obj)
    if len(coords) != len(authoritative) or len(massing.objects) != len(source["massing_only_ids"]):
        raise ValueError("白模与体量接入数量不同")

    old_terrain = bpy.data.collections["Terrain_Display"]
    old_terrain.hide_viewport = old_terrain.hide_render = True
    terrain = attach(spaces, "连续地表 · 校道水面广场与局部接地")
    data = read(root / "组合地表.json.gz")
    surface = mesh_object(terrain, "校园组合地表", data["vertices"], data["faces"], data["materials"])
    surface["source_role"] = "frozen_display_tin_plus_saved_local_site_and_transition"
    del data

    context = bpy.data.collections["Vegetation_Procedural_Proxies"]
    context.hide_render = context.hide_viewport = True
    pilot = read(root / "环境样段.json")
    pilot_layer = attach(spaces, "B3A-01 · 园东环境试制")
    for feature in pilot["objects"]:
        obj = mesh_object(pilot_layer, feature["name"], feature["vertices"], feature["faces"], [feature])
        obj["feature_id"] = "SYSU-SC/B3A-01/" + feature["key"]
        obj["review_state"] = feature["review_state"]
        obj["source_ids_json"] = json.dumps(pilot["route_source_ids"])
    views = guide_pilot(scene, pilot_layer, pilot)
    views["campus_top"] = next(o.name for o in bpy.data.objects if o.type == "CAMERA" and "全校北向" in o.name)
    views["campus_oblique"] = next(o.name for o in bpy.data.objects if o.type == "CAMERA" and "全校三维" in o.name)
    scene.camera = bpy.data.objects[views["campus_oblique"]]
    write(root / "地图相机清单.json", views)

    detailed = attach(spaces, "现有白模 · 高精度外观")
    included = group_tiles(detailed, source["detailed"], root, coords)
    scene["included_detailed_parts"] = len(included)
    scene["remaining_massing_parts"] = len(massing.objects)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.filepath = "//"
    scene.display.render_aa = "FXAA"
    scene.render.resolution_percentage = 100
    scene.frame_set(1)
    scene.view_layers[0].name = "全校地图"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                vis = area.spaces.active
                vis.clip_start, vis.clip_end = .07, 3500.
                vis.shading.color_type = "MATERIAL"
                vis.overlay.show_extras = False
                vis.overlay.show_floor = False
                vis.region_3d.view_perspective = "CAMERA"
    tool_file = root / "切换建筑室内.py"
    if tool_file.is_file():
        bpy.data.texts.load(str(tool_file), internal=True)
    bpy.ops.file.make_paths_relative()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root / FINAL), compress=True)
    print("SAVED_MAP", len(included), len(massing.objects), flush=True)


def make_tree(objects, xy_bounds=None):
    vertices, faces = [], []
    for obj in objects:
        if obj.type != "MESH":
            continue
        if xy_bounds and len(obj.data.polygons) > 50_000:
            mesh = obj.data
            source = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
            mesh.vertices.foreach_get("co", source)
            basis = np.asarray(obj.matrix_world, dtype=float)
            xyz = source.reshape((-1, 3)) @ basis[:3, :3].T + basis[:3, 3]
            mesh.calc_loop_triangles()
            indices = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
            mesh.loop_triangles.foreach_get("vertices", indices)
            indices = indices.reshape((-1, 3))
            xy = xyz[indices, :2]
            minimum, maximum = xy.min(axis=1), xy.max(axis=1)
            lo_x, lo_y, hi_x, hi_y = xy_bounds
            keep = (maximum[:, 0] > lo_x) & (maximum[:, 1] > lo_y) & (minimum[:, 0] < hi_x) & (minimum[:, 1] < hi_y)
            which, unique = np.unique(indices[keep].ravel(), return_inverse=True)
            offset = len(vertices)
            vertices.extend(xyz[which].tolist())
            faces.extend((unique.reshape((-1, 3)) + offset).tolist())
            continue
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vertex.co for vertex in obj.data.vertices)
        faces.extend([offset + i for i in face.vertices] for face in obj.data.polygons)
    return BVHTree.FromPolygons(vertices, faces)


def verify(root):
    path = root / FINAL
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    manifest = read(root / "地图输入清单.json")
    detailed = {row["part_id"] for row in manifest["detailed"]}
    active = bpy.data.collections["现有白模 · 高精度外观"]
    collections = {col.get("part_id"): col for col in active.children_recursive if col.get("integration_scope") == "exterior"}
    mass = {obj.get("part_id") for obj in bpy.data.collections["Building_Massing"].objects}
    if set(collections) != detailed or detailed.intersection(mass) or mass != set(manifest["massing_only_ids"]):
        raise ValueError("保存地图存在缺失或重复部件")
    if scene.unit_settings.system != "METRIC" or abs(scene.unit_settings.scale_length - 1) > 1e-8:
        raise ValueError("保存地图未保持 V01 米制")
    errors = []
    counts = {}
    mismatches = []
    for part, collection in collections.items():
        row = read(root / "装配记录" / f"{part[-6:]}.json")
        actual = {obj.get("component_id"): obj for obj in collection.all_objects if obj.type == "MESH"}
        if not actual or len(actual) != row["exterior_mesh_objects"]:
            raise ValueError(f"保存外观构件数量不同 {part}")
        bounds = [obj.matrix_world @ Vector(corner) for obj in actual.values() if not obj.get("room_id") for corner in obj.bound_box]
        measured = [[min(v[i] for v in bounds) for i in range(3)], [max(v[i] for v in bounds) for i in range(3)]]
        deltas = []
        for i in range(3):
            deltas.extend((abs(measured[0][i] - row["bounds_xyz"][0][i]), abs(measured[1][i] - row["bounds_xyz"][1][i])))
        points = []
        for anchor in row["anchors"]:
            obj = actual.get(anchor["component_id"])
            if obj:
                matched = obj.matrix_world @ obj.data.vertices[anchor["vertex_index"]].co
                points.append(((matched - Vector(anchor["world_xyz"])).length, anchor["component_id"]))
        errors.extend(deltas + [error for error, _ in points])
        if max(deltas) > .010 or max((value for value, key in points), default=0.) > .010:
            mismatches.append({"part_id": part, "expected_bounds": row["bounds_xyz"], "measured_bounds": measured,
                               "maximum_bounds_delta_m": max(deltas), "anchor_deltas": points})
        counts[part] = len(actual)
    if max(errors) > .010 or not all(isfinite(v) for v in errors):
        write(root / "坐标回读差异.json", mismatches)
        raise ValueError(f"保存地图的细模世界坐标不同，涉及 {len(mismatches)} 个部件，最大 {max(errors):.5f} m")

    pilot = read(root / "环境样段.json")
    terrain = bpy.data.collections["连续地表 · 校道水面广场与局部接地"]
    environment = bpy.data.collections["B3A-01 · 园东环境试制"]
    feet = [Vector(row["foot_xyz_m"]) for row in pilot["stations"]]
    limits = tuple(min(p[i] for p in feet) - 4 for i in (0, 1)) + tuple(max(p[i] for p in feet) + 4 for i in (0, 1))
    sample_support = make_tree([*terrain.objects, *[o for o in environment.objects if o.name in {"步行铺面", "广场细分铺面", "石板分缝"}]], limits)
    nearby = [obj for part in ("000295", "000064", "000280") for obj in collections[f"SYSU-SC-DRAFT-PART-{part}"].all_objects
              if obj.get("walk_role") in {"obstacle", "both"}]
    fixtures = [o for o in environment.objects if o.get("feature_id", "").endswith(("seat", "curb", "shore"))]
    obstacles = make_tree(nearby + fixtures)
    maximum, unmatched, intrusion = 0.0, [], []
    pts = feet
    down = Vector((0, 0, -1))
    for i, p in enumerate(pts):
        hit = sample_support.ray_cast(p + Vector((0,0,.42)), down, .75)[0]
        if hit is None:
            unmatched.append(i)
        else:
            maximum = max(maximum, abs(hit.z - p.z))
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        diff = b - a
        side = Vector((-diff.y, diff.x, 0)).normalized()
        for shoulder in (-.24, 0, .24):
            for height in (.63, 1.48):
                p = a + shoulder * side + Vector((0, 0, height))
                if obstacles.ray_cast(p, diff.normalized(), diff.length)[0] is not None:
                    intrusion.append(i)
    library_count = len(bpy.data.libraries)
    outside_package = []
    for library in bpy.data.libraries:
        relative = Path(bpy.path.abspath(library.filepath)).resolve()
        if not relative.is_relative_to(root) or not relative.is_file():
            outside_package.append(library.filepath)
    if library_count != len(detailed) or outside_package:
        raise ValueError(f"地图库链接数量或归档路径异常 {outside_package}")
    result = {"passed": True, "map_sha256": digest(path), "detailed_parts": len(detailed),
              "massing_only_parts": len(mass), "library_paths_verified": library_count,
              "integrated_exterior_mesh_objects": sum(counts.values()), "maximum_world_difference_m": max(errors),
              "world_point_and_bound_checks": len(errors), "pilot_stations": len(pts),
              "pilot_route_length_m": pilot["route_length_m"], "pilot_maximum_surface_error_m": maximum,
              "pilot_missing_support_station_indexes": unmatched, "pilot_clearance_collision_segments": sorted(set(intrusion)),
              "pilot_passed": maximum <= .03 and not unmatched and not intrusion, "pilot_clearance_ray_count": (len(pts)-1) * 6}
    write(root / "地图独立回读.json", result)
    print(json.dumps(result, ensure_ascii=False), flush=True)


def render(root, views):
    bpy.ops.wm.open_mainfile(filepath=str(root / FINAL), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    cams = read(root / "地图相机清单.json")
    original = bpy.data.collections["现有白模 · 高精度外观"]
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_percentage = 100
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "outdoor.sl"
    scene.display.shading.show_specular_highlight = False
    scene.display.shading.show_cavity = True
    output = root / "预览"
    output.mkdir(exist_ok=True)
    rendered = {}
    for name in views:
        pilot = name in {"pilot_ortho", "lakeside", "square"}
        for tile in original.children:
            if tile.name.startswith("区块"):
                east, north = map(int, (tile.name.split()[1][1:], tile.name.split()[2][1:]))
                tile.hide_render = pilot and (east not in (1,2,3) or north not in (-1,0))
        scene.camera = bpy.data.objects[cams[name]]
        scene.render.resolution_x, scene.render.resolution_y = (1440, 1030) if pilot else (1640, 1280)
        if name == "campus_top":
            scene.display.shading.light = "FLAT"
        else:
            scene.display.shading.light = "STUDIO"
        image = output / (name + ".png")
        scene.render.filepath = str(image)
        bpy.ops.render.render(write_still=True)
        rendered[name] = {"sha256": digest(image), "camera": cams[name]}
    write(output / "画面校验.json", rendered)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "verify", "render"))
    parser.add_argument("--root", type=Path, default=HERE)
    parser.add_argument("--views", nargs="+", default=["campus_top", "campus_oblique", "pilot_ortho", "lakeside", "square"])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.action == "build":
        build(args.root.resolve())
    elif args.action == "verify":
        verify(args.root.resolve())
    else:
        render(args.root.resolve(), args.views)
