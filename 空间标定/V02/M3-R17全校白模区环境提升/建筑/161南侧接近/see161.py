"""Two fixed, low-resolution stills of the 161 approach and its optional lobby use."""

from pathlib import Path
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE),str(ROOT)]
from audit161 import SOURCE, STATION, cid, load, save, sha
import daylight171
import director17 as director
import reception_light161 as lamp
from south161 import apply,CODE


OUT = HERE/"同机位"
SITE = ROOT/"工作/精修/联合景观.blend"
SKY = ROOT/"实景精修/装配/日照与远岸.blend"
LOCAL = {"E+02 N+01 · 接地与绿地","E+02 N+01 · 地面道路与广场","E+02 N+01 · 水面参考"}


def inside_loaded_scope(scene):
    with bpy.data.libraries.load(str(SITE),link=False) as (available,selected):
        selected.objects = [name for name in available.objects if name in LOCAL]
    for obj in selected.objects:
        scene.collection.objects.link(obj)
    inner = bpy.data.collections[f"Interior_{CODE}"]
    culled = 0
    for obj in inner.all_objects:
        if obj.type!="MESH" or obj.hide_render:
            continue
        points = [obj.matrix_world@Vector(p) for p in obj.bound_box]
        if min(p.x for p in points)>681. or max(p.x for p in points)<632. or min(p.y for p in points)>344. or min(p.z for p in points)>20.0:
            obj.hide_render = True
            culled += 1
    return {"terrain":[cid(obj) for obj in selected.objects],"interior_off_near_view":culled,"site_sha256":sha(SITE)}


def camera(scene,key,row):
    m = bpy.data.cameras.new(key)
    camera = bpy.data.objects.new(key,m)
    scene.collection.objects.link(camera)
    camera.matrix_world = Matrix(row["projection"])
    m.lens = row["lens"]
    m.clip_start = .055
    m.clip_end = 650.
    return camera


def photograph(scene,view,key,variant):
    image = OUT/(key+"-"+variant+".png")
    scene.render.filepath = str(image)
    print("161 local still",key,variant,len(scene.objects),director.mem(),flush=True)
    bpy.ops.render.render(write_still=True)
    return {"file":image.name,"sha256":sha(image),"projection":[list(a) for a in view.matrix_world],"lens_mm":view.data.lens}


def configure(scene):
    director.sky17.install(scene)
    daylight171.controls(scene)
    daylight171.exposure(scene)
    director.import_groups(scene,SKY,[director.GROUP],world=True)
    scene["场地 · 铺面湿润"] = .13
    scene[director.indoor17.CAMERA_SWITCH] = 1
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.use_persistent_data = False
    scene.render.film_transparent = False
    scene.render.resolution_x,scene.render.resolution_y = 640,400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 7
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .06
    scene.cycles.max_bounces = 7
    scene.cycles.transmission_bounces = 6
    scene.cycles.sample_clamp_indirect = 7.


def main():
    begin = time.monotonic()
    OUT.mkdir(exist_ok=True)
    station = {k:load(STATION/f"{k}_{v}.json") for k,v in (("D06","廊下校色"),("D09","二次接边"))}
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    # Bind the material changes before activating the small preview mask, as the assembly does.
    views = {k:camera(scene,k,row) for k,row in station.items()}
    configure(scene)
    ground = inside_loaded_scope(scene)
    output = {}
    for variant in ("原签名","新饰面自然光","门厅日间使用"):
        if variant=="新饰面自然光":
            applied = apply(scene,CODE)
            assert applied["passed"],applied
        for key,view in views.items():
            if variant=="新饰面自然光" and key=="D09":
                continue
            scene.camera = view
            row = station[key]
            scene[daylight171.LOCAL] = row["local_hour"]
            solar = director.sky17.look(scene,0,row["cloud"])
            regular = director.indoor17.apply(scene,[CODE])
            extra = None
            if variant=="门厅日间使用":
                scene[lamp.USE_DAY] = 1
                extra = lamp.apply(scene,allow_editable=True)
                assert extra["passed"]
            scene.view_layers[0].update()
            out = photograph(scene,view,key,variant)
            if variant!="原签名":
                assert out["projection"]==output[key+"-原签名"]["projection"]
            output[key+"-"+variant] = {**out,"sun":solar,"ordinary_indoor_receipt":regular,"south_foyer_fixture_status":extra}
    save(OUT/"南廊同机位回执.json",{"passed":True,"signed_building_sha256":sha(SOURCE),"material_entry_sha256":sha(HERE/"south161.py"),
         "light_entry_sha256":sha(HERE/"reception_light161.py"),"context":ground,"views":output,
         "seconds":round(time.monotonic()-begin,2),"form":"原门、南廊、新门槛承托及路侧同保存位置；D06另有只校材料的对照。"})


if __name__=="__main__":
    main()
