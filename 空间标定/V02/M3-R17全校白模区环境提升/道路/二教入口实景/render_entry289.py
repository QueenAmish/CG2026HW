"""Reopen and photograph the local N14 entry, using the original camera and a junction detail."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from entry289_data import FILE,FINAL,HERE,N14,WHITE,read,sha,write,xy


def create_camera(scene):
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=6
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=828
    scene.render.resolution_y=518
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.world=bpy.data.worlds.new("N14 西广场阴晴天光")
    scene.world.use_nodes=True
    tree=scene.world.node_tree
    sky=tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type="HOSEK_WILKIE"
    sky.sun_direction=(-.58,-.24,.778)
    tree.links.new(sky.outputs["Color"],tree.nodes.get("Background").inputs["Color"])
    tree.nodes.get("Background").inputs["Strength"].default_value=.68
    sun=bpy.data.lights.new("西广场软侧光","SUN")
    sun.energy=2.04
    sun.angle=radians(14)
    o=bpy.data.objects.new("西广场软侧光",sun)
    scene.collection.objects.link(o)
    o.rotation_euler=(radians(26),radians(-31),radians(-11))
    data=bpy.data.cameras.new("N14 exact projection")
    data.sensor_width=36.
    data.clip_end=330
    ob=bpy.data.objects.new("N14 exact projection",data)
    scene.collection.objects.link(ob)
    scene.camera=ob
    return ob


def main(stage,views):
    src={"原样":FILE,"白模":WHITE,"实景":FINAL}[stage]
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    camera=create_camera(scene)
    pose=read(N14)
    directory=HERE/"同机位核图"/stage
    directory.mkdir(parents=True,exist_ok=True)
    report=[]
    for view in views:
        if view=="N14原站位":
            camera.matrix_world=Matrix(pose["projection"])
            camera.data.lens=pose["lens"]
        else:
            a,b,h,target_u,target_v,target_z,lens=(10.70,33.04,8.70,16.30,32.77,7.87,49.)
            eye=Vector((*xy(a,b),h))
            target=Vector((*xy(target_u,target_v),target_z))
            camera.location=eye
            camera.rotation_euler=(target-eye).to_track_quat("-Z","Y").to_euler()
            camera.data.lens=lens
        scene.view_layers[0].update()
        scene.render.filepath=str(directory/(view+".png"))
        bpy.ops.render.render(write_still=True)
        report.append({"view":view,"world_camera":[list(r) for r in camera.matrix_world],
                       "focal_length_mm":camera.data.lens})
    write(directory/"站位与签名.json",{"asset_sha256":sha(src),"views":report,"width_px":828,"height_px":518})


if __name__=="__main__":
    stage,*argv=sys.argv[sys.argv.index("--")+1:]
    main(stage,argv or ["N14原站位","坡道和楼梯贴接"])
