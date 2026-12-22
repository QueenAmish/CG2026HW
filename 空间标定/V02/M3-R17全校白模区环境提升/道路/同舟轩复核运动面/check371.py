"""Verify reversible material assignment and local same-camera stills."""

from math import radians
import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit371 as audit
import finish371 as finish

WORK = HERE / "工作"
LOCAL = WORK / "371西引道局部重开.blend"
REPORT = HERE / "保存重开及还原回读.json"
WEST = ((319.2, 363.83, 11.44), (328.6, 369.3, 10.35), 34.)
ROOT = ((324.92, 365.74, 11.03), (326.84, 368.15, 9.41), 43.)


def snap(host):
    return [[index, slot.link, slot.material.name if slot.material else None] for index, slot in enumerate(host.material_slots)]


def start(scene):
    WORK.mkdir(exist_ok=True)
    audit.scope(scene, exterior=True)
    host = finish.host_in(scene)
    untouched = finish.stamp(host)
    source_slots = snap(host)
    first = finish.apply(scene)
    if not first["passed"]:
        raise ValueError(first)
    after = snap(host)
    assert [item[0] for item, other in zip(after, source_slots, strict=True) if item != other] == [13]
    assert finish.apply(scene)["rebound"] == 0 and finish.stamp(host) == untouched
    assert finish.rollback(scene)["passed"] and snap(host) == source_slots and finish.stamp(host) == untouched
    assert finish.apply(scene)["passed"] and finish.stamp(host) == untouched
    audit.save(WORK / "局部写入与撤回控制.json", {"original_slots": source_slots, "geometry_sha256": untouched,
                                             "source_sha256": audit.digest(audit.SOURCE), "review": first})
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(LOCAL), compress=True)


def reopen(scene):
    proof = audit.data_load(WORK / "局部写入与撤回控制.json")
    host = finish.host_in(scene)
    state = finish.review(scene)
    first = state["passed"] and proof["geometry_sha256"] == finish.stamp(host)
    assert first, state
    assert finish.rollback(scene)["passed"] and snap(host) == proof["original_slots"]
    after = finish.apply(scene)
    assert after["passed"] and finish.stamp(host) == proof["geometry_sha256"]
    audit.save(REPORT, {"passed": True, "source_scene_sha256": proof["source_sha256"], "local_scene_sha256": audit.digest(LOCAL),
                        "unchanged_geometry": proof["geometry_sha256"], "changed_slots": [13],
                        "all_other_slots_preserved": True, "source_restored_on_rollback": True,
                        "second_apply_changed_slots": 0, "saved_reopen": state})


def lighting(scene):
    world = bpy.data.worlds.new("371 局部复查日光")
    world.use_nodes = True
    sky = world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (.49, .55, .63, 1.)
    sky.inputs["Strength"].default_value = .49
    scene.world = world
    sun = bpy.data.lights.new("西侧斜向日光", "SUN")
    sun.energy, sun.angle = 1.65, radians(16.)
    light = bpy.data.objects.new(sun.name, sun)
    light.rotation_euler = (radians(19.), radians(-33.), radians(14.))
    scene.collection.objects.link(light)
    camera = bpy.data.cameras.new("371 西侧地面复核")
    camera.clip_start = .053
    eye = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(eye)
    scene.camera = eye
    scene.render.engine = "CYCLES"
    scene.render.threads_mode, scene.render.threads = "FIXED", 3
    scene.render.resolution_x, scene.render.resolution_y = 760, 475
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 10
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    return eye


def render(scene, eye, pose, name):
    camera, aim, lens = pose
    eye.location = Vector(camera)
    eye.rotation_euler = (Vector(aim) - eye.location).to_track_quat("-Z", "Y").to_euler()
    eye.data.lens = lens
    scene.render.filepath = str(HERE / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def images(scene):
    eye = lighting(scene)
    assert finish.rollback(scene)["passed"]
    render(scene, eye, WEST, "西引道原来着色")
    assert finish.apply(scene)["passed"]
    render(scene, eye, WEST, "西引道草土恢复")
    render(scene, eye, ROOT, "24460原位根颈与通道")


def foreground(scene):
    """Separate the actual visible hard path from the terrain supporting it."""
    part_file = audit.STAGE / "实景精修/装配/构件定位/000274.json.gz"
    with gzip.open(part_file, "rt", encoding="utf8") as stream:
        index = json.load(stream)["parts"]["R17_Out_000274"]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    scene.view_layers[0].update()
    hits = []
    root_xy = finish.ROOT
    for dx, dy in ((0., 0.), (.08, -.10), (-.08, .10), (.18, -.11), (-.18, .11)):
        start = Vector((root_xy[0] + dx, root_xy[1] + dy, 10.2))
        present, point, normal, face, obj, _ = scene.ray_cast(depsgraph, start, Vector((0., 0., -1.)), distance=3.)
        if present:
            match = next((row[0] for row in index if row[2] == obj.name and row[5] <= face < row[5] + row[6]), None)
            material = obj.material_slots[obj.data.polygons[face].material_index].material
            hits.append({"view": "root vertical", "world": list(point), "face": face, "obj": audit.cid(obj),
                         "building_component": match, "material": None if material is None else material.name})
    for view, pose, pixels in (("west", WEST, [(465, 283), (470, 313), (443, 321), (492, 347), (450, 360),
                                               (413, 379), (407, 440), (326, 398), (575, 283)]),
                               ("root", ROOT, [(470, 271), (420, 277), (451, 310), (245, 255), (511, 358)])):
        eye, aim, focal = pose
        orient = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y")
        for x, y in pixels:
            dx, dy = (x / 760. - .5) * 36. / focal, (.5 - y / 475.) * 36. / focal * 475. / 760.
            direction = orient @ Vector((dx, dy, -1.))
            present, point, normal, face, obj, _ = scene.ray_cast(depsgraph, Vector(eye), direction.normalized(), distance=40.)
            if not present:
                continue
            match = next((row[0] for row in index if row[2] == obj.name and row[5] <= face < row[5] + row[6]), None)
            material = obj.material_slots[obj.data.polygons[face].material_index].material
            hits.append({"view": view, "pixel": [x, y], "world": list(point), "face": face,
                         "obj": audit.cid(obj), "building_component": match,
                         "material": None if material is None else material.name})
    audit.save(WORK / "亮色引道首击分辨.json", hits)


if __name__ == "__main__":
    phase = sys.argv[sys.argv.index("--") + 1]
    {"start": start, "reopen": reopen, "images": images, "foreground": foreground}[phase](bpy.context.scene)
