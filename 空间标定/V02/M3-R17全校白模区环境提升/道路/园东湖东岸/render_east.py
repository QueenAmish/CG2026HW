"""CPU stills using the E07 camera and local handover positions."""

from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_common import HERE, view
from east_lake17 import FLAG, identity


def clay(name,rgb,roughness=.81):
    result=bpy.data.materials.new(name)
    result.use_nodes=True
    shade=next(n for n in result.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    shade.inputs["Base Color"].default_value=(*rgb,1.)
    shade.inputs["Roughness"].default_value=roughness
    return result


def study_surface(scene):
    colors={"bank":(.44,.38,.30),"stone":(.62,.59,.53),"plant":(.31,.33,.21),
            "mass":(.59,.57,.51),"water":(.135,.224,.265),"R03":(.68,.64,.57)}
    mats={kind:clay("园东湖试样 · "+kind,color) for kind,color in colors.items()}
    for obj in scene.objects:
        if obj.type!="MESH" or obj.hide_render:
            continue
        feature=identity(obj)
        for slot in obj.material_slots:
            old=slot.material.name if slot.material else ""
            if feature in {"CAMPUS/TERRAIN/1/-1/2","CAMPUS/TERRAIN/2/-1/2"} or "园东湖" in old and (feature.endswith("/water") or "薄水" in old or "3cf1fe7fa" in old):
                kind="water"
            elif feature.startswith(("SYSU-SC/B3A-01/","R03-CAMPUS/")):
                kind="R03"
            else:
                kind=obj.get(FLAG,"mass")
            slot.link="OBJECT"
            slot.material=mats[kind]


def setup(scene):
    world=bpy.data.worlds.new("园东湖同机位软日光")
    world.use_nodes=True
    nodes=world.node_tree.nodes
    tree=world.node_tree
    daylight=nodes.new("ShaderNodeTexSky")
    daylight.sky_type="MULTIPLE_SCATTERING"
    daylight.sun_elevation=.91
    daylight.sun_rotation=2.44
    daylight.sun_size=.03
    daylight.sun_intensity=.65
    base=nodes.get("Background")
    tree.links.new(daylight.outputs["Color"],base.inputs["Color"])
    base.inputs["Strength"].default_value=.23
    scene.world=world
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=10
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.085
    scene.cycles.max_bounces=4
    scene.cycles.transmission_bounces=2
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=768
    scene.render.resolution_y=480
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=-.12
    cam=bpy.data.cameras.new("E07 原同址岸脚机位")
    obj=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(obj)
    scene.camera=obj
    return obj


DETAIL={"东南岸低看":((573.95,-114.52,17.52),(573.04,-110.70,16.105),36.),
        "北岸低石边":((524.22,-64.04,17.60),(525.89,-67.98,16.114),32.)}


def render(scene,phase,mode,names):
    if mode=="white":
        study_surface(scene)
    camera=setup(scene)
    target=HERE/"复核图"/phase
    target.mkdir(exist_ok=True,parents=True)
    for name in names:
        if name=="E07":
            setting=view()
            camera.matrix_world=Matrix(setting["matrix"])
            camera.data.lens=setting["lens"]
        else:
            eye,aim,focal=DETAIL[name]
            camera.location=eye
            camera.rotation_euler=(Vector(aim)-camera.location).to_track_quat("-Z","Y").to_euler()
            camera.data.lens=focal
        scene.render.filepath=str(target/(name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    phase,mode,*names=sys.argv[sys.argv.index("--")+1:]
    render(bpy.context.scene,phase,mode,names or ["E07"])
