"""Render named R11 cameras in a saved before or after forest scene."""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent


def argument_view():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("before","after","study"))
    parser.add_argument("views", nargs="+")
    return parser.parse_args(sys.argv[sys.argv.index("--")+1:])


def find_view(scene, key):
    if key == "F01":
        eye = Vector((315.86, 353.85, 10.72))
        target = Vector((318.30,358.4,9.84))
        data = bpy.data.cameras.new("林下人眼")
        data.lens = 33.
        obj = bpy.data.objects.new("F01_林缘蕨叶近看", data)
        scene.collection.objects.link(obj)
        obj.location = eye
        obj.rotation_euler = (target-eye).to_track_quat("-Z","Y").to_euler()
        return obj
    return next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(key+"_"))


def main():
    args=argument_view()
    print("Forest camera review:",args.stage,args.views,flush=True)
    collection=HERE/("取证暂存" if args.stage=="study" else "预览")
    out=collection / args.stage
    out.mkdir(exist_ok=True, parents=True)
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=11
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=672
    scene.render.resolution_y=420
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    for key in args.views:
        scene.camera = find_view(scene,key)
        scene.render.filepath = str(out/(scene.camera.name+".png"))
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    main()
