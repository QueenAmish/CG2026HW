"""CPU previews of the same local geometry and the same inspection view before and after."""

import argparse
import json
from pathlib import Path
import sys

import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from audit496 import open_scene
from check496 import controls
import light496 as lights
import mount496 as mounts

OUT=HERE/"同位置局部样张"
DERIVED=HERE/"000272-局部照明复验.blend"
STATIONS={
    "首层门内":dict(eye=(12.92,41.6,15.94),look=(12.63,27.12,17.05),focal=23.,room=mounts.MAIN),
    "首层梯口":dict(eye=(20.63,26.40,15.66),look=(21.11,29.09,17.28),focal=22.,room="L1-EAST-DINING"),
    "负一层餐位":dict(eye=(13.41,8.8,12.98),look=(12.4,20.1,13.42),focal=24.,room=mounts.B1),
    "北雨篷":dict(eye=(13.30,47.9,15.55),look=(13.67,44.10,16.23),focal=19.,room=mounts.NORTH),
    "首层格栅近看":dict(eye=(11.46,41.66,16.17),look=(11.22,39.75,17.48),focal=43.,room=mounts.MAIN),
}


def camera(scene, label, station):
    data=bpy.data.cameras.new(label)
    view=bpy.data.objects.new(label,data)
    scene.collection.objects.link(view)
    view.location=mounts.xyz(*station["eye"])
    view.rotation_euler=(mounts.xyz(*station["look"])-view.location).to_track_quat("-Z","Y").to_euler()
    data.lens=station["focal"]
    data.clip_start=.055
    scene.camera=view
    bpy.context.view_layer.update()
    return view


def options(scene, interior_study=False, stage=None):
    world=bpy.data.worlds.new("496 · 固定检验环境")
    world.use_nodes=True
    node=world.node_tree.nodes.get("Background")
    env={None:((.62,.67,.73,1.),.33),0:((.62,.67,.73,1.),.33),
         1:((.46,.51,.63,1.),.16),2:((.37,.435,.53,1.),.08)}
    node.inputs[0].default_value,node.inputs[1].default_value=env[stage]
    scene.world=world
    scene.render.engine="CYCLES"
    scene.render.threads_mode="FIXED"
    scene.render.threads=3
    scene.render.resolution_x,scene.render.resolution_y=640,440
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.film_transparent=False
    scene.render.use_persistent_data=False
    scene.cycles.device="CPU"
    scene.cycles.samples=13
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.054
    scene.cycles.max_bounces=5
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=.10 if stage in (None,0) else .33
    if interior_study:
        # Fixed fill only for the unenergized joint comparison. It is never part of the handoff file.
        fixture=bpy.data.lights.new("仅检验 · 等量散射光",type="AREA")
        lamp=bpy.data.objects.new(fixture.name,fixture)
        scene.collection.objects.link(lamp)
        lamp.location=scene.camera.location+mounts.UP*.08
        forward=scene.camera.matrix_world.to_quaternion() @ mounts.UP
        lamp.rotation_euler=(-forward+mounts.UP*.31).to_track_quat("-Z","Y").to_euler()
        fixture.size=.65
        fixture.energy=66


def frame(label, variant, path, gate=None, diagnostic=False):
    station=STATIONS[label]
    scene=open_scene(path)
    view=camera(scene,label,station)
    options(scene,diagnostic,gate[0] if gate else None)
    receipt={}
    if gate is not None:
        state=lights.apply_lighting(scene,rooms=(station["room"],))
        assert state["passed"] and state["areas"]
        receipt=controls(scene,*gate)
    shot=OUT/(label+"-"+variant+".png")
    scene.render.filepath=str(shot)
    print("496 preview",label,variant,flush=True)
    bpy.ops.render.render(write_still=True)
    return {"file":shot.name,"sha256":mounts.sha(shot),"asset_sha256":mounts.sha(path),
            "camera_world_matrix":[list(row) for row in view.matrix_world],"focal_length_mm":view.data.lens,
            "selection":receipt,"same_inspection_fill":diagnostic}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("geometry","use"))
    parser.add_argument("--only",nargs="+")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    OUT.mkdir(exist_ok=True)
    readback=OUT/"样张与机位.json"
    report=json.loads(readback.read_text(encoding="utf8")) if readback.exists() else {"pixels":[640,440],"looks":{}}
    if args.stage=="geometry":
        picks=[("首层梯口","原罩",mounts.PACKED,None,True),("首层梯口","避开梯段",DERIVED,None,True),
               ("首层门内","原罩",mounts.PACKED,None,True),("首层门内","吸顶格栅",DERIVED,None,True)]
    else:
        picks=[("首层门内","傍晚使用",DERIVED,(1,1,0),False),
               ("负一层餐位","日间使用",DERIVED,(0,1,0),False),
               ("北雨篷","夜间待用",DERIVED,(2,0,0),False),("北雨篷","夜间通行",DERIVED,(2,0,1),False),
               ("首层格栅近看","承托与分格",DERIVED,None,True)]
    if args.only:
        picks=[item for item in picks if item[0] in args.only]
    for label,variant,path,gate,diagnostic in picks:
        report["looks"].setdefault(label,{})[variant]=frame(label,variant,path,gate,diagnostic)
        readback.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
