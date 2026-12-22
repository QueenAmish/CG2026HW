"""Reopen the actual lake subset and compare independent append and eye-height images."""

from array import array
from hashlib import sha256
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_west as build
import westwalk171 as walk


STILLS = HERE / "同机位"
NORTH = ((-461.67, -367.30, 14.93), (-457.61, -372.45, 13.65), 25.)
EXIT = ((-456.89, -370.42, 14.99), (-459.97, -367.74, 13.33), 28.)
SOUTH = ((-471.46, -397.05, 14.82), (-474.26, -400.24, 12.97), 32.)
JUNCTION = ((-457.13, -367.93, 14.96), (-461.03, -367.52, 13.28), 28.)


def snapshot(scene, addon=False):
    fingerprints = {}
    for obj in scene.objects:
        key = walk.cid(obj)
        if obj.type != "MESH" or (key in walk.KINDS) != addon:
            continue
        mesh = obj.data
        fields = [(mesh.vertices, "co", "f", 3), (mesh.loops, "vertex_index", "i", 1),
                  (mesh.polygons, "material_index", "i", 1), (mesh.polygons, "loop_total", "i", 1)]
        if value := mesh.attributes.get("source_surface_code"):
            fields.append((value.data, "value", "i", 1))
        if value := mesh.attributes.get("局部使用痕迹"):
            fields.append((value.data, "value", "f", 1))
        digest = sha256()
        for sequence, field, data_type, width in fields:
            values = array(data_type, [0]) * (len(sequence) * width)
            sequence.foreach_get(field, values)
            digest.update(values.tobytes())
        digest.update(array("f", (k for row in obj.matrix_world for k in row)).tobytes())
        if not addon:
            digest.update(repr([slot.material.name for slot in obj.material_slots if slot.material]).encode("utf8"))
        fingerprints[key] = digest.hexdigest()
    return fingerprints


def world_foot_controls(scene):
    originals = walk.active_originals(scene)
    feet = {}
    for key, pose in (("东北桥头", NORTH), ("东北反看", EXIT), ("西南站坪", SOUTH), ("沿石铺看既有灰道", JUNCTION)):
        eye = pose[0]
        ground = walk.top((originals[walk.TILE], originals[walk.BODY], originals[walk.TRAFFIC], originals[walk.CRAZY_PAVING]),
                          eye[:2], z=eye[2])
        feet[key] = {"eye": eye, "look_at": pose[1], "lens_mm": pose[2], "foot_z": ground,
                     "height_m": None if ground is None else eye[2] - ground}
        if ground is None or not .94 <= eye[2] - ground <= 2.08:
            raise ValueError(f"Checking eye outside the standing height band: {key}, {ground}")
    return feet


def actual_sections(scene):
    established = walk.active_originals(scene)
    placement = build.start(HERE / "桥头几何落位预审.json")
    paths = {}
    objects = {walk.cid(obj): obj for obj in scene.objects if walk.cid(obj) in walk.KINDS}
    for key in walk.PARTS:
        polyline = [Vector(xy) for xy in placement["parts"][key]["centerline"]["coordinates"]]
        entry = (polyline[0] - polyline[1]).normalized()
        exit_direction = (polyline[-1] - polyline[-2]).normalized()
        guide = [polyline[0] + entry * .64, *polyline, polyline[-1] + exit_direction * .55]
        replacement = [objects[key + "/BED"], objects[key + "/FLAGS"]]
        rows, distance = [], -.64
        for a, b in zip(guide[:-1], guide[1:]):
            span = (b - a).length
            points = max(3, round(span / .024))
            for index in range(points + 1):
                ratio = index / points
                xy = a.lerp(b, ratio)
                existing = walk.top([established[walk.BODY], established[walk.CRAZY_PAVING], established[walk.TRAFFIC]], xy)
                ground, _ = walk.ray(established[walk.TILE], xy)
                new = walk.top(replacement, xy)
                rows.append([round(distance + ratio * span, 6), existing, ground, new])
            distance += span
        paths[key] = rows
    return paths


def identify_shore_paving(scene):
    walk.rollback(scene)
    pose = build.start(build.STAGE / "工作/精修/站位初样/W10_水廊接回.json")
    camera = Matrix(pose["projection"])
    scale = 36. / pose["lens"]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    observations = []
    for y in (306, 323, 344, 369, 392, 421, 456, 486, 508):
        for x in (310, 350, 390, 425, 465, 515, 570, 620, 700, 780):
            v = Vector(((x / 836. - .5) * scale, (.5 - y / 522.) * scale * 522. / 836., -1.))
            direction = (camera.to_3x3() @ v).normalized()
            hit, point, normal, face, obj, _ = scene.ray_cast(depsgraph, camera.translation, direction, distance=160.)
            if hit:
                ast = obj.data.attributes.get("source_surface_code") if obj.type == "MESH" else None
                mat_id = obj.data.polygons[face].material_index if face >= 0 and face < len(obj.data.polygons) else None
                slot = obj.material_slots[mat_id].material.name if mat_id is not None and obj.material_slots[mat_id].material else None
                observations.append([x, y, walk.cid(obj), slot, list(point), list(normal),
                                     ast.data[face].value if ast is not None and face < len(ast.data) else None])
    build.save(build.WORK / "W10实际石面像素反投影.json", observations)


def reopen(scene):
    old = snapshot(scene)
    saved = snapshot(scene, addon=True)
    assert walk.review(scene)["passed"]
    group = next(group for group in scene.collection.children if group.get("r171_westwalk") == walk.REVISION)
    assert walk.rollback(scene)["passed"] and snapshot(scene) == old
    bpy.data.collections.remove(group)
    for obj in list(bpy.data.objects):
        if walk.cid(obj) in walk.KINDS and obj.users == 0:
            bpy.data.objects.remove(obj)
    report = walk.apply(scene)
    if not report["passed"]:
        raise ValueError(report)
    repeated = walk.apply(scene)
    before_after_originals = snapshot(scene) == old
    signed_geometry = snapshot(scene, addon=True)
    same_source_faces = signed_geometry == saved
    assert walk.rollback(scene)["passed"] and snapshot(scene) == old
    assert walk.apply(scene)["passed"] and snapshot(scene, addon=True) == signed_geometry
    proof = {"passed": report["passed"] and repeated["passed"] and same_source_faces and before_after_originals,
             "final_asset_sha256": build.sha(walk.ASSET), "local_scene_sha256": build.sha(build.LOCAL),
             "source_original_meshes_unchanged": before_after_originals, "identical_new_geometry_on_reappend": same_source_faces,
             "initial_geometry_signatures": saved,
             "reapplied_geometry_signatures": signed_geometry, "source_fingerprints": old,
             "camera": world_foot_controls(scene), "reopened": report}
    build.save(HERE / "保存重开与通行回读.json", proof)
    build.save(build.WORK / "桥头保存版纵剖读数.json", actual_sections(scene))
    if not proof["passed"]:
        raise ValueError("Saved-scene result did not match the re-appended layer")


def setup(scene):
    world = bpy.data.worlds.new("West Lake still light")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.49, .55, .65, 1.)
    bg.inputs["Strength"].default_value = .58
    scene.world = world
    sun = bpy.data.lights.new("West Lake blurred sun", "SUN")
    sun.energy, sun.angle = 1.7, radians(18.)
    lamp = bpy.data.objects.new(sun.name, sun)
    lamp.rotation_euler = (radians(17.), radians(42.), radians(34.))
    scene.collection.objects.link(lamp)
    camera = bpy.data.cameras.new("West Lake approach view")
    camera.clip_start, camera.clip_end = .055, 195.
    eye = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(eye)
    scene.camera = eye
    scene.render.engine = "CYCLES"
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    scene.render.resolution_x, scene.render.resolution_y = 800, 500
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 10
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    return eye


def render(scene, eye, name, pose):
    location, look_at, lens = pose
    eye.location = Vector(location)
    eye.rotation_euler = (Vector(look_at) - eye.location).to_track_quat("-Z", "Y").to_euler()
    eye.data.lens = lens
    scene.render.filepath = str(STILLS / f"{name}.png")
    bpy.ops.render.render(write_still=True)


def images(scene):
    STILLS.mkdir(exist_ok=True)
    eye = setup(scene)
    white = bpy.data.materials.new("West Lake signed white check")
    white.use_nodes = True
    sockets = white.node_tree.nodes.get("Principled BSDF").inputs
    sockets["Base Color"].default_value = (.55, .55, .53, 1.)
    sockets["Roughness"].default_value = .8
    scene.view_layers[0].material_override = white
    assert walk.rollback(scene)["passed"]
    render(scene, eye, "东北桥脚-原地", NORTH)
    assert walk.apply(scene)["passed"]
    render(scene, eye, "东北桥脚-接合白模", NORTH)
    scene.view_layers[0].material_override = None
    render(scene, eye, "东北桥脚-石面", NORTH)
    render(scene, eye, "东北短接湖岸-反望", EXIT)
    render(scene, eye, "西南桥脚-站坪", SOUTH)
    build.save(STILLS / "脚点和同机位.json", world_foot_controls(scene))


def junction_image(scene):
    assert walk.review(scene)["passed"]
    eye = setup(scene)
    render(scene, eye, "沿石铺看既有灰道", JUNCTION)
    build.save(STILLS / "脚点和同机位.json", world_foot_controls(scene))


if __name__ == "__main__":
    action = sys.argv[sys.argv.index("--") + 1]
    {"reopen": reopen, "images": images, "probe": identify_shore_paving, "join-image": junction_image}[action](bpy.context.scene)
