"""Use the old approved cameras to review the same local R17 copy before and after."""

import argparse
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
sys.path[:0] = [str(HERE),str(STAGE)]

import director17 as director
from capture_lingnan171 import append, digest
from check_lingnan171 import scope
from lingnan171 import apply
from sign_lingnan171 import apply_cached


CAMERAS = {
    "B04": ((137.59,441.60,12.2),(129.6,399.95,16.52),36.),
    "B05": ((110.46,317.53,15.95),(124.,387.,19.7),33.),
    "B17": ((120.3,355.4,14.2),(129.5,399.,15.4),26.),
}


def building(scene,code, interiors=False):
    path = STAGE / "实景精修/装配/实网格" / (code + ".blend")
    if not path.is_file():
        path = STAGE / "装配/实网格" / (code + ".blend")
    if not path.is_file():
        return None
    names = [f"R17_Out_{code}"]
    if interiors:
        names.append(f"R17_In_{code}")
    with bpy.data.libraries.load(str(path),link=False) as (available, selected):
        if not set(names) <= set(available.collections):
            raise ValueError(f"没有保存的 {code} 场景集合")
        selected.collections = names
    for group in selected.collections:
        scene.collection.children.link(group)
    return path


def exterior(scene, partial, key):
    for obj in partial:
        bpy.data.objects.remove(obj,do_unlink=True)
    path = building(scene,"000038",True)
    neighbors = {}
    for code in (("000010","000289","000002") if key=="B05" else
                 ("000010","000289") if key=="B17" else ("000010",)):
        beyond = building(scene,code)
        if beyond:
            neighbors[code] = digest(beyond)
    return path,neighbors


def visible_trees(path, camera, key):
    rows = append(path,lambda n:("lingnan_established_trees" in n or
                                 (key!="B04" and n.startswith("R17 北湖 · tall_palm · "))))
    kept = []
    for o in rows:
        ids = list(o.get("r17_north_ids",()))
        target = [name for name in ids if ("LN-GATE-TREES" in name if key=="B04"
                                          else "LN-S-PALM" in name or "T-ST-E-S-01" in name)]
        if not target or len(ids) != len(o.data.vertices):
            bpy.data.objects.remove(o,do_unlink=True)
            continue
        edit = bmesh.new()
        edit.from_mesh(o.data)
        edit.verts.ensure_lookup_table()
        discard = [v for i,v in enumerate(edit.verts) if ids[i] not in target]
        if discard:
            bmesh.ops.delete(edit,geom=discard,context="VERTS")
        edit.to_mesh(o.data)
        edit.free()
        o["r17_north_ids"] = target
        o.data.update()
        kept.extend(target)
        for modifier in o.modifiers:
            tree = modifier.node_group
            for node in tree.nodes if tree else ():
                if node.type == "OBJECT_INFO":
                    ref = node.inputs.get("Object")
                    if ref and ref.default_value and ref.default_value.type == "CAMERA":
                        ref.default_value = camera
    return kept


def render(scene,path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return digest(path)


def take(key):
    base = STAGE / "实景精修/装配/南校园地表与景观.blend"
    scene, _, partial = scope(base)
    architecture,neighbors = exterior(scene,partial,key)
    director.sky17.install(scene)
    director.import_groups(scene,director.SKY,[director.GROUP],world=True)
    director.sky17.exposure(scene)
    director.sky17.look(scene,0,.139)
    eye, look, lens = CAMERAS[key]
    opt = bpy.data.cameras.new("原比对镜头 "+key)
    cam = bpy.data.objects.new("岭南堂比对 "+key,opt)
    scene.collection.objects.link(cam)
    opt.lens = lens
    cam.location = eye
    cam.rotation_euler = (Vector(look)-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.camera = cam
    protected = visible_trees(base,cam,key)
    scene[director.indoor17.CAMERA_SWITCH] = 1
    lights = director.indoor17.apply(scene,["000038"])
    director.sky17.look(scene,0,.139)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 7
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.transmission_bounces = 4
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.render.resolution_x,scene.render.resolution_y = 640,400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.use_persistent_data = False
    scene.view_layers[0].update()
    matrix = [list(v) for v in cam.matrix_world]
    out = HERE / "同机位"
    out.mkdir(exist_ok=True)
    a = render(scene,out/(key+"-当前地表.png"))
    contact = apply(scene)
    assert contact["passed"]
    lettering = apply_cached(scene)
    assert lettering["passed"]
    assert [list(v) for v in cam.matrix_world] == matrix
    b = render(scene,out/(key+"-局部接回.png"))
    note = {"camera":key,"eye_xyz":eye,"look_xyz":look,"lens":lens,"same_context":True,
            "source_sha256":digest(base),"exterior_sha256":digest(architecture),
            "before_image_sha256":a,"after_image_sha256":b,
            "local_original_palms":sum("LN-S-PALM" in t for t in protected),"original_view_trees":protected,
            "adjacent_buildings":neighbors,"actual_indoor":lights,"lettering":lettering,
            "contact":contact,"scope":"岭南堂室内外、原地表及可核相邻建筑与树位的小范围样张"}
    (out/(key+"-实看记录.json")).write_text(json.dumps(note,ensure_ascii=False,indent=2)+"\n",encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--view",choices=list(CAMERAS),required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    take(args.view)
