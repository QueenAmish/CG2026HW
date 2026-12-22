"""Render the repaired packed hall and a small ceiling attachment detail, on CPU."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check408 import TEMP,legacy
from inspect408 import CODE,UP,VIEW,load,sha,xyz
import hall408_mounts as hall


def options(scene, detail):
    scene.render.engine="CYCLES"
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.render.resolution_x,scene.render.resolution_y=(640,455) if detail else (670,485)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.use_persistent_data=False
    scene.cycles.device="CPU"
    scene.cycles.samples=16 if detail else 24
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.04
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=.35


def close_camera(scene):
    dc=bpy.data.cameras.new("124 灯槽东端安装检验")
    eye=bpy.data.objects.new(dc.name,dc)
    scene.collection.objects.link(eye)
    eye.location=xyz(42.22,37.22,21.14)
    look=xyz(43.41,39.01,22.00)
    eye.rotation_euler=(look-eye.location).to_track_quat("-Z","Y").to_euler()
    dc.lens=46
    dc.clip_start=.04
    scene.camera=eye
    data=bpy.data.lights.new("124 局部承托检验光",type="AREA")
    lamp=bpy.data.objects.new(data.name,data)
    scene.collection.objects.link(lamp)
    lamp.location=eye.location+UP*.14
    lamp.rotation_euler=(look-lamp.location).to_track_quat("-Z","Y").to_euler()
    data.size=.42
    data.energy=52
    bpy.context.view_layer.update()
    return eye


def main():
    report={"code":CODE,"source_sha256":sha(TEMP),"reference_view_sha256":sha(VIEW),"views":{}}
    for key,detail in (("124会议厅-同向修正",False),("124会议厅-东顶及吊件近样",True)):
        scene=load(TEMP)
        assert hall.review(scene)["passed"] and legacy.review(scene,CODE)["areas"]==5
        if detail:
            eye=close_camera(scene)
        else:
            eye=scene.camera
        options(scene,detail)
        shot=HERE/(key+".png")
        scene.render.filepath=str(shot)
        print("408 preview",key,flush=True)
        bpy.ops.render.render(write_still=True)
        report["views"][key]={"file":shot.name,"sha256":sha(shot),"camera_world_matrix":[list(row) for row in eye.matrix_world],
                              "lens_mm":eye.data.lens,"extra_inspection_light":detail}
        (HERE/"同机位与吊件样张回执.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
