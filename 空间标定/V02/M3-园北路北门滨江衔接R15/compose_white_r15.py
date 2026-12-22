"""Assemble the new white-model area before starting material or planting work."""

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r15 import BASE, BASE_SHA, CITY, REVIEW, ROADS, WHITE, WORK, digest, write
import model_city_r15
import model_context_r15
import north_gate
import road_r15


def cameras(scene):
    col=model_city_r15.group(scene.collection,"R15 · 实景对读与验证机位")
    poses=[
        ("N01_松园湖至滨江接续", (643.,198.,626.), (202.,557.,11.), 37.,813.),
        ("N02_R14西口接园北路", (366.5,516.4,9.25), (315.5,519.8,7.60), 31.,0.),
        ("N03_湖东逸仙路横坡", (182.3,554.,6.10), (185.5,571.5,5.48), 35.,0.),
        ("N04_北湖转入广场", (179.2,632.7,4.25), (185.7,676.5,3.5), 34.,0.),
        ("N05_江侧北门石坊", (193.8,746.9,7.1), (187.9,714.65,8.05), 36.,0.),
        ("N06_滨江东路西口", (51.0,657.75,2.45), (130.0,659.25,-1.7), 34.,0.),
        ("N07_箱涵内四车道", (146.0,660.1,-2.31), (220.0,658.0,-2.2), 24.,0.),
        ("N08_北门及公路正射", (171.0,702.0,445.), (171.0,702.0,8.), 38.,501.),
        ("N09_临江人眼视线", (151.9,741.5,5.15), (209.2,738.55,4.75), 35.,0.),
        ("N10_学人馆与北湖", (154.5,609.0,5.1), (111.3,588.4,13.0), 29.,0.),
        ("N11_并行慢行下穿", (88.0,648.15,1.65), (140.0,649.60,-1.92), 29.,0.),
        ("N12_箱涵东口与回环", (298.0,719.0,21.0), (239.3,665.0,-.9), 32.,0.),
    ]
    for name,eye,aim,lens,ortho in poses:
        spec=bpy.data.cameras.new(name)
        spec.lens=lens
        spec.clip_start=.035
        spec.clip_end=1150.
        if ortho:
            spec.type="ORTHO"
            spec.ortho_scale=ortho
        cam=bpy.data.objects.new(name,spec)
        col.objects.link(cam)
        cam.location=eye
        cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat("-Z","Y").to_euler()
    return poses


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--trial",action="store_true")
    opts=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    assert digest(BASE)==BASE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    data={"frozen_scene":BASE_SHA,"stage":"white","modules":{}}
    steps=[("campus_road",road_r15.apply),("north_gate",north_gate.apply),
           ("campus_context",model_context_r15.apply),("city_road",model_city_r15.apply)]
    if not opts.trial and (ROADS/"crossfall_r15.py").exists():
        from crossfall_r15 import apply
        steps.append(("crossfall",apply))
    if not opts.trial and (ROADS/"north_lake_turn_r15.py").exists():
        from north_lake_turn_r15 import apply
        steps.append(("north_lake_turn",apply))
    for label,apply in steps:
        print("R15 apply",label,flush=True)
        data["modules"][label]=apply(scene)
        bpy.context.view_layer.update()
    data["cameras"]=cameras(scene)
    scene.camera=scene.objects["N01_松园湖至滨江接续"]
    scene["edition"]="R15-white"
    scene["R15_scope"]="松园湖至园北路、北门及滨江东路"
    scene["R15_vertical"]="V01 EGM2008 display; city tunnel grades are distinct indicative surfaces"
    scene.render.resolution_x=1440
    scene.render.resolution_y=900
    bpy.context.preferences.filepaths.save_version=0
    out=WORK/"R15白模初试.blend" if opts.trial else WHITE
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)
    data["saved_sha256"]=digest(out)
    write((WORK if opts.trial else REVIEW)/"白模装配记录.json",data)
    print("R15 WHITE SAVED",data["saved_sha256"],flush=True)


if __name__=="__main__":
    main()
