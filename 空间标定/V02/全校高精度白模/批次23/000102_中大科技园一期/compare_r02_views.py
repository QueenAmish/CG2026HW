"""Repeat two R02 cameras on the archived R01 file without saving it."""
from argparse import ArgumentParser
from pathlib import Path
import sys

import bpy

SHOTS={"match_east_upper":(1400,980),"match_L2_stage":(1400,960)}

def match(root,previous,output):
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
    specs={}
    for label in SHOTS:
        obj=bpy.data.objects[label]
        c=obj.data
        specs[label]=(obj.matrix_world.copy(),c.type,c.lens,c.ortho_scale,c.clip_start,c.clip_end)
    bpy.ops.wm.open_mainfile(filepath=str(previous),load_ui=False)
    bpy.data.worlds.get("Warm white review")
    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    for label,(mat,type_,lens,scale,clip0,clip1) in specs.items():
        name="Archived same-view "+label
        dat=bpy.data.cameras.new(name)
        cam=bpy.data.objects.new(name,dat)
        scene.collection.objects.link(cam)
        cam.matrix_world=mat
        dat.type=type_
        dat.lens=lens
        dat.ortho_scale=scale
        dat.clip_start=clip0
        dat.clip_end=clip1
        scene.camera=cam
        scene.view_settings.exposure=.93 if label=="match_L2_stage" else .59
        scene.render.resolution_x,scene.render.resolution_y=SHOTS[label]
        scene.render.image_settings.file_format="PNG"
        scene.render.filepath=str(output/(label+".png"))
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument("--previous",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    opts=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    match(opts.root.resolve(),opts.previous.resolve(),opts.output.resolve())

