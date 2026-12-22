"""Render two fixed 609 stations and one cladding detail with the existing local site."""

from pathlib import Path
import argparse
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
PLANTS = STAGE/"园林/西区餐厅林缘"
sys.path[:0] = [str(HERE),str(STAGE),str(PLANTS)]
from audit609 import CACHE, SITE, STATICS, cid, load, save, sha, world
import daylight171
import director17 as director
from dining609 import CODE, apply
from w01_source171 import ground_name, load_objects


OUT = HERE/"同机位"
NEIGHBOR = STAGE/"实景精修/装配/实网格/000267.blend"
SKY = STAGE/"实景精修/装配/日照与远岸.blend"
GROVE = PLANTS/"R17.1西区餐厅临湖两树.blend"


def append_collection(scene,path,name,link=False):
    with bpy.data.libraries.load(str(path),link=link) as (available,chosen):
        assert name in available.collections,(path,name)
        chosen.collections = [name]
    scene.collection.children.link(chosen.collections[0])


def trees(scene):
    field = load(PLANTS/"餐厅已保存支承.json")
    candidates = {r["obj"] for r in field["original_plant_points"] if r["role"]=="tree_point_instances" and r["id"]}
    bounds = set(r["id"] for r in field["original_plant_points"] if r["role"]=="tree_point_instances" and r["id"])
    found = load_objects(scene,SITE,candidates.__contains__,"609 同位既有树")
    trees = []
    for obj in found:
        labels = list(obj.get("r17_tree_ids",()))
        assert len(labels)==len(obj.data.vertices)
        keep = [k for k in labels if k in bounds]
        if not keep:
            bpy.data.objects.remove(obj,do_unlink=True)
            continue
        if labels!=keep:
            edit = bmesh.new()
            edit.from_mesh(obj.data)
            edit.verts.ensure_lookup_table()
            excluded = [edit.verts[i] for i,k in enumerate(labels) if k not in bounds]
            bmesh.ops.delete(edit,geom=excluded,context="VERTS")
            edit.to_mesh(obj.data)
            edit.free()
            obj.data.update()
        obj["r17_tree_ids"] = keep
        trees.extend(keep)
    return trees


def surroundings(scene):
    ground = load_objects(scene,SITE,ground_name,"609 保存的桥、硬铺和湖面")
    nearby_tree_ids = trees(scene)
    append_collection(scene,NEIGHBOR,"R17_Out_000267",link=True)
    append_collection(scene,GROVE,"R17.1 · 西区餐厅 · 临湖两冠")
    manifest = load(director.ASSET.parent/"现场落位.json")["objects"]
    labels = {x["id"][-8:] for x in manifest if -483.<x["position"][0]<-381. and -448.<x["position"][1]<-362.}
    lamps = load_objects(scene,director.ASSET,lambda label:label.rsplit(" ",1)[-1] in labels,"609 签名场地家具")
    return {"current_site_sha256":sha(SITE),"neighbors":{"000267":sha(NEIGHBOR)},"lake_crowns_asset_sha256":sha(GROVE),
            "tree_ids":nearby_tree_ids,"ground_components":[cid(o) for o in ground if not o.hide_render],
            "public_furniture":[cid(o) for o in lamps]}


def camera(scene,name,pose=None):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    if pose:
        obj.matrix_world = Matrix(pose["projection"])
        data.lens = pose["lens"]
    else:
        # Detail viewpoint places the existing glass and cassette geometry in the same crop.
        eye = world(13.3,25.7,16.42)
        look = world(17.4,13.96,17.05)
        obj.location = eye
        obj.rotation_euler = (look-eye).to_track_quat("-Z","Y").to_euler()
        data.lens = 40.
    data.sensor_width = 36.
    data.clip_start = .055
    data.clip_end = 740.
    return obj


def set_view(scene,choice,pose):
    scene.camera = choice
    for graph in bpy.data.node_groups:
        if not graph.library and graph.bl_idname=="GeometryNodeTree" and (node:=graph.nodes.get("R17_ACTIVE_VIEW")):
            node.inputs["Object"].default_value = choice
    scene[director.indoor17.CAMERA_SWITCH] = 1
    lights = director.indoor17.apply(scene,[CODE])
    sun = director.sky17.look(scene,pose["phase"],pose["cloud"])
    scene.view_layers[0].update()
    return {"sun":sun,"actual_rooms_light":lights}


def display(scene,pose):
    director.sky17.install(scene)
    daylight171.controls(scene,pose["local_hour"])
    daylight171.exposure(scene)
    director.import_groups(scene,SKY,[director.GROUP],world=True)
    scene["场地 · 铺面湿润"] = .13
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
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .05
    scene.cycles.max_bounces = 7
    scene.cycles.transmission_bounces = 6
    scene.cycles.sample_clamp_indirect = 7.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake-finish-only",action="store_true")
    cli = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    begin = time.monotonic()
    OUT.mkdir(exist_ok=True)
    stations = {k:load(STATICS/(k+"_二次接边.json")) for k in ("W01","W08")}
    bpy.ops.wm.open_mainfile(filepath=str(CACHE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    ground = surroundings(scene)
    display(scene,stations["W08"])
    views = {k:camera(scene,k,pose) for k,pose in stations.items()}
    views["湖窗近看"] = camera(scene,"湖窗与外挂空调 · 独立近样")
    record = OUT/"同机位成果与签名背景.json"
    account = {}
    if cli.lake_finish_only:
        older = load(record)
        account = older["shots"]
        for shot in account.values():
            shot.setdefault("module_sha256",older["entry_sha256"])
    states = ("校正",) if cli.lake_finish_only else ("原签名","校正")
    for state in states:
        if state=="校正":
            assert apply(scene,CODE)["passed"]
        for key,eye in views.items():
            if cli.lake_finish_only and key=="W01":
                continue
            if key=="湖窗近看" and state=="原签名":
                continue
            lights = set_view(scene,eye,stations.get(key,stations["W08"]))
            out = OUT/(key+"-"+state+".png")
            scene.render.filepath = str(out)
            print("609 still",key,state,len(scene.objects),director.mem(),flush=True)
            bpy.ops.render.render(write_still=True)
            matrix = [list(row) for row in eye.matrix_world]
            if state=="校正" and key in stations:
                assert matrix==account[key+"-原签名"]["camera_world"]
            account[key+"-"+state] = {"file":out.name,"sha256":sha(out),"camera_world":matrix,
                                        "lens_mm":eye.data.lens,"lights":lights,"module_sha256":sha(HERE/"dining609.py")}
    save(record,{"passed":True,"source_packed_sha256":sha(CACHE),"entry_sha256":sha(HERE/"dining609.py"),
         "shared_context":ground,"shots":account,"pixels":[640,400],"elapsed_seconds":round(time.monotonic()-begin,2),
         "scope":"W01 和 W08 保留发表镜头、湖水、地形、桥、相邻建筑和保存乔木。近样另设镜头。样图未接入另行处理的湖脚坡线。"})


if __name__=="__main__":
    main()
