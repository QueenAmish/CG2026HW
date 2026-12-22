"""Render verifiable white-model views by reopening the final saved Blender scene."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


ROOT=Path(__file__).resolve().parent
INPUT=ROOT/"model.blend"
VIEWS=ROOT/"visual"
config=json.loads((ROOT/"同坐标概念.json").read_text(encoding="utf-8"))
frame=config["local_building_frame"]
u,v,o=frame["u_unit"],frame["v_unit"],frame["origin_xy_m"]
world=Matrix(((u[0],v[0],0,o[0]),(u[1],v[1],0,o[1]),(0,0,1,0),(0,0,0,1)))

cli=argparse.ArgumentParser()
cli.add_argument("--only",nargs="+")
cli.add_argument("--width",type=int,default=1320)
options=cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])


def setup():
    bpy.ops.wm.open_mainfile(filepath=str(INPUT),load_ui=False)
    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.resolution_x=options.width
    scene.render.resolution_y=round(options.width*2/3)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.film_transparent=False
    sh=scene.display.shading
    sh.light="STUDIO"
    sh.studio_light="paint.sl"
    sh.studiolight_rotate_z=.48
    sh.color_type="MATERIAL"
    sh.show_shadows=True
    sh.shadow_intensity=.31
    sh.show_cavity=True
    sh.cavity_type="BOTH"
    sh.curvature_ridge_factor=1.19
    sh.curvature_valley_factor=1.10
    sh.cavity_ridge_factor=1.20
    sh.cavity_valley_factor=1.12
    sh.background_type="WORLD"
    scene.world=bpy.data.worlds.new("Neutral backdrop")
    scene.world.color=(.72,.75,.73)
    scene.view_settings.view_transform="Standard"
    scene.display.render_aa="16"
    scene.display.shading.show_object_outline=False
    scene.display.shading.show_specular_highlight=True
    return scene


def move(scene,position,target,ortho=None,lens=39.,basis="local"):
    if basis in {"local","plan"}:
        pos=world@Vector(position)
        dst=world@Vector(target)
    else:
        dst=world@Vector(target)
        pos=dst+Vector(position)
    data=bpy.data.cameras.new("White model review camera")
    data.clip_start=.06
    data.clip_end=500.
    if ortho:
        data.type="ORTHO"
        data.ortho_scale=ortho
    else:
        data.type="PERSP"
        data.lens=lens
    camera=bpy.data.objects.new("White model review camera",data)
    bpy.data.collections["Inspection_Only"].objects.link(camera)
    scene.camera=camera
    camera.location=pos
    if basis=="plan":
        camera.rotation_euler=(0,0,-.189708)
    else:
        camera.rotation_euler=(dst-pos).to_track_quat("-Z","Y").to_euler()
    return camera


def limit(classification,level=None):
    shell=bpy.data.collections["Campus_Model"]
    for obj in tuple(shell.all_objects):
        if obj is None:
            continue
        item=obj.get("level_id")
        if classification=="floor":
            seminar=obj.get("room_id") in {"L4-403","L5-503"}
            overhead=obj.get("role")=="ceiling" or seminar and (obj.get("role")=="lighting" or obj.name.endswith(".VentilationGrilles"))
            obj.hide_render=item!=level or overhead
        elif classification=="inside":
            obj.hide_render=item!=level and obj.get("role")!="floor"
        else:
            obj.hide_render=False


def neutral_seminar_lighting(scene,name):
    scene.render.engine="BLENDER_EEVEE"
    scene.eevee.taa_render_samples=48
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=.08
    solid=name.endswith("soffit_solid")
    for mat in bpy.data.materials:
        if mat.node_tree is None:
            mat.use_nodes=True
        bsdf=next((m for m in mat.node_tree.nodes if m.type=="BSDF_PRINCIPLED"),None)
        if bsdf is None:
            continue
        bsdf.inputs["Base Color"].default_value=(.78,.78,.78,1.) if solid else mat.diffuse_color
        bsdf.inputs["Roughness"].default_value=.68
        if mat.name=="seminar_lamp" and not solid:
            bsdf.inputs["Emission Color"].default_value=(1,1,1,1)
            bsdf.inputs["Emission Strength"].default_value=2.12

    floor=25.55 if name.startswith("room_403") else 29.01
    layer=bpy.data.collections["Inspection_Only"]

    def area(label,at,toward,energy,size):
        data=bpy.data.lights.new(label,"AREA")
        data.shape="DISK"
        data.size=size
        data.energy=energy
        data.color=(1,1,1)
        obj=bpy.data.objects.new(label,data)
        layer.objects.link(obj)
        obj.location=world@Vector(at)
        obj.rotation_euler=((world@Vector(toward))-obj.location).to_track_quat("-Z","Y").to_euler()

    for x in (12.65,18.80):
        for y in (2.90,7.92):
            area("Neutral uplight",(x,y,floor+1.56),(x,y,floor+3.15),142.,3.04)
            area("Neutral downlight",(x,y,floor+2.46),(x,y,floor),119.,3.28)
    area("Neutral front fill",(20.81,5.32,floor+1.92),(11.98,5.32,floor+1.61),232.,3.14)
    area("Neutral side fill",(15.65,.71,floor+1.91),(16.28,8.45,floor+1.24),202.,3.35)


def clip(section_axis,threshold,clear_inner):
    point=[0.,0.,0.]
    axis=[0.,0.,0.]
    point[section_axis]=threshold
    axis[section_axis]=1.
    for obj in tuple(bpy.data.collections["Campus_Model"].all_objects):
        if obj is None or obj.type!="MESH" or obj.hide_render:
            continue
        coords=[pt[section_axis] for pt in obj.bound_box]
        if clear_inner and max(coords)<threshold-.006 or not clear_inner and min(coords)>threshold+.006:
            obj.hide_render=True
            continue
        if min(coords)>=threshold+.006 or max(coords)<=threshold-.006:
            continue
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        elements=list(bm.verts)+list(bm.edges)+list(bm.faces)
        result=bmesh.ops.bisect_plane(bm,geom=elements,dist=.0005,plane_co=point,plane_no=axis,
                                      clear_inner=clear_inner,clear_outer=not clear_inner)
        borders=[e for e in result["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
        if borders:
            try:
                bmesh.ops.holes_fill(bm,edges=borders,sides=0)
            except ValueError:
                pass
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()


frames={
    "south":((0.,-125.,0.),(38.5,19.8,24.2),91.,None,"world"),
    "east":((130.,0.,0.),(43.,20.7,24.4),64.,None,"world"),
    "north":((0.,130.,0.),(39.,22.0,24.4),93.,None,"world"),
    "west":((-125.,0.,0.),(29.,21.,24.5),63.,None,"world"),
    "exterior":((-79.,-55.,66.),(31.,19.6,22.7),100.,None,"local"),
    "wall_site":((96.,48.,21.6),(64.,31.,17.36),None,37.,"local"),
    "roof":((38.7,22.,113.),(38.7,22.,19.),86.,None,"plan"),
    "east_entry":((89.1,42.3,16.92),(61.63,31.5,21.41),None,25.,"local"),
    "east_eaves_low":((87.6,42.3,16.85),(58.1,30.3,26.05),None,27.,"local"),
    "south_eaves_low":((19.1,-18.2,17.1),(28.4,3.7,27.91),None,28.,"local"),
    "west_tower_eaves_low":((-18.8,13.75,18.75),(6.7,18.45,29.95),None,29.,"local"),
    "round_hall_low":((87.8,31.8,16.78),(73.2,23.35,19.23),None,28.,"local"),
    "east_bridge_and_arches":((78.,51.,19.2),(67.65,35.53,19.4),None,32.,"local"),
    "corner_sw":((-30.,-26.,33.),(11.,12.3,23.6),None,41.,"local"),
    "corner_ne":((82.,68.,37.5),(45.,29.8,23.8),None,41.,"local"),
    "west_pavilion":((-26.,15.,41.),(4.8,18.8,30.3),None,45.,"local"),
    "interior":((17.12,32.98,20.16),(9.09,33.2,20.12),None,22.,"local"),
    "room_403":((17.93,9.54,27.11),(14.78,1.28,27.04),None,20.,"local"),
    "room_503":((12.1,2.08,30.55),(16.65,8.52,30.73),None,19.,"local"),
    "room_403_front":((19.94,5.38,27.18),(10.33,5.38,27.06),None,22.,"local"),
    "room_503_front":((20.08,5.42,30.64),(10.59,5.42,30.48),None,22.,"local"),
    "room_403_terminals":((17.52,2.97,27.03),(13.44,10.01,27.13),None,23.,"local"),
    "room_403_furniture":((18.64,7.87,26.78),(15.45,5.88,26.22),None,34.,"local"),
    "room_503_terminals":((16.05,3.13,30.38),(13.95,9.84,30.68),None,24.,"local"),
    "room_503_soffit_solid":((19.18,4.73,30.83),(13.23,5.84,31.78),None,20.,"local"),
    "courtyard":((14.76,18.93,17.03),(44.9,19.24,23.90),None,19.,"local"),
    "section":((-98.,20.,25.6),(40.,20.,25.6),62.,None,"local"),
    "stair_section":((9.,-56.,26.3),(9.,22.,25.4),44.,None,"local"),
}
for level in range(1,7):
    floor=f"L{level}"
    if level<6:
        frames[f"floor_{floor}"]=((39.,20.,103.),(39.,20.,20.),85.,None,"plan")
    else:
        frames[f"floor_{floor}"]=((6.1,18.5,89.),(6.1,18.5,32.2),22.4,None,"plan")

specified=options.only or list(frames)
VIEWS.mkdir(exist_ok=True)
with INPUT.open("rb") as model_file:
    meta={"source_model_sha256":hashlib.file_digest(model_file,"sha256").hexdigest(),"views":{}}
for name in specified:
    scene=setup()
    pos,targ,ortho,lens,basis=frames[name]
    camera=move(scene,pos,targ,ortho,lens,basis)
    if name.startswith("floor_"):
        limit("floor",name[6:])
    elif name=="interior" or name.startswith("room_"):
        limit("inside", "L2" if name=="interior" else "L4" if name.startswith("room_403") else "L5")
        if name.startswith("room_"):
            neutral_seminar_lighting(scene,name)
    elif name=="section":
        clip(0,30.9,True)
    elif name=="stair_section":
        clip(1,17.7,True)
    scene.render.filepath=str(VIEWS/(name+".png"))
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    meta["views"][name]={"camera_xyz":list(camera.location),"camera_type":camera.data.type,"lens_mm":camera.data.lens,
                         "section_axis_and_coordinate":[0,30.9] if name=="section" else [1,17.7] if name=="stair_section" else None}

if not options.only:
    (ROOT/"渲染来源.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
