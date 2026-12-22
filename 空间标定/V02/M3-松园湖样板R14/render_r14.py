"""Render fixed samples, road profiles, and full/LOD visual comparisons from saved files."""
import argparse
from pathlib import Path
import sys
import time

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r14 import FINAL, PREVIEW, ROOT, WORK, digest, write
from turf_detail_r14 import MODE,VIEW_RANGE

EXPOSURE = {"45":.39,"65":.44,"66":.55,"80":.17,"06":.63,"49":.25,"58":.63,"90":.34}


def mode(scene,value):
    scene[MODE]=value
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()


def settings(scene,options):
    if options.clay:
        scene.render.engine="BLENDER_WORKBENCH"
        scene.display.render_aa="8"
        shade=scene.display.shading
        shade.type="SOLID"
        shade.light="STUDIO"
        shade.color_type="SINGLE"
        shade.single_color=(.67,.681,.656)
        shade.show_cavity=True
        shade.cavity_type="BOTH"
        shade.show_shadows=False
        scene.view_settings.view_transform="Standard"
        scene.view_settings.look="None"
        scene.world.color=(.74,.77,.75)
    else:
        scene.render.engine="CYCLES"
        scene.cycles.samples=options.samples
        scene.cycles.adaptive_threshold=.032
        scene.cycles.adaptive_min_samples=min(options.samples,6)
    scene.render.use_persistent_data=False if options.benchmark else True
    scene.render.resolution_x=options.width
    scene.render.resolution_y=round(options.width*.625)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"


def arguments():
    p=argparse.ArgumentParser()
    p.add_argument("--stage",choices=("final","before","trial"),default="final")
    p.add_argument("--out",default="预览")
    p.add_argument("--ids",nargs="+",required=True)
    p.add_argument("--benchmark",action="store_true")
    p.add_argument("--clay",action="store_true")
    p.add_argument("--width",type=int,default=1344)
    p.add_argument("--samples",type=int,default=21)
    p.add_argument("--phase",type=int,choices=(0,1,2),default=0)
    return p.parse_args(sys.argv[sys.argv.index("--")+1:])


def main():
    a=arguments()
    source={"final":FINAL,"before":WORK/"R13同机位.blend","trial":WORK/"分级试样.blend"}[a.stage]
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene["照明 · 00 时段"]=a.phase
    scene.update_tag()
    scene.frame_set(1)
    bpy.context.view_layer.update()
    out=ROOT/a.out
    out.mkdir(parents=True,exist_ok=True)
    settings(scene,a)
    stamp=digest(source)
    record={"scene":stamp,"file":source.name,"engine":scene.render.engine,"phase":a.phase,"views":{}}
    for n in a.ids:
        scene.camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(n+"_"))
        if a.clay:
            scene.view_settings.exposure=0.
        else:
            scene.view_settings.exposure=EXPOSURE.get(n,.12)+(0 if a.phase==0 else .74 if a.phase==1 else 1.43)
        active_modes=(1,0) if a.benchmark else (0,)
        for level in active_modes:
            mode(scene,level)
            title=scene.camera.name
            if a.phase:
                title+= "_暮" if a.phase==1 else "_夜"
            if a.benchmark:
                title+= "_原叶全量" if level==1 else "_距离分级"
            filename=out/(title+".png")
            scene.render.filepath=str(filename)
            if n=="65":
                scene.render.resolution_y=round(a.width*.562)
            else:
                scene.render.resolution_y=round(a.width*.625)
            print("R14 render",title, flush=True)
            start=time.perf_counter()
            bpy.ops.render.render(write_still=True)
            record["views"][filename.name]={
                "sha256":digest(filename),"camera":scene.camera.name,"mode":level,"wall_seconds":round(time.perf_counter()-start,2),
                "samples":None if a.clay else scene.cycles.samples,"width":a.width,"exposure":scene.view_settings.exposure,
            }
            write(out/"保存件出图记录.json",record)
    print("R14 render complete",stamp,flush=True)


if __name__=="__main__":
    main()
