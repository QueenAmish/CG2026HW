"""Render independent orthographs, floor views and detail views from the saved Building 558 model."""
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
    l3=level_list["L3"]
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
          "exterior" : ((-40,-51,z+37),(x*.48,y*.58,z+7.8),66,35,None,False),
          "south" : ((x*.50,-64,z+9.4),(x*.50,0,z+9.4),52,35,None,False),
          "north" : ((x*.50,84,z+9.4),(x*.50,y,z+9.4),53,35,None,False),
          "west" : ((-73,y*.74,z+10.2),(0,y*.74,z+10.2),38,35,None,False),
          "east" : ((x+72,y*.74,z+10.2),(x,y*.74,z+10.2),38,35,None,False),
          "roof" : ((x*.50,y*.82,z+77),(x*.50,y*.82,z+12),57,35,None,True),
          "entry" : ((12.35,-6.15,z+2.0),(16.85,.06,z+1.58),None,32,None,False),
          "wall_site" : ((-2.8,-8.4,z+1.30),(11.9,-.01,z+.99),None,45,None,False),
          "corner_ne" : ((x+22,y+23,z+14),(x*.68,y*.62,z+7.3),50,37,None,False),
          "corner_sw" : ((-19,-23,z+15),(12,2.50,z+7.2),43,39,None,False),
          "section" : ((x*.50,-54,z+10.3),(x*.50,y*.71,z+10.3),48,35,"section",False),
          "interior" : ((12.3,5.90,z+1.62),(6.67,1.83,z+1.06),None,23,None,False),
          "lab_equip" : ((25.2,5.5,l3+1.55),(27.4,1.70,l3+.92),None,27,None,False),
          "equipment_detail" : ((3.85,4.2,z+1.55),(2.45,1.48,z+1.09),None,39,None,False),
          "stairs" : ((15.66,8.34,z+1.54),(15.88,13.45,z+2.30),None,26,None,False),
          "annex" : ((-12,y+37,z+16),(12,y+4,z+3.2),39,36,None,False)
    }
    for lv,bottom in level_list.items():
        focus=12.4 if lv=="L1" else 8.1
        views["floor_"+lv]=((x*.50,focus,bottom+106),(x*.50,focus,bottom+.3),
                             50 if lv=="L1" else 49,35,lv,True)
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
        data.clip_start=62.1 if clip=="section" else .045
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

