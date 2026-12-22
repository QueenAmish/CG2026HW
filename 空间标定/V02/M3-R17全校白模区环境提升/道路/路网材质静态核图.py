"""Single-process CPU previews from the reopened road-material environment."""

import json
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
READBACK=HERE/"接合路网材质保存版回读.json"
TARGET=HERE/"接合路网材质.blend"
OUTPUT=HERE/"路网材质静态核图"
CAMERAS={
    "一教西阶压边":((127.87,264.03,18.34),(131.38,266.41,17.32),40.,None),
    "一教灰缝与托面":((129.86,265.48,18.02),(131.20,266.62,17.23),48.,None),
    "逸仙路景观石材":((106.45,155.14,20.16),(111.90,178.04,18.67),35.,None),
    "园东路车道接续":((600.2,-42.5,18.2),(596.7,-28.0,15.5),33.,None),
    "园东湖石岸与水面":((590.6,-80.1,18.38),(581.5,-84.3,16.14),39.,None),
    "园西湖石桥与水面":((-490.1,-370.8,15.0),(-464.5,-384.6,13.28),47.,None),
}


def environment_only_context(scene):
    ids={str(o.get("part_id",""))[-6:] for o in scene.objects if o.get("part_id")}
    if "000291" not in ids:
        path=ROOT/"预审白模库"/"000291.blend"
        if path.exists():
            with bpy.data.libraries.load(str(path),link=False) as (available,selected):
                if "Exterior_000291" in available.collections:
                    selected.collections=["Exterior_000291"]
            for group in selected.collections:
                scene.collection.children.link(group)
    for material in bpy.data.materials:
        if not material.name.startswith("全校 · "):
            continue
        if material.node_tree is None:
            material.use_nodes=True
        nodes=material.node_tree.nodes
        shader=next((node for node in nodes if node.type=="BSDF_PRINCIPLED"),None)
        if shader is not None and not shader.inputs["Base Color"].is_linked:
            shader.inputs["Base Color"].default_value=material.diffuse_color


def set_world(scene):
    for old_light in [ob for ob in scene.objects if ob.type=="LIGHT"]:
        old_light.hide_render=True
    world=bpy.data.worlds.new("R17 路材验证 · 日间天空")
    if world.node_tree is None:
        world.use_nodes=True
    nodes,links=world.node_tree.nodes,world.node_tree.links
    background=next(node for node in nodes if node.type=="BACKGROUND")
    sky=nodes.new("ShaderNodeTexSky")
    modes={element.identifier for element in sky.bl_rna.properties["sky_type"].enum_items}
    possible=next((mode for mode in ("MULTIPLE_SCATTERING","NISHITA","HOSEK_WILKIE") if mode in modes),None)
    if possible:
        sky.sky_type=possible
    if hasattr(sky,"sun_elevation"):
        sky.sun_elevation=radians(39.)
        sky.sun_rotation=radians(146.)
        sky.sun_disc=False
    background.inputs["Strength"].default_value=.065
    links.new(sky.outputs["Color"],background.inputs["Color"])
    scene.world=world
    sun=bpy.data.lights.new("R17 路材核图日光","SUN")
    sun.energy=2.05
    sun.color=(1.,.92,.83)
    sun.angle=.085
    emitter=bpy.data.objects.new(sun.name,sun)
    scene.collection.objects.link(emitter)
    emitter.rotation_euler=Vector((.43,.34,-.835)).to_track_quat("-Z","Y").to_euler()


def set_camera(scene,key):
    loc,target,lens,orthographic=CAMERAS[key]
    eye=Vector(loc)
    camera_data=bpy.data.cameras.new(key)
    camera_data.lens=lens
    camera_data.clip_start=.035
    camera_data.clip_end=1800.
    if orthographic:
        camera_data.type="ORTHO"
        camera_data.ortho_scale=orthographic
    camera=bpy.data.objects.new(key,camera_data)
    scene.collection.objects.link(camera)
    camera.location=eye
    camera.rotation_euler=(Vector(target)-eye).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera


def run(requested):
    if Path(bpy.data.filepath).resolve()!=TARGET.resolve() or not json.loads(READBACK.read_bytes())["passed"]:
        raise ValueError("需打开重开验收已通过的接合路网材质场景")
    scene=bpy.context.scene
    environment_only_context(scene)
    set_world(scene)
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=15
    scene.cycles.use_denoising=True
    scene.render.resolution_x=960
    scene.render.resolution_y=630
    scene.render.resolution_percentage=100
    scene.render.film_transparent=False
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=-.26
    try:
        scene.view_settings.look="AgX - Medium High Contrast"
    except TypeError:
        pass
    OUTPUT.mkdir(exist_ok=True)
    for key in requested or CAMERAS:
        set_camera(scene,key)
        scene.render.filepath=str(OUTPUT/(key+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    run(sys.argv[sys.argv.index("--")+1:])
