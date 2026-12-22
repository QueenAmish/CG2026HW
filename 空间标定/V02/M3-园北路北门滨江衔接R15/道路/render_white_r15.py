"""Render four local neutral inspection cameras from the saved R15 roads."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_r15 import HERE, digest, load, write
from road_r15 import Bed, surface
from verify_r15 import SAVED


CAMERAS={
    "01_园北路东接原R14":((371.63,516.26),(357.70,517.86),1.45,.68,32.),
    "02_园北转逸仙路":((189.37,532.51),(179.11,537.41),1.55,.54,31.),
    "03_逸仙路北湖东侧石铺":((188.91,591.40),(191.16,605.11),1.28,.44,31.),
    "04_北门步行舌与广场接口":((179.56,637.56),(181.45,644.70),1.23,.31,28.),
}
LOCAL={
    "01_横看车行石铺":((178.35,558.9),(185.48,559.9),1.20,.18,32.),
    "02_沿东线看中段":((181.76,554.83),(184.19,566.34),1.14,.48,33.),
}


def setup(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.resolution_x=864
    scene.render.resolution_y=540
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.display.render_aa="8"
    shade=scene.display.shading
    shade.type="SOLID"
    shade.light="STUDIO"
    shade.color_type="MATERIAL"
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.curvature_valley_factor=1.15
    shade.curvature_ridge_factor=1.10
    shade.show_shadows=False
    shade.background_type="WORLD"
    scene.world.color=(.67,.68,.69)
    for m in bpy.data.materials:
        if m.name.startswith("R15 白模"):
            continue
        gray=.36 if "沥青" in m.name else .59 if any(x in m.name.lower() for x in ("草","leaf","土","earth","foliage")) else .70
        m.diffuse_color=(gray,gray,gray,1.)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.view_settings.exposure=0.


def poses(grade,cameras):
    found={}
    for label,(eye,aim,rise,aim_rise,lens) in cameras.items():
        e,t=grade.at(eye)[0],grade.at(aim)[0]
        if e is None or t is None:
            raise ValueError(f"没有保存的道路支持检查机位 {label}")
        found[label]=(*eye,e+rise),(*aim,t+aim_rise),lens
    return found


def render(scene,view,folder,suffix=""):
    folder.mkdir(exist_ok=True)
    receipt={}
    for label,(p,q,lens) in view.items():
        data=bpy.data.cameras.new(label)
        data.lens=lens
        data.sensor_width=36.
        data.clip_start=.026
        data.clip_end=140.
        camera=bpy.data.objects.new(label,data)
        scene.collection.objects.link(camera)
        camera.location=p
        camera.rotation_euler=(Vector(q)-camera.location).to_track_quat("-Z","Y").to_euler()
        scene.camera=camera
        filename=folder/(label+suffix+".png")
        scene.render.filepath=str(filename)
        bpy.ops.render.render(write_still=True)
        receipt[label]={"eye_xyz_m":p,"target_xyz_m":q,"lens_mm":lens,"file":filename.name,"sha256":digest(filename)}
        write(folder/("道路白模机位"+suffix+".json"),receipt)
        print("R15 WHITE CAMERA",label,p,q,flush=True)


def main():
    scene=load(SAVED)
    setup(scene)
    if "--crossfall" in sys.argv:
        from crossfall_r15 import AFTER
        view=poses(Bed(surface(scene)),LOCAL)
        folder=HERE/"横坡白模前后"
        render(scene,view,folder,"_原")
        scene=load(AFTER)
        setup(scene)
        render(scene,view,folder,"_改")
    else:
        render(scene,poses(Bed(surface(scene)),CAMERAS),HERE/"白模局部近景")


if __name__=="__main__":
    main()
