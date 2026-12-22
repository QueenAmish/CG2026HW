"""Render independent orthographs, floor views and detail views from the saved Building 280 model."""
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
    x,y=b["local_size_m"]
    z=b["floor_first_display_m"]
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
    views={
          "exterior" : ((-14,24,z+13),(x*.53,y*.55,z+3.5),29,35,None,False),
          "south" : ((x*.50,-41,z+4.4),(x*.50,0,z+4.4),23.5,35,None,False),
          "north" : ((x*.50,45,z+4.4),(x*.50,y,z+4.4),23.5,35,None,False),
          "west" : ((-39,y*.53,z+4.4),(0,y*.53,z+4.4),17.5,35,None,False),
          "east" : ((x+39,y*.53,z+4.4),(x,y*.53,z+4.4),17.5,35,None,False),
          "roof" : ((x*.50,y*.50,z+67),(x*.50,y*.50,z+8),24.5,35,None,True),
          "entry" : ((4.9,14.9,z+1.8),(x*.50,y-.16,z+1.46),None,32,None,False),
          "archive_front_comparison" : ((x*.50,y+33,z+4.02),(x*.50,y+.30,z+4.02),None,47,None,False),
          "insertion_brackets_close" : ((-1.80,y+1.12,l2+1.22),(.09,y-1.90,l2+3.11),None,36,None,False),
          "column_and_stone_landing" : ((x*.5+3.15,y+5.34,z+.73),(x*.5+.45,y+1.05,z+.90),None,37,None,False),
          "lower_roof_corner" : ((-3.14,y+2.63,l2+.42),(0,y,l2-.17),None,37,None,False),
          "wall_site" : ((-3.5,y+3.,z+1.36),(4.2,y+.016,z+.13),None,37,None,False),
          "corner_ne" : ((x+13,y+17,z+9.1),(x*.65,y*.62,z+4.7),24.5,35,None,False),
          "corner_sw" : ((-13,-16,z+9.1),(x*.42,y*.27,z+4.2),25.5,35,None,False),
          "section" : ((x*.5,-37,z+4.25),(x*.5,y*.65,z+4.25),23.2,35,"section",False),
          "interior" : ((10.90,3.55,z+1.60),(8.65,1.35,z+.95),None,24,None,False),
          "first_floor_reception" : ((9.1,9.21,z+1.48),(6.45,7.45,z+1.02),None,32,None,False),
          "second_floor_meeting" : ((10.93,3.78,l2+1.61),(8.57,1.15,l2+.98),None,27,None,False),
          "stairs" : ((14.97,5.80,z+1.51),(15.01,8.31,z+2.61),None,23,None,False),
    }
    for lv,bottom in level_list.items():
        views["floor_"+lv]=((x*.5,y*.5,bottom+106),(x*.5,y*.5,bottom+.32),22,35,lv,True)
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
        data.clip_start=41.4 if clip=="section" else .045
        data.clip_end=150 if clip in level_list else 600
        modified=[]
        for ob in assets:
            lv=ob.get("model_level","")
            role=ob.get("role")
            hidden=clip in level_list and (lv!=clip or role in {"roof","ceiling","light_fixture","canopy"})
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

