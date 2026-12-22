"""Render the same local, pedestrian-height cameras from the R11 and R12 saved copies."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey_r12 import HERE, digest, open_copy
from road_detail import Support
from verify_r12 import SAVED


VIEWS={
    "N01": ((393.6,384.85),(381.9,379.5),1.08,.44,32.,"共享广场贴地观察西侧板缝和排水格栅背景"),
    "S01": ((407.7,296.7),(393.9,300.05),1.02,.55,30.,"松涛园南弧沿灯杆与末级台阶走向观察铺面"),
    "D01": ((384.48,378.23),(383.58,379.17),.53,.01,48.,"保留北广场原格栅的通缝、凹口与接石"),
    "E01": ((207.,338.),(216.4,350.2),1.28,2.20,31.,"善思堂南门方形院坪与原门阶"),
    "E02": ((151.1,357.1),(162.4,358.7),1.12,.52,33.,"善衡堂西门铺地与立面脚线"),
}


def settings(scene,mode):
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=800
    scene.render.resolution_y=500
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    scene.render.use_compositing=False
    scene.render.use_sequencer=False
    if mode=="pbr":
        scene.render.engine="CYCLES"
        scene.cycles.device="CPU"
        scene.cycles.samples=10
        scene.cycles.use_denoising=True
        scene.cycles.use_adaptive_sampling=True
        scene.cycles.adaptive_threshold=.06
        return
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.render_aa="8"
    shade=scene.display.shading
    shade.light="STUDIO"
    shade.color_type="MATERIAL"
    shade.show_shadows=False
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.curvature_valley_factor=1.23
    shade.curvature_ridge_factor=1.08
    shade.cavity_ridge_factor=.91
    shade.cavity_valley_factor=1.04
    shade.show_object_outline=False
    shade.background_type="WORLD"
    scene.world.color=(.68,.69,.70)
    for m in bpy.data.materials:
        name=m.name.lower()
        if any(token in name for token in ("leaf","leaves","foliage","草","冠","earth")):
            rgb=(.53,.55,.52)
        elif any(token in name for token in ("玻璃","glass","skylight")):
            rgb=(.57,.59,.60)
        elif any(token in name for token in ("沥青","铸铁","围框","下槽")):
            rgb=(.45,.46,.46)
        else:
            rgb=(.73,.73,.72)
        m.diffuse_color=(*rgb,1.)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.view_settings.exposure=0.


def camera(scene,location,aim,lens,key):
    data=bpy.data.cameras.new("R12 观察 "+key)
    data.lens=lens
    data.sensor_width=36.
    data.clip_start=.022
    data.clip_end=110.
    ob=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(ob)
    ob.location=location
    ob.rotation_euler=(Vector(aim)-Vector(location)).to_track_quat("-Z","Y").to_euler()
    return ob


def main():
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",choices=("R11","R12"),required=True)
    parser.add_argument("--modes",choices=("clay","pbr"),nargs="+",default=["clay","pbr"])
    parser.add_argument("--views",choices=list(VIEWS),nargs="+",default=["N01","S01"])
    a=parser.parse_args(argv)
    out=HERE/"同机位近景"
    out.mkdir(exist_ok=True)
    prior=out/f"{a.stage}_机位和图像.json"
    images=json.loads(prior.read_text(encoding="utf-8")) if prior.is_file() else {}
    ordered=sorted(a.modes,key=lambda m:m!="pbr")
    for mode in ordered:
        if a.stage=="R11":
            scene=open_copy()
        else:
            bpy.ops.wm.open_mainfile(filepath=str(SAVED),load_ui=False,use_scripts=False)
            scene=bpy.context.scene
            scene.frame_set(1)
        support=Support(scene)
        settings(scene,mode)
        for key in a.views:
            p,target,rise,aim_rise,lens,meaning=VIEWS[key]
            eye_z,aim_z=(support.tap(np.array(q))[0] for q in (p,target))
            if eye_z is None or aim_z is None:
                raise ValueError(f"局部机位缺少保存路面 {key}")
            eye=(*p,eye_z+rise)
            aim=(*target,aim_z+aim_rise)
            scene.camera=camera(scene,eye,aim,lens,key)
            filename=out/f"{key}_{a.stage}_{mode}.png"
            scene.render.filepath=str(filename)
            bpy.ops.render.render(write_still=True)
            images[f"{key}_{mode}"]={"comment":meaning,"eye_xyz_m":eye,"aim_xyz_m":aim,"lens_mm":lens,
                                      "image":filename.relative_to(HERE).as_posix(),"sha256":digest(filename)}
            prior.write_text(json.dumps(images,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
            print("R12 ROAD RENDER",filename.name,eye,aim,flush=True)


if __name__=="__main__":
    main()
