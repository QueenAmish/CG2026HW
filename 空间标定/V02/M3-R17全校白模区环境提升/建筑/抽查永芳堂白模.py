"""对读已保存的原白模和东檐修订白模，另摄四层室内接点。"""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from 应用建筑材质 import digest, reopen_current_library
from 抽查建筑材质 import set_view
from 永芳堂东檐修订 import Frame, NAMES, OUT, ROOT


def local_room(path):
    reopen_current_library(path, NAMES)
    axes = Frame()
    chosen = set()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        extent = [axes.local(obj.matrix_world @ Vector(point)) for point in obj.bound_box]
        if all(max(p[i] for p in extent) > lo and min(p[i] for p in extent) < hi
               for i, (lo, hi) in enumerate(((27.0, 36.65), (-11.3, 3.1), (27.32, 34.1)))):
            chosen.add(obj.name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(path), link=False) as (available, selected):
        selected.objects = sorted(chosen.intersection(available.objects))
    for obj in selected.objects:
        scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return scene


def exterior(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(path), link=False) as (_, selected):
        selected.collections = [NAMES[0]]
    scene.collection.children.link(selected.collections[0])
    bpy.context.view_layer.update()
    return scene


def room_view(scene):
    axes = Frame()
    eye = axes.world(31.70, -3.80, 28.91)
    target = axes.world(35.71, -6.50, 30.06)
    scene.camera.location = eye
    scene.camera.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.type = "PERSP"
    scene.camera.data.lens = 20
    for position, power in (((32.15, -4.95, 30.46), 220.), ((34.25, -6.95, 30.45), 125.)):
        lamp = bpy.data.lights.new("L4 白模顶缝复核天光", "AREA")
        lamp.energy = power
        lamp.size = 1.25
        light = bpy.data.objects.new(lamp.name, lamp)
        scene.collection.objects.link(light)
        light.location = axes.world(*position)
        light.rotation_euler = (target - light.location).to_track_quat("-Z", "Y").to_euler()
    return {"eye": list(eye), "target": list(target), "lens": 20, "inside": True}


def render(label, model):
    room = label == "室内425墙顶"
    scene = local_room(model) if room else exterior(model)
    camera = set_view(scene, "000136", "yongfang_east")
    if room:
        camera = room_view(scene)
    neutral = bpy.data.materials.new("白模复核 · 中性表面")
    neutral.use_nodes = True
    principled = neutral.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = (.61, .61, .61, 1.)
    principled.inputs["Roughness"].default_value = .76
    scene.view_layers[0].material_override = neutral
    scene.render.resolution_x, scene.render.resolution_y = 790, 590
    scene.render.filepath = str(OUT / f"000136_{label}.png")
    bpy.ops.render.render(write_still=True)
    result = {"model_sha256": digest(model), "png_sha256": digest(Path(scene.render.filepath)), "camera": camera}
    (OUT / f"000136_{label}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run = sys.argv[sys.argv.index("--") + 1:]
    names = {"原白模东向": ROOT, "修订白模东向": OUT / "000136.blend", "室内425墙顶": OUT / "000136.blend"}
    for name in run:
        render(name, names[name])
