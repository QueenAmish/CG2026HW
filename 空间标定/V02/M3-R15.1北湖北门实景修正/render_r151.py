"""Render reopened files at shared R15 cameras and a north lake walking view."""
import argparse
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r151 import BASE, OUT, PREVIEW, R15, digest, put_path, write

put_path(R15)
from render_r15 import settings

VIEWS={
    "N01":"松园湖至滨江接续",
    "N03":"湖东逸仙路横坡",
    "N04":"北湖转入广场",
    "N05":"江侧北门石坊",
    "N08":"北门及公路正射",
    "N09":"临江人眼视线",
    "N10":"学人馆与北湖",
    "P01":"北湖东岸朝学人馆",
    "P02":"北湖长轴朝北门",
}


def lake_camera(scene,ident):
    name=ident+"_"+VIEWS[ident]
    cam=bpy.data.cameras.new(name)
    cam.lens=34. if ident=="P01" else 28.5
    cam.clip_end=410.
    obj=bpy.data.objects.new(name,cam)
    scene.collection.objects.link(obj)
    location,target=(((183.0,548.0,5.91),(139.,588.,10.3)) if ident=="P01"
                     else ((148.9,502.0,4.36),(172.4,640.,5.96)))
    obj.location=Vector(location)
    target=Vector(target)
    obj.rotation_euler=(target-obj.location).to_track_quat("-Z","Y").to_euler()
    return obj


def run():
    ap=argparse.ArgumentParser()
    ap.add_argument("--old",action="store_true")
    ap.add_argument("--samples",type=int,default=22)
    ap.add_argument("--width",type=int,default=1328)
    ap.add_argument("--folder",default="修订后")
    ap.add_argument("--ids",nargs="+",choices=VIEWS,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    args.clay=False
    model=BASE if args.old else OUT
    checksum=digest(model)
    path=PREVIEW/args.folder
    path.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    settings(scene,args)
    scene["照明 · 00 时段"]=0
    scene.view_settings.exposure=.14
    scene.update_tag()
    scene.frame_set(1)
    info={"saved_source_sha256":checksum,"engine":scene.render.engine,"samples":args.samples,"views":{}}
    for ident in args.ids:
        camera=lake_camera(scene,ident) if ident.startswith("P") else scene.objects[ident+"_"+VIEWS[ident]]
        scene.camera=camera
        scene.render.resolution_y=round(args.width*(.8 if ident=="N01" else .625))
        bpy.context.view_layer.update()
        filename=camera.name+".png"
        scene.render.filepath=str(path/filename)
        start=time.perf_counter()
        print("R151 render",filename,flush=True)
        bpy.ops.render.render(write_still=True)
        info["views"][ident]={"filename":filename,"sha256":digest(path/filename),
            "saved_world_matrix":list(v for r in camera.matrix_world for v in r),
            "orthographic_scale_m":camera.data.ortho_scale if camera.data.type=="ORTHO" else None,
            "lens_mm":camera.data.lens if camera.data.type=="PERSP" else None,
            "resolution":[scene.render.resolution_x,scene.render.resolution_y],"seconds":round(time.perf_counter()-start,1)}
        write(path/"出图指纹与相机.json",info)
    assert digest(model)==checksum


if __name__=="__main__":
    run()
