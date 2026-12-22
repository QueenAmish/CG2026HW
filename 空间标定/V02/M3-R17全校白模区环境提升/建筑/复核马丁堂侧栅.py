"""构建和重读马丁堂侧栅独立小库，生成小尺寸中性同机位比较。"""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fabric17 import controls, signature
from supplement004 import GROUP, PARENT, PREFIX, MartinAxes, apply, review_points


WORKSPACE = HERE.parents[3]
OUTPUT = HERE / "马丁堂南门侧栅"


def digest(file):
    with file.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def objects(exterior):
    return [ob for ob in exterior.all_objects if ob.type == "MESH" and not str(ob.get("component_id", "")).startswith(PREFIX)]


def views(scene):
    axes = MartinAxes()
    group = bpy.data.collections.new("R17 · 仅南门比较相机与灯光")
    scene.collection.children.link(group)
    for name, point, target, size in (("door", (0, -7.2, 22.11), (0, 1.56, 22.11), 4.75),
                                      ("fixed_panel", (3.25, -6.9, 22.18), (1.10, 1.61, 21.78), 2.31)):
        data = bpy.data.cameras.new(name)
        data.type = "ORTHO"
        data.ortho_scale = size
        ob = bpy.data.objects.new(name, data)
        group.objects.link(ob)
        ob.location = axes.world(point)
        ob.rotation_euler = (axes.world(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = ob
    for name, point, size, power in (("soft_key", (-8, -8.3, 27), 10., 1550.),
                                    ("side_fill", (5, -5.4, 25.2), 5., 380.)):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.shape = "DISK"
        data.size = size
        ob = bpy.data.objects.new(name, data)
        group.objects.link(ob)
        ob.location = axes.world(point)
        ob.rotation_euler = (axes.world((0, 1.55, 22.1)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    scene.world = bpy.data.worlds.new("R17 南门中性天光")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .46
    white = bpy.data.materials.new("R17 南门中性诊断")
    surface = white.node_tree.nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = (.58, .58, .58, 1.)
    surface.inputs["Roughness"].default_value = .82
    scene.view_layers[0].material_override = white
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 810
    scene.render.resolution_y = 635


def draw(scene, group):
    names = []
    for angle in ("door", "fixed_panel"):
        scene.camera = bpy.data.objects[angle]
        for stage in ("before", "after"):
            group.hide_render = stage == "before"
            name = f"{angle}_{stage}.png"
            scene.render.filepath = str(OUTPUT / name)
            bpy.ops.render.render(write_still=True)
            names.append(name)
    group.hide_render = False
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draw", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    record = controls()["000004"]
    source = WORKSPACE / record["r09_asset"]
    if digest(source) != record["r09_asset_sha256"]:
        raise ValueError("R09 母件指纹不符")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(source), link=False) as (_, selected):
        selected.collections = [PARENT]
    exterior = selected.collections[0]
    scene = bpy.context.scene
    scene.collection.children.link(exterior)
    bpy.context.view_layer.update()
    before = signature(objects(exterior))
    group = apply(scene)
    if args.draw:
        views(scene)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    trial = OUTPUT / "马丁堂南门_独立试件.blend"
    patch = OUTPUT / "马丁堂南门_补件.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(trial), compress=True)
    bpy.data.libraries.write(str(patch), {group}, compress=True, fake_user=True)
    bpy.ops.wm.open_mainfile(filepath=str(trial), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    exterior = bpy.data.collections[PARENT]
    group = bpy.data.collections[GROUP]
    after = signature(objects(exterior))
    mesh_stats, notes = review_points(exterior, group)
    unchanged = before == after and digest(source) == record["r09_asset_sha256"]
    passed = unchanged and len(mesh_stats) == 2 and len(notes) == 12 and all(
        item["overlap_m"] is not None and item["overlap_m"] >= .012 for item in notes
    ) and all(
        item["closed"] and item["minimum_distance_from_central_axis_m"] >= 1.01
        and item["glass_minimum_clearance_m"] > .03 for item in mesh_stats
    )
    result = {"passed": passed, "r09_source_unchanged": unchanged, "source_sha256": digest(source),
              "geometry_slot_hash_before": list(before), "geometry_slot_hash_after": list(after),
              "trial_sha256": digest(trial), "patch_sha256": digest(patch), "guards": mesh_stats,
              "fixed_jamb_support": notes, "views": []}
    if args.draw and passed:
        result["views"] = draw(scene, group)
    (OUTPUT / "保存回读.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not passed:
        raise ValueError("马丁堂侧栅支承或净空未通过")


if __name__ == "__main__":
    main()
