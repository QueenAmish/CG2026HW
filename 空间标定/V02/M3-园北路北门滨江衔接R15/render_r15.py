"""Render fixed sections of the site from the reopened scene."""

import argparse
from pathlib import Path
import sys
import time

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r15 import FINAL, PREVIEW, WHITE, WORK, digest, write


def settings(scene,a):
    scene.render.resolution_x=a.width
    scene.render.resolution_y=round(a.width*.625)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    if a.clay:
        scene.render.engine="BLENDER_WORKBENCH"
        shade=scene.display.shading
        shade.type="SOLID"
        shade.light="STUDIO"
        shade.color_type="SINGLE"
        shade.single_color=(.69,.69,.67)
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
        scene.cycles.adaptive_threshold=.032
        scene.cycles.adaptive_min_samples=min(a.samples,6)
        scene.render.use_persistent_data=True


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--stage",choices=("trial","white","city-test","final"),required=True)
    p.add_argument("--clay",action="store_true")
    p.add_argument("--ids",nargs="+",required=True)
    p.add_argument("--out",required=True)
    p.add_argument("--width",type=int,default=1280)
    p.add_argument("--phase",type=int,choices=(0,1,2),default=0)
    p.add_argument("--samples",type=int,default=22)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    target={"trial":WORK/"R15白模初试.blend","white":WHITE,"city-test":WORK/"R15市政材质试片.blend",
            "final":FINAL}[a.stage]
    stamp=digest(target)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    settings(scene,a)
    scene["照明 · 00 时段"]=a.phase
    scene.update_tag()
    scene.frame_set(1)
    out=PREVIEW/a.out
    out.mkdir(exist_ok=True,parents=True)
    report={"source":stamp,"engine":scene.render.engine,"phase":a.phase,"shots":{}}
    for cam in a.ids:
        scene.camera=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(cam+"_"))
        scene.render.resolution_y=round(a.width*(.80 if cam=="N01" else .625))
        if not a.clay:
            scene.view_settings.exposure=(.14 if a.phase==0 else 1.26)+(.32 if cam=="N07" else 0.)
        bpy.context.view_layer.update()
        file=out/(scene.camera.name+".png")
        scene.render.filepath=str(file)
        t=time.perf_counter()
        print("R15 render",cam,flush=True)
        bpy.ops.render.render(write_still=True)
        report["shots"][file.name]={"sha256":digest(file),"time_s":round(time.perf_counter()-t,2)}
        write(out/"保存件出图记录.json",report)


if __name__=="__main__":
    main()
