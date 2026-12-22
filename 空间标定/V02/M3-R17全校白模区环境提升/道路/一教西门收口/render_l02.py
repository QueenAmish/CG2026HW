"""Fixed L25 photo registration and L02 pedestrian still checks from the local saved scenes."""

from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from l02_data import AS_IS,FINAL,HERE,POSE,R17,read,sha,write
from l02_finish import from_suz


def run(stage,shots):
    path=FINAL if stage=="新阶" else AS_IS
    bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=5
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_percentage=100
    scene.render.resolution_x=900
    scene.render.resolution_y=598
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.world=bpy.data.worlds.new("L25 位暖侧天光")
    scene.world.use_nodes=True
    nt=scene.world.node_tree
    sky=nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type="HOSEK_WILKIE"
    sky.sun_direction=(-.58,.36,.73)
    nt.links.new(sky.outputs["Color"],nt.nodes.get("Background").inputs["Color"])
    nt.nodes.get("Background").inputs["Strength"].default_value=.75
    sun=bpy.data.lights.new("侧向漫日光","SUN")
    sun.energy=1.65
    sun.angle=radians(13)
    ob=bpy.data.objects.new("侧向漫日光",sun)
    scene.collection.objects.link(ob)
    ob.rotation_euler=(radians(-31),radians(-35),radians(18))
    cam=bpy.data.cameras.new("L02 L25 same projection")
    cam.sensor_width=36.
    cam.clip_end=360.
    camera=bpy.data.objects.new("L02 L25 same projection",cam)
    scene.collection.objects.link(camera)
    scene.camera=camera
    folder=HERE/"静态复核"/stage
    folder.mkdir(parents=True,exist_ok=True)
    data={}
    for case in shots:
        if case in ("L25","L02"):
            pose=read(R17/"工作/精修/站位初样/L25_原位退回.json") if case=="L25" else read(POSE)
            camera.matrix_world=Matrix(pose["projection"])
            cam.lens=pose["lens"]
            scene.render.resolution_x,scene.render.resolution_y=(900,598) if case=="L25" else (912,570)
        else:
            camera.location=from_suz(.9,-4.7,18.65)
            location=from_suz(-2.9,.15,17.33)
            camera.rotation_euler=(location-camera.location).to_track_quat("-Z","Y").to_euler()
            cam.lens=39
            scene.render.resolution_x,scene.render.resolution_y=900,598
        scene.view_layers[0].update()
        data[case]={"matrix":[list(row) for row in camera.matrix_world],"lens":cam.lens}
        scene.render.filepath=str(folder/(case+".png"))
        bpy.ops.render.render(write_still=True)
    write(folder/"核图站位.json",{"source_sha256":sha(path),"positions":data})


if __name__=="__main__":
    stage,*shots=sys.argv[sys.argv.index("--")+1:]
    run(stage,shots or ["L25","L02","新踏面和原坪"])
