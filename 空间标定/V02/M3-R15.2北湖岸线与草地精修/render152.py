"""Render comparisons from reopened R15.1 and R15.2 files with fixed cameras."""
import argparse
from pathlib import Path
import sys
import time

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from site152 import BASE, OUT, PREVIEW, WORK, digest, write
from build152 import add_cameras
from materials152 import daylight


def render():
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",choices=("old","new"),default="new")
    ap.add_argument("--folder",default="修订后")
    ap.add_argument("--ids",nargs="+",default=["F01"])
    ap.add_argument("--width",type=int,default=1440)
    ap.add_argument("--samples",type=int,default=32)
    ap.add_argument("--native-light",action="store_true")
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    path=BASE if args.source=="old" else OUT
    stamp=digest(path)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if args.source=="old":
        add_cameras(scene)
        if not args.native_light: daylight(scene)
    folder=PREVIEW/args.folder
    folder.mkdir(exist_ok=True,parents=True)
    record={"model":stamp,"sky":"saved R15.1" if args.native_light else "common R15.2 daylight",
            "engine":"Cycles","views":{}}
    scene["照明 · 00 时段"]=0
    scene.render.engine="CYCLES"
    scene.cycles.samples=args.samples
    scene.cycles.use_denoising=True
    scene.cycles.adaptive_threshold=.024
    scene.render.use_persistent_data=True
    scene.view_settings.exposure=.05
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    for ident in args.ids:
        ob=next(o for o in scene.objects if o.type=="CAMERA" and o.name.startswith(ident+"_"))
        scene.camera=ob
        scene.render.resolution_x=args.width
        scene.render.resolution_y=round(args.width*(667/1000 if ident=="F01" else .80 if ident=="N01" else .625))
        scene.frame_set(1)
        bpy.context.view_layer.update()
        print("R152 render",ob.name,flush=True)
        dest=folder/(ob.name+".png")
        scene.render.filepath=str(dest)
        start=time.perf_counter()
        bpy.ops.render.render(write_still=True)
        record["views"][ident]={"filename":dest.name,"sha256":digest(dest),"seconds":round(time.perf_counter()-start,2),
               "size":[scene.render.resolution_x,scene.render.resolution_y],"matrix":[float(v) for r in ob.matrix_world for v in r],
               "lens_mm":ob.data.lens, "samples":args.samples}
        write(folder/"出图相机与指纹.json",record)
    assert digest(path)==stamp


if __name__=="__main__":
    render()
