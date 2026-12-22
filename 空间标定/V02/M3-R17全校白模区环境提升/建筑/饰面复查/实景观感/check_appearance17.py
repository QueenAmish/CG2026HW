"""Compare supported façade optics in a fixed, single-building, signed-scene copy."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[2]
PREVIOUS = HERE.parent
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(PREVIOUS))
sys.path.insert(0, str(PREVIOUS / "门前接缝"))
sys.path.insert(0, str(HERE))

import director17 as director
from appearance17 import apply, component, existing_surface, materials_for, review, STAMP
from audit_appearance17 import read
from check_finish17 import invariants
from entrance_overlap17 import apply as repair_contact
from finish_review17 import apply as previous_finish
from inspect_area17 import camera, shotlist


OUT = HERE / "同向小样"
SOURCE = STAGE / "建筑/材质库"
VIEWS = {
    "000010": ("WU-E", (69., 343., 108., 400.)),
    "000091": ("H06", (120., -120., 177., -88.)),
    "000129": ("H04", (13., -159., 47., -109.)),
    "000283": ("D06", (635., 303., 685., 334.)),
    "000289": ("N14", (165., 435., 215., 477.)),
}


def digest(path):
    with path.open("rb") as r:
        return file_digest(r, "sha256").hexdigest()


def camera_for(scene, code, view):
    if code != "000010":
        return camera(scene, view, shotlist()[view])
    # The east door and long window rebates establish the published entrance direction.
    cam_data = bpy.data.cameras.new("吴馆东入口对照")
    obj = bpy.data.objects.new("WU-E_伍舜德图书馆东门", cam_data)
    scene.collection.objects.link(obj)
    obj.location = (104.9, 374.2, 12.48)
    obj.rotation_euler = (Vector((82.8, 368.8, 18.6)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens, cam_data.clip_start, cam_data.clip_end = 28., .05, 200.
    scene.camera = obj
    bpy.context.view_layer.update()
    return obj


def visible_box(row, box):
    if not row:
        return False
    a, b = row
    return a[0] <= box[2] and b[0] >= box[0] and a[1] <= box[3] and b[1] >= box[1]


def append(scene, path, names, group=None):
    with bpy.data.libraries.load(str(path), link=False) as (available, selected):
        selected.objects = sorted(names & set(available.objects))
    target = scene.collection
    if group:
        target = bpy.data.collections.new(group)
        scene.collection.children.link(target)
    for obj in selected.objects:
        if obj is not None:
            target.objects.link(obj)
    return target


def local_dorm(scene, path, box):
    indexes = read(STAGE / "工作/外观构件索引.json.gz")["000283"]
    near = {r["name"] for r in indexes if not r.get("hidden") and visible_box(r.get("bounds"), box)
            and r["bounds"][0][2] < 23.0}
    append(scene, path, near, "Exterior_000283")
    room = read(STAGE / "装配/构件定位/000283.json.gz")["parts"]["R17_In_000283"]
    frames = {r[0] for r in room if r[7] == "L1-SOUTH-LOBBY" or
              re.search(r"^L1-(?:S-LOBBY|GROUND-LOBBY|S-ENTRY)", r[0])}
    fittings = read(STAGE / "建筑/室内照明/灯位/000283.json")["lights"]
    frames.update(r["object"] for r in fittings if r["level"] == "L1" and
                  647. < r["origin_m"][0] < 669. and 318. < r["origin_m"][1] < 331.)
    append(scene, path, frames, "Interior_000283")


def setup(code, width, preset):
    path = SOURCE / (code + ".blend")
    signed = read(SOURCE / "回读" / (code + ".json"))
    assert digest(path) == signed["library_sha256"]
    view, box = VIEWS[code]
    if code == "000283":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        local_dorm(scene, path, box)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
    land = read(STAGE / "工作/环境构件索引.json.gz")
    named = {r["name"] for r in land if r["kind"] == "MESH" and r["visible"] and
             r["id"].startswith(("CAMPUS/TERRAIN/", "CAMPUS/PAVE/", "CAMPUS/R05/", "CAMPUS/R17/EXTRA/"))
             and visible_box(r.get("bounds"), box)}
    append(scene, director.LAND, named, "同向样张局部场地")
    scene.view_layers[0].update()
    cam = camera_for(scene, code, view)
    if code in {"000091", "000283"}:
        optical = previous_finish(scene, code)
        assert optical["passed"]
        if code == "000283":
            assert repair_contact(scene, code)["passed"]
    director.sky17.install(scene)
    director.import_groups(scene, director.SKY, [director.GROUP], world=True)
    director.sky17.exposure(scene)
    scene[director.indoor17.CAMERA_SWITCH] = 1
    lighting = director.indoor17.apply(scene, [code])
    director.sky17.look(scene, preset, .139)
    scene.camera = cam
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 7
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .055
    scene.cycles.sample_clamp_indirect = 7.
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * .625)
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_persistent_data = False
    scene.view_layers[0].update()
    return (scene, view, signed["library_sha256"], lighting, len(named))


def render(scene, path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return digest(path)


def shader_state(scene, code):
    rows = {}
    for obj in materials_for(scene, code):
        for slot in obj.material_slots:
            m = slot.material
            if m is None or not m.get(STAMP) or m.name in rows:
                continue
            _, active = existing_surface(m)
            lookup = [node for node in m.node_tree.nodes if node.type == "GROUP" and node.inputs.get("Micro Relief m")]
            roughness = active.inputs["Roughness"]
            rows[m.name] = {
                "source": m["r17_appearance_source_name"],
                "scope": m["r17_appearance_scope"],
                "surface": active.type,
                "transmission": active.inputs["Transmission Weight"].default_value,
                "roughness": ([a.from_node.type for a in roughness.links] if roughness.is_linked else roughness.default_value),
                "base": ([a.from_node.type for a in active.inputs["Base Color"].links] or list(active.inputs["Base Color"].default_value)),
                "retained_original_surface_group": len(lookup),
                "local_weather_nodes": len([n for n in m.node_tree.nodes if n.label.startswith("按踏面")]),
            }
    return rows


def inspect(code, width, period, no_render):
    OUT.mkdir(exist_ok=True)
    module_sha = digest(HERE / "appearance17.py")
    s, view, sig, lights, ground = setup(code, width, period)
    name = f"{view}-时段{period}"
    original, prior_slots = invariants(s, code)
    cam = [list(row) for row in s.camera.matrix_world]
    before = render(s, OUT / (name + "-原有效面.png")) if not no_render else None
    edited = apply(s, code)
    assert edited["passed"] and apply(s, code) == edited
    same, changed = invariants(s, code)
    assert same == original and all(a[:2] == b[:2] for a, b in zip(prior_slots, changed, strict=True))
    shaders = shader_state(s, code)
    print(code, "verified live", edited["patched_slots"], "unique materials", len(shaders), flush=True)
    temp = OUT / (name + "-局部测试.blend")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(temp), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(temp), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    assert cam == [list(row) for row in s.camera.matrix_world]
    assert invariants(s, code) == (same, changed) and review(s, code) == edited
    assert shaders == shader_state(s, code)
    after = render(s, OUT / (name + "-局部订正.png")) if not no_render else None
    note = {
        "passed": True, "code": code, "shot": view, "period": period, "source_sha256": sig,
        "patch_sha256": module_sha, "geometry_visibility_slot_map": same,
        "source_camera": cam, "fixed_lens": s.camera.data.lens, "same_context_background_ground_pieces": ground,
        "lighting_controls": lights, "new_signatures": edited, "reopened_shader_state": shaders,
        "before_image_sha256": before, "after_image_sha256": after,
        "reopened_after_save": True, "changed_slots": sum(a != b for a, b in zip(prior_slots, changed, strict=True)),
    }
    assert module_sha == digest(HERE / "appearance17.py")
    (OUT / (name + "-复验.json")).write_text(json.dumps(note, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    temp.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--code", required=True, choices=sorted(VIEWS))
    parser.add_argument("--width", type=int, default=560)
    parser.add_argument("--period", type=int, choices=(0, 1, 2), default=0)
    parser.add_argument("--no-render", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    inspect(args.code, args.width, args.period, args.no_render)
