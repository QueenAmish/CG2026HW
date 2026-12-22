"""Assemble the localized campus sample with a closed, refractive, animated lake."""
import argparse
from collections import Counter
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/"建筑")]
sys.path[:0]=[str(ROOT/"道路"), str(ROOT/"园林/草被"),str(ROOT/"园林/亭岸复核")]
sys.path.insert(0,str(ROOT/"建筑/深化/廊脚"))
from scene_io import BASE, CONFIG, DATA, PILOT, SCENE, digest, read, write
from refine_scene import refine
from site_materials import lake_material, project, site_material
from lighting import set_environment, interiors, configure_gi
from building_materials import apply_materials
from road_refit import refit as fit_roads
from seat_groundcover import seat_groundcover
from court_planting import make_underplants
from terrace_refit import refit as fit_terrace
from court_base import apply as seat_plinth
from court_surface import fit_under_slab


FINISH = {
    0:"meadow",1:"walk",2:"lane",4:"bank",5:"meadow",7:"paving",8:"paving",9:"lane",10:"meadow",
    13:"meadow",14:"paving",15:"joint",19:"meadow",31:"shade",42:"meadow",46:"meadow",47:"walk",
    52:"meadow",71:"meadow",72:"walk",99:"meadow",100:"walk",119:"walk",120:"meadow",
    123:"joint",130:"shade",142:"shade",143:"bank",201:"lane",202:"washed",203:"apron",204:"walk",
}
PARTS = [("园林/garden.blend","R10_Garden"),("乔木/trees.blend","R10_Trees"),
         ("乔木/understory.blend","R10_Understory")]


def add_collection(root, name):
    layer=bpy.data.collections.new(name)
    root.children.link(layer)
    return layer


def make_mesh(parent, name, coords, triangles, identifier, smooth=False):
    data=bpy.data.meshes.new(name)
    data.from_pydata(coords.tolist(),[],triangles.tolist())
    data.update()
    if data.validate(verbose=False):
        raise ValueError(f"需要修正几何 {identifier}")
    if smooth:
        data.polygons.foreach_set("use_smooth",np.ones(len(data.polygons),dtype=bool))
    obj=bpy.data.objects.new(name,data)
    parent.objects.link(obj)
    obj["component_id"] = identifier
    obj["geometry_revision"] = "R10-SONGYUAN"
    obj["source_status"] = "inferred_display"
    return obj


def ground(scene):
    surfaces=add_collection(scene.collection,"03 · 连续地形与园路")
    with np.load(DATA/"园路与场地.npz") as model:
        vertices,faces=model["vertices"],model["faces"]
    codes = set(faces[:,3])
    if codes-FINISH.keys():
        raise ValueError(f"缺少地面分类 {codes-FINISH.keys()}")
    names=sorted({FINISH[i] for i in codes})
    obj=make_mesh(surfaces,"松园湖片区 · 连续地表",vertices,faces[:,:3],"R10/SITE/GROUND",True)
    for key in names:
        obj.data.materials.append(site_material(key))
    remap=np.array([names.index(FINISH[k]) if k in codes else 0 for k in range(max(codes)+1)],dtype=np.int32)
    obj.data.polygons.foreach_set("material_index",np.ascontiguousarray(remap[faces[:,3]]))
    attr=obj.data.attributes.new("source_surface_code","INT","FACE")
    attr.data.foreach_set("value",faces[:,3].astype(np.int32).copy())
    obj.data.update()
    project(obj,-9.82671)
    for o in bpy.data.collections["02 · 松园路原铺石"].objects:
        for i,slot in enumerate(o.material_slots):
            slot.material=site_material(("granite","lightstone","joint")[i%3])
        project(o,-9.1)
    return {name:int(sum(1 for value in faces[:,3] if FINISH[value]==name)) for name in names}


def lake(scene):
    group=add_collection(scene.collection,"04 · 松园湖 水体与湖床")
    with np.load(DATA/"松园湖波场.npz") as data:
        xy=data["xy"]
        z=float(data["level"].item())
        bed=data["bed"]
        tris=data["faces"]
        edges=data["boundary"]
        offset=data["modes"]
        frequencies=data["harmonics"]
    count=len(xy)
    faces=np.vstack([tris,tris[:,::-1]+count,
                     np.column_stack([edges[:,1],edges[:,0],edges[:,0]+count]),
                     np.column_stack([edges[:,1],edges[:,0]+count,edges[:,1]+count])])
    coordinates=np.vstack((np.column_stack((xy,np.full(count,z))),np.column_stack((xy,bed))))
    water=make_mesh(group,"松园湖 · 重力与毛细波",coordinates,faces,"R10/LAKE/VOLUME")
    water.data.materials.append(lake_material())
    water["source_record_id"]=CONFIG["water"]["source"]
    water["water_display_z_m"]=z
    water["depth_status"]="inferred"
    water["wind_status"]="inferred"
    water["wave_spectrum"]="24 linear finite-depth components; shore displacement pinned to zero"
    smooth=np.zeros(len(faces),dtype=bool)
    smooth[:len(tris)]=True
    water.data.polygons.foreach_set("use_smooth",smooth)
    water.data.update()
    water.shape_key_add(name="静水位 · EGM2008 显示值",from_mix=False)
    phase_length=int(CONFIG["water"]["fps"]*CONFIG["water"]["loop_seconds"])
    for i,delta in enumerate(offset):
        harmonic=int(frequencies[i//2])
        key=water.shape_key_add(name=f"行波 {harmonic:02d} · {('正弦','余弦')[i%2]}",from_mix=False)
        key.slider_min=-1.
        deformed=coordinates.copy()
        deformed[:count,2]+=delta
        key.data.foreach_set("co",deformed.astype(np.float32).ravel())
        for f in range(phase_length+1):
            phase=math.tau*harmonic*f/phase_length
            key.value = math.sin(phase) if i%2 else math.cos(phase)
            key.keyframe_insert(data_path="value",frame=f+1)
    bottom=make_mesh(group,"松园湖 · 缓降浅滩与湖底",np.column_stack((xy,bed-.008)),tris,"R10/LAKE/BED",True)
    bottom.data.materials.append(site_material("silt"))
    project(bottom)
    scene.frame_set(1)
    return {"vertices":len(coordinates),"wave_keys":len(offset),"water_display_z_m":z,"triangles":len(faces)}


def append_group(path,name):
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        if name not in src.collections:
            raise ValueError(f"装配缺少集合 {name}")
        dst.collections = [name]
    group=dst.collections[0]
    bpy.context.scene.collection.children.link(group)
    return {"sha256":digest(path),"collection":name,"objects":len(group.all_objects)}


def add_cameras(scene):
    group=add_collection(scene.collection,"06 · 相机")
    cameras=read(ROOT/"机位.json")
    room_list=read(ROOT/"建筑/室内复验机位.json")["views"]
    views=[("000287","m203","10_善思堂国际会议厅"),("000287","m201","11_善思堂课堂"),
           ("000274","salon","12_校友之家沙龙"),("000274","gallery","13_校友之家展室"),
           ("000278","atrium","14_松涛园中庭"),("000278","western","15_松涛园四层西餐区")]
    for part,space,key in views:
        row=room_list[part][space]
        cameras.append({"key":key, "eye":row["eye"], "aim":row["target"], "lens":row["focal_length_mm"],"part":part})
    for pose in cameras:
        data=bpy.data.cameras.new(pose["key"])
        data.lens=pose["lens"]
        data.sensor_width=36.
        data.clip_start=.045
        data.clip_end=1800.
        data.passepartout_alpha=1.
        if "ortho" in pose:
            data.type="ORTHO"
            data.ortho_scale=pose["ortho"]
        obj=bpy.data.objects.new(pose["key"],data)
        group.objects.link(obj)
        obj.location=pose["eye"]
        obj.rotation_euler=(Vector(pose["aim"])-obj.location).to_track_quat("-Z","Y").to_euler()
        if pose["key"].startswith("01_"):
            scene.camera=obj
    return cameras


def configure_viewport():
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!="VIEW_3D":
                continue
            space=area.spaces.active
            space.region_3d.view_distance=178.
            space.region_3d.view_location=(305.,352.,14.)
            space.region_3d.view_perspective="CAMERA"
            space.region_3d.view_camera_zoom=7.
            space.shading.color_type="MATERIAL"
            space.shading.show_cavity=True
            space.clip_end=2300.
            space.overlay.show_overlays=False


def build(preview=False):
    profile=read(DATA/"建筑与场地输入.json")
    if digest(BASE)!=profile["raw_scene_sha256"]:
        raise ValueError("底稿与 R09 提取指纹不符")
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.name="松园湖 · 386 善思堂　371 同舟轩　359 松涛园"
    scene["edition"]="R10"
    scene["scope"]="Songyuan Lake · N 23.0996 E 113.2925 project origin · R09 local coordinates"
    scene["coordinate_reference"]="EPSG:32649 V01 / metre +X east +Y north +Z up / EGM2008 display"
    scene["source_R09_sha256"]=profile["r09_scene"]
    scene["vertical_measurements"]="display estimates only"
    scene["source_terrain_sha256"]=read(DATA/"地表与波场计算.json")["source_sha256"]
    scene.render.filepath="//"
    configure_gi(scene)
    grouped={part:list(bpy.data.collections[row["wrapper"]].all_objects) for part,row in profile["geometry"].items()}
    finishes=apply_materials(grouped)
    for part,data in finishes.items():
        if data["unmapped_source_slots"]:
            raise ValueError(f"未识别的建筑材质 {part} {data['unmapped_examples']}")
    for obj in grouped["000287"]:
        if obj.get("component_id")=="site.lakeshore_transition":
            for slot in obj.material_slots:
                slot.material=site_material("bank")
            project(obj)
    print("BUILDINGS",[(k,data["objects"],data["slots"]) for k,data in finishes.items()],flush=True)
    topography=ground(scene)
    wave=lake(scene)
    print("SURFACES",topography,wave,flush=True)
    appended=[append_group(ROOT/path,name) for path,name in PARTS]
    revisions=refine(scene,grouped)
    revisions["road_profiles"]=fit_roads(scene)
    revisions["court_ground"]=fit_under_slab(scene)
    revisions["court_plinth"]=seat_plinth(scene)
    appended.append(append_group(ROOT/"园林/草被/grass.blend","R10_Groundcover"))
    surface=next(o for o in scene.objects if o.get("component_id")=="R10/SITE/GROUND")
    revisions["groundcover"]=seat_groundcover(surface,scene)
    revisions["terrace"]=fit_terrace(scene)
    revisions["court_herbs"]=make_underplants(add_collection(scene.collection,"08 · 善思堂内院地被"))
    print("REFINED",len(revisions["moved_plants"]),len(revisions["buffer_trees"]),flush=True)
    lights=add_collection(scene.collection,"05 · 日光与室内灯")
    set_environment(scene,lights,CONFIG["light"])
    interiors(lights,profile["geometry"])
    cameras=add_cameras(scene)
    from close_court import enhance
    enhance(scene,{"revisions":revisions,"cameras":cameras})
    scene.frame_set(1)
    bpy.context.view_layer.update()
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    configure_viewport()
    for image in bpy.data.images:
        if image.type=="IMAGE" and image.source=="FILE" and not image.packed_file and image.has_data:
            image.pack()
    target=PILOT/"复拟整合.blend" if preview else SCENE
    target.parent.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    info={"sha256":digest(target),"surfaces":topography,"building_finishes":finishes,"water":wave,
          "append":appended,"world_and_lights":len(lights.objects),"cameras":cameras,
          "scene_objects":len(scene.objects),"types":dict(Counter(obj.type for obj in scene.objects)),
          "config":CONFIG,"material_count":len(bpy.data.materials)}
    info["revisions"]=revisions
    write((PILOT if preview else DATA)/"集成记录.json",info)
    print("SAVED",target,len(scene.objects),len(bpy.data.libraries),len(bpy.data.images),info["sha256"],flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--preview",action="store_true")
    opts=cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    build(opts.preview)
