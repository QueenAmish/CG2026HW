"""Render the full campus white model and reopen it for actual contact checks."""

import gzip
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "M2-B3-B1"))
from blender_prototype import (add_mesh, attach_camera, check, configure, json_file, make_camera, material,
                               put_props, rgb, vector_error, world_vertex)

BLEND_NAME = "中山大学南校园_全校园体量.blend"
STABLE_TERRAIN = "SYSU-SC/DISPLAY_TERRAIN"


def read_payload(output):
    with gzip.open(output / "校园场景数据.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)


def layer(scene, name):
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    return collection


def add(scene, row, target, paint):
    mesh = add_mesh(row["mesh"] | {"name": row["name"], "stable_id": row["stable_id"]})
    obj = bpy.data.objects.new(row["name"], mesh)
    target.objects.link(obj)
    obj.location = row["mesh"].get("location", (0, 0, 0))
    obj["stable_id"] = row["stable_id"]
    put_props(obj, row["provenance"])
    mesh.materials.append(paint)
    return obj


def terrain(scene, payload, path):
    native_layer = layer(scene, "Terrain_Reference")
    native_layer.hide_render = native_layer.hide_viewport = True
    obj = add(scene, {"stable_id": "SYSU-SC/FABDEM_NATIVE", "name": "FABDEM 原生参考节点", "mesh": payload["native"],
                      "provenance": {"vertical_datum": "EGM2008", "source": "V01 original raster centres"}},
              native_layer, material("参考地表", "#969e88", None, path))
    target = layer(scene, "Terrain_Display")
    mesh = payload["terrain_mesh"]
    mat_data = payload["palette"]
    surface = add(scene, {"stable_id": STABLE_TERRAIN, "name": "校园连续地表 · 带道路与场地",
                          "mesh": mesh, "provenance": {"role": "graded_preview_using_bounded_PCHIP"}},
                  target, material(*mat_data[0], None, path))
    for name, color in mat_data[1:]:
        surface.data.materials.append(material(name, color, None, path))
    for face, shade in zip(surface.data.polygons, mesh["face_material"], strict=True):
        face.material_index = shade
        face.use_smooth = True
    return surface


def canopies(scene, trees, root):
    target = layer(scene, "Vegetation_Procedural_Proxies")
    colors = [material(name, tone, None, root) for name, tone in [
        ("阔幅冠", "#446d50"), ("常绿冠", "#5d8054"), ("浅色冠", "#6d8857"), ("疏林冠", "#52764c"),
        ("树干占位", "#847057")]]
    seed = bmesh.new()
    bmesh.ops.create_icosphere(seed, subdivisions=1, radius=1.0)
    seed.verts.index_update()
    ico = [tuple(v.co) for v in seed.verts]
    tris = [[v.index for v in f.verts] for f in seed.faces]
    seed.free()
    by_quadrant = {}
    for tree in trees:
        x, y, z = tree["xyz"]
        idx = (x >= 0, y >= 0)
        data = by_quadrant.setdefault(idx, {"vertices": [], "faces": [], "shade": [], "count": 0})
        vertices, faces, shade = (data[k] for k in ("vertices", "faces", "shade"))
        data["count"] += 1
        height, crown, style = tree["proxy_height_m"], tree["proxy_radius_m"], tree["style"]
        generator = random.Random(tree["id"])
        start = len(vertices)
        radius = max(.08, min(.26, crown * .09))
        for k in (0, .69):
            vertices.extend([(x + math.cos(i * math.tau / 5) * radius, y + math.sin(i * math.tau / 5) * radius,
                              z + height * k) for i in range(5)])
        for j in range(5):
            k = (j + 1) % 5
            faces.append([start + j, start + k, start + k + 5, start + j + 5])
            shade.append(4)
        start = len(vertices)
        use_lobes = [(0, 0, .73, 1)] if style != 0 else [(-.26, 0, .69, .76), (.34, .03, .72, .78)]
        for dx, dy, hz, mult in use_lobes:
            distort = generator.uniform(.86, 1.12)
            vertical = .26 * height
            vertices.extend([(x + crown * (a * mult + dx), y + crown * (b * mult * distort + dy),
                              z + height * hz + c * vertical) for a, b, c in ico])
            faces.extend([[start + n for n in f] for f in tris])
            shade.extend([style] * len(tris))
            start += len(ico)
    for i, data in enumerate(by_quadrant.values(), start=1):
        mesh = bpy.data.meshes.new(f"植被代理分组 {i}")
        mesh.from_pydata(data["vertices"], [], data["faces"])
        mesh.update()
        check(not mesh.validate(), "植被代理修改了索引")
        obj = bpy.data.objects.new(mesh.name, mesh)
        target.objects.link(obj)
        obj["stable_id"] = f"SYSU-SC/TREE_CLUSTER_BATCH_{i}"
        obj["proxy_count"] = data["count"]
        obj["source_role"] = "CHM、地类及 OSM 树列约束的程序化体量"
        for paint in colors:
            mesh.materials.append(paint)
        for face, index in zip(mesh.polygons, data["shade"], strict=True):
            face.material_index = index
            face.use_smooth = index != 4


def native_camera(collection, view_id, points, direction, resolution, margin):
    view = make_camera(view_id, collection, direction, points, resolution, margin)
    view.data.clip_end = max(6500, view.data.ortho_scale * 4)
    view["stable_id"] = "SYSU-SC/CAMERA/" + view_id
    return view


def camera_frame(bounds, min_z=0, max_z=35):
    a, b, c, d = bounds
    return [(x, y, z) for x in (a, c) for y in (b, d) for z in (min_z, max_z)]


def build(root, data):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "中山大学南校园 · 全校园白模"
    configure(scene, data["coordinates"])
    scene["region_id"] = "SYSU-SC-FULL-CAMPUS"
    scene["active_display_profile"] = "null"
    scene["registered_visible_massing_count"] = 296
    scene["prototype_state"] = "campus massing ready for visual review"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.studio_light = "outdoor.sl"
    scene.display.shading.show_specular_highlight = False
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.display.shading.cavity_valley_factor = .35
    scene.display.shading.cavity_ridge_factor = .39
    scene.world.color = rgb("#e8edef")
    terrain(scene, data, root)
    masses = layer(scene, "Building_Massing")
    decks = layer(scene, "Deck_Preview")
    alternatives = layer(scene, "Overlapping_Source_Alternatives")
    alternatives.hide_viewport = alternatives.hide_render = True
    missed = layer(scene, "Missing_Footprint_Reference")
    missed.hide_render = True
    walls = material("白模体量", "#ece5d6", None, root)
    caps = material("白模屋面", "#e5e0d2", None, root)
    boarding = material("步桥试显", "#babfbc", None, root)
    groups = {"Building_Massing": masses, "Overlapping_Source_Alternatives": alternatives, "Deck_Preview": decks}
    for row in data["objects"]:
        obj = add(scene, row, groups[row["layer"]], boarding if row["layer"] == "Deck_Preview" else walls)
        if obj.get("part_id"):
            obj.data.materials.append(caps)
            z = max(v.co.z for v in obj.data.vertices)
            for p in obj.data.polygons:
                if all(abs(obj.data.vertices[v].co.z - z) <= .00005 for v in p.vertices):
                    p.material_index = 1
    for raw in data["missing"]:
        obj = bpy.data.objects.new("生命科学楼 2 号楼 · 待补平面", None)
        obj.empty_display_type, obj.empty_display_size = "CIRCLE", 8
        obj.location = raw["local_xyz"]
        put_props(obj, raw)
        missed.objects.link(obj)
    canopies(scene, data["trees"], root)
    cameras = layer(scene, "Review_Cameras")
    region = data["campus_bounds_local"]
    base = camera_frame(region, 0, 68)
    views = [
        ("top", native_camera(cameras, "01 全校北向俯瞰", base, (0, 0, 1), (2130, 1670), 1.06)),
        ("oblique", native_camera(cameras, "02 全校三维斜视", base, (.58, -1.40, 1.48), (2240, 1610), 1.07)),
        ("axis", native_camera(cameras, "03 中轴与草坪", camera_frame((-194, -222, 330, 419), 8, 28),
                               (.53, -1.52, 1.45), (1690, 1240), 1.03)),
        ("east", native_camera(cameras, "04 园东湖与亲新广场", camera_frame((275, -192, 743, 174), 8, 38),
                               (.64, -1.50, 1.29), (1680, 1150), 1.07)),
    ]
    folder = root / "Blender原图"
    folder.mkdir(exist_ok=True)
    manifest = {}
    style = scene.display.shading
    for key, camera in views:
        attach_camera(scene, camera)
        style.light = "FLAT" if key == "top" else "STUDIO"
        style.show_shadows = key != "top"
        style.show_cavity = key != "top"
        bpy.context.view_layer.update()
        path = folder / f"{key}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        manifest[key] = {"image": path.relative_to(root).as_posix(), "target_xyz_m": list(camera["target_xyz_m"]),
                         "ortho_scale_m": camera.data.ortho_scale, "resolution_px": list(camera["resolution_px"]),
                         "camera_world_matrix": [list(r) for r in camera.matrix_world]}
    json_file(root / "相机与渲染.json", manifest)
    attach_camera(scene, views[1][1])
    scene.render.filepath = "//"
    for work in bpy.data.screens:
        for region in work.areas:
            if region.type != "VIEW_3D":
                continue
            frame = region.spaces.active
            frame.region_3d.view_perspective = "CAMERA"
            frame.clip_end = 20000
            frame.overlay.show_floor = False
            frame.overlay.show_axis_x = False
            frame.overlay.show_axis_y = False
            frame.overlay.show_extras = False
            frame.shading.color_type = "MATERIAL"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root / BLEND_NAME), compress=True)


def verify(root, payload):
    bpy.ops.wm.open_mainfile(filepath=str(root / BLEND_NAME), load_ui=False)
    scene = bpy.context.scene
    alternate_layer = bpy.data.collections["Overlapping_Source_Alternatives"]
    check(alternate_layer.hide_render and alternate_layer.hide_viewport, "备用体量应在默认场景隐藏")
    alternate_layer.hide_viewport = False  # Evaluate the saved transforms of hidden source alternatives in memory.
    bpy.context.view_layer.update()
    ids = {o.get("stable_id"): o for o in scene.objects if o.get("stable_id")}
    native = ids["SYSU-SC/FABDEM_NATIVE"].data
    recorded = [[native.attributes[k].data[i].value for k in ("native_row", "native_col", "H_EGM2008_m")]
                for i in range(len(native.vertices))]
    check(recorded == payload["native"]["native_rows_cols_H"], "原生参考高程在 Blender 中变化")
    topography = ids[STABLE_TERRAIN].data
    real_terrain = [tuple(v.co) for v in topography.vertices]
    xy_error = max(vector_error(a, b) for a, b in zip(real_terrain, payload["terrain_mesh"]["vertices"], strict=True))
    check(xy_error < .001 and [list(p.vertices) for p in topography.polygons] == payload["terrain_mesh"]["faces"],
          "校园地表坐标或拓扑回读失败")
    index = BVHTree.FromPolygons(real_terrain, payload["terrain_mesh"]["faces"], all_triangles=True)

    def support(p):
        result = index.ray_cast(Vector((p[0], p[1], 120)), Vector((0, 0, -1)), 180)[0]
        return None if result is None else float(result.z)

    def check_bottom(points):
        worst, missed = 0., 0
        for p in points:
            height = support(p)
            if height is None:
                missed += 1
            else:
                worst = max(worst, abs(height - p[2]))
        return worst, missed

    reports = []
    for row in payload["objects"]:
        target = ids[row["stable_id"]]
        expected = row["mesh"]
        location = expected.get("location", (0, 0, 0))
        xyz = [world_vertex(target.matrix_world, v.co) for v in target.data.vertices]
        planned = [[v + d for v, d in zip(a, location, strict=True)] for a in expected["vertices"]]
        err = max(vector_error(p, q) for p, q in zip(xyz, planned, strict=True))
        check(err < .001 and [list(item.vertices) for item in target.data.polygons] == expected["faces"],
              f"体量 {row['stable_id']} 拓扑或世界坐标回读异常")
        if row["layer"] == "Building_Massing":
            upper = row["provenance"]["display_roof_z_m"]
            at_ground = [p for p in xyz if p[2] < upper - .001]
            ground_error, missed = check_bottom(at_ground)
            check(ground_error < .004 and missed == 0, f"部件 {row['stable_id']} 地面贴合复核异常 {ground_error} m / {missed}")
            reports.append({"part_id": row["stable_id"], "bottom_point_count": len(at_ground),
                            "max_ground_contact_error_m": ground_error, "missed_bottom_samples": missed,
                            "coordinate_replay_error_m": err})
    tree_count = sum(o.get("proxy_count", 0) for o in bpy.data.collections["Vegetation_Procedural_Proxies"].objects)
    check(tree_count == len(payload["trees"]) and len(reports) == 296 and scene["active_display_profile"] == "null",
          "体量、植被或显示审批状态错误")
    tree_root_error, missing = check_bottom([r["xyz"] for r in payload["trees"][::13]])
    check(tree_root_error < .004 and missing == 0, "树冠代理根点脱离地面")
    alternate_layer.hide_viewport = True
    json_file(root / "Blender回读验收.json", {"passed": True, "blender": bpy.app.version_string, "native_nodes": len(recorded),
                                                "body_checks": reports, "preview_tree_count": tree_count,
                                                "max_ground_contact_error_m": max(r["max_ground_contact_error_m"] for r in reports),
                                                "max_procedural_tree_root_error_m": tree_root_error,
                                                "max_world_terrain_readback_error_m": xy_error,
                                                "no_texture_images_used_by_materials": not any(
                                                    m.node_tree and any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes)
                                                    for m in bpy.data.materials)})
    print("Blender checked all 296 world bodies against the actual terrain")


if __name__ == "__main__":
    action, location = sys.argv[sys.argv.index("--") + 1:]
    root = Path(location).resolve()
    {"build": build, "verify": verify}[action](root, read_payload(root))
