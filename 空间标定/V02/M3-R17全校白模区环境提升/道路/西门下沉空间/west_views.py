"""Neutral small CPU views at the same eye points before and after work."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from west_common import HERE, archive, read


def framing():
    transform=read(archive("000102")/"预审骨架.json")["transform"]
    o=np.asarray(transform["v01_origin_of_local_grid"])
    axes=np.asarray([transform["east_along_long_axis"],transform["north_inward_axis"]])
    def at(uvw):
        return (*((np.asarray(uvw[:2])@axes)+o),uvw[2])
    return {"南侧门洞人眼":(at((13.81,-6.65,15.18)),at((13.81,.99,13.78)),34.),
            "南门洞临阈近看":(at((13.81,-1.49,15.63)),at((13.81,1.71,12.71)),21.),
            "东门阶脚人眼":(at((72.16,14.46,15.20)),at((67.03,12.96,13.83)),38.),
            "705前庭待核":((-743.18,-458.14,15.36),(-735.90,-440.30,13.90),37.)}


def setup(scene):
    world=bpy.data.worlds.new("西门白模观察日光")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.63,.75,.93,1.)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.41
    scene.world=world
    sun_data=bpy.data.lights.new("西门白模阳光","SUN")
    sun_data.energy=2.80
    sun_data.angle=.105
    sunlight=bpy.data.objects.new(sun_data.name,sun_data)
    scene.collection.objects.link(sunlight)
    sunlight.rotation_euler=Vector((-.58,.45,-.65)).to_track_quat("-Z","Y").to_euler()
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=11
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=4
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=820
    scene.render.resolution_y=515
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"
    neutral=bpy.data.materials.new("入口接地中性白模")
    neutral.use_nodes=True
    shader=next(n for n in neutral.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value=(.58,.56,.51,1.)
    shader.inputs["Roughness"].default_value=.82
    scene.view_layers[0].material_override=neutral
    cam=bpy.data.cameras.new("西门验证机位")
    obj=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(obj)
    scene.camera=obj
    return obj


def render(scene,phase,labels):
    settings=framing()
    camera=setup(scene)
    out=HERE/"复核图"/phase
    out.mkdir(parents=True,exist_ok=True)
    area=bpy.data.lights.new("门洞暗部白模核对灯","AREA")
    area.energy=235.
    area.shape="DISK"
    area.size=1.3
    lamp=bpy.data.objects.new(area.name,area)
    scene.collection.objects.link(lamp)
    for label in labels or tuple(settings):
        eye,aim,focal=settings[label]
        camera.location=eye
        camera.rotation_euler=(Vector(aim)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.lens=focal
        lamp.hide_render=label!="南门洞临阈近看"
        lamp.location=Vector(eye)+Vector((0.,0.,.10))
        lamp.rotation_euler=camera.rotation_euler
        scene.render.filepath=str(out/(label+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]
    render(bpy.context.scene,args[0],args[1:])
