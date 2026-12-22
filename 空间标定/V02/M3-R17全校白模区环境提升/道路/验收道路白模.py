"""Save the reviewed road layer and independently check it in the reopened scene."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import routes17


SAVED = HERE / "R17道路白模.blend"
MATERIAL_SAVED = HERE / "R17道路与水面材质复核.blend"
CAMERAS = {
    "中轴东线眼高": ((109.3, 160.0, 20.15), (112.0, 176.0, 18.9), 42.),
    "园东路车行接续": ((600.2, -42.5, 18.1), (596.7, -28.0, 15.75), 35.),
    "园东路与支路顶视": ((597.6, -30.0, 44.5), (597.6, -30.0, 15.35), 26.),
    "园东湖岸脚眼高": ((590.7, -79.5, 18.7), (581.5, -84.3, 16.30), 41.),
    "园东湖压顶末端": ((582.4, -78.8, 17.9), (575.2, -80.0, 16.21), 45.),
    "园西湖过桥侧视": ((-505.7, -363.5, 17.9), (-464.5, -384.6, 13.6), 43.),
    "园西湖北岸桥台": ((-454.0, -365.0, 15.25), (-459.1, -374.5, 14.0), 48.),
    "园西湖南岸桥台": ((-474.2, -402.1, 14.8), (-470.0, -394.6, 13.7), 45.),
    "园西湖拱脚低视": ((-480.0, -376.0, 13.38), (-464.5, -384.5, 13.6), 54.),
    "逸仙路南段原排水口": ((-44.2, -519.0, 17.43), (-46.6, -515.99, 16.27), 43.),
}


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def inspection_camera(scene, key):
    name = f"R17 路面审核 · {key}"
    obj = bpy.data.objects.get(name)
    if obj is None:
        data = bpy.data.cameras.new(name)
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
    loc, look_at, lens = CAMERAS[key]
    obj.location = loc
    obj.rotation_euler = (Vector(look_at) - obj.location).to_track_quat("-Z", "Y").to_euler()
    if key.endswith("顶视") or key == "园西湖过桥侧视":
        obj.data.type = "ORTHO"
        obj.data.ortho_scale = lens
    else:
        obj.data.type = "PERSP"
        obj.data.lens = lens
    obj.data.clip_end = 250
    return obj


def style(scene):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    settings = scene.display.shading
    settings.light = "STUDIO"
    settings.color_type = "MATERIAL"
    settings.show_shadows = False
    settings.show_cavity = True
    settings.cavity_type = "BOTH"
    settings.background_type = "WORLD"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("R17 白模背景")
    scene.world.color = (.16, .17, .17)


def stills(scene, prefix, keys):
    folder = HERE / "白模静态核图"
    folder.mkdir(exist_ok=True)
    style(scene)
    for key in keys:
        scene.camera = inspection_camera(scene, key)
        scene.render.filepath = str(folder / f"{prefix}_{key}.png")
        bpy.ops.render.render(write_still=True)


def build(scene):
    for key in CAMERAS:
        inspection_camera(scene, key)
    stills(scene, "R09", [*list(CAMERAS)[:3], "园西湖过桥侧视"])
    stats = routes17.apply_geometry(scene)
    bpy.context.view_layer.update()
    confirmation = routes17.review_geometry(scene)
    write(HERE / "R17道路白模装配复核.json", {"build": stats, "review": confirmation})
    if not confirmation["passed"]:
        raise RuntimeError("R17 道路白模装配检查失败")
    scene.camera = inspection_camera(scene, "中轴东线眼高")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(SAVED), compress=True)


def reopen(scene, with_stills=True):
    confirmation = routes17.review_geometry(scene)
    write(HERE / "R17道路白模保存版回读.json", confirmation)
    if not confirmation["passed"]:
        raise RuntimeError("R17 道路白模保存版回读失败")
    if with_stills:
        stills(scene, "R17", CAMERAS)


def finish(scene):
    baseline = routes17.review_geometry(scene)
    if not baseline["passed"]:
        raise RuntimeError("保存的道路白模未通过几何回读")
    assignment = routes17.apply(scene)
    result = routes17.review(scene)
    write(HERE / "R17道路与水面材质装配复核.json", {"assignment": assignment, "review": result})
    if not result["passed"]:
        raise RuntimeError("道路材质装配未通过原槽检查")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(MATERIAL_SAVED), compress=True)


def finish_verify(scene):
    result = routes17.review(scene)
    structure = routes17.review_geometry(scene)
    write(HERE / "R17道路与水面材质保存版回读.json", {"materials": result, "geometry": structure})
    if not result["passed"] or not structure["passed"]:
        raise RuntimeError("道路材质保存版回读失败")


def finish_stills(scene):
    finish_verify(scene)
    folder = HERE / "道路与水面静态核图"
    folder.mkdir(exist_ok=True)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 840
    scene.render.resolution_y = 560
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    world = bpy.data.worlds.new("道路材质复核用天空")
    if world.node_tree is None:
        world.use_nodes = True
    background = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs["Color"].default_value = (.64, .73, .86, 1.)
    background.inputs["Strength"].default_value = .38
    scene.world = world
    sun = bpy.data.lights.new("道路材质复核日光", "SUN")
    sun.energy = 2.0
    sun.angle = .06
    daylight = bpy.data.objects.new(sun.name, sun)
    scene.collection.objects.link(daylight)
    daylight.rotation_euler = Vector((-.35, .42, -.835)).to_track_quat("-Z", "Y").to_euler()
    for key in ("中轴东线眼高", "园东路车行接续", "园东湖岸脚眼高", "园西湖拱脚低视"):
        scene.camera = inspection_camera(scene, key)
        scene.render.filepath = str(folder / f"R17_{key}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    [phase] = sys.argv[sys.argv.index("--") + 1:]
    if phase == "build":
        build(bpy.context.scene)
    elif phase in {"reopen", "verify"}:
        reopen(bpy.context.scene, with_stills=phase=="reopen")
    elif phase == "finish":
        finish(bpy.context.scene)
    elif phase == "finish-verify":
        finish_verify(bpy.context.scene)
    elif phase == "finish-stills":
        finish_stills(bpy.context.scene)
    else:
        raise ValueError(f"未知复核阶段 {phase}")
