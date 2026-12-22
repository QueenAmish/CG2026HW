"""Build the staged, editable 106 computing center from its preflight and frozen crop."""
from __future__ import annotations

import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from exterior import build_exterior
from geometry import Building
from interior import FLOORS, build_interior
from site_mesh import build_site


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def build(root):
    campus=load(root/"campus_input.json")
    plan=load(root/"骨架与通行草图.json")
    evidence=load(root/"evidence.json")
    if campus["part_id"] != plan["part_id"] or campus["part_id"] != evidence["part_id"]:
        raise ValueError("Missing 106 identity in frozen input and preflight")
    with gzip.open(root/"terrain_input.json.gz",mode="rt",encoding="utf-8") as file:
        terrain=json.load(file)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b=Building(campus,plan)
    scene=b.scene
    scene.name="SYSU South 106 Computing Center"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.0
    scene.unit_settings.length_unit="METERS"
    scene.world=bpy.data.worlds.new("106 neutral")
    scene.world.color=(.82,.84,.835)
    build_exterior(b)
    build_site(b,terrain)
    build_interior(b)
    controls=[
        b.control("EX.LOW.S.body",0),b.control("EX.LOW.W.body",7),
        b.control("RF.east",4),b.control("RF.main",3),
        b.control("SITE.entry.landing",5),b.control("INT.L3.floor",7),
    ]
    reference=bpy.data.collections.new("106 presentation · outside Campus_Model")
    scene.collection.children.link(reference)
    cam_data=bpy.data.cameras.new("106 acceptance camera")
    camera=bpy.data.objects.new("106 acceptance camera",cam_data)
    reference.objects.link(camera)
    scene.camera=camera
    camera.location=b.world(74.0,46.0,47.0)
    location=Vector(b.world(22.8,9.8,20.5))
    camera.rotation_euler=(location-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.clip_start=.035
    camera.data.clip_end=315.
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!="VIEW_3D":
                continue
            subspace=area.spaces.active
            subspace.clip_end=450.
            subspace.region_3d.view_distance=68.
            subspace.region_3d.view_location=location
            subspace.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
            subspace.shading.color_type="MATERIAL"
    scene.render.engine="BLENDER_WORKBENCH"
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"model.blend"),compress=True)
    manifest={key:campus[key] for key in ["part_id","entity_id","geometry_revision"]}
    manifest.update({
        "name":"中山大学南校园 106 栋计算中心",
        "scene":scene.name, "collection":"Campus_Model",
        "design_display_revision":"106-S02",
        "coordinates":campus["coordinates"],
        "design_preserves_frozen_wall_outline":True,
        "frozen_roof_display_m":campus["display_roof_z_m"],
        "low_wing_roof_display_m":23.14,"central_high_roof_display_m":27.42,
        "display_height_evidence":"photo_estimated relative top, inferred absolute elevations",
        "entry":{"type":"east_canopy_candidate","state":"inferred","local_v_m":7.8},
        "levels":[{"id":f"L{i+1}","floor_z_m":z,"state":"inferred","presence":"documented",
                   "basis_ids":["F01","F02"]} for i,z in enumerate(FLOORS)],
        "rooms":b.rooms, "paths":b.paths, "site_contacts":b.contacts,
        "control_points":controls,
    })
    save_json(root/"model.json",manifest)
    save_json(root/"detail_probes.json",b.required_probe)
    save_json(root/"场地接地.json",b.site_report)
    print(f"106: {len(b.parts)} meshes, {len(b.rooms)} rooms, {len(b.paths)} routes")


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    build(Path(args[0]).resolve() if args else ROOT)
