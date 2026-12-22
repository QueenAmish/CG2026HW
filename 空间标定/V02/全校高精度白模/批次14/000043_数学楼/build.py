"""Rebuild the 336 historic teaching-period white model in Blender.

Run in Blender 5.2 from this directory:
    blender -b -t 4 --python build.py
Use render.py after reopening the saved model to regenerate the review images.
"""

import gzip
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from building_data import EAVE, LEVELS, RIDGE, Plan
from envelope import build_envelope
from interior import build_interiors
from model_geom import Model
from site_grade import Grade


def render_setup(scene, camera):
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.display.render_aa = "16"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.studio_light = "paint.sl"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.background_type = "WORLD"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.cavity_ridge_factor = 1.31
    scene.display.shading.cavity_valley_factor = 1.21
    scene.display.shading.curvature_ridge_factor = .82
    scene.display.shading.curvature_valley_factor = 1.11
    scene.display.shading.show_object_outline = False
    scene.display.shading.show_specular_highlight = True
    scene.display.shading.show_xray = False
    scene.world.color = (.835,.826,.803)
    scene.display.shadow_shift = .16
    scene.display.shadow_focus = .68


def main():
    campus = json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "SYSU · 336 historic mathematics building"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.length_unit="METERS"
    scene.unit_settings.scale_length=1.0
    model=Model(campus,scene)
    plan=Plan(model)
    if scene.world is None:
        scene.world=bpy.data.worlds.new("White model studio")
    grade=Grade(model,plan,ROOT/campus["context_terrain"])
    grade.build()
    build_envelope(model,plan)
    build_interiors(model,plan)

    references=model.collection("Review cameras and references",scene.collection)
    camera_data=bpy.data.cameras.new("Review camera")
    camera_data.clip_start=.045
    camera_data.clip_end=300
    camera=bpy.data.objects.new("Review camera",camera_data)
    references.objects.link(camera)
    render_setup(scene,camera)
    target=Vector(model.world(plan.cx,plan.cy,28.5))
    camera.location=model.world(plan.w+25,-65,57)
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera_data.type="ORTHO"
    camera_data.ortho_scale=71
    scene.render.resolution_x=1450
    scene.render.resolution_y=980
    bpy.context.view_layer.update()
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                view=area.spaces.active.region_3d
                view.view_location=target
                view.view_rotation=(camera.location-target).to_track_quat("Z","Y")
                view.view_distance=82
                area.spaces.active.shading.color_type="MATERIAL"
    (ROOT/"model.json").write_text(json.dumps({
        "part_id":campus["part_id"],"entity_id":campus["entity_id"],
        "geometry_revision":campus["geometry_revision"],"display_revision":"WM-336-R1",
        "name":"336栋旧数学楼","represented_period":"Historical public teaching and academic use, c. 2015–2019.",
        "model_limit":"Exterior is partial aerial interpretation. All room positions, internal passage arrangements, counts and elevations are designed. Given historical room functions do not identify their mapped location or its present-day use.",
        "scene":scene.name,"collection":"Campus_Model","coordinates":campus["coordinates"],
        "local_origin_xy_m":model.world(0,0)[:2],
        "local_x_axis_world":list(model.u),"local_y_axis_world":list(model.v),
        "wall_footprint_local_m":[plan.x0,plan.x1,plan.y0,plan.y1],
        "frozen_perimeter_local_m":[0,plan.w,0,plan.d],
        "wall_footprint_area_m2":(plan.x1-plan.x0)*(plan.y1-plan.y0),
        "south_eave_z_m":EAVE,"main_ridge_z_m":RIDGE,
        "frozen_roof_z_m":campus["display_roof_z_m"],"roof_state":"photo_estimated",
        "levels":[{"id":f"L{i+1}","floor_z_m":z,"state":"inferred","existence_state":"documented",
                   "existence_source_ids":["E04"]} for i,z in enumerate(LEVELS)],
        "rooms":model.rooms,"control_points":model.controls,"paths":model.paths,
        "site_contacts":model.contact,"site_display":grade.site_report,"entry":grade.entry_report,
        "opening_checks":model.openings,"stairs_checks":model.stair_checks,
        "physical_support_checks":model.support_checks,
    },ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    terrain={"vertices":[model.world(*v) for v in grade.mesh_points],"faces":grade.mesh_faces,
             "bounds_local_m":grade.site_report["patch_bounds_local_m"],
             "display_revision":"WM-336-R1"}
    (ROOT/"site_display.json.gz").write_bytes(gzip.compress(json.dumps(
        terrain,separators=(",",":")).encode(),mtime=0))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    print(json.dumps({"model":str(ROOT/"model.blend"),"components":len(model.components),
                      "rooms":len(model.rooms),"paths":len(model.paths),
                      "entry":grade.entry_report,"site":grade.site_report},ensure_ascii=False))


if __name__ == "__main__":
    main()

