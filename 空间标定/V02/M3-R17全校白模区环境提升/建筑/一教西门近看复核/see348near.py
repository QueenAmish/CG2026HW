"""Small fixed-camera samples. Only the signed First Teaching Building is loaded."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from probe348near import ROOT,CODE,SOURCE,UP,U,V,load,sha,xyz
import west_near348 as near

L25=ROOT/"实景精修/检查图/场景实景复核/L25_日间复核.json"
OUT=HERE/"近看样张"


def eye(scene,key):
    lens=bpy.data.cameras.new(key)
    obj=bpy.data.objects.new(key,lens)
    scene.collection.objects.link(obj)
    scene.camera=obj
    if key.startswith("L25"):
        pose=json.loads(L25.read_text(encoding="utf-8"))
        obj.matrix_world=Matrix(pose["projection"])
        lens.lens=pose["lens"]
    else:
        choices={"西廊直条灯及板底":((3.39,14.42,19.32),(3.63,20.46,20.36),26.),
                 "远柱公告安装面":((1.73,23.14,18.83),(1.22,25.76,18.73),43.),
                 "栏板实缝与浅弧":((-2.65,13.30,21.15),(1.05,15.65,21.495),35.)}
        start,aim,focal=choices[key]
        obj.location=xyz(*start)
        obj.rotation_euler=(xyz(*aim)-obj.location).to_track_quat("-Z","Y").to_euler()
        lens.lens=focal
    lens.clip_start=.06
    bpy.context.view_layer.update()
    return obj


def options(scene,view,key):
    w=bpy.data.worlds.new("348 · 背景校样")
    w.use_nodes=True
    sky=w.node_tree.nodes.get("Background")
    sky.inputs[0].default_value=(.63,.70,.81,1.)
    sky.inputs[1].default_value=.55
    scene.world=w
    sun=bpy.data.lights.new("348 局部日照检查",type="SUN")
    sun.energy=.93
    sun.angle=.22
    external=bpy.data.objects.new(sun.name,sun)
    scene.collection.objects.link(external)
    external.rotation_euler=(.50*U-.49*V-.69*UP).to_track_quat("-Z","Y").to_euler()
    if not key.startswith("L25"):
        display=bpy.data.lights.new("仅近样补光",type="AREA")
        lamp=bpy.data.objects.new(display.name,display)
        scene.collection.objects.link(lamp)
        lamp.location=view.location+UP*.07
        lamp.rotation_euler=view.rotation_euler
        display.energy=32
        display.size=.64
    scene.render.engine="CYCLES"
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.render.use_persistent_data=False
    scene.render.resolution_x, scene.render.resolution_y=(600,399) if key.startswith("L25") else (520,345)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.cycles.device="CPU"
    scene.cycles.samples=11
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.065
    scene.cycles.max_bounces=5
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=.20


def main():
    OUT.mkdir(exist_ok=True)
    experiment={"source_sha256":sha(SOURCE),"entry_sha256":sha(HERE/"west_near348.py"),"case_projection_sha256":sha(L25),"views":{}}
    target=OUT/"同机位和近景回执.json"
    if "--panel" in sys.argv:
        experiment=json.loads(target.read_text(encoding="utf-8"))
        cases=("栏板实缝与浅弧",)
    else:
        cases=("L25局部-既有","L25局部-再核准","西廊直条灯及板底","远柱公告安装面","栏板实缝与浅弧")
    for key in cases:
        scene=load()
        if not key.endswith("既有"):
            result=near.apply(scene,CODE)
            assert result["passed"],result["errors"]
        view=eye(scene,key)
        options(scene,view,key)
        image=OUT/(key+".png")
        scene.render.filepath=str(image)
        print("West near check",key,flush=True)
        bpy.ops.render.render(write_still=True)
        experiment["views"][key]={"file":image.name,"sha256":sha(image),"camera":[list(r) for r in view.matrix_world],
                                   "lens_mm":view.data.lens,"local_inspection_light":not key.startswith("L25")}
        target.write_text(json.dumps(experiment,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    a,b=list(experiment["views"].values())[:2]
    assert a["camera"]==b["camera"] and a["lens_mm"]==b["lens_mm"]


if __name__=="__main__":main()
