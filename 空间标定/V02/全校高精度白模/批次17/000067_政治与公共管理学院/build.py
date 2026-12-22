"""Rebuild the editable Building 507 display from this folder's frozen inputs.

Run with Blender in background and --python-exit-code 1. The evidence-aligned
outer shell and rooms are given by the independently reviewed preproduction
table in 预审/开工草图数据.json.
"""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from exterior_507 import CENTRAL_PIERS, exterior
from geometry import Building, CAMPUS, EAVE_Z, GALLERY, P0, PLAN, RIDGE_Z, U0, U1, V0, VP, Z, world
from interior_507 import interior
from roof_507 import RU1, RV, roof
from site_507 import site


def review_scene(b):
    scene=b.scene
    camera_data=bpy.data.cameras.new("507 Review camera")
    camera=bpy.data.objects.new("507 Review camera",camera_data)
    b.review.objects.link(camera)
    camera.location=world(47.0,-28.0,38.4)
    target=Vector(world(20.5,4.1,23.8))
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera_data.type="ORTHO"
    camera_data.ortho_scale=52
    camera_data.clip_end=240
    scene.camera=camera
    for name,position,energy,size in [
        ("507 Key",world(5.4,-12,41),894,18),("507 Fill",world(34,12,36),480,14),
    ]:
        light_data=bpy.data.lights.new(name,"AREA")
        light=bpy.data.objects.new(name,light_data)
        b.review.objects.link(light)
        light.location=position
        light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
        light_data.energy=energy
        light_data.shape="DISK"
        light_data.size=size
    datum=bpy.data.objects.new("V01 display U and V origin",None)
    datum.empty_display_type="ARROWS"
    datum.empty_display_size=1.85
    datum.location=world(0,0,Z[0])
    b.review.objects.link(datum)
    mesh=bpy.data.meshes.new("Frozen terrain context kept for comparison")
    mesh.from_pydata(b.frozen["vertices"],[],b.frozen["faces"])
    datum=bpy.data.objects.new("V01 frozen terrain reference (hidden)",mesh)
    b.review.objects.link(datum)
    datum.hide_render=True
    datum.hide_viewport=True
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.resolution_x=1500
    scene.render.resolution_y=940
    scene.render.resolution_percentage=100
    scene.display.shading.light="STUDIO"
    scene.display.shading.color_type="MATERIAL"
    scene.display.shading.studio_light="paint.sl"
    scene.display.shading.show_cavity=True
    scene.display.shading.cavity_type="BOTH"
    scene.display.shading.show_object_outline=False
    scene.display.shading.show_shadows=True
    scene.display.shading.background_type="WORLD"
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                view=area.spaces.active
                view.region_3d.view_location=target
                view.region_3d.view_distance=55
                view.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
                view.clip_end=250
                view.shading.color_type="MATERIAL"


def manifest(b):
    source_outline=CAMPUS["frozen_plan"]["coordinates"][0]
    return {
        **{name:CAMPUS[name] for name in ("part_id","entity_id","geometry_revision","osm_id")},
        "scene":b.scene.name,"collection":"Campus_Model","campus_building_number":"507",
        "project_title":"岭南大学附中第一寄宿舍 · 人文高等研究院",
        "display_name":"507 栋 原岭南大学附中第一寄宿舍（现人文高等研究院）",
        "legacy_register_name":CAMPUS["name"],"display_revision":"507-2026-白模R02",
        "era":"2024修缮后、2026使用状态",
        "selection_state":"white_model_candidate",
        "coordinate_system":CAMPUS["coordinates"],
        "survey_status":"本栋实际基底及总高暂无测绘。显示标高与冻结参考分别记录。",
        "frozen_outline":source_outline,
        "display_option":{"id":PLAN["display_option"],"main_wall":PLAN["main_wall"],
                          "north_entrance_projection":PLAN["rear_projection"],
                          "roof":PLAN["roof"],"north_architectural_revision":PLAN["north_revision"],"native_campus_revision_retained":CAMPUS["geometry_revision"],
                          "review_plan":"预审/01_平面叠合与屋面.png","north_refit_sheet":"预审/04_北立面返修剖面.png"},
        "levels":PLAN["levels"],"rooms":b.rooms,"paths":b.paths,"site_contacts":b.contacts,
        "site_model":b.site,"openings":b.openings,
        "control_points":[
            {"component_id":key,"vertex_index":index,"expected_xyz":world(*location)}
            for key,index,location in (
                ("507-L1-STRUCTURAL-SLAB",0,(U0,GALLERY+.015,Z[0]-.247)),
                ("507-L2-SOUTH-GALLERY-DECK",5,(U1,V0,Z[1])),
                ("507-N-PROJECTING-PORTAL-WALL-L1",3,(P0,VP-.39,Z[0])),
                ("507-ROOF-DECK-SOUTH",6,(RU1,RV,RIDGE_Z+.003)),
                ("507-S-FULL-HEIGHT-BRICK-PIER-2",6,(CENTRAL_PIERS[1]+.354,V0+.561,EAVE_Z-.49)),
            )],
    }


def main():
    b=Building()
    approach,exit_walk=site(b)
    exterior(b)
    interior(b,approach,exit_walk)
    roof(b)
    review_scene(b)
    bpy.context.view_layer.update()
    data=manifest(b)
    (ROOT/"model.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    b.scene["display_option"]=PLAN["display_option"]
    b.scene["selection_state"]="white_model_candidate"
    b.scene["number_of_room_paths"]=sum("room_id" in path for path in b.paths)
    b.scene["basis_for_campus_append"]="模型候选按V01世界米制保存，北门凸体见资料与建模依据"
    bpy.context.preferences.filepaths.save_version=0
    if b.font is not None:
        bpy.data.fonts.remove(b.font,do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    print(json.dumps({"saved":"model.blend","meshes":len(b.objects),"rooms":len(b.rooms),
                      "paths":len(b.paths),"actual_openings":len(b.openings)},ensure_ascii=False))


if __name__=="__main__":
    main()
