"""Grounded still comparisons for the 301 lake arc. No complete campus scene is opened."""

import gzip
import json
from pathlib import Path
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
sys.path[:0] = [str(HERE),str(STAGE)]
from audit301 import GROUND, ORIGINAL, PICTURES, SOURCE, cid, load, save, sha, source_name
import director17 as director
from xiong301 import CODE, apply

OUT = HERE/"同机位"
CHART = STAGE/"道路/园东湖东岸/园东湖树位真实点来源.json"
LOCAL = (470.,-136.,620.,-8.)
WOOD = ((497.,-77.,563.,-37.),(579.,-121.,602.,-20.))
NEARBY = STAGE/"实景精修/装配/实网格/000030.blend"
SHORE = STAGE/"道路/园东湖东岸/园东湖岸缘独立增量库.blend"
SHORE_GROUP = "R17 · 园东湖东南岸局部接合"


def overlap(bounds, box):
    a,b = bounds
    x1,y1,x2,y2 = box
    return a[0]<=x2 and b[0]>=x1 and a[1]<=y2 and b[1]>=y1


def append(scene,path,accept):
    with bpy.data.libraries.load(str(path),link=False) as (available,selected):
        selected.objects = [name for name in available.objects if accept(name)]
    for obj in selected.objects:
        scene.collection.objects.link(obj)
    return selected.objects


def keep_trees(scene):
    names = {item["datablock"] for item in load(CHART)["records"]}
    hosts = append(scene,GROUND,names.__contains__)
    retained = []
    for host in hosts:
        ids = list(host.get("r17_tree_ids",()))
        world = host.matrix_world
        assert len(ids)==len(host.data.vertices)
        extra = []
        keep = []
        for vertex, key in zip(host.data.vertices,ids,strict=True):
            point = world@vertex.co
            if any(overlap((point,point),area) for area in WOOD):
                keep.append(key)
            else:
                extra.append(vertex.index)
        if not keep:
            bpy.data.objects.remove(host,do_unlink=True)
            continue
        if extra:
            edit = bmesh.new()
            edit.from_mesh(host.data)
            edit.verts.ensure_lookup_table()
            bmesh.ops.delete(edit,geom=[edit.verts[i] for i in extra],context="VERTS")
            edit.to_mesh(host.data)
            edit.free()
            host.data.update()
        host["r17_tree_ids"] = keep
        retained.extend(keep)
    return retained


def link_surroundings(scene):
    with gzip.open(STAGE/"工作/环境构件索引.json.gz","rt",encoding="utf8") as stream:
        records = json.load(stream)
    names = {row["name"] for row in records if row["visible"] and row.get("bounds") and overlap(row["bounds"],LOCAL)
             and (row["id"].startswith(("CAMPUS/TERRAIN/","SYSU-SC/B3A-01/EASTBANK-R02/","SYSU-SC/B3A-01/EASTBANK-R03/"))
                  or row["id"]=="R03-CAMPUS")}
    ground = append(scene,GROUND,names.__contains__)
    if not any("水面" in obj.name for obj in ground):
        raise ValueError("Missing the saved lake surface in the local still scope")
    with bpy.data.libraries.load(str(SHORE),link=False) as (available,selected):
        assert SHORE_GROUP in available.collections
        selected.collections = [SHORE_GROUP]
    scene.collection.children.link(selected.collections[0])
    tree_ids = keep_trees(scene)
    with bpy.data.libraries.load(str(NEARBY),link=True) as (available,selected):
        assert "R17_Out_000030" in available.collections
        selected.collections = ["R17_Out_000030"]
    scene.collection.children.link(selected.collections[0])
    anchors = load(director.ASSET.parent/"现场落位.json")["objects"]
    selection = {item["id"][-8:] for item in anchors if overlap((item["position"],item["position"]),LOCAL)}
    furniture = append(scene,director.ASSET,lambda name:name.rsplit(" ",1)[-1] in selection)
    return {"surface_input_sha256": sha(GROUND),"nearby_signature":sha(NEARBY),"public_ground_objects":len(ground),
            "water_components":[cid(obj) for obj in ground if "水面" in obj.name],"saved_tree_ids":tree_ids,
            "nearby_shore_asset_sha256":sha(SHORE),"public_fixture_ids":[cid(obj) for obj in furniture]}


def camera(scene,name,station=None,eye=None,look=None,lens=None):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    if station:
        data.lens = station["lens"]
        obj.matrix_world = Matrix(station["projection"])
    else:
        data.lens = lens
        obj.location = eye
        obj.rotation_euler = (Vector(look)-obj.location).to_track_quat("-Z","Y").to_euler()
    data.clip_start = .055
    data.clip_end = 900.
    return obj


def view(scene,eye):
    scene.camera = eye
    for graph in bpy.data.node_groups:
        if graph.bl_idname=="GeometryNodeTree" and not graph.library and (node:=graph.nodes.get("R17_ACTIVE_VIEW")):
            node.inputs["Object"].default_value = eye
    scene[director.indoor17.CAMERA_SWITCH] = 1
    lighting = director.indoor17.apply(scene,[CODE])
    scene.view_layers[0].update()
    return lighting


def east_base(scene, eye):
    deps = bpy.context.evaluated_depsgraph_get()
    matrix = eye.matrix_world
    pixels = [(x,y) for x in (.10,.20,.27,.50,.72,.83,.92) for y in (.939,.959,.978)]
    camera_hits = []
    for x,y in pixels:
        vector = Vector(((x-.5)*36./eye.data.lens,(.5-y)*36./eye.data.lens*.625,-1.))
        direction = (matrix.to_3x3()@vector).normalized()
        hit,point,n,face,obj,_ = scene.ray_cast(deps,matrix.translation,direction,distance=65.)
        if hit and face>=0 and obj.type=="MESH" and face<len(obj.data.polygons):
            slot = obj.material_slots[obj.data.polygons[face].material_index].material
            camera_hits.append({"frame_xy":[x,y],"id":cid(obj),"xyz_m":list(point),"normal":list(n),
                                "material":source_name(slot) if slot else None})

    axes = load(ORIGINAL/"layout_xiong.json")["transform"]
    org,east,south = (axes[k] for k in ("origin_local_xy_m","u_axis_east","s_axis_south"))
    controls = []
    public = [obj for obj in scene.objects if cid(obj) in {"CAMPUS/TERRAIN/2/-1/0","CAMPUS/TERRAIN/2/-1/1"}]
    bearing = [obj for obj in scene.objects if cid(obj).startswith(("L1.floor.00","site.foundation.shoe",
                                                                   "site.east.landing.","site.east.entry-step."))]
    for u in (39.9,40.5,41.0):
        for s in (10.,12.,13.8,15.2,17.6,20.1,21.8,24.7,26.3):
            p = Vector((*[org[i]+east[i]*u+south[i]*s for i in range(2)],16.3))
            samples = {}
            for obj in public+bearing:
                inv = obj.matrix_world.inverted()
                ok,where,_,_ = obj.ray_cast(inv@p,inv.to_3x3()@Vector((0.,0.,-1.)),distance=2.3)
                if ok:
                    samples[cid(obj)] = round((obj.matrix_world@where).z,6)
            controls.append({"u_s":[u,s],"world_xy":list(p[:2]),"sampled_top_z":samples})
    return {"frame_probe":camera_hits,"door_front_support_sections":controls}


def options(scene,station):
    director.sky17.install(scene)
    director.import_groups(scene,director.SKY,[director.GROUP],world=True)
    director.sky17.exposure(scene)
    director.sky17.look(scene,0,station["cloud"])
    scene["场地 · 铺面湿润"] = .13
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x,scene.render.resolution_y = 640,400
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.use_persistent_data = False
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
    since = time.monotonic()
    OUT.mkdir(exist_ok=True)
    station = load(PICTURES/"T01_草皮二次.json")
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    context = link_surroundings(scene)
    options(scene,station)
    stations = {
        "T01":camera(scene,"T01 · 原草皮取样机位",station=station),
        "南弧廊":camera(scene,"南弧廊 · 岸外察看",eye=(589.0,-86.3,18.4),look=(568.,-66.,21.75),lens=32.),
        "东门":camera(scene,"东门 · 2015 / 2025 正面参照",eye=(599.0,-29.1,18.0),look=(578.9,-29.5,20.7),lens=38.),
    }
    register = {}
    east_under_deck = {}
    for state in ("原签名","校正"):
        if state == "校正":
            assert apply(scene,CODE)["passed"]
        for key,eye in stations.items():
            if state=="原签名" and key=="东门":
                continue
            lighting = view(scene,eye)
            if key == "东门":
                east_under_deck = east_base(scene,eye)
            print("301 local still ready",key,state,len(scene.objects),director.mem(),flush=True)
            out = OUT/(key+"-"+state+".png")
            scene.render.filepath = str(out)
            bpy.ops.render.render(write_still=True)
            key_in = f"{key}-{state}"
            matrix = [list(row) for row in eye.matrix_world]
            if state=="校正" and key!="东门":
                assert register[f"{key}-原签名"]["camera_world"] == matrix
            register[key_in] = {"camera_world":matrix,"lens_mm":eye.data.lens,"cloud":station["cloud"],
                                "file":out.name,"sha256":sha(out),"existing_light_receipt":lighting}
    save(OUT/"同机位成果和环境来源.json",{"passed":True,"signed_301":sha(SOURCE),"entry_sha256":sha(HERE/"xiong301.py"),
         "retained_existing_local_context":context,"published_T01_camera_sha256":sha(PICTURES/"T01_草皮二次.json"),
         "shots":register,"east_step_and_base_probe":east_under_deck,"size":[640,400],
         "scope":"原地表、水面、R03 步道石栏、保存树与 030，完整 301 室内外。两组对照中的相机和场地均固定。",
         "seconds":round(time.monotonic()-since,2)})


if __name__=="__main__":
    main()
