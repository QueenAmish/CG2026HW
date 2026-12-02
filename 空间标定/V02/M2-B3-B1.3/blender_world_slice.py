"""Render and verify the balanced local environment and a walk through it."""

import gzip
import json
import math
import random
import sys
from bisect import bisect_right
from pathlib import Path

import bmesh
import bpy
from bpy_extras.anim_utils import action_get_channelbag_for_slot
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "M2-B3-B1.1"))
from blender_grounding import (add_mesh, attach_camera, check, configure, json_file, link_rows, make_camera,
                               material, vector_error, world_vertex)
from blender_prototype import rgb

BLEND_NAME = "000128_挖填平衡与步行场景.blend"
SCENES = {
    "OLD_C": "01 旧整平试面",
    "BALANCED": "02 挖填平衡与顺坡",
    "WALK": "03 场地与步行路径",
}


def read_payload(path):
    with gzip.open(path / "场景生成数据.json.gz", "rt", encoding="utf-8") as stream:
        return json.load(stream)


def build_terrain_ref(data):
    group = bpy.data.collections.new("Terrain_Reference")
    group.hide_render, group.hide_viewport = True, True
    mesh = add_mesh(data["native_reference"] | {"name": "FABDEM 原生冻结地形", "stable_id": "FABDEM/native"})
    ref = bpy.data.objects.new("FABDEM 原生冻结地形", mesh)
    ref["stable_id"] = "FABDEM/native"
    ref["role"] = "immutable_source_reference"
    ref["vertical_datum"] = "EGM2008"
    group.objects.link(ref)
    return group


def foliage_lobe(bm, center, radii, color_index, rng):
    points = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)["verts"]
    for p in points:
        factor = rng.uniform(.91, 1.10)
        p.co = (center[0] + p.co.x * radii[0] * factor,
                center[1] + p.co.y * radii[1] * factor,
                center[2] + p.co.z * radii[2] * factor)
    for face in {f for p in points for f in p.link_faces}:
        face.material_index = color_index
        face.smooth = True


def build_plants(scene, data, root):
    group = bpy.data.collections.new("Procedural_Vegetation_Preview")
    scene.collection.children.link(group)
    paints = [material(n, h, None, root) for n, h in (
        ("树干", "#73654e"), ("低冠偏深", "#45694f"), ("树冠中绿", "#5e8056"), ("顶冠暖绿", "#7b925a"),
        ("路侧灌木", "#8b9d65"),
    )]
    for row in data["vegetation"]["trees"] + data["vegetation"]["verge_clusters"]:
        x, y, z = row["xyz"]
        size = row["display_height_m"]
        staged_tree = "crown_radius_m" in row
        radius = row["crown_radius_m"] if staged_tree else row["radius_m"]
        rng = random.Random(row["variant_seed"])
        bm = bmesh.new()
        if staged_tree:
            stem = size * .70
            trunk = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=9,
                                          radius1=size * .022, radius2=size * .008, depth=stem,
                                          matrix=Matrix.Translation((0, 0, stem / 2)))
            for f in {f for v in trunk["verts"] for f in v.link_faces}:
                f.material_index = 0
            for j in range(6):
                a = rng.uniform(-.22, .22) + j * math.tau / 6
                r = rng.uniform(.50, .67) * radius
                center = (.46 * radius * math.cos(a), .46 * radius * math.sin(a), size * (.64 + rng.uniform(-.045, .055)))
                foliage_lobe(bm, center, (r, r * rng.uniform(.86, 1.07), size * .19), 1 + j % 3, rng)
            foliage_lobe(bm, (0, 0, size * .80), (radius * .70, radius * .69, size * .20), 3, rng)
        else:
            for j in (-1, 0, 1):
                center = (j * radius * .39, rng.uniform(-.09, .09), size * .42)
                foliage_lobe(bm, center, (radius * .62, radius * .65, size * rng.uniform(.43, .56)), 4 if j else 2, rng)
        mesh = bpy.data.meshes.new(row["procedural_id"])
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(row["procedural_id"], mesh)
        obj.location = (x, y, z)
        obj["stable_id"] = row["procedural_id"]
        obj["geometry_status"] = row["position_status"]
        for paint in paints:
            mesh.materials.append(paint)
        group.objects.link(obj)


def walk_camera(scene, collection, route):
    data = bpy.data.cameras.new("行走视角")
    data.lens = 30
    data.clip_start = .05
    data.clip_end = 800
    camera = bpy.data.objects.new("行走视角", data)
    collection.objects.link(camera)
    camera["review_role"] = "pedestrian_preview_along_registered_and_generated_centerlines"
    camera["resolution_px"] = [1500, 1000]
    samples = route["samples"]
    steps = [row["s_m"] for row in samples]
    total = steps[-1]
    eye = [Vector((r["x_m"], r["y_m"], r["z_eye_m"])) for r in samples]
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = math.ceil(total / 1.35 * scene.render.fps) + 1
    camera.rotation_mode = "QUATERNION"

    def where(s):
        low = min(len(steps) - 2, max(0, bisect_right(steps, s) - 1))
        return eye[low].lerp(eye[low + 1], (s - steps[low]) / (steps[low + 1] - steps[low]))

    shots = {}
    for frame in range(1, scene.frame_end + 1):
        distance = total * (frame - 1) / (scene.frame_end - 1)
        origin = where(distance)
        direction = where(min(total, distance + 2.5)) - where(max(0, distance - 1.4))
        direction.z = 0
        direction.normalize()
        look_west = max(0.0, 1 - distance / 8) * .72
        direction.lerp(Vector((-.41, .91, 0)), look_west)
        turning = max(0, min(.80, (distance - (total - 4)) / 4))
        direction.lerp(Vector((1, 0, 0)), turning)
        direction.z = -.155
        camera.location = origin
        camera.rotation_quaternion = direction.to_track_quat("-Z", "Y")
        camera.keyframe_insert("location", frame=frame)
        camera.keyframe_insert("rotation_quaternion", frame=frame)
        shots[frame] = {"xyz": list(origin), "distance_along_route_m": distance}
    animation = camera.animation_data
    for curve in action_get_channelbag_for_slot(animation.action, animation.action_slot).fcurves:
        for frame in curve.keyframe_points:
            frame.interpolation = "LINEAR"
    return camera, shots


def configure_scene(key, data, existing=None):
    scene = existing or bpy.data.scenes.new(SCENES[key])
    scene.name = SCENES[key]
    coordinate_system = {"crs": "EPSG:32649", "origin_v01": data["origin"], "vertical_datum": "EGM2008",
                         "vertical_crs": "EPSG:3855", "h0_display_m": 0.0,
                         "v01_plan_status": "原始测绘资料与可探索试显分层"}
    configure(scene, coordinate_system)
    scene["active_display_profile"] = "null"
    scene["prototype_state"] = "B3-B1.3 exploration preview"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "outdoor.sl"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "WORLD"
    scene.display.shading.cavity_valley_factor = .55
    scene.display.shading.cavity_ridge_factor = .65
    if key == "WALK":
        scene.world.color = rgb("#dce9ed")
    return scene


def scene_shot(scene, camera, path, frame=None):
    bpy.context.window.scene = scene
    attach_camera(scene, camera)
    if frame is not None:
        scene.frame_set(frame)
    bpy.context.view_layer.update()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    scene.render.filepath = "//"
    return {"image": path.name, "camera_matrix_world": [list(row) for row in camera.matrix_world],
            "ortho_scale_m": camera.data.ortho_scale if camera.data.type == "ORTHO" else None,
            "resolution_px": list(camera["resolution_px"]), "frame": scene.frame_current}


def build(root, data):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scenes = {key: configure_scene(key, data, bpy.context.scene if key == "OLD_C" else None) for key in SCENES}
    reference = build_terrain_ref(data)
    camera_collection = bpy.data.collections.new("Review_Cameras")
    reuse, palette = {}, {}
    roof_paint = material("建筑试显屋面", "#8f907f", None, root)
    for key, scene in scenes.items():
        scene.collection.children.link(reference)
        scene.collection.children.link(camera_collection)
        link_rows(scene, key, data["scenes"][key], reuse, palette, root)
    for obj in reuse.values():
        if obj["stable_id"].startswith(("WORLD/", "EARTHWORK/")) and "facade_" not in obj["stable_id"]:
            for f in obj.data.polygons:
                f.use_smooth = True
        if obj.get("part_id") and obj["stable_id"].endswith(("/frozen-body", "/site_grade_preview")):
            obj.data.materials.append(roof_paint)
            highest = max(v.co.z for v in obj.data.vertices)
            for face in obj.data.polygons:
                if all(abs(obj.data.vertices[i].co.z - highest) < 1e-5 for i in face.vertices):
                    face.material_index = len(obj.data.materials) - 1
    build_plants(scenes["WALK"], data, root)
    a, b, c, d = data["local_extent"]
    view_limits = [(x, y, z) for x in (a, c) for y in (b, d) for z in (13, 21)]
    camera = make_camera("场地共同正交视角", camera_collection, (.62, -1.35, .96), view_limits, (1400, 942), 1.05)
    walker, frames = walk_camera(scenes["WALK"], camera_collection, data["walkway"])
    directory = root / "Blender原始渲染"
    directory.mkdir(exist_ok=True)
    saved = {}
    for variant in SCENES:
        saved[variant] = scene_shot(scenes[variant], camera, directory / f"{variant}.png")
    for label, fraction in (("approach", .12), ("transition", .62)):
        scene = scenes["WALK"]
        frame = 1 + round((scene.frame_end - 1) * fraction)
        saved[label] = scene_shot(scene, walker, directory / f"{label}.png", frame)
    json_file(root / "视角与行走动画.json", {"views": saved, "walk_animation_samples": frames,
                                              "walk_scene": SCENES["WALK"], "walk_frame_final": scenes["WALK"].frame_end})
    scene = scenes["WALK"]
    attach_camera(scene, walker)
    bpy.context.window.scene = scene
    scene.frame_set(1)
    for sc in bpy.data.screens:
        for area in sc.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.region_3d.view_rotation = camera.rotation_quaternion
                view.region_3d.view_location = camera["target_xyz_m"]
                view.region_3d.view_distance = camera.data.ortho_scale * 1.10
                view.region_3d.view_perspective = "CAMERA"
                view.overlay.show_floor = False
                view.overlay.show_axis_x = False
                view.overlay.show_axis_y = False
                view.overlay.show_extras = False
                view.shading.color_type = "MATERIAL"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(root / BLEND_NAME), compress=True)


def verify(root, data):
    bpy.ops.wm.open_mainfile(filepath=str(root / BLEND_NAME), load_ui=False)
    scenes = {key: bpy.data.scenes[name] for key, name in SCENES.items()}
    check(scenes["OLD_C"].camera == scenes["BALANCED"].camera, "对照场景相机不同")
    native = bpy.data.objects["FABDEM 原生冻结地形"].data
    reference = [[native.attributes[prop].data[i].value for prop in ("native_row", "native_col", "H_EGM2008_m")]
                 for i in range(len(native.vertices))]
    check(reference == data["native_reference"]["native_rows_cols_H"], "原始栅格顶点改变")
    registered, errors = {}, []
    for key, scene in scenes.items():
        bpy.context.window.scene = scene
        bpy.context.view_layer.update()
        check(scene["active_display_profile"] == "null" and scene["vertical_datum"] == "EGM2008", "场景基准或审批状态错误")
        ids = {obj["stable_id"]: obj for obj in scene.objects if "stable_id" in obj}
        for row in data["scenes"][key]:
            obj = ids[row["stable_id"]]
            mesh = row["mesh"]
            vertices = [world_vertex(obj.matrix_world, v.co) for v in obj.data.vertices]
            dx = mesh.get("location", [0, 0, 0])
            plan = [[c + t for c, t in zip(xyz, dx, strict=True)] for xyz in mesh["vertices"]]
            check([list(p.vertices) for p in obj.data.polygons] == mesh["faces"], f"{row['stable_id']} 拓扑回读失败")
            err = max(vector_error(a, b) for a, b in zip(vertices, plan, strict=True))
            check(err < .001, f"{row['stable_id']} 坐标回读失败")
            errors.append(err)
            if row["stable_id"] == "WORLD/path":
                registered["path_mesh"] = BVHTree.FromPolygons(vertices, mesh["faces"], all_triangles=True)
            if row["stable_id"] == "EARTHWORK/balanced":
                registered["ground_mesh"] = BVHTree.FromPolygons(vertices, mesh["faces"], all_triangles=True)
    walker = scenes["WALK"].camera
    check(walker.animation_data and scenes["WALK"].frame_end > 100, "行走动画未保存")
    camera_data = json.loads((root / "视角与行走动画.json").read_text(encoding="utf-8"))
    eye_height = data["walkway"]["samples"][0]["z_eye_m"] - data["walkway"]["samples"][0]["z_ground_m"]
    grade_error, route_eye_error, tested = [], [], 0
    for r in data["walkway"]["samples"][1:-1]:
        ray = Vector((r["x_m"], r["y_m"], 60))
        hit_path = registered["path_mesh"].ray_cast(ray, Vector((0, 0, -1)), 75)[0]
        hit_ground = registered["ground_mesh"].ray_cast(ray, Vector((0, 0, -1)), 75)[0]
        check(hit_path is not None and hit_ground is not None, "行走路线穿出路面")
        grade_error.append(abs(hit_path.z - hit_ground.z))
    walking = scenes["WALK"]
    totals = list(camera_data["walk_animation_samples"].items())
    for frame_key, expected in totals[2:-2:13]:
        frame = int(frame_key)
        walking.frame_set(frame)
        check(vector_error(walker.location, expected["xyz"]) < .001, "行走相机运动偏离已采样路线")
        origin = Vector((walker.location.x, walker.location.y, 60))
        ground = registered["ground_mesh"].ray_cast(origin, Vector((0, 0, -1)), 75)[0]
        check(ground is not None, "行走相机超出场地范围")
        route_eye_error.append(abs(walker.location.z - ground.z - eye_height))
        tested += 1
    check(max(*grade_error, *route_eye_error) < .002, "步行贴地回读超差")
    plants = len(bpy.data.collections["Procedural_Vegetation_Preview"].objects)
    check(plants == data["vegetation"]["count"] + len(data["vegetation"]["verge_clusters"]), "程序化环境对象数改变")
    report = {"passed": True, "blender": bpy.app.version_string, "native_nodes_preserved": len(reference),
              "max_xyz_readback_m": max(errors), "walkway_samples_tested": len(grade_error),
              "max_route_surface_z_error_m": max(grade_error), "animation_frames_tested": tested,
              "max_eye_height_error_m": max(route_eye_error), "walk_duration_s": (walking.frame_end - 1) / walking.render.fps,
              "generated_vegetation_objects": plants}
    json_file(root / "场景回读验证.json", report)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    mode, directory = sys.argv[sys.argv.index("--") + 1:]
    root = Path(directory).resolve()
    {"build": build, "verify": verify}[mode](root, read_payload(root))
