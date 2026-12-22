
"""Portable Blender entry point for the independent 359 cafeteria reconstruction."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from songtao_architecture import NORTH_AXIS, NORTH_GRADE, STAIR_EAST, STAIR_ROOM_X, STAIR_WEST, structure
from songtao_geometry import ATRIUM, BASE_PLAN, ESC_LANES, FIFTH_PLAN, LEVELS, Building, polygon_area
from songtao_interiors import interiors


def entrance_routes(model,steps,stair_links,site_result):
    surface,points,south_points,_=site_result
    z1=LEVELS["L1"]
    outdoor=[[x,y,surface.shown(x,y)] for x,y in points[:4]]
    north=[*outdoor,*steps,[402.0,368.12,z1],[402.0,366.3,z1],[402.0,364.8,z1],
           [402.0,361.25,z1],[402.0,354.1,z1],[402.0,347.03,z1],[431.55,346.45,z1],
           [431.55,332.84,z1],[STAIR_ROOM_X,332.84,z1],[STAIR_ROOM_X,335.58,z1]]
    model.paths.append({"id":"north-court-to-L1-core","level":"L1","points":north,"clearance_m":.25})
    south_z=[*[surface.shown(*p) for p in south_points[:2]],13.15,13.30,13.45,13.45,13.45,13.45]
    model.paths.append({"id":"south-court-to-L1-lobby","level":"L1",
                        "points":[[*p,z] for p,z in zip(south_points,south_z)],"clearance_m":.24})

    for floor,seq in zip(list(LEVELS)[2:],stair_links[1:]):
        lower,upper=seq[0][2],seq[-1][2]
        a=[STAIR_ROOM_X,335.62,lower]
        b=[STAIR_ROOM_X,335.62,upper]
        model.paths.append({"id":f"main-stair-to-{floor}","level":floor,
                            "points":[a,[STAIR_WEST,336.09,lower],*seq,
                                      [STAIR_EAST,335.89,upper],b,[STAIR_ROOM_X,332.78,upper]],
                            "clearance_m":.28})
    link=stair_links[0]
    low=LEVELS["B1"]
    model.paths.append({"id":"main-stair-to-B1","level":"B1",
                        "points":[[STAIR_ROOM_X,335.62,z1],[STAIR_EAST,335.96,z1],
                                  *reversed(link),[STAIR_WEST,335.89,low],
                                  [STAIR_ROOM_X,335.63,low],[STAIR_ROOM_X,332.80,low]],
                        "clearance_m":.28})


def gallery_links(model):
    # In the published view the next stair begins at the other end of the same curved gallery.
    for floor,arrival,departure in (
        ("L2",ESC_LANES[("L1","L2")][0],ESC_LANES[("L2","L3")][0]),
        ("L3",ESC_LANES[("L2","L3")][0],ESC_LANES[("L3","L4")][0])):
        z=LEVELS[floor]
        xy=[(arrival,338.20),(arrival,340.30),(384.45,338.70),(381.94,336.74),
            (378.25,334.55),(377.47,331.22),(378.9,327.0),(383.46,325.72),
            (departure,325.51),(departure,328.13)]
        model.paths.append({"id":f"atrium-gallery-return-{floor}","level":floor,
                            "points":[[x,y,z] for x,y in xy],"clearance_m":.245})


def make_document(model,seats,change,folder):
    floor_facts = {
        "B1":("中央备料、储存、烹制和洗消",["ST359-B1"]),
        "L1":("大众分餐、茶饮水吧和小卖部",["ST359-F1","ST359-F1-DEV"]),
        "L2":("称重自选餐和特色出餐档",["ST359-F2","ST359-F23"]),
        "L3":("风味套餐和档口供餐",["ST359-F3","ST359-F3-2026"]),
        "L4":("中西餐厅与自助",["ST359-F4","ST359-F4-2025"]),
        "L5":("面点制作、后勤和露台",["ST359-F5-PASTRY","ST359-ROOF"]),
    }
    levels=[{"id":floor,"floor_z_m":height,"state":"inferred",
            "function":floor_facts[floor][0],"function_source_ids":floor_facts[floor][1]}
            for floor,height in LEVELS.items()]
    geometry={
        "method":"同栋启用实照、空中照片和世界坐标复原，照片遮挡的部分沿本栋尺寸与功能推定",
        "maximum_reported_relative_height_m":23.85,
        "north_entry_display_floor_z_m":LEVELS["L1"],
        "north_entry_local_grade_z_m":NORTH_GRADE,
        "display_crest_target_z_m":35.55,
        "height_state":"inferred",
        "height_note":"23.85 m 为建设通报最大高度，未见竣工口径。试显最高体量按北广场参照标高加公布尺度约束。",
        "frozen_roof_z_m":model.campus["display_roof_z_m"],
        "candidate_outline_area_m2":round(abs(polygon_area(BASE_PLAN)),3),
        "candidate_l5_wall_extent_area_m2":round(abs(polygon_area(FIFTH_PLAN)),3),
        "atrium_clear_cut_area_before_landings_m2":round(abs(polygon_area(ATRIUM)),3),
        "site":change,
    }
    payload={
        **{key:model.campus[key] for key in ("part_id","entity_id","geometry_revision","osm_id")},
        "display_revision":"SONGTAO-359-R03","display_name":"松涛园食堂（359 栋）",
        "scene":model.scene.name,"collection":"Campus_Model","units":"m","crs":model.campus["coordinates"],
        "levels":levels,"rooms":model.records,"paths":model.paths,"site_contacts":model.contacts,
        "control_points":model.controls,"display_geometry":geometry,
        "modelled_public_dining_hall_seats_by_floor":seats,
        "room_and_seat_note":"实物为试显设计数量。只计大众和餐厅桌椅；独立房、回廊和露台陈设各自登记。"
    }
    (folder/"model.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def main(folder):
    campus_file=folder/"campus_input.json"
    terrain_file=folder/"terrain_input.json.gz"
    campus=json.loads(campus_file.read_text(encoding="utf-8-sig"))
    evidence=json.loads((folder/"evidence.json").read_text(encoding="utf-8-sig"))
    for item in (campus_file,terrain_file):
        known=evidence["verified_frozen_sha256"][item.name]
        if hashlib.sha256(item.read_bytes()).hexdigest()!=known:
            raise ValueError(f"Frozen input changed {item.name}")
    frozen=json.loads(gzip.decompress(terrain_file.read_bytes()))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    model=Building(campus)
    steps,stairs,site_result=structure(model,frozen)
    seats=interiors(model)
    entrance_routes(model,steps,stairs,site_result)
    gallery_links(model)

    # The linkable collection contains no cameras. A single overview camera belongs to the inspection collection.
    from mathutils import Vector
    cam=bpy.data.cameras.new("Campus overview")
    camera=bpy.data.objects.new("Campus overview",cam)
    model.diagnostics.objects.link(camera)
    camera.location=(473.0,447.0,100.0)
    camera.rotation_euler=(Vector((402.0,332.5,19.5))-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type="ORTHO"
    camera.data.ortho_scale=147
    model.scene.camera=camera
    model.scene.world=bpy.data.worlds.new("Neutral background")
    model.scene.world.color=(.16,.16,.16)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_distance=143
                area.spaces.active.region_3d.view_location=(401.0,333.0,21.0)
                area.spaces.active.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
    make_document(model,seats,site_result[-1],folder)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/"model.blend"),compress=True)
    print(json.dumps({"components":len(model.object_lookup),"closed_and_open_rooms":len(model.records),
                      "modelled_seats":seats,"cut_and_fill":site_result[-1]},ensure_ascii=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building",nargs="?",type=Path,default=Path(__file__).resolve().parent)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    main(args.building.resolve())

