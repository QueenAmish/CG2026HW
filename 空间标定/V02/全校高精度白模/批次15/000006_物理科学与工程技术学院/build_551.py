"""Generate the editable standalone model of Sun Yat-sen University Building 551."""
import hashlib
import math
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector


ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from data_551 import (CAMPUS, FACE_NAMES, TOP_NAMES, FRAME, PLAN, MAIN_PLAN,
                     FLOORS, MAIN_EAVE, WING_EAVE, MAIN_RIDGE, write_json)
from facade_551 import ring_facades
from geometry_551 import Builder, materials
from foreground_551 import foreground
from interior_551 import interiors
from roof_551 import roof
from relief_551 import south_relief
from site_551 import add_site


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def diagnostics(scene,builder):
    group=bpy.data.collections.new("551 | Camera and frozen references")
    scene.collection.children.link(group)
    reference=bpy.data.meshes.new("V01/B1.1 footprint and candidate flat top")
    b=CAMPUS["display_ground_contact_range_m"]
    z=CAMPUS["display_roof_z_m"]
    points=[builder.xyz((x,y,h)) for h in (sum(b)/2,z) for x,y in PLAN]
    n=len(PLAN)
    edges=[(i,(i+1)%n) for i in range(n)]
    edges+=[(n+a,n+b) for a,b in edges]+[(i,i+n) for i in range(n)]
    reference.from_pydata(points,edges,[])
    ghost=bpy.data.objects.new("Frozen display reference • switch on to compare",reference)
    group.objects.link(ghost)
    ghost.display_type="WIRE"
    ghost.hide_render=True
    ghost.hide_set(True)

    data=bpy.data.cameras.new("551 southeast view")
    camera=bpy.data.objects.new("551 southeast view",data)
    group.objects.link(camera)
    target=Vector(builder.xyz((32.,14.,FLOORS[0]+8.55)))
    camera.location=builder.xyz((85.,-72.,50.))
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    data.type="ORTHO"
    data.ortho_scale=91
    scene.camera=camera
    for space in (a.spaces.active for screen in bpy.data.screens for a in screen.areas if a.type=="VIEW_3D"):
        space.region_3d.view_location=target
        space.region_3d.view_distance=83.
        space.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
        space.region_3d.view_perspective="ORTHO"
        space.shading.color_type="MATERIAL"


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="551 物理学系楼"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.length_unit="METERS"
    scene.unit_settings.scale_length=1.
    scene.world=bpy.data.worlds.new("Neutral review environment")
    scene.world.color=(.835,.84,.834)
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.shading.color_type="MATERIAL"

    builder=Builder(scene,CAMPUS,{"transformation":FRAME},materials())
    builder.root["study_identity"]="中山大学（南校园）物理学系楼 / 西北区551号 / HZ_01_0070"
    builder.root["coordinate_system"]="EPSG:32649 – V01 / x east, y north, z project EGM2008 display"
    builder.root["fixed_geometry_revision"]=CAMPUS["geometry_revision"]
    builder.root["display_design_revision"]="551-white-model-R1"
    contacts,site=add_site(builder)
    openings=[]
    for i in range(len(FLOORS)):
        openings.extend(ring_facades(builder,i,MAIN_PLAN if i==4 else PLAN,TOP_NAMES if i==4 else FACE_NAMES))
    south_relief(builder)
    roof(builder)
    interiors(builder)
    for key,vertex in (("L1-south-main-wall",0),("L2-east-wing-wall",1),
                       ("L4-west-wing-wall",0),("L5-north-main-wall",2),("roof-main-structure",2)):
        builder.control(key,vertex)
    diagnostics(scene,builder)
    foreground(scene,builder)
    report={k:CAMPUS[k] for k in ("part_id","entity_id","geometry_revision","osm_id")}
    report.update(builder.records)
    report.update({
        "scene":scene.name,"collection":builder.root.name,"name":"551 栋物理学系楼",
        "model_display_revision":"551-white-model-R1","coordinates":CAMPUS["coordinates"],
        "transform_local_to_world":FRAME,
        "footprint_reference":{"frozen_plan_area_m2":CAMPUS["frozen_plan_area_m2"],
                               "wall_line":"frozen WGS84/UTM-derived ring (exact lower footprint)",
                               "frozen_display_flat_top_m":CAMPUS["display_roof_z_m"],
                               "frozen_display_height_candidate_m":CAMPUS["nominal_relative_display_height_m"]},
        "display_heights":{"floor_L1_m":FLOORS[0],"central_eave_datum_m":MAIN_EAVE,
                           "central_ridge_datum_m":MAIN_RIDGE,"wings_eave_datum_m":WING_EAVE,
                           "state":"photo_estimated"},
        "site_contacts":contacts,"site_report":"场地采样与挖填.json","opening_samples":openings,
        "input_sha256":{f:sha(ROOT/f) for f in ("campus_input.json","terrain_input.json.gz","evidence.json")}
    })
    write_json(ROOT/"model.json",report)
    write_json(ROOT/"场地采样与挖填.json",site)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    print("551-READY",len(builder.objects),len(report["rooms"]),len(openings),jsonsafe(site))


def jsonsafe(site):
    return {key:site[key] for key in ("cut_approx_m3","fill_approx_m3","display_change_range_m")}


if __name__=="__main__":
    build()
