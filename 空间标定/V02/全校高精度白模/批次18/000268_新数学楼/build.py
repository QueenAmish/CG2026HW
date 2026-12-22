"""Build and save the editable 266 new Mathematics Building from its reviewed plans."""
import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from external import building_shell, deck_walk, finish_roofs, general_site
from layout import build_room_levels
from mesh_parts import Building, collection


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def make_camera(build):
    scene=build.scene
    display=scene.display.shading
    display.light="STUDIO"
    display.color_type="MATERIAL"
    display.show_shadows=True
    display.show_cavity=True
    display.cavity_type="BOTH"
    display.curvature_ridge_factor=1.21
    display.curvature_valley_factor=.96
    display.show_specular_highlight=False
    display.background_type="WORLD"
    display.show_object_outline=False
    scene.render.engine="BLENDER_WORKBENCH"
    scene.world = bpy.data.worlds.new("Neutral review background")
    scene.world.color=(.76,.776,.793)
    scene.view_settings.view_transform="Standard"
    scene.render.resolution_x=1520
    scene.render.resolution_y=1050
    scene.render.resolution_percentage=100
    cameras=collection(scene.collection,"Review cameras")
    data=bpy.data.cameras.new("266 Overview")
    obj=bpy.data.objects.new("266 Overview",data)
    cameras.objects.link(obj)
    loc=Vector(build.world(-51,-79,68))
    target=Vector(build.world(19,31,29.0))
    obj.location=loc
    obj.rotation_euler=(target-loc).to_track_quat("-Z","Y").to_euler()
    data.type="ORTHO"
    data.ortho_scale=93
    data.clip_start=.065
    data.clip_end=540
    scene.camera=obj


def write_model():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="SYSU SC 266"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.0
    campus=read("campus_input.json")
    plan=read("预审方案.json")
    with gzip.open(HERE/"geometry_input.json.gz","rt",encoding="utf-8") as f:
        prepared=json.load(f)
    model=Building(scene,plan,campus)
    general_site(model,prepared)
    building_shell(model,prepared)
    build_room_levels(model,prepared)
    finish_roofs(model,prepared)
    deck_walk(model)
    make_camera(model)
    bpy.context.view_layer.update()
    scene["campus_building_number"]="266"
    scene["massing_scope"]="七个占用层以及屋面检修。8–9 公共房层待核。"
    scene["reference_day"]="2024-11-12 校庆改造后"
    for font in list(bpy.data.fonts):
        if font.filepath not in ("","<builtin>"):
            bpy.data.fonts.remove(font,do_unlink=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"model.blend"),compress=True)
    result={key:campus[key] for key in ("part_id","entity_id","geometry_revision")}
    result.update({
        "display_revision":"WM-266-R1",
        "building_number":"266",
        "scene":scene.name,
        "collection":"Campus_Model",
        "coordinates":campus["coordinates"],
        "levels":[{**{key:f[key] for key in ("id","floor_z_m","state","title")},
                   "floor_z_m":38.65 if f["id"]=="RF" else f["floor_z_m"]} for f in plan["levels"]],
        "rooms":model.rooms,
        "control_points":model.anchors,
        "paths":model.paths,
        "site_contacts":model.contacts,
        "openings":model.openings,
        "stairs":model.stair_records,
        "local_sketch_basis":plan["local_sketch_basis"],
        "exterior_outline_local_uv":prepared["outline"],
        "candidate_area_m2":prepared["area_m2"],
        "neighbor_outline_comparison":prepared["site"]["neighbor_outline_comparison"],
        "surface_ties":prepared["site"]["seam_blend"],
        "counted_seats":{"209":149,"415":48,"416":48},
        "unconfirmed_occupied_floors":["L8","L9"],
    })
    (HERE/"model.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"components":len(model.ids),"rooms":len(model.rooms),"paths":len(model.paths),
                      "openings":len(model.openings),"stair_links":len(model.stair_records),
                      "site_contacts":len(model.contacts)},ensure_ascii=False))


if __name__=="__main__":
    write_model()
