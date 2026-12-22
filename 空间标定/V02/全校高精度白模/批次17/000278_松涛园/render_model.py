
"""Render review plates by reopening the final linked collection in Blender."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def cam(camera, position, target, width=None, focal=32, clip=.08):
    camera.location=position
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.clip_start=clip
    camera.data.clip_end=460
    camera.data.type="ORTHO" if width is not None else "PERSP"
    if width is not None:
        camera.data.ortho_scale=width
    else:
        camera.data.lens=focal


def setup(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    studio=scene.display.shading
    studio.light="STUDIO"
    entitled={x.name for x in bpy.context.preferences.studio_lights if x.type=='STUDIO'}
    if "paint.sl" in entitled:
        studio.studio_light="paint.sl"
    studio.color_type="MATERIAL"
    studio.background_type="WORLD"
    studio.show_shadows=True
    studio.show_cavity=True
    studio.cavity_type="WORLD"
    studio.cavity_ridge_factor=1.02
    studio.cavity_valley_factor=.82
    studio.curvature_ridge_factor=1.15
    studio.curvature_valley_factor=1.14
    studio.show_specular_highlight=True
    scene.view_settings.view_transform="Standard"
    scene.world.color=(.71,.74,.73)
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=22
    scene.render.film_transparent=False
    scene.display.render_aa="16"


VIEWS={
 "north":((402,460,26),(402,333,26),131),
 "south":((402,211,25),(402,334,25),130),
 "east":((562,336.5,25),(402,336.5,25),85),
 "west":((260,336.5,25),(402,336.5,25),85),
 "exterior":((463,435,58),(401.5,332.5,22),134),
 "roof":((421,422,129),(403,334,28.0),142),
 "site_overhead":((402,334,139),(402,334,10.0),151),
 "north_entry":((408.5,387.8,24.60),(403,365,21.1),47),
 "north_east_corner":((486,393,34),(447,348,21),44),
 "north_west_corner":((331,380,32),(364,345,21),49),
 "south_entry":((420,287.7,18.5),(405,303.8,17.4),None,24,.12),
 "wall_site":((388,390,14.35),(400,367.7,13.7),45.5),
 "section":((404,259,22.4),(404,343,22.4),126,32,71.9),
 "section_site":((495,331,20.3),(403,331,20.3),101,32,94),
 "interior":((425.15,332.8,15.13),(392.0,332.65,23.75),None,21,.15),
 "north_hall_current":((403.2,357.8,15.05),(406.2,331.5,16.05),None,18.5,.13),
 "north_food_counter_oblique":((403.4,352.3,15.075),(428.65,349.97,15.53),None,22,.13),
 "atrium_from_south":((402.8,317.1,15.13),(393.8,336.2,20.55),None,22,.14),
 "second_counter":((398.0,346.0,19.18),(415.6,350.31,19.13),None,22,.12),
 "third_gallery":((406.65,321.02,23.315),(404.5,347.30,23.10),None,20,.22),
 "third_counter":((390.8,344.3,23.035),(408.4,351.24,23.00),None,22,.14),
 "fourth_chinese":((393.60,317.6,27.20),(378.5,320.41,26.74),None,22,.18),
 "fourth_chair_detail":((393.60,317.6,27.20),(386.36,318.82,26.18),None,38,.18),
 "fourth_booth_end":((432.17,326.97,27.48),(429.2,323.73,26.31),None,35,.18),
 "fourth_booths":((432.17,326.97,27.48),(422.1,319.7,26.72),None,22,.18),
 "piano_atrium":((414.78,326.96,15.04),(408.29,326.93,14.63),None,35,.12),
 "pastry_studio":((392.18,353.17,31.05),(387.6,357.31,30.39),None,26,.12),
 "atrium_upper":((410.2,343.9,26.89),(390.1,332.45,21.11),None,22,.18),
 "back_of_house":((400.9,335.6,10.68),(412.54,328.88,10.41),None,21,.19),
 "north_colonnade":((394.5,376,16.1),(400.2,366.4,16.5),None,27,.18),
 "atrium_crossview":((412.5,332.68,21.86),(390.05,332.7,22.57),None,23,.18),
}


def inspection_lamps(scene):
    """Neutral physical light for the transparent rail panels and understory."""
    world=scene.world
    world.use_nodes=True
    ambient=world.node_tree.nodes.get("Background")
    ambient.inputs[0].default_value=(.81,.84,.86,1)
    ambient.inputs[1].default_value=.23

    def area(label, position, target, power, width, depth, color=(1.0,.985,.963)):
        light=bpy.data.lights.new(label,"AREA")
        light.energy=power
        light.color=color
        light.shape="RECTANGLE"
        light.size=width
        light.size_y=depth
        lamp=bpy.data.objects.new(label,light)
        bpy.data.collections["Inspection"].objects.link(lamp)
        lamp.location=position
        lamp.rotation_euler=(Vector(target)-lamp.location).to_track_quat("-Z","Y").to_euler()

    area("A roof diffuse daylight",(404,332,33.12),(401.5,332,19),8250,39,13,(.96,.99,1.0))
    area("B reflected south light",(408,313,18.15),(402,332,17.15),1700,21,3.4)
    area("C north court ceiling spill",(402,351.5,16.66),(404,345.0,13.45),1250,15,4.6)
    area("D south underside fill",(403,325.45,15.42),(409,323.8,23),1275,24,6.3)
    area("E north underside fill",(402,344.0,15.5),(395,342.85,23.0),1100,20,8.4)
    for z in (20.55,24.54,28.49,32.32):
        for side,toward in [(345,-1),(320,1)]:
            area("Reflected gallery daylight",(404,side,z),(400,side+toward*5,z-1.91),1400,24,4.0)
    area("F dining window daylight",(426,313.9,28.38),(425,321.55,26.06),1060,11,6)
    area("G dining ceiling ambience",(384,322,28.95),(385.1,316,25.72),1340,17,7.5)
    area("H kitchen ceiling diffuser",(404,334.8,12.83),(407,330.32,9.52),465,10,5)
    area("I L5 pastry ceiling",(389.5,354.2,32.61),(390.03,353,29.7),390,7,4)
    area("J north portal wall bounce",(405,358.3,23.81),(404,364.54,23.61),410,7,3.5)


def plan_view(level, inspect_level, metadata):
    pair={row["id"]:row["floor_z_m"] for row in metadata["levels"]}
    h=pair[level]
    return ((402,333,h+90),(402,333,h),123,32,86.50)


INTERIOR_VIEWS={"interior","atrium_crossview","atrium_upper","back_of_house","north_hall_current",
                "atrium_from_south","second_counter","third_gallery","third_counter","fourth_chinese",
                "fourth_booths","fourth_chair_detail","fourth_booth_end","piano_atrium","pastry_studio"}

def use_cut_plan_palette():
    # Strong cut faces preserve legible room boundaries in the orthographic plates.
    palette={
        "interior":(.37,.414,.409),"slab":(.835,.83,.793),"stone":(.734,.718,.687),
        "kitchen":(.513,.570,.565),"metal":(.450,.505,.501),"wood":(.540,.471,.376),
        "casework":(.555,.503,.417),"soft":(.473,.513,.493),"light":(.895,.893,.872),
        "rail_glass":(.584,.662,.659),"seat":(.525,.486,.414),
    }
    for name,rgb in palette.items():
        mat=bpy.data.materials.get(name)
        if mat:
            mat.diffuse_color=(*rgb,1.0)


PHYSICAL_LIGHT_VIEWS={
    "interior","north_hall_current","north_food_counter_oblique","atrium_crossview","third_gallery",
    "fourth_booths","fourth_chinese","fourth_chair_detail","fourth_booth_end","piano_atrium","back_of_house","second_counter",
    "third_counter","pastry_studio","atrium_upper","atrium_from_south",
}

def visibility(objects,key):
    is_floor=key.startswith("floor_")
    floor=key.split("_",1)[1] if is_floor else None
    for obj in objects:
        group=obj.get("white_model_group","")
        hide=False
        if is_floor:
            hide=(group!=f"level-{floor}" or obj.get("component_id")=="L4-restaurant-ceilings")
            if obj.get("role") in ("guardrail",):
                hide=False if group==f"level-{floor}" else hide
        elif key=="back_of_house":
            hide=group not in ("level-B1","basement","interior-fixed")
        elif key=="atrium_upper":
            hide=False
        obj.hide_render=hide


def render(folder,keys,output,width,height,mode):
    metadata=json.loads((folder/"model.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
    scene=bpy.data.scenes[metadata["scene"]]
    bpy.context.window.scene=scene
    setup(scene)
    if mode=="daylight":
        inspection_lamps(scene)
        scene.render.engine="CYCLES"
        scene.cycles.device="CPU"
        scene.cycles.samples=6
        scene.cycles.use_denoising=True
        scene.cycles.max_bounces=5
        scene.cycles.transparent_max_bounces=7
        scene.view_settings.view_transform="AgX"
        scene.view_settings.look="AgX - Medium High Contrast"
        scene.view_settings.exposure=-.32
        scene.render.use_persistent_data=True
    camera=scene.camera
    model=tuple(bpy.data.collections["Campus_Model"].all_objects)
    output.mkdir(exist_ok=True)
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.resolution_percentage=100
    for key in keys:
        if key.startswith("floor_"):
            use_cut_plan_palette()
        visibility(model,key)
        scene.display.shading.show_shadows=key not in INTERIOR_VIEWS and not key.startswith("floor_")
        scene.display.shading.show_specular_highlight=key not in INTERIOR_VIEWS
        if key.startswith("floor_"):
            cam(camera,*plan_view(key.split("_",1)[1],model,metadata))
            camera.rotation_euler=(0,0,0)
        else:
            cam(camera,*VIEWS[key])
        scene.render.filepath=str(output/(key+".png"))
        bpy.ops.render.render(write_still=True)
        print("REVIEW_VIEW",key,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("building",nargs="?",type=Path,default=Path(__file__).resolve().parent)
    p.add_argument("--views",nargs="+")
    p.add_argument("--output",type=Path)
    p.add_argument("--mode",choices=("workbench","daylight"),default="workbench")
    p.add_argument("--width",type=int,default=1260)
    p.add_argument("--height",type=int,default=820)
    args=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    folder=args.building.resolve()
    if args.views:
        view_keys=args.views
    elif args.mode=="daylight":
        view_keys=[key for key in VIEWS if key in PHYSICAL_LIGHT_VIEWS]
    else:
        view_keys=[key for key in VIEWS if key not in PHYSICAL_LIGHT_VIEWS]
        view_keys.extend(f"floor_{name}" for name in ("B1","L1","L2","L3","L4","L5"))
    render(folder,view_keys,args.output or folder/"visual",args.width,args.height,args.mode)


