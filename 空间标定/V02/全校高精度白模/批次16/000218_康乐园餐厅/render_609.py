"""Render independent orthographs, floor views and detail views from the saved Building 609 model."""
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
D=ROOT/"visual"


def read():
    return json.loads((ROOT/"model.json").read_text(encoding="utf-8"))


def cut_floor(obj,z,cap):
    mesh=obj.data.copy()
    original=obj.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    local_height=(obj.matrix_world.inverted()@Vector((0,0,z))).z
    report=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00001,
        plane_co=(0,0,local_height),plane_no=(0,0,1),clear_outer=True,clear_inner=False)
    edges=[x for x in report["geom_cut"] if isinstance(x,bmesh.types.BMEdge) and x.is_valid and x.is_boundary]
    if edges:
        closed=bmesh.ops.holes_fill(bm,edges=edges,sides=0)
        mesh.materials.append(cap)
        for face in closed["faces"]:
            face.material_index=len(mesh.materials)-1
    bm.to_mesh(mesh)
    bm.free()
    obj.data=mesh
    return original


def main():
    b=read()
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    x,y=57.1,29.0
    z=b["levels"][0]["floor_z_m"]
    t=b["model_transform"]
    D.mkdir(exist_ok=True)
    level_list={p["id"]:p["floor_z_m"] for p in b["levels"]}
    l2=level_list["L2"]
    def world(pt):
        a,c,d=pt
        return Vector((t["translation"][0]+a*t["u"][0]+c*t["v"][0],
                       t["translation"][1]+a*t["u"][1]+c*t["v"][1],d))

    cameras=bpy.data.collections.new("Review_Cameras")
    sc.collection.children.link(cameras)
    sc.render.engine="BLENDER_WORKBENCH"
    shade=sc.display.shading
    shade.light="STUDIO"
    shade.color_type="MATERIAL"
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.curvature_ridge_factor=1.15
    shade.curvature_valley_factor=1.05
    shade.cavity_ridge_factor=1.1
    shade.cavity_valley_factor=1.15
    shade.show_shadows=False
    light=ROOT/"neutral_white_model.sl"
    levels=bpy.context.preferences.studio_lights
    if levels.get(light.name) is None:
        levels.load(str(light),"STUDIO")
    shade.studio_light=light.name
    shade.show_specular_highlight=True
    shade.background_type="WORLD"
    sc.world=bpy.data.worlds.new("White review world")
    sc.world.color=(.83,.845,.84)
    sc.display.render_aa="16"
    sc.render.resolution_x=1420
    sc.render.resolution_y=1030
    sc.render.image_settings.file_format="PNG"
    sc.render.image_settings.color_mode="RGB"
    sc.render.film_transparent=False
    sc.view_settings.view_transform="Standard"
    sc.view_settings.look="None"
    cap=bpy.data.materials.new("White-model section cut")
    cap.diffuse_color=(.32,.36,.36,1)
    data=bpy.data.cameras.new("Work camera")
    camera=bpy.data.objects.new("Work camera",data)
    cameras.objects.link(camera)
    sc.camera=camera
    assets=list(bpy.data.collections["Campus_Model"].all_objects)
    a,c=t["u"]
    d,e=t["v"]
    focus=(28.5,10.7,16.08)
    def cardinal(dx,dy):
        return focus[0]+90*(dx*a+dy*c),focus[1]+90*(dx*d+dy*e),16.08
    views={
        "exterior":((85,-76,57),(29,7,16.0),94,35,None,False),
        "south":(cardinal(0,-1),focus,73,35,None,False),
        "north":(cardinal(0,1),focus,73,35,None,False),
        "east":(cardinal(1,0),focus,73,35,None,False),
        "west":(cardinal(-1,0),focus,73,35,None,False),
        "corner_nw":((-35,60,35),(27,12,15.9),73,35,None,False),
        "corner_se":((89,-54,33),(27,8,16.5),76,35,None,False),
        "roof":((28.9,8.6,85),(28.9,8.6,17),70,35,None,True),
        "entry":((41.8,-14.7,z+1.62),(43.2,-5.07,z+1.62),None,34,None,False),
        "east_bay_and_plants":((67.4,5.3,16.55),(55,12.0,16.1),None,38,None,False),
        "wall_site":((8.25,24.3,13.27),(12.7,13.85,14.7),None,31,None,False),
        "lake_2026":((9.4,35.50,14.7),(14.7,13.8,16.0),None,34,None,False),
        "section":((29.2,-59,18.3),(29.2,12,18.3),66,35,"section",False),
        "interior":((26.6,6.99,z+1.55),(4.4,6.87,z+1.28),None,27,None,False),
        "banquet_arc":((11.75,4.58,l2+1.66),(6.69,12.98,l2+1.54),None,27,None,False),
        "cut_glass_doors":((11.37,8.23,l2+1.51),(12.77,5.93,l2+1.105),None,28,None,False),
        "kitchen":((44.52,19.55,z+1.64),(36.0,24.13,z+1.21),None,28,None,False),
        "stairs":((51.37,8.34,z+1.49),(51.57,12.91,z+2.03),None,30,None,False),
        "arc_exterior":((-1.4,20.52,20.13),(7.68,13.80,18.56),None,35,None,False),
    }
    for lv,bottom in level_list.items():
        views["floor_"+lv]=((x*.5,y*.43,bottom+94),(x*.5,y*.43,bottom+.32),64,35,lv,True)
    wanted=set(sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else set()
    for name,(eye,target,ortho,lens,clip,top) in views.items():
        if wanted and name not in wanted:
            continue
        camera.location=world(eye)
        toward=world(target)-camera.location
        if top:
            camera.rotation_euler=(0,0,math.atan2(t["u"][1],t["u"][0]))
        else:
            camera.rotation_euler=toward.to_track_quat("-Z","Y").to_euler()
        data.type="ORTHO" if ortho else "PERSP"
        data.ortho_scale=ortho or 45
        data.lens=lens
        data.clip_start=70.3 if clip=="section" else .045
        data.clip_end=150 if clip in level_list else 600
        reference=bpy.data.collections.get("Water_Reference_Diagnostic")
        if reference:
            reference.hide_render=name not in {"wall_site","lake_2026","corner_nw"}
        modified=[]
        for ob in assets:
            lv=ob.get("model_level","")
            role=ob.get("role")
            hidden=clip in level_list and (lv!=clip or role in {"roof","ceiling","light_fixture","lighting","canopy"})
            if ob.hide_render!=hidden:
                ob.hide_render=hidden
            if clip in level_list and not hidden and role in {"wall","door","door_frame","window","window_frame","lintel"}:
                modified.append((ob,cut_floor(ob,level_list[clip]+1.27,cap)))
        sc.render.filepath=str(D/(name+".png"))
        bpy.ops.render.render(write_still=True)
        for ob,original in modified:
            detail=ob.data
            ob.data=original
            bpy.data.meshes.remove(detail)


if __name__=="__main__":
    main()

