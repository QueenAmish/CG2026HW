"""Produce matched clay/finished renders from the saved Blender stages."""

import argparse
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import FINAL,PREVIEW,WHITE,digest,write


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--stage",choices=("white","final"),required=True)
    p.add_argument("--views",nargs="+",required=True)
    p.add_argument("--width",type=int,default=1328)
    p.add_argument("--samples",type=int,default=19)
    p.add_argument("--out",required=True)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    model=WHITE if a.stage=="white" else FINAL
    stamp=digest(model)
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if a.stage=="white":
        scene.render.engine="BLENDER_WORKBENCH"
        shade=scene.display.shading
        shade.type="SOLID"
        shade.light="STUDIO"
        shade.color_type="SINGLE"
        shade.single_color=(.73,.733,.704)
        shade.show_shadows=False
        shade.show_cavity=True
        shade.cavity_type="BOTH"
        scene.display.render_aa="8"
        scene.view_settings.view_transform="Standard"
        scene.view_settings.look="None"
        scene.view_settings.exposure=0.
        scene.world.color=(.72,.75,.75)
    else:
        scene.render.engine="CYCLES"
        scene.cycles.samples=a.samples
        scene.cycles.adaptive_threshold=.04
        scene.cycles.adaptive_min_samples=min(6,a.samples)
        scene.render.use_persistent_data=True
        scene.view_settings.exposure=.12
    scene.render.resolution_x=a.width
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    scene["照明 · 00 时段"]=0
    scene.update_tag()
    scene.frame_set(1)
    out=PREVIEW/a.out
    out.mkdir(exist_ok=True,parents=True)
    log={"source_sha256":stamp,"engine":scene.render.engine,"views":{}}
    for cam in a.views:
        scene.camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(cam+"_"))
        scene.render.resolution_y=round(a.width*(.77 if cam in ("A01","A07") else .625))
        bpy.context.view_layer.update()
        file=out/(scene.camera.name+".png")
        scene.render.filepath=str(file)
        print("R16 RENDER",cam,flush=True)
        started=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        log["views"][file.name]={"sha256":digest(file),"time_s":round(time.perf_counter()-started,2)}
        write(out/"保存件出图记录.json",log)


if __name__=="__main__":
    main()
