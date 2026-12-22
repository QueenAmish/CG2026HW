"""Generate the 103 building, its manifest and inspection stations in the V01 coordinate frame."""
from pathlib import Path
import gzip
import json
import sys

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from envelope import build_walls
from geometry import Building, Solid, slab
from interior import build_interior
from layout import ENTRY, LEVELS
from site_mesh import build_site


def bootstrap(b):
    b.scene.name="SYSU South Campus 103 Residence"
    b.scene.unit_settings.system="METRIC"
    b.scene.unit_settings.scale_length=1.
    b.scene.unit_settings.length_unit="METERS"
    b.scene.world=bpy.data.worlds.new("103 Campus daylight")
    b.scene.world.color=(.78,.81,.82)
    views=bpy.data.collections.new("103 验收相机｜独立")
    b.scene.collection.children.link(views)
    cam_data=bpy.data.cameras.new("103 building evidence")
    camera=bpy.data.objects.new("103 building evidence",cam_data)
    views.objects.link(camera)
    b.scene.camera=camera
    camera.location=b.world(61.5,54.,39.)
    look=Vector(b.world(25.30,8.13,24.2))
    camera.rotation_euler=(look-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.clip_start=.035
    camera.data.clip_end=300.
    b.scene.render.engine="BLENDER_WORKBENCH"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                item=area.spaces.active
                item.clip_end=350.
                item.region_3d.view_distance=66.
                item.region_3d.view_location=look
                item.region_3d.view_rotation=camera.rotation_euler.to_quaternion()
                item.shading.color_type="MATERIAL"


def add_entry_geometry(b):
    for name,x,title in (("service",46.69,"南后厨"),("auxiliary",37.99,"南辅梯")):
        step=slab(((x-.655,x+.655,-.55,0.),),(),14.77,LEVELS[0],"concrete")
        b.add("SITE."+name+".landing",title+"门石台",step,"site","site",walk="support",
              sources=("F02","F03","G01"))
        tread=slab(((x-.655,x+.655,-.97,-.55),),(),14.75,15.079,"concrete")
        b.add("SITE."+name+".step",title+"门石踏步",tread,"site","site",walk="support",
              sources=("F02","F03","G01"))
    sign=Solid()
    x=ENTRY["餐饮 101–108"]
    sign.box(x-.98,x+.98,10.895,10.931,18.014,18.341,"case")
    sign.box(x-.90,x+.90,10.927,10.94,18.069,18.286,"soffit")
    b.add("EX.shop.sign-recess","餐饮门头面板与边框",sign,"signage","exterior",sources=("F03",))


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def build():
    inputs=read(ROOT/"campus_input.json")
    plan=read(ROOT/"research_geometry.json")
    evidence=read(ROOT/"evidence.json")
    for name in ("part_id","entity_id","geometry_revision"):
        if plan[name]!=inputs[name] or evidence[name]!=inputs[name]:
            raise ValueError(f"Geometry identity does not match input {name}")
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as input_data:
        surface=json.load(input_data)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builder=Building(inputs,plan)
    bootstrap(builder)
    build_walls(builder)
    paths=build_site(builder,surface)
    add_entry_geometry(builder)
    build_interior(builder,paths)
    corepoint="L1.main-stair.flights"
    checks=[builder.control("EX.S.skin",0),builder.control("EX.NC.skin",5),
            builder.control("RF.plate",7),builder.control("SITE.restaurant.landing",5),
            builder.control(corepoint,11),builder.control("L7.plate",13)]
    manifest={key:inputs[key] for key in ("part_id","entity_id","geometry_revision")}
    manifest.update(
        name=plan["display_name"],frozen_name=inputs["name"],school_number="103",
        scene=builder.scene.name,collection="Campus_Model",design_display_revision=plan["display_geometry_id"],
        coordinates=inputs["coordinates"],roof=plan["roof"],levels=plan["levels"],
        planned_footprint_notes=plan["wall_comparison"],presumed_entry_doors=plan["presumed_entry_doors"],
        rooms=builder.rooms,paths=builder.paths,site_contacts=builder.contacts,control_points=checks,
        time_basis=evidence["model_period"],
    )
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    write(ROOT/"model.json",manifest)
    write(ROOT/"场地接地.json",builder.site_report)
    print(f"103 geometry saved, {len(builder.parts)} mesh objects, {len(builder.rooms)} rooms, {len(builder.paths)} routes")


if __name__=="__main__":
    build()
