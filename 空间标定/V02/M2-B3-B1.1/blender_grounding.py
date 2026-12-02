"""Save and reopen four isolated Blender scenes using one comparison camera."""

import gzip
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "M2-B3-B1"))
from blender_prototype import (add_mesh, attach_camera, check, configure, id_value, json_file, make_camera, material,
                               put_props, vector_error, world_vertex)

BLEND_NAME = "000128_建筑接地策略对照.blend"
SCENES = {
    "REF": "00 原型 · 保留间隙",
    "A": "01 A · 水平主体与基础体",
    "B": "02 B · 贴合底面诊断",
    "C": "03 C · 场地整平对照",
}


def read_payload(root):
    with gzip.open(root / "实验几何与来源.json.gz", "rt", encoding="utf-8") as stream:
        return json.load(stream)


def create_scene(key, coordinates, base_scene=None):
    scene = base_scene or bpy.data.scenes.new(SCENES[key])
    scene.name = SCENES[key]
    configure(scene, coordinates)
    scene["prototype_state"] = "B3-B1.1 / research only"
    scene["strategy_key"] = key
    scene["display_profile_approval"] = "unapproved"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    return scene


def link_rows(scene, case, rows, reuse, palette, output):
    layers = {}
    for row in rows:
        layer = row["layer"]
        if layer not in layers:
            layers[layer] = bpy.data.collections.new(f"{case} · {layer}")
            layers[layer]["layer_role"] = layer
            scene.collection.children.link(layers[layer])
        key = row["stable_id"]
        if key not in reuse:
            mesh = add_mesh(row["mesh"] | {"name": row["name"], "stable_id": key})
            obj = bpy.data.objects.new(row["name"], mesh)
            obj.location = row["mesh"].get("location", (0, 0, 0))
            obj["stable_id"] = key
            put_props(obj, row["provenance"])
            color = row["color"]
            if color not in palette:
                palette[color] = material(row["name"], color, None, output)
            obj.data.materials.append(palette[color])
            reuse[key] = obj
        layers[layer].objects.link(reuse[key])


def build(root, payload):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    original = bpy.context.scene
    coordinate_system = {
        "crs": payload["config"]["horizontal_crs"], "vertical_datum": payload["config"]["vertical_datum"],
        "vertical_crs": "EPSG:3855", "h0_display_m": payload["config"]["h0_display_m"],
        "origin_v01": payload["origin_v01"], "v01_plan_status": "绘图平面 Z=0，实际基底待测",
    }
    scenes = {key: create_scene(key, coordinate_system, original if key == "A" else None) for key in SCENES}
    ground = payload["terrain_reference"]
    reference = bpy.data.collections.new("Terrain_Reference")
    reference.hide_render = True
    reference.hide_viewport = True
    ref_data = add_mesh(ground | {"name": "FABDEM 原生参考", "stable_id": "FABDEM/native"})
    ref = bpy.data.objects.new("FABDEM 原生参考 · 未改写", ref_data)
    ref["stable_id"] = "FABDEM/native"
    ref["source_id"] = "south-campus-fabdem-v1-2.tif"
    ref["vertical_datum"] = coordinate_system["vertical_datum"]
    ref["role"] = "raw_terrain_reference"
    reference.objects.link(ref)
    cameras = bpy.data.collections.new("Review_Cameras")
    for scene in scenes.values():
        scene.collection.children.link(reference)
        scene.collection.children.link(cameras)
    reuse, palette = {}, {}
    for key, rows in payload["variants"].items():
        link_rows(scenes[key], key, rows, reuse, palette, root)
    x0, y0, x1, y1 = payload["review_extent_local_m"]
    top = payload["body_preview_roof_z_m"]
    base = payload["body_preview_base_z_m"]
    points = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (base - 1.5, top + .25)]
    camera = make_camera("四案共同正交视角", cameras, (.44, -1.25, .49), points, (1150, 778), 1.025)
    camera["camera_review_id"] = "B3-B1.1-000128-shared-oblique"

    image_root = root / "Blender对照原图"
    image_root.mkdir(exist_ok=True)
    views = {}
    for key, scene in scenes.items():
        attach_camera(scene, camera)
        bpy.context.window.scene = scene
        bpy.context.view_layer.update()
        scene.render.filepath = str(image_root / f"{key}.png")
        bpy.ops.render.render(write_still=True)
        views[key] = {
            "image": (image_root / f"{key}.png").relative_to(root).as_posix(),
            "scene": scene.name, "camera_review_id": camera["camera_review_id"],
            "matrix_world": [list(row) for row in camera.matrix_world],
            "orthographic_scale_m": camera.data.ortho_scale, "resolution_px": list(camera["resolution_px"]),
        }
        scene.render.filepath = "//"
    json_file(root / "共同相机与渲染.json", views)
    bpy.context.window.scene = scenes["A"]
    for screen in bpy.data.screens:
        for window in screen.areas:
            if window.type == "VIEW_3D":
                space = window.spaces.active
                space.region_3d.view_rotation = camera.rotation_quaternion
                space.region_3d.view_location = camera["target_xyz_m"]
                space.region_3d.view_distance = camera.data.ortho_scale * 1.10
                space.region_3d.view_perspective = "ORTHO"
                space.shading.color_type = "MATERIAL"
                space.overlay.show_floor = False
                space.overlay.show_axis_x = False
                space.overlay.show_axis_y = False
                space.overlay.show_extras = False
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root / BLEND_NAME), compress=True)


def ground_z(ref, mapping):
    return sum(ref[i][2] * w for i, w in zip(mapping[:3], mapping[3:], strict=True))


def verify(root, payload):
    bpy.ops.wm.open_mainfile(filepath=str(root / BLEND_NAME), load_ui=False)
    tolerance = payload["config"]["mesh_axis_tolerance_m"]
    scenes = {key: bpy.data.scenes[name] for key, name in SCENES.items()}
    check(len({s.camera for s in scenes.values()}) == 1, "保存后方案相机不再共用")
    terrain = payload["terrain_reference"]
    native_values = bpy.data.objects["FABDEM 原生参考 · 未改写"].data
    triplets = [[native_values.attributes[k].data[i].value for k in ("native_row", "native_col", "H_EGM2008_m")]
                for i in range(len(native_values.vertices))]
    check(triplets == terrain["native_rows_cols_H"], "原生参考行列或高程发生变化")
    base, roof = payload["body_preview_base_z_m"], payload["body_preview_roof_z_m"]
    reports = {}
    for key, scene in scenes.items():
        bpy.context.window.scene = scene
        bpy.context.view_layer.update()
        check(scene.unit_settings.scale_length == 1 and scene["vertical_datum"] == "EGM2008"
              and scene["display_profile_approval"] == "unapproved", "显示基准或审批状态不符")
        actual = {obj["stable_id"]: obj for obj in scene.objects if "stable_id" in obj and obj["stable_id"] != "FABDEM/native"}
        rows = {r["stable_id"]: r for r in payload["variants"][key]}
        check(set(rows) == set(actual), "方案中存在未登记对象")
        coordinates, errors = {}, []
        for obj_id, obj in actual.items():
            row = rows[obj_id]
            mesh = row["mesh"]
            check(all(obj.get(k) == id_value(v) for k, v in row["provenance"].items()), "方案对象的来源或审核标签未保留")
            geometry = [world_vertex(obj.matrix_world, v.co) for v in obj.data.vertices]
            shift = mesh.get("location", [0, 0, 0])
            expect = [[x + a for x, a in zip(v, shift, strict=True)] for v in mesh["vertices"]]
            check([list(face.vertices) for face in obj.data.polygons] == mesh["faces"], "Blender 压缩回读改变面索引")
            errors.extend(vector_error(a, b) for a, b in zip(geometry, expect, strict=True))
            coordinates[obj_id] = geometry
        report = {"object_count_excluding_native_terrain_and_camera": len(rows), "max_world_xyz_error_m": max(errors)}
        special = next((i for i in rows if i.endswith("/foundation") or i.endswith("/conformed-body")), None)
        if special:
            mesh = rows[special]["mesh"]
            solved = coordinates[special]
            n = mesh["lower_vertex_count"]
            discrepancy = [abs(point[2] - ground_z(terrain["vertices"], mapping))
                           for point, mapping in zip(solved[:n], mesh["lower_contact_native_mappings"], strict=True)]
            plane = base if key == "A" else roof
            report["native_support_max_vertical_residual_m"] = max(discrepancy)
            report["flat_cap_max_vertical_residual_m"] = max(abs(z - plane) for _, _, z in solved[n:])
        if key == "C":
            ramp_id = next(i for i in rows if i.endswith("/transition"))
            ramp = rows[ramp_id]["mesh"]
            ring = coordinates[ramp_id]
            drape = terrain["vertices"]
            report["outer_seam_max_vertical_residual_m"] = max(
                abs(point[2] - ground_z(drape, map_row)) for point, map_row, w
                in zip(ring, ramp["support_native_mappings"], ramp["natural_terrain_weight"], strict=True) if w == 1
            )
            report["inner_seam_max_vertical_residual_m"] = max(
                abs(point[2] - base) for point, w in zip(ring, ramp["natural_terrain_weight"], strict=True) if w == 0
            )
            platform_id = next(i for i in rows if i.endswith("/platform"))
            report["platform_body_contact_max_vertical_residual_m"] = max(abs(p[2] - base) for p in coordinates[platform_id])
        check(max(v for k, v in report.items() if k.endswith("_m")) <= tolerance, f"{key} 接合数值偏差超限")
        reports[key] = report
    json_file(root / "Blender重开校验.json", {
        "status": "passed", "blender": bpy.app.version_string,
        "original_reference_nodes_in_blend": len(triplets), "shared_camera": True,
        "numeric_tolerance_m": tolerance, "scenes": reports,
    })
    print("reopened all four scene variants with one camera")


if __name__ == "__main__":
    stage, directory = sys.argv[sys.argv.index("--") + 1:]
    root = Path(directory).resolve()
    {"build": build, "verify": verify}[stage](root, read_payload(root))
