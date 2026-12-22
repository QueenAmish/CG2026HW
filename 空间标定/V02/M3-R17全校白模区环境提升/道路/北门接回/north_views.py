"""Small CPU-only stills at fixed geometry audit views. Nothing is saved to the libraries."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from north_common import HERE, ROOT_COLLECTION, SELECTION, TARGET_PBR, TARGET_WHITE, read


VIEWS={
    "广场与双面牌坊":((215.,695.,10.8),(186.,715.,6.2),39),
    "校内题额与脚点":((185.3,697.4,5.35),(187.9,713.,7.55),42),
    "珠江面题额":((193.4,733.6,6.7),(187.9,715.5,8.35),52),
    "珠江面与江岸":((188.,761.,11.2),(188.,714.3,6.1),47),
    "北界与铺面共边":((173.,637.,5.8),(188.,664.,3.),38),
    "机动车箱涵剖视":((103.,654.,2.5),(155.,656.,-.65),31),
    "步道车路与江岸分层":((276.,680.,33.),(181.,700.,1.6),41),
}


def inputs(scene,phase):
    plan=read(SELECTION)
    wanted=[row["name"] for row in plan["matching_target_names"]]
    interface=TARGET_WHITE if phase=="白模" else TARGET_PBR
    with bpy.data.libraries.load(str(interface),link=False) as (_,target):
        target.objects=wanted
    for o in target.objects:
        scene.collection.objects.link(o)


def setup(scene):
    world=bpy.data.worlds.new("北门近景光照")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.62,.72,.86,1.)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.48
    scene.world=world
    data=bpy.data.lights.new("近景阳光","SUN")
    data.energy=2.65
    data.angle=.095
    sun=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(sun)
    sun.rotation_euler=Vector((-.62,.51,-.56)).to_track_quat("-Z","Y").to_euler()
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.cycles.transmission_bounces=2
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=780
    scene.render.resolution_y=500
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    camera=bpy.data.cameras.new("北门复核")
    cam=bpy.data.objects.new(camera.name,camera)
    scene.collection.objects.link(cam)
    scene.camera=cam
    return cam


def render(scene,phase,views):
    inputs(scene,phase)
    cam=setup(scene)
    output=HERE/"复核图"/phase
    output.mkdir(parents=True,exist_ok=True)
    ext=scene.collection.children[ROOT_COLLECTION]
    for title in views:
        eye,focus,lens=VIEWS[title]
        cam.location=eye
        cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.lens=lens
        scene.render.filepath=str(output/(title+".png"))
        bpy.ops.render.render(write_still=True)
        if phase=="白模" and title=="北界与铺面共边":
            ext.hide_render=True
            scene.render.filepath=str(output/(title+"_接回前.png"))
            bpy.ops.render.render(write_still=True)
            ext.hide_render=False


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    render(bpy.context.scene,args[0],args[1:] or list(VIEWS))
