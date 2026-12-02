"""Compare 14.32 m and 14.31 m in one independent, unapproved Blender study."""

import gzip
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "M2-B3-B1.1"))
from blender_grounding import (add_mesh, attach_camera, check, configure, ground_z, json_file,
                               link_rows, make_camera, vector_error, world_vertex)

BLEND_FILE = "000128_保守基底接地隔离诊断.blend"
CASES = {
    "OLD_REF": "01 旧14.32 · 试显间隙",
    "OLD_A": "02 旧14.32 · 接地填隙显示体",
    "NEW_REF": "03 保守14.31 · 试显间隙",
    "NEW_A": "04 保守14.31 · 接地填隙显示体",
}
ROLE = "unmeasured_terrain_contact_preview"


def read_payload(root):
    with gzip.open(root / "000128隔离试验几何.json.gz", "rt", encoding="utf-8") as stream:
        return json.load(stream)


def build(root, data):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coordinates = {"crs": data["config"]["horizontal_crs"], "vertical_datum": "EGM2008", "vertical_crs": "EPSG:3855",
                   "h0_display_m": data["config"]["h0_display_m"], "origin_v01": data["origin_v01"],
                   "v01_plan_status": "绘图平面 Z=0，基底高程待核"}
    scenes = {}
    for key, name in CASES.items():
        scene = bpy.context.scene if key == "OLD_REF" else bpy.data.scenes.new(name)
        scene.name = name
        configure(scene, coordinates)
        scene["prototype_state"] = "B3-B1.2 · isolated diagnostic"
        scene["active_display_profile"] = "null"
        scene["terrain_affinity"] = "frozen_NW_SE_only"
        scene.display.shading.color_type = "MATERIAL"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.show_shadows = True
        scenes[key] = scene

    ref = bpy.data.collections.new("Terrain_Reference")
    ref.hide_render, ref.hide_viewport = True, True
    native = data["terrain_reference"]
    mesh = add_mesh(native | {"name": "冻结的 315 个原生节点", "stable_id": "FABDEM/native"})
    object_ref = bpy.data.objects.new("FABDEM 原生参考节点", mesh)
    object_ref["stable_id"] = "FABDEM/native"
    object_ref["datum"] = "EGM2008"
    ref.objects.link(object_ref)
    cameras = bpy.data.collections.new("Review_Cameras")
    reuse, palette = {}, {}
    for key, scene in scenes.items():
        scene.collection.children.link(ref)
        scene.collection.children.link(cameras)
        link_rows(scene, key, data["variants"][key], reuse, palette, root)

    em, nm, ex, nx = data["scope_view_bounds"]
    base = data["old_preview_base_z_m"]
    sample_points = [(x, y, z) for x in (em, ex) for y in (nm, nx)
                     for z in (base - 1.5, base + data["display_h_m"] + .35)]
    camera = make_camera("新旧同相机", cameras, (.44, -1.25, .49), sample_points, (1150, 778), 1.025)
    images = root / "Blender隔离试验原图"
    images.mkdir(exist_ok=True)
    views = {}
    for key, scene in scenes.items():
        attach_camera(scene, camera)
        bpy.context.window.scene = scene
        bpy.context.view_layer.update()
        target = images / f"{key}.png"
        scene.render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        views[key] = {"image": target.relative_to(root).as_posix(), "camera_matrix": [list(r) for r in camera.matrix_world],
                      "orthographic_scale_m": camera.data.ortho_scale, "image_wh": list(camera["resolution_px"])}
        scene.render.filepath = "//"
    json_file(root / "000128对照相机与原图.json", views)
    bpy.context.window.scene = scenes["NEW_A"]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                viewport = area.spaces.active
                viewport.region_3d.view_rotation = camera.rotation_quaternion
                viewport.region_3d.view_location = camera["target_xyz_m"]
                viewport.region_3d.view_distance = camera.data.ortho_scale * 1.10
                viewport.region_3d.view_perspective = "ORTHO"
                viewport.overlay.show_floor = False
                viewport.overlay.show_axis_x = False
                viewport.overlay.show_axis_y = False
                viewport.overlay.show_extras = False
                viewport.shading.color_type = "MATERIAL"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root / BLEND_FILE), compress=True)


def verify(root, data):
    bpy.ops.wm.open_mainfile(filepath=str(root / BLEND_FILE), load_ui=False)
    native = data["terrain_reference"]
    source_mesh = bpy.data.objects["FABDEM 原生参考节点"].data
    attrs = ("native_row", "native_col", "H_EGM2008_m")
    actual_nodes = [[source_mesh.attributes[k].data[i].value for k in attrs] for i in range(len(source_mesh.vertices))]
    check(actual_nodes == native["native_rows_cols_H"], "出现原生高程变动")
    scenes = {key: bpy.data.scenes[name] for key, name in CASES.items()}
    check(len({scene.camera for scene in scenes.values()}) == 1, "对照相机未共享")
    tolerance = data["config"]["readback_tolerance_m"]
    results = {}
    for key, scene in scenes.items():
        bpy.context.window.scene = scene
        bpy.context.view_layer.update()
        check(scene["active_display_profile"] == "null" and scene["terrain_affinity"] == "frozen_NW_SE_only",
              "试验场景错误启用配置或丢失地形方向说明")
        items = {o.get("stable_id"): o for o in scene.objects if o.get("stable_id") and o["stable_id"] != "FABDEM/native"}
        expected = {r["stable_id"]: r for r in data["variants"][key]}
        check(set(items) == set(expected), "独立试验场景对象集合错误")
        base = data["old_preview_base_z_m"] if key.startswith("OLD") else data["new_preview_base_z_m"]
        row = {"preview_base_z_m": base, "max_world_coordinate_error_m": 0.0, "fill_mesh_present": key.endswith("_A")}
        for stable_id, item in items.items():
            planned = expected[stable_id]
            mesh = planned["mesh"]
            world = [world_vertex(item.matrix_world, v.co) for v in item.data.vertices]
            origin = mesh.get("location", [0, 0, 0])
            coords = [[v + d for v, d in zip(vertex, origin, strict=True)] for vertex in mesh["vertices"]]
            error = max(vector_error(p, q) for p, q in zip(world, coords, strict=True))
            check(error <= tolerance and [list(p.vertices) for p in item.data.polygons] == mesh["faces"],
                  "试显 Mesh 拓扑或世界坐标回读失败")
            row["max_world_coordinate_error_m"] = max(row["max_world_coordinate_error_m"], error)
            if "lower_contact_native_mappings" in mesh:
                check(item["display_role"] == ROLE and item.name.startswith("接地填隙显示体")
                      and item["profile_approval"] == "unapproved", "接地填隙体标记不当")
                n = mesh["lower_vertex_count"]
                low = [abs(v[2] - ground_z(native["vertices"], m))
                       for v, m in zip(world[:n], mesh["lower_contact_native_mappings"], strict=True)]
                high = [abs(v[2] - base) for v in world[n:]]
                check(max(*low, *high) <= tolerance, "试显填隙体与基底或冻结地形交接错误")
                row["maximum_lower_seam_numeric_residual_m"] = max(low)
                row["maximum_upper_seam_numeric_residual_m"] = max(high)
            if planned["layer"] == "Building_Body":
                low, high = min(v[2] for v in world), max(v[2] for v in world)
                check(abs(low - base) <= tolerance and abs(high - low - data["display_h_m"]) <= tolerance,
                      "建筑主体底部或者冻结的相对高度异常")
        results[key] = row
    json_file(root / "000128隔离试验回读.json", {"blender": bpy.app.version_string, "passed": True,
                                                   "reference_native_nodes": len(actual_nodes), "scenes": results})
    print("reopened four isolated views; both gap-fill meshes have preview-only provenance")


if __name__ == "__main__":
    action, directory = sys.argv[sys.argv.index("--") + 1:]
    destination = Path(directory).resolve()
    {"build": build, "verify": verify}[action](destination, read_payload(destination))
