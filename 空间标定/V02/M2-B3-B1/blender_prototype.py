"""Assemble the B3-B1 payload in Blender, render views, and independently reopen it."""

import gzip
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

BLEND_NAME = "B3-B1_园东湖亲新广场_垂直原型.blend"
LAYERS = (
    "Terrain_Reference", "Terrain_Display", "Buildings_Preview", "Buildings_Reference", "Buildings_Unresolved",
    "Roads_Reference", "Roads_Display", "Water_Reference", "Water_Display_Diagnostic", "OpenSpace_Reference",
    "OpenSpace_Display", "Vegetation_WorldCover", "Vegetation_Canopy",
)
REFINED = "DEM/FABDEM/refined"
UNCOLORED = "DEM/FABDEM/core-full"
NATIVE = "DEM/FABDEM/native"
BUILDING_VIEW = "000128 · 接合诊断"
PROTOTYPE_VIEW = "B3-B1 · 园东湖—亲新广场"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_payload(root):
    with gzip.open(root / "数据" / "场景几何与映射.json.gz", "rt", encoding="utf-8") as archive:
        return json.load(archive)


def json_file(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def id_value(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")) if isinstance(value, (dict, list)) else value


def put_props(target, props):
    for key, value in props.items():
        if value is not None:
            target[key] = id_value(value)


def rgb(hex_value):
    components = [int(hex_value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in components)


def material(name, hex_value, texture, root):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*rgb(hex_value), 1)
    if texture:
        result.use_nodes = True
        nodes = result.node_tree.nodes
        node = nodes.new("ShaderNodeTexImage")
        node.label = "原生栅格颜色 · 独立参考"
        node.image = bpy.data.images.load(str(root / texture), check_existing=True)
        node.image.pack()
        node.image.filepath = "//" + texture
        node.interpolation = "Closest"
        node.extension = "CLIP"
        nodes.active = node
        shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        result.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    return result


def attribute(mesh, name, kind, entries):
    prop = mesh.attributes.new(name=name, type=kind, domain="POINT")
    prop.data.foreach_set("value", [int(v) if kind == "INT" else float(v) for v in entries])


def add_mesh(row):
    mesh = bpy.data.meshes.new(row["name"])
    mesh.from_pydata(row["vertices"], row.get("edges", []), row["faces"])
    mesh.update(calc_edges=True)
    check(not mesh.validate(), f"Blender 改写了网格 {row['stable_id']}")
    if "native_rows_cols_H" in row:
        for k, name in enumerate(("native_row", "native_col", "H_EGM2008_m")):
            attribute(mesh, name, "FLOAT" if k == 2 else "INT", [v[k] for v in row["native_rows_cols_H"]])
    if "native_vertex_mappings" in row:
        for k in range(3):
            attribute(mesh, f"fabdem_ref{k}", "INT", [v[k] for v in row["native_vertex_mappings"]])
            attribute(mesh, f"fabdem_w{k}", "FLOAT", [v[k + 3] for v in row["native_vertex_mappings"]])
    if "uv" in row:
        uv = mesh.uv_layers.new(name="Native Raster Window")
        uv.active = True
        uv.active_render = True
        for loop in mesh.loops:
            uv.uv[loop.index].vector = row["uv"][loop.vertex_index]
    return mesh


def add_paths(row):
    curve = bpy.data.curves.new(row["name"], "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = row["symbol_radius_m"]
    curve.bevel_resolution = 1
    curve.resolution_u = 1
    for path in row["paths"]:
        if len(path) > 1:
            line = curve.splines.new("POLY")
            line.points.add(len(path) - 1)
            for point, xyz in zip(line.points, path, strict=True):
                point.co = (*xyz, 1)
    check(len(curve.splines) == len(row["paths"]) and len(curve.splines) > 0, "来源参考线为空")
    return curve


def configure(scene, coordinates):
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    put_props(scene, {
        "prototype_state": "isolated_pending_human_acceptance",
        "horizontal_crs": coordinates["crs"], "vertical_datum": coordinates["vertical_datum"],
        "vertical_crs": coordinates["vertical_crs"], "h0_display_m": coordinates["h0_display_m"],
        "origin_east_m": coordinates["origin_v01"]["easting_m"], "origin_north_m": coordinates["origin_v01"]["northing_m"],
        "v01_plan_z_semantics": coordinates["v01_plan_status"], "region_id": "B3A-01",
    })
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    style = scene.display.shading
    style.background_type = "WORLD"
    style.show_object_outline = False
    style.show_specular_highlight = False
    style.show_cavity = False
    scene.world = bpy.data.worlds.new("样板图底色")
    scene.world.color = rgb("#eef0ee")
    scene.render.film_transparent = False


def make_camera(name, collection, direction, points, resolution, pad):
    direction = Vector(direction).normalized()
    rotation = Quaternion() if direction.z == 1 else (-direction).to_track_quat("-Z", "Y")
    vectors = list(map(Vector, points))
    center = sum(vectors, Vector()) / len(vectors)
    view = [rotation.inverted() @ (p - center) for p in vectors]
    x0, y0 = min(p.x for p in view), min(p.y for p in view)
    x1, y1 = max(p.x for p in view), max(p.y for p in view)
    center += rotation @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    scale = max(x1 - x0, (y1 - y0) * resolution[0] / resolution[1]) * pad
    data = bpy.data.cameras.new(name)
    data.type = "ORTHO"
    data.ortho_scale = scale
    data.clip_end = 4000
    cam = bpy.data.objects.new(name, data)
    collection.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = rotation
    cam.location = center + direction * max(250, scale * 2)
    cam["target_xyz_m"] = list(center)
    cam["resolution_px"] = list(resolution)
    return cam


def attach_camera(scene, camera):
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = camera["resolution_px"]


def render_views(main, focus, objects, cameras, payload, root, layers):
    directory = root / "数据" / "Blender渲染原图"
    directory.mkdir(parents=True, exist_ok=True)
    shown = {r["stable_id"] for r in payload["objects"] if r["default_visible"]}
    ref_layers = {"Buildings_Reference", "Buildings_Unresolved", "Roads_Reference", "Water_Reference",
                  "OpenSpace_Reference"}
    reference = {r["stable_id"] for r in payload["objects"] if r["collection"] in ref_layers
                 and r["representation"] == "line"} | {UNCOLORED}
    specs = [
        ("top", main, "top", shown, False, True),
        ("oblique", main, "oblique", shown, False, False),
        ("building", focus, "building", shown, False, False),
        ("reference", main, "top", reference, False, True),
        ("worldcover", main, "top", {"VEG/WorldCover/native-reference"}, True, True),
        ("canopy", main, "top", {"VEG/Canopy/native-reference"}, True, True),
    ]
    views = {}
    for name, scene, camera_key, ids, texture, flat in specs:
        camera = cameras[camera_key]
        attach_camera(scene, camera)
        for col in layers.values():
            col.hide_render = False
        for key, obj in objects.items():
            obj.hide_render = key not in ids
        style = scene.display.shading
        style.color_type = "TEXTURE" if texture else "MATERIAL"
        style.light = "FLAT" if flat else "STUDIO"
        style.show_shadows = not flat
        scene.render.filepath = str(directory / f"{name}.png")
        bpy.context.window.scene = scene
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        views[name] = {
            "image": (directory / f"{name}.png").relative_to(root).as_posix(),
            "ortho_scale_m": camera.data.ortho_scale, "target_xyz_m": list(camera["target_xyz_m"]),
            "camera_position_xyz_m": list(camera.location), "camera_matrix_world": [list(row) for row in camera.matrix_world],
            "res_px": list(camera["resolution_px"]), "visible_stable_ids": sorted(ids),
            "color_type": style.color_type,
        }
    json_file(root / "数据" / "视图与显隐.json", views)


def build(root, payload):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = PROTOTYPE_VIEW
    for item in list(scene.objects):
        bpy.data.objects.remove(item, do_unlink=True)
    for child in list(scene.collection.children):
        scene.collection.children.unlink(child)
    focus = bpy.data.scenes.new(BUILDING_VIEW)
    sections = {}
    for name in LAYERS:
        group = bpy.data.collections.new(name)
        scene.collection.children.link(group)
        focus.collection.children.link(group)
        sections[name] = group
    sections["Water_Display_Diagnostic"]["status"] = "empty / no observed water level"
    camera_collection = bpy.data.collections.new("Review_Cameras")
    scene.collection.children.link(camera_collection)
    focus.collection.children.link(camera_collection)
    configure(scene, payload["coordinates"])
    configure(focus, payload["coordinates"])
    objects, palette, active_groups = {}, {}, set()
    for row in payload["objects"]:
        data = add_mesh(row) if row["representation"] == "mesh" else add_paths(row)
        obj = bpy.data.objects.new(row["name"], data)
        obj.location = row.get("location", [0, 0, 0])
        obj["stable_id"] = row["stable_id"]
        obj["prototype_layer"] = row["collection"]
        put_props(obj, row["properties"])
        sections[row["collection"]].objects.link(obj)
        objects[row["stable_id"]] = obj
        key = (row["color"], row.get("texture"))
        if key not in palette:
            palette[key] = material(row["name"], *key, root)
        obj.data.materials.append(palette[key])
        if row["default_visible"]:
            active_groups.add(row["collection"])

    native = next(r for r in payload["objects"] if r["stable_id"] == NATIVE)
    heights = [v[2] for v in native["vertices"]]
    envelope = [(x, y, z) for x, y in payload["scope_xy"] for z in (min(heights), max(heights))]
    bldg = next(r for r in payload["objects"] if r["stable_id"] == payload["config"]["building"]["part_id"])
    ex, ey, ez = bldg["location"]
    focus_envelope = [(ex + x, ey + y, z) for x in (-31, 31) for y in (-23, 23) for z in (ez - 2, ez + 5.5)]
    cameras = {
        "top": make_camera("01 正射俯瞰", camera_collection, (0, 0, 1), envelope, (1536, 1152), 1.08),
        "oblique": make_camera("02 三维斜视", camera_collection, (0.65, -1.25, 1.38), envelope, (1536, 1152), 1.12),
        "building": make_camera("03 000128 接合", camera_collection, (0.45, -1.35, .52), focus_envelope, (1280, 860), 1.05),
    }
    render_views(scene, focus, objects, cameras, payload, root, sections)

    for row in payload["objects"]:
        item = objects[row["stable_id"]]
        in_active_group = row["collection"] in active_groups
        item.hide_render = in_active_group and not row["default_visible"]
        item.hide_viewport = item.hide_render
    for name, group in sections.items():
        group.hide_render = name not in active_groups
        group.hide_viewport = name not in active_groups
    for current, key in ((scene, "oblique"), (focus, "building")):
        attach_camera(current, cameras[key])
        current.render.filepath = "//"
        style = current.display.shading
        style.color_type, style.light, style.show_shadows = "MATERIAL", "STUDIO", True
    bpy.context.window.scene = scene
    camera = cameras["oblique"]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_rotation = camera.rotation_quaternion
                space.region_3d.view_location = camera["target_xyz_m"]
                space.region_3d.view_distance = camera.data.ortho_scale * 1.20
                space.region_3d.view_perspective = "ORTHO"
                space.overlay.show_floor = False
                space.overlay.show_axis_x = False
                space.overlay.show_axis_y = False
                space.overlay.show_extras = False
                space.shading.color_type = "MATERIAL"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root / BLEND_NAME), compress=True)


def world_vertex(matrix, coordinates):
    return [sum(float(matrix[r][c]) * float(coordinates[c]) for c in range(3)) + float(matrix[r][3])
            for r in range(3)]


def vector_error(a, b):
    return max(abs(float(v) - float(w)) for v, w in zip(a, b, strict=True))


def compare_road_seams(surface_geometry, diagnostics, tolerance):
    terrain = BVHTree.FromPolygons(*surface_geometry[UNCOLORED], all_triangles=True)
    routes = {
        road["way_id"]: BVHTree.FromPolygons(*surface_geometry[road["way_id"] + "/surface"], all_triangles=True)
        for road in diagnostics["roads"]
    }

    def ray_z(mesh, xy):
        hit, *_ = mesh.ray_cast(Vector((*xy, 100)), Vector((0, 0, -1)), 150)
        return None if hit is None else float(hit.z)

    station_errors = []
    for road in diagnostics["roads"]:
        for x, y, z in road["stations_xyz_m"][1:-1]:
            gt, actual = ray_z(terrain, (x, y)), ray_z(routes[road["way_id"]], (x, y))
            check(gt is not None and actual is not None, f"道路内部站位未命中实际网格 {road['way_id']}")
            station_errors.append(max(abs(actual - gt), abs(actual - z)))
    junction_values = []
    for node in diagnostics["road_junctions"]:
        actual = ray_z(routes[node["overlap_assigned_to_way"]], node["xy"])
        gt = ray_z(terrain, node["xy"])
        check(actual is not None and gt is not None, f"道路共享节点未命中 {node['node_id']}")
        junction_values.append({
            "node_id": node["node_id"], "mesh_Z_m": actual, "mesh_terrain_Z_m": gt,
            "abs_difference_m": abs(actual - gt),
        })
    points = [diagnostics["building"][key] for key in ("lowest_ground_on_boundary_xyz_m",
                                                       "highest_ground_on_boundary_xyz_m")]
    contact_errors = []
    for x, y, z in points:
        value = ray_z(terrain, (x, y))
        check(value is not None, "建筑接合处未命中显示地形")
        contact_errors.append(abs(value - z))
    check(max(*station_errors, *contact_errors, *(p["abs_difference_m"] for p in junction_values)) <= tolerance,
          "实际网格道路或建筑接合采样超出容差")
    return {"interior_road_stations_tested": len(station_errors),
            "max_road_station_height_difference_m": max(station_errors), "shared_osm_junctions": junction_values,
            "max_building_contact_probe_difference_m": max(contact_errors)}


def verify(root, payload):
    bpy.ops.wm.open_mainfile(filepath=str(root / BLEND_NAME), load_ui=False)
    scene = bpy.data.scenes[PROTOTYPE_VIEW]
    focus = bpy.data.scenes[BUILDING_VIEW]
    for current in (scene, focus):
        check(current.unit_settings.scale_length == 1 and current["h0_display_m"] == payload["config"]["h0_display_m"]
              and current["horizontal_crs"] == "EPSG:32649" and current["vertical_datum"] == "EGM2008",
              "场景参考基准回读错误")
        check(set(LAYERS) <= {c.name for c in current.collection.children}, "场景集合缺失")
    bpy.context.view_layer.update()
    objects = {obj["stable_id"]: obj for obj in scene.objects if "stable_id" in obj}
    check(set(objects) == {r["stable_id"] for r in payload["objects"]}, "场景对象 ID 集合改变")
    native_row = next(r for r in payload["objects"] if r["stable_id"] == NATIVE)
    tolerance = payload["config"]["readback_tolerance_m"]
    h0 = payload["config"]["h0_display_m"]
    report, building, sample_surfaces = [], {}, {}
    for row in payload["objects"]:
        key = row["stable_id"]
        item = objects[key]
        layer = bpy.data.collections[row["collection"]]
        check(layer in item.users_collection and bool(row["default_visible"]) == (not layer.hide_render and not item.hide_render)
              and bool(row["default_visible"]) == (not layer.hide_viewport and not item.hide_viewport),
              f"默认显隐或集合回读错误 {key}")
        for prop, value in row["properties"].items():
            check(item.get(prop) == (id_value(value) if value is not None else None), f"回读来源字段不同 {key} {prop}")
        shift = row.get("location", [0, 0, 0])
        record = {"stable_id": key, "collection": row["collection"], "type": item.type,
                  "default_visible": row["default_visible"]}
        if row["representation"] == "line":
            check(item.type == "CURVE" and len(item.data.splines) == len(row["paths"]), f"回读线几何丢失 {key}")
            record["max_world_xyz_error_m"] = max(
                vector_error(world_vertex(item.matrix_world, point.co), xyz)
                for path, spline in zip(row["paths"], item.data.splines, strict=True)
                for point, xyz in zip(spline.points, path, strict=True)
            )
            check(record["max_world_xyz_error_m"] <= tolerance, f"源符号线坐标回读超差 {key}")
            report.append(record)
            continue
        mesh = item.data
        faces = [list(f.vertices) for f in mesh.polygons]
        check(faces == row["faces"], f"回读连接索引改变 {key}")
        world = [world_vertex(item.matrix_world, v.co) for v in mesh.vertices]
        expected = [[x + p for x, p in zip(v, shift, strict=True)] for v in row["vertices"]]
        record["max_world_xyz_error_m"] = max(vector_error(v, e) for v, e in zip(world, expected, strict=True))
        check(record["max_world_xyz_error_m"] <= tolerance, f"网格 XYZ 回读超差 {key}")
        record["vertices"], record["faces"] = len(world), len(faces)
        if key == UNCOLORED or row["collection"] == "Roads_Display":
            sample_surfaces[key] = (world, faces)
        if "native_rows_cols_H" in row:
            values = [[mesh.attributes[k].data[i].value for k in ("native_row", "native_col", "H_EGM2008_m")]
                      for i in range(len(world))]
            check(values == row["native_rows_cols_H"], "原 FABDEM 行列及 H 回读不精确")
            record["native_H_roundtrip_exact"] = True
        if "native_vertex_mappings" in row:
            errors, xy_errors = [], []
            refs = [mesh.attributes[f"fabdem_ref{k}"].data for k in range(3)]
            ws = [mesh.attributes[f"fabdem_w{k}"].data for k in range(3)]
            for i, (point, target_mapping) in enumerate(zip(world, row["native_vertex_mappings"], strict=True)):
                keys = [a[i].value for a in refs]
                weights = [a[i].value for a in ws]
                check(keys == target_mapping[:3] and abs(sum(weights) - 1) < 2e-6,
                      f"FABDEM 参考序号或系数丢失 {key}/{i}")
                z = sum(w * (native_row["native_rows_cols_H"][j][2] - h0)
                        for j, w in zip(keys, weights, strict=True))
                expected_xy = [sum(w * native_row["vertices"][j][axis] for j, w in zip(keys, weights, strict=True))
                               for axis in range(2)]
                errors.append(abs(z - point[2]))
                xy_errors.append(vector_error(expected_xy, point[:2]))
            record["max_z_error_from_stored_native_mapping_m"] = max(errors)
            record["max_xy_error_from_stored_native_mapping_m"] = max(xy_errors)
            check(max(*errors, *xy_errors) <= tolerance, f"地形映射回读超差 {key}")
        if "uv" in row:
            node = next(n for n in item.active_material.node_tree.nodes if n.type == "TEX_IMAGE")
            check(node.image.packed_file and node.interpolation == "Closest" and mesh.uv_layers.active,
                  "独立原生栅格纹理未打包或采样设置不同")
            record["packed_image_px"] = list(node.image.size)
            uv_layer = mesh.uv_layers.active
            record["max_uv_error"] = max(
                vector_error(uv_layer.uv[loop.index].vector, row["uv"][loop.vertex_index]) for loop in mesh.loops
            )
            check(record["max_uv_error"] < 2e-6, "原生纹理映射回读错误")
        if row["collection"] == "Buildings_Preview":
            zs = [p[2] for p in world]
            building = {"stable_id": key, "z_base_m": min(zs), "z_top_m": max(zs),
                        "height_m": max(zs) - min(zs), "vertices_world_xyz_m": world, "faces": faces}
            check(math.isclose(building["height_m"], row["properties"]["display_height_m"], abs_tol=tolerance),
                  "建筑基底调整改变了 B2 相对高度")
        report.append(record)
    unresolved = bpy.data.collections["Buildings_Unresolved"]
    check({o["stable_id"] for o in unresolved.objects} == set(payload["config"]["unresolved_parts"])
          and all(o.type == "CURVE" for o in unresolved.objects) and unresolved.hide_render
          and not bpy.data.collections["Water_Display_Diagnostic"].objects, "待核状态隔离错误")
    check(len(bpy.data.collections["Roads_Display"].objects) == 3 and
          len(bpy.data.collections["OpenSpace_Display"].objects) == 1 and
          len(bpy.data.collections["Buildings_Preview"].objects) == 1, "试显体量或表面数超出当前范围")
    diagnostics = json.loads((root / "高程采样及异常.json").read_text(encoding="utf-8"))
    seam = compare_road_seams(sample_surfaces, diagnostics, tolerance)
    json_file(root / "Blender回读校验.json", {
        "status": "passed", "blender": bpy.app.version_string, "scenes": [scene.name, focus.name],
        "objects": report, "building": building, "surface_ray_checks": seam, "readback_tolerance_m": tolerance,
        "max_world_xyz_error_m": max(r["max_world_xyz_error_m"] for r in report),
        "max_mapping_z_error_m": max(r.get("max_z_error_from_stored_native_mapping_m", 0) for r in report),
    })
    print(f"re-opened {len(report)} Blender objects; accepted file readback")


if __name__ == "__main__":
    command, target = sys.argv[sys.argv.index("--") + 1:]
    root = Path(target).resolve()
    payload = read_payload(root)
    {"build": build, "verify": verify}[command](root, payload)
