"""保存、重读并拍摄广寒宫下檐边缘的局部白模试件。"""

import argparse
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fabric17 import controls
from pieces17 import apply_white, review_white
from supplement114 import CID, GROUP, PARENT, GuanghanAxes
from 复验构造接口 import open_assets
from 节点保存网格 import cut_at_u, file_sha


OUTPUT = HERE / "广寒宫下檐构造"
WORKSPACE = HERE.parents[3]


def locate_near_view(scene, coordinates):
    axes = GuanghanAxes()
    u, v, z = coordinates
    data = bpy.data.cameras.new("北檐边剖接")
    data.type = "ORTHO"
    data.ortho_scale = 2.05
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    camera.location = axes.world((u + 1.1, v + 3.7, z - 1.12))
    interest = axes.world((u, v, z - .13))
    camera.rotation_euler = (interest - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    for name, direction, watts in (("檐外主光", (-1.8, 2.8, 3.4), 190), ("檐底返光", (1.5, 1.6, -1.8), 52)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy = watts
        light.size = 3.0
        ob = bpy.data.objects.new(name, light)
        scene.collection.objects.link(ob)
        ob.location = axes.world(tuple(a + b for a, b in zip(coordinates, direction, strict=True)))
        ob.rotation_euler = (interest - ob.location).to_track_quat("-Z", "Y").to_euler()
    scene.world = bpy.data.worlds.new("R17 檐底诊断天光")
    if scene.world.node_tree is None:
        scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = .40
    mat = bpy.data.materials.new("R17 局部中性白模")
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (.57, .57, .57, 1.0)
    bsdf.inputs["Roughness"].default_value = .83
    scene.view_layers[0].material_override = mat
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = False
    scene.render.resolution_x = 810
    scene.render.resolution_y = 580
    scene.render.resolution_percentage = 100
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3


def section(scene, at):
    u, v, z = at
    axes = GuanghanAxes()
    marker = ("roof.lower_eaves.north.roof", "roof.lower_cornice.north.stone_light", CID)
    lookup = {obj.get("component_id"): obj for obj in scene.objects}
    return {"axis_u_m": u, "center": at,
            "curves": {key: cut_at_u(lookup[key], axes.local, u, (v - .32, v + .14)) for key in marker}}


def draw(scene):
    group = bpy.data.collections[GROUP]
    files = []
    for revision in ("before", "after"):
        group.hide_render = revision == "before"
        path = OUTPUT / f"north_eave_{revision}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        files.append(path.name)
    group.hide_render = False
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draw", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    code = "000114"
    asset = controls()[code]
    source = WORKSPACE / asset["r09_asset"]
    if file_sha(source) != asset["r09_asset_sha256"]:
        raise ValueError("R09 母件指纹不符")
    scene, _ = open_assets(source, [PARENT])
    review = apply_white(scene, code)
    possible = [row for row in review["contacts"] if row["side"] == "north" and row["original_eave_gap"]]
    at = min((row["local_eave_xyz"] for row in possible), key=lambda p: abs(p[0] - 4.5))
    if args.draw:
        locate_near_view(scene, at)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    trial = OUTPUT / "广寒宫下檐_独立试件.blend"
    patch = OUTPUT / "广寒宫下檐_补件.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(trial), compress=True)
    bpy.data.libraries.write(str(patch), {bpy.data.collections[GROUP]}, compress=True, fake_user=True)
    bpy.ops.wm.open_mainfile(filepath=str(trial), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    result = review_white(scene, code)
    result["trial_sha256"], result["patch_sha256"] = file_sha(trial), file_sha(patch)
    result["views"] = draw(scene) if args.draw and result["passed"] else []
    (OUTPUT / "保存回读.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUTPUT / "下檐朝北局部剖面.json").write_text(json.dumps(section(scene, at), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not result["passed"]:
        raise ValueError("广寒宫檐缘补件回读未通过")


if __name__ == "__main__":
    main()
