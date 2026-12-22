"""Render same-camera material comparisons from the two R15 saved road copies."""

import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_r15 import HERE, digest, load, write
from road_r15 import Bed, surface
from verify_road_finish_r15 import AFTER, BEFORE


VIEWS={
    "01_园北沥青接头":((370.83,516.26),(365.10,516.88),.92,.25,35.),
    "02_逸仙东线石铺":((181.76,554.83),(182.98,560.17),.85,.23,34.),
    "03_北湖步行硬接":((185.55,629.67),(180.27,631.74),.93,.34,34.),
    "04_北门舌板与齐平边":((179.40,637.52),(181.45,644.52),.93,.26,33.),
    "05_园北沥青颗粒近检":((365.9,516.74),(364.92,516.83),.43,.018,40.),
    "06_逸仙花岗岩与实体缝近检":((182.9,558.35),(183.18,559.43),.42,.018,43.),
}
FOLDER=HERE/"校园道路PBR同机位"
POSES=FOLDER/"同机位坐标.json"


def configure(scene):
    scene["照明 · 00 时段"]=0
    scene.update_tag()
    scene.frame_set(1)
    bpy.context.view_layer.update()
    scene.render.engine="CYCLES"
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x=896
    scene.render.resolution_y=560
    scene.render.resolution_percentage=100
    scene.render.use_persistent_data=True
    scene.render.film_transparent=False
    scene.render.use_sequencer=False
    scene.render.use_compositing=False
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_depth="8"
    scene.cycles.device="CPU"
    scene.cycles.samples=11
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.045
    scene.cycles.use_denoising=True
    scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=2


def fixed_poses():
    if POSES.is_file():
        data=json.loads(POSES.read_text(encoding="utf-8"))
        if data["white_seed_sha256"]==digest(BEFORE) and set(data["cameras"])==set(VIEWS):
            return data["cameras"]
    s=load(BEFORE)
    bed=Bed(surface(s))
    found={}
    for name,(eye,aim,eye_height,aim_height,lens) in VIEWS.items():
        z,target=bed.at(eye)[0],bed.at(aim)[0]
        if z is None or target is None:
            raise ValueError(f"道路照明比较机位缺活动承托 {name}")
        found[name]={"eye_xyz_m":[*eye,z+eye_height],"target_xyz_m":[*aim,target+aim_height],
                     "lens_mm":lens,"sensor_width_mm":36.,"eye_height_above_original_ground_m":eye_height}
    write(POSES,{"white_seed_sha256":digest(BEFORE),"cameras":found})
    return found


def view(scene,name,pose):
    cam=bpy.data.cameras.new("R15 检查 "+name)
    cam.lens=pose["lens_mm"]
    cam.sensor_width=pose["sensor_width_mm"]
    cam.clip_start=.026
    cam.clip_end=125.
    obj=bpy.data.objects.new(cam.name,cam)
    scene.collection.objects.link(obj)
    obj.location=pose["eye_xyz_m"]
    obj.rotation_euler=(Vector(pose["target_xyz_m"])-obj.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=obj


def main():
    x=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage",choices=["白模","材质"],required=True)
    parser.add_argument("--view",nargs="+",choices=list(VIEWS),default=list(VIEWS))
    opts=parser.parse_args(x)
    FOLDER.mkdir(exist_ok=True)
    poses=fixed_poses()
    stage=BEFORE if opts.stage=="白模" else AFTER
    scene=load(stage)
    configure(scene)
    state=FOLDER/(opts.stage+"图像索引.json")
    prior=json.loads(state.read_text(encoding="utf-8")) if state.is_file() else {}
    pin=digest(stage)
    if prior.get("scene_sha256")!=pin:
        prior={"scene_sha256":pin,"images":{}}
    for k in opts.view:
        probe=k.startswith(("05_","06_"))
        scene.cycles.samples=24 if probe else 11
        scene.cycles.adaptive_threshold=.028 if probe else .045
        view(scene,k,poses[k])
        file=FOLDER/(k+"_"+opts.stage+".png")
        scene.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
        prior["images"][k]={**poses[k],"image":file.name,"image_sha256":digest(file)}
        write(state,prior)
        print("R15 CAMPUS MATERIAL CAMERA",opts.stage,k,poses[k],flush=True)


if __name__=="__main__":
    main()
