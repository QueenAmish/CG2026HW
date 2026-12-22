"""Generate the saved, independently editable 258 white model in campus V01 metres."""
from pathlib import Path
import hashlib
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from atrium_258 import hall_fixtures
from data_258 import HEIGHTS, INPUT, FRAME, PLAN, ROOF, LOBBY, write_json
from facade_258 import facades
from interior_258 import rooms
from mesh_258 import Builder, materials
from portal_258 import crest, portal
from roof_258 import roof_deck
from site_258 import terrain


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def camera_and_baseline(builder,scene):
    extra=bpy.data.collections.new("258 | 相机与冻结诊断")
    scene.collection.children.link(extra)
    frozen=bpy.data.meshes.new("冻结外轮廓及校园体量顶，V01")
    vertices=[builder.xyz((x,y,z)) for z in (HEIGHTS[0],INPUT["display_roof_z_m"]) for x,y in PLAN]
    n=len(PLAN)
    edges=[(i,(i+1)%n) for i in range(n)]
    edges.extend(((i+n,(i+1)%n+n) for i in range(n)))
    edges.extend(((i,i+n) for i in range(n)))
    frozen.from_pydata(vertices,edges,[])
    asset=bpy.data.objects.new("冻结参照｜图层可查看",frozen)
    extra.objects.link(asset)
    asset.hide_render=True
    asset.display_type="WIRE"
    asset.hide_set(True)

    c=bpy.data.cameras.new("258 校道西南正门")
    cam=bpy.data.objects.new("258 校道西南正门",c)
    extra.objects.link(cam)
    cam.location=builder.xyz((-63.,-34.,42.0))
    aim=Vector(builder.xyz((12.8,26.3,25.84)))
    cam.rotation_euler=(aim-cam.location).to_track_quat("-Z","Y").to_euler()
    c.type="ORTHO"
    c.ortho_scale=80.
    scene.camera=cam
    for sc in bpy.data.screens:
        for area in sc.areas:
            if area.type=="VIEW_3D":
                space=area.spaces.active
                space.region_3d.view_location=aim
                space.region_3d.view_distance=84.
                space.region_3d.view_perspective="ORTHO"
                space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                space.shading.color_type="MATERIAL"


def create():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.name="258 外国语学院"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.length_unit="METERS"
    scene.unit_settings.scale_length=1.
    scene.render.engine="BLENDER_WORKBENCH"
    scene.world=bpy.data.worlds.new("258 Neutral world")
    scene.world.color=(.834,.839,.834)
    builder=Builder(scene,INPUT,{"transformation":FRAME},materials())
    group=builder.root
    group["campus_number"]="258"
    group["site_identity"]="中山大学广州校区南校园 · 外国语学院"
    group["V01_CRS"]="EPSG:32649 / EGM2008 display / 1 m"
    group["base_geometry_revision"]=INPUT["geometry_revision"]
    group["display_geometry_revision"]="258-WM16-R02"
    contacts,site_report=terrain(builder)
    ports,attic=facades(builder)
    pillars=portal(builder)
    crest(builder)
    chambers=rooms(builder)
    hall_fixtures(builder)
    roof_deck(builder)
    camera_and_baseline(builder,scene)
    for font in list(bpy.data.fonts):
        if font.filepath not in {"<builtin>",""}:
            bpy.data.fonts.remove(font,do_unlink=True)
    for control in ("L1-east-wall","L2-west-wall","L4-south-wall","L6-north-wall","roof-flat-deck"):
        builder.control(control,0)
    for row in attic:
        builder.control(row["tier_seat"],0)
    data={k:INPUT[k] for k in ("part_id","entity_id","geometry_revision","osm_id")}
    data.update(builder.records)
    data.update({"scene":scene.name,"collection":group.name,"coordinates":INPUT["coordinates"],
                 "transform_local_to_world":FRAME,"display_geometry_revision":"258-WM16-R02",
                 "adopted_external_walls":"Frozen V01 outline. Architecturally identified west portal and eaves project locally.",
                 "manifested_floor_counts":{"state":"documented","count":6},
                 "heights_display_m":{"roof_deck":ROOF,"state":"photo_estimated",
                      "frozen_display_top":INPUT["display_roof_z_m"]},
                 "opening_checks":ports,"west_columns":pillars,"west_attic_axes":attic,"site_contacts":contacts,
                 "roof_glazing_local_rect":LOBBY,
                 "source_sha256":{f:digest(ROOT/f) for f in ("campus_input.json","evidence.json","terrain_input.json.gz","dai_bust_mesh_258.json.gz")}})
    write_json(ROOT/"model.json",data)
    write_json(ROOT/"场地剖面与挖填.json",site_report)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    print("258 SAVED",len(builder.objects),len(data["rooms"]),len(data["paths"]),len(ports),flush=True)


if __name__=="__main__":
    create()
