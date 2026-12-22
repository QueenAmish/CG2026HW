"""Blender background build entry point for SYSU part 000081."""

import hashlib
import json
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

import geometry_501 as gm
from envelope_501 import BAYS, ENTRY_FRONT, ENTRY_TOE, SOUTH_BAYS, build_roof, build_site, build_walls
from interior_501 import build_floor, build_rooms, build_stairs
from dormers_196 import DORMER_X, levels_for


def dump(folder, key, payload):
    (folder / (key + ".json")).write_text(json.dumps(payload, indent=2, ensure_ascii=False)+"\n",
                                         encoding="utf-8")


def overview():
    data = bpy.data.cameras.new("501 · 北廊全景")
    cam = bpy.data.objects.new(data.name,data)
    gm.scene.collection.objects.link(cam)
    target = Vector(gm.world((gm.CENTRE,5.1,21.75)))
    cam.location = gm.world((49.0,36.5,30.5))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z","Y").to_euler()
    data.type="ORTHO"
    data.ortho_scale=52
    gm.scene.camera=cam
    gm.scene.render.engine="BLENDER_WORKBENCH"
    shading=gm.scene.display.shading
    shading.light="STUDIO"
    shading.studio_light="paint.sl"
    shading.color_type="MATERIAL"
    shading.show_shadows=True
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.show_object_outline=False
    shading.background_type="WORLD"
    gm.scene.world=bpy.data.worlds.new("501 · 中性摄影棚")
    gm.scene.world.color=(.76,.76,.76)
    gm.scene.render.resolution_x=1500
    gm.scene.render.resolution_y=950
    gm.scene.render.resolution_percentage=100
    for area in bpy.context.screen.areas if bpy.context.screen else []:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
            area.spaces.active.region_3d.view_location=target
            area.spaces.active.region_3d.view_distance=52


def main():
    gm.initialise()
    terrain = gm.Terrain()
    build_walls()
    build_roof()
    entry_points, plinth = build_site(terrain)
    for i in range(len(gm.Z)):
        build_floor(i)
    build_rooms()
    build_stairs(entry_points)
    overview()
    bpy.context.view_layer.update()
    for face_font in list(bpy.data.fonts):
        if face_font.filepath != "<builtin>":
            bpy.data.fonts.remove(face_font,do_unlink=True)
    metadata = {
        **gm.IDENT,
        "name":"501 栋 · 原岭南大学附属中学第四寄宿舍",
        "display_revision":"R19.6-501-B",
        "replaces_display_revision":"R19.4-501-A",
        "previous_stage":"中轴草坪R19.5",
        "scene":gm.scene.name,
        "collection":gm.campus.name,
        "coordinates":gm.CAMPUS["coordinates"],
        "local_frame":{"origin": [gm.OX,gm.OY],"east_long_axis":[gm.UX,gm.UY],
                       "north_short_axis":[-gm.UY,gm.UX]},
        "levels":[{"id":f"L{i+1}","floor_z_m":z,"state":"inferred",
                   "source_ids":["E081-HISTORY","E081-SITE","E081-INTERIOR"]}
                  for i,z in enumerate(gm.Z)],
        "rooms":gm.rooms,
        "control_points":gm.controls,
        "paths":gm.routes,
        "site_contacts":gm.site_contacts,
        "openings_readback":gm.opening_checks,
        "entrance":{
            "orientation":"north-northeast","state":"inferred",
            "threshold": gm.world((gm.CENTRE,gm.Y1,gm.Z[0])),
            "upper_landing":gm.world((gm.CENTRE,ENTRY_FRONT,gm.Z[0])),
            "lowest_riser_toe":gm.world((gm.CENTRE,ENTRY_TOE,terrain.z(gm.CENTRE,ENTRY_TOE))),
            "road_contact":gm.world((gm.CENTRE,16.6,terrain.z(gm.CENTRE,16.6))),
            "reference_site_role":"site",
        },
        "envelope":{
            "north_enclosed_gallery_bay_centres_m": BAYS, "south_window_axes_m": SOUTH_BAYS,
            "width_m": gm.L, "depth_m":gm.D, "main_eave_z_m":gm.EAVE,
            "main_ridge_z_m": gm.RIDGE, "state":"photo_estimated",
            "north_elevation_source":"E081-R196-NORTH",
            "roof_dormers":{label:{"state":status,"front_half_span_m":half,
               "peak_z_m":round(levels_for(half)[1],3)} for label,_x,half,status in
               sorted(DORMER_X,key=lambda row:row[0])},
            "photo_uncertainty":"两端与第三层楼面基准之外的标高仍为实照比例推定",
            "historical_display_roof_z_m":gm.CAMPUS["display_roof_z_m"],
            "roof_plan_world":[gm.world((x,y,gm.EAVE)) for x,y in
                               ((-.11,-.10),(gm.L+.11,-.10),(gm.L+.11,gm.D+.10),(-.11,gm.D+.10))],
            "walls_plan_world":[gm.world((x,y,gm.Z[0])) for x,y in
                                ((gm.X0,gm.Y0),(gm.X1,gm.Y0),(gm.X1,gm.Y1),(gm.X0,gm.Y1))]
        },
        "materials":{k:v.name for k,v in gm.materials.items()},
        "source_hashes":{"site_R193.npz":hashlib.sha256((gm.ROOT/"site_R193.npz").read_bytes()).hexdigest()},
    }
    dump(gm.ROOT,"model",metadata)
    dump(gm.ROOT,"墙脚采样",{"source":"R19.3 保存网格局部实三角形","profile":plinth,
                            "entrance":metadata["entrance"],
                            "contact_check_comparison":"既有地面，石构仅沿实际工程地形落定",
                            "smoothing_or_area_grading":False})
    folder=gm.ROOT/"model.saving.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(folder),compress=True)
    os.replace(folder,gm.ROOT/"model.blend")
    print("501 ready",len(gm.campus.all_objects),"meshes",len(gm.rooms),"rooms")


if __name__=="__main__":
    main()
