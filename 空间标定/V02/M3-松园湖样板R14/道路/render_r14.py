"""Render local roadway witnesses from the R13 baseline or the R14 saved road copy."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_r13 import HERE, open_baseline, sha, write
from verify_r14 import OUT, Roadbed, load


VIEWS={
    "west":((368.64,397.65),(371.40,421.5),1.48,.80,31.,"西夹道南口，浅色共享场地接入连续沥青"),
    "east":((479.10,438.1),(481.40,463.6),1.52,.80,32.,"369 东夹道，左侧人行带、原坡道与车行"),
    "court":((483.80,394.40),(481.70,395.60),5.30,.06,28.,"东球场侧近俯，核对脚下铺面和原横道端部"),
    "t":((358.0,453.71),(371.30,452.2),1.48,.65,29.,"西夹道 T 口，既有圆缘、原横纹与沥青接缝"),
    "songyuan":((279.95,307.46),(293.2,310.8),1.54,.80,30.,"松园路与原东北支路接头"),
}


def setup(scene,mode):
    scene["照明 · 00 时段"]=0
    scene.frame_set(1)
    scene.update_tag()
    bpy.context.view_layer.update()
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=896
    scene.render.resolution_y=560
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    scene.render.film_transparent=False
    if mode=="pbr":
        scene.render.engine="CYCLES"
        scene.cycles.samples=9
        scene.cycles.adaptive_threshold=.04
        scene.cycles.use_adaptive_sampling=True
        scene.cycles.use_denoising=True
        scene.cycles.device="CPU"
        scene.render.use_persistent_data=True
        scene.view_settings.exposure=.12
    else:
        scene.render.engine="BLENDER_WORKBENCH"
        scene.display.render_aa="8"
        s=scene.display.shading
        s.type="SOLID"
        s.light="STUDIO"
        s.color_type="MATERIAL"
        s.show_cavity=True
        s.cavity_type="BOTH"
        s.show_shadows=False
        s.background_type="WORLD"
        scene.world.color=(.66,.69,.70)
        for mat in bpy.data.materials:
            name=mat.name
            rgb=(.72,.72,.70)
            if "沥青" in name:
                rgb=(.34,.36,.38)
            elif any(w in name for w in ("草","leaf","TURF")):
                rgb=(.50,.58,.44)
            elif "回转道灰石" in name:
                rgb=(.59,.58,.54)
            mat.diffuse_color=(*rgb,1.)
        scene.view_settings.view_transform="Standard"
        scene.view_settings.look="None"
        scene.view_settings.exposure=0.


def observed_camera(scene,ground,name):
    eye,aim,h,d,lens,title=VIEWS[name]
    a=ground.at(eye)[0]
    b=ground.at(aim)[0]
    if a is None or b is None:
        raise ValueError(f"机位范围无原地表 {name}")
    p=(*eye,a+h)
    q=(*aim,b+d)
    cam=bpy.data.cameras.new("R14 道路复核 "+name)
    cam.lens=lens
    cam.sensor_width=36.
    cam.clip_start=.025
    cam.clip_end=160.
    ob=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(ob)
    ob.location=p
    ob.rotation_euler=(Vector(q)-Vector(p)).to_track_quat("-Z","Y").to_euler()
    scene.camera=ob
    return p,q,lens,title


def main():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",choices=["R13","R14"],required=True)
    parser.add_argument("--view",choices=list(VIEWS),nargs="+",default=["west","east","court"])
    parser.add_argument("--mode",choices=["pbr","clay"],default="pbr")
    parser.add_argument("--terrain-review",action="store_true")
    opt=parser.parse_args(argv)
    camera_base=open_baseline()
    grade=Roadbed(camera_base)
    scene=camera_base if opt.stage=="R13" else load(OUT)
    if opt.terrain_review:
        for obj in scene.objects:
            if str(obj.get("component_id","")).startswith("R13/TURF/"):
                obj.hide_render=True
    setup(scene,opt.mode)
    target=HERE/"同机位近景"
    target.mkdir(exist_ok=True)
    manifest=target/f"{opt.stage}_复验机位.json"
    report=json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else {}
    for v in opt.view:
        p,q,lens,title=observed_camera(scene,grade,v)
        name=f"{v}_{opt.stage}_{opt.mode}.png"
        file=target/name
        scene.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        report[name]={"witness":title,"eye":p,"target":q,"lens_mm":lens,"sha256":sha(file),
                      "hide_R13_short_turf_for_surface_review":opt.terrain_review}
        write(manifest,report)
        print("R14 PREVIEW",name,p,q,lens,flush=True)


if __name__=="__main__":
    main()
