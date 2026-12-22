"""Render orthographs, site joints, evidence-matched rooms and floor cutaways from disk."""
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from settings_071 import ENTRY,FLOORS,ROOF


def main():
    model=json.loads((ROOT/"model.json").read_text(encoding="utf8"))
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    directory=ROOT/"visual"
    directory.mkdir(exist_ok=True)
    t=model["model_transform"]
    def world(p):
        a,c,z=p
        return Vector((t["translation"][0]+a*t["u"][0]+c*t["v"][0],
                       t["translation"][1]+a*t["u"][1]+c*t["v"][1],z))
    camera=bpy.data.objects.new("Independent review camera",bpy.data.cameras.new("review camera"))
    sc.collection.objects.link(camera)
    sc.camera=camera
    sc.render.engine="BLENDER_WORKBENCH"
    shade=sc.display.shading
    shade.light="STUDIO"
    shade.color_type="MATERIAL"
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.curvature_ridge_factor=1.11
    shade.curvature_valley_factor=1.05
    shade.cavity_ridge_factor=1.15
    shade.cavity_valley_factor=1.15
    shade.show_shadows=False
    shade.show_specular_highlight=True
    shade.background_type="WORLD"
    light=ROOT/"neutral_white_model.sl"
    sources=bpy.context.preferences.studio_lights
    if not sources.get(light.name):
        sources.load(str(light),"STUDIO")
    shade.studio_light=light.name
    sc.world=bpy.data.worlds.new("White review world")
    sc.world.color=(.87,.889,.881)
    sc.render.resolution_x=1450
    sc.render.resolution_y=1000
    sc.render.image_settings.file_format="PNG"
    sc.render.image_settings.color_mode="RGB"
    sc.display.render_aa="16"
    sc.view_settings.view_transform="Standard"
    sc.view_settings.look="None"
    cap=bpy.data.materials.new("Cut wall fill")
    cap.diffuse_color=(.44,.48,.47,1)
    objects=list(bpy.data.collections["Campus_Model"].all_objects)
    z=FLOORS[0]
    focus=(30.,0.,(z+ROOF)*.5)
    def cardinal(dx,dy):
        a,c=t["u"]
        d,e=t["v"]
        return (focus[0]+103*(dx*a+dy*c),focus[1]+103*(dx*d+dy*e),focus[2])
    h8=FLOORS[7]
    h5=FLOORS[4]
    views={
        "exterior":((-55,-107,z+65),(30,0,z+16),105,36,None,False),
        "south":(cardinal(0,-1),focus,91,35,None,False),
        "north":(cardinal(0,1),focus,88,35,None,False),
        "east":(cardinal(1,0),focus,71,35,None,False),
        "west":(cardinal(-1,0),focus,68,35,None,False),
        "roof":((32,0,z+104),(32,0,z+17),85,35,None,True),
        "corner_ne":((98,91,z+49),(33,.5,z+15),94,35,None,False),
        "corner_sw":((-36,-87,z+41),(35,1,z+15),89,35,None,False),
        "photo_from_courtyard":((9.4,-79,z+23.8),(31.7,1.5,z+15.6),None,37,None,False),
        "photo_east_air":((105,-45,z+43),(47,-2,z+22),None,51,None,False),
        "entry":((ENTRY-1.2,-22,z+4.21),(ENTRY,-.38,z+2.64),None,35,None,False),
        "canopy_and_column":((ENTRY-7.8,-9.1,z+3.6),(ENTRY-4.3,-1.25,z+2.81),None,46,None,False),
        "wall_site":((39.2,-17,z+2.3),(34,-.27,z+.66),None,39,None,False),
        "inner_corner":((28.0,-10.4,z+14.4),(42.7,1.7,z+15.51),None,35,None,False),
        "section":((29.8,-77,z+16.32),(29.8,0,z+16.32),76,36,"section",False),
        "interior":((37.1,1.62,z+1.67),(38.4,7.29,z+1.34),None,31,None,False),
        "archive":((27.7,4.92,h5+1.72),(39.28,6.94,h5+1.48),None,25,None,False),
        "hall_103":((7.9,2.44,z+1.84),(7.6,15.9,z+1.20),None,29,None,False),
        "hall_801":((54.41,9.14,h8+1.72),(25.12,9.14,h8+1.47),None,26,None,False),
        "hall_801_from_stage":((28.23,9.14,h8+1.75),(48.5,9.14,h8+1.49),None,26,None,False),
        "classroom_204":((17.2,12.1,FLOORS[1]+1.62),(19.1,16.93,FLOORS[1]+1.23),None,24,None,False),
        "stair_interior":((16.16,5.8,FLOORS[0]+1.59),(19.36,3.02,FLOORS[0]+2.46),None,24,None,False),
    }
    for i,h in enumerate(FLOORS):
        views[f"floor_L{i+1}"]=((32,0,h+70),(32,0,h+1.2),74,35,f"L{i+1}",True)

    def cut(obj,height):
        original=obj.data
        mesh=original.copy()
        bm=bmesh.new()
        bm.from_mesh(mesh)
        local_height=(obj.matrix_world.inverted()@Vector((0,0,height))).z
        clipped=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.000012,
                                        plane_co=(0,0,local_height),plane_no=(0,0,1),
                                        clear_outer=True,clear_inner=False)
        sides=[edge for edge in clipped["geom_cut"] if isinstance(edge,bmesh.types.BMEdge)
               and edge.is_valid and edge.is_boundary]
        if sides:
            mesh.materials.append(cap)
            for face in bmesh.ops.holes_fill(bm,edges=sides,sides=0)["faces"]:
                face.material_index=len(mesh.materials)-1
        bm.to_mesh(mesh)
        bm.free()
        obj.data=mesh
        return original

    wanted=set(sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else set()
    for name,(eye,focus,ortho,lens,clip,top) in views.items():
        if wanted and name not in wanted:
            continue
        camera.location=world(eye)
        camera.rotation_euler=(0,0,math.atan2(t["u"][1],t["u"][0])) if top else (world(focus)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.type="ORTHO" if ortho else "PERSP"
        camera.data.ortho_scale=ortho or 45
        camera.data.lens=lens
        camera.data.clip_start=78.8 if clip=="section" else .036
        camera.data.clip_end=600
        changed=[]
        for o in objects:
            role=o.get("role")
            scoped=clip is not None and clip.startswith("L")
            o.hide_render=scoped and (o.get("model_level")!=clip or role in {"lighting","roof","roof_detail","roof_eave","roof_equipment"})
            if scoped and not o.hide_render and role in ("wall","window","door","door_frame","window_frame","facade_trim","stair","railing"):
                changed.append((o,cut(o,FLOORS[int(clip[1:])-1]+1.29)))
        sc.render.filepath=str(directory/(name+".png"))
        bpy.ops.render.render(write_still=True)
        for obj,original in changed:
            mesh=obj.data
            obj.data=original
            bpy.data.meshes.remove(mesh)


if __name__=="__main__":
    main()
