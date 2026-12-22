"""Paired daylight and night stills from the verified local Martin Hall assembly."""

import argparse
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE),str(ROOT)]
import daylight171
import director17 as director
from audit_martin import digest, export
from martin_mounts import CODE, PACKED, world, hit, UP, simple
import martin_light17 as lamps

OUT = HERE/"室内同机位"
SITE = ROOT/"实景精修/装配/南校园地表与景观.blend"
SKY = ROOT/"实景精修/装配/日照与远岸.blend"
TILES = ("E+00 N+00 · 接地与绿地","E+00 N+00 · 地面道路与广场")
CASES = {
    "二楼中厅": dict(eye=(4.43,13.16,26.38), look=(-4.28,13.72,26.87), lens=27.,rooms=("L2.N04",)),
    "西梯": dict(eye=(-8.77,8.89,22.48), look=(-8.20,3.44,23.30), lens=25., rooms=("L1.S03","L2.S03")),
    "南门厅": dict(eye=(.10,6.65,22.47), look=(-.12,2.92,22.49), lens=22.,rooms=("L1.S04",)),
}


def ground(scene):
    with bpy.data.libraries.load(str(SITE),link=False) as (available,used):
        used.objects = [name for name in available.objects if name in TILES]
    for obj in used.objects:
        scene.collection.objects.link(obj)
    return [obj.name for obj in used.objects]


def camera(scene,key,detail):
    lens = bpy.data.cameras.new(key)
    obj = bpy.data.objects.new("马丁堂室内 · "+key,lens)
    scene.collection.objects.link(obj)
    obj.location = world(*detail["eye"])
    look = world(*detail["look"])
    obj.rotation_euler = (look-obj.location).to_track_quat("-Z","Y").to_euler()
    lens.lens = detail["lens"]
    lens.clip_start = .04
    lens.clip_end = 480.
    scene.camera = obj
    scene.view_layers[0].update()
    support = hit(scene,obj.location,-UP,3.3)
    if support is None:
        raise ValueError(f"No saved standing support for {key}")
    return obj,simple(support[2])


def options(scene):
    director.sky17.install(scene)
    daylight171.controls(scene)
    daylight171.exposure(scene)
    director.import_groups(scene,SKY,[director.GROUP],world=True)
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.use_persistent_data = False
    scene.render.film_transparent = False
    scene.render.resolution_x,scene.render.resolution_y = 680,425
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 11
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .046
    scene.cycles.max_bounces = 7
    scene.cycles.transmission_bounces = 6
    scene.cycles.sample_clamp_indirect = 7.


def main():
    begin = time.monotonic()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--day-use",action="store_true")
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    OUT.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(PACKED),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    public = ground(scene)
    options(scene)
    # Each of these close inspection views selects its explicitly listed room group.
    scene[director.indoor17.CAMERA_SWITCH] = 0
    record = OUT/"同机位回执.json"
    in_use = json.loads(record.read_text(encoding="utf8")) if args.day_use else None
    report = in_use["images"] if in_use else {}
    for key, detail in CASES.items():
        if args.day_use and key=="南门厅":
            continue
        aim,foot = camera(scene,key,detail)
        frames = report[key]["day_night"] if args.day_use else {}
        period_states = ((0,"日间使用"),(2,"夜间")) if args.day_use and key=="西梯" else \
                        ((0,"日间使用"),) if args.day_use else ((0,"日间"),(2,"夜间"))
        for period,label in period_states:
            solar = director.sky17.look(scene,period,.21)
            scene[lamps.ACTIVITY] = 2 if key=="二楼中厅" and (period==2 or args.day_use) else 0
            scene[lamps.STAIR_USE] = 1 if key=="西梯" and args.day_use and period==0 else 0
            result = lamps.apply(scene,CODE,rooms=detail["rooms"])
            assert result["passed"] and result["applicable"]
            path = OUT/(key+"-"+label+".png")
            scene.render.filepath = str(path)
            print("Martin room still",key,label,len(result["registered"]),director.mem(),flush=True)
            bpy.ops.render.render(write_still=True)
            frames[label] = {"file":path.name,"sha256":digest(path),"phase":period,"sun":solar,"entry_sha256":digest(HERE/"martin_light17.py"),
                             "exposure":scene.view_settings.exposure,"lights":result}
        report[key] = {"camera_world_matrix":[list(r) for r in aim.matrix_world],"standing_support_model_m":foot,
                       "camera_lens_mm":aim.data.lens,"day_night":frames}
    export(record,{"passed":True,"site_asset_sha256":digest(SITE),"public_ground":public,
           "signed_packed_sha256":digest(PACKED),"lighting_entry_sha256":digest(HERE/"martin_light17.py"),
           "images":report,"pixels":[680,425],"duration_s":round(time.monotonic()-begin,2),
           "view_scope":"signed interior geometry, complete Martin Hall exterior and exact nearby terrain; all day/night pairs keep one camera"})


if __name__=="__main__":
    main()
