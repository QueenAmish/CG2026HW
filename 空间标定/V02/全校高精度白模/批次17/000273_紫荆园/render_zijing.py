"""Render the acceptance and close-up views from the final saved 259 mesh."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from zijing_geometry import ANGLE, COS, SIN, local, world

VIEWS=("south","east","north","west","exterior","wall_site","section","interior","roof","west_entry",
       "court","east_corner","guest","guest_bath","restaurant_stair","lobby",
       "floor_L1","floor_L2","floor_L3","floor_L4","floor_L5",
       "west_entry_front","west_entry_oblique","west_foyer_ground","west_foyer_section","west_bays_cut")
FLOOR_Z=(16.26,20.02,23.14,26.26,29.38)
POSES={
    "south":((20.5,-91,24.20),(20.5,6,24.20),51.2),
    "east":((100,13.15,23.73),(22,13.15,23.73),72.8),
    "north":((20.7,112,24.0),(20.7,25,24.0),51.1),
    "west":((-83,13.15,23.75),(10,13.15,23.75),72.8),
    "exterior":((-22,-36,44),(19.3,19.0,21.7),70.3),
    "wall_site":((-13.5,-12.8,20.64),(2.9,1.3,17.42),31.6),
    "west_entry":((-19.40,-3.7,17.82),(.35,8.25,24.05),23.5),
    "court":((5.10,25.60,20.68),(24.7,22.2,21.4),24),
    "east_corner":((67,26.0,37.5),(35.4,18.2,23.0),39.0),
    "roof":((20.75,13.15,102),(20.75,13.15,0),78.3),
    "section":((27.5,-58.0,36),(20.65,9.5,23.65),51.8),
    "interior":((35.64,17.41,18.25),(35.67,30.8,18.15),21),
    "guest":((15.29,4.81,24.66),(17.26,1.89,24.18),16),
    "guest_bath":((17.28,3.69,24.82),(18.03,4.49,24.20),15),
    "restaurant_stair":((-9.5,21.1,18.69),(3.87,16.67,18.69),29),
    "lobby":((.82,5.38,18.05),(5.74,4.32,17.98),14),
    "west_foyer_section":((-42,-11.0,28.1),(5.71,.83,19.55),43.8),
    "west_bays_cut":((1.85,-52,30.25),(4.05,12.37,25.23),29.7),
}


def config(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.film_transparent=False
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.view_settings.exposure=-.33
    shading=scene.display.shading
    shading.light="STUDIO"
    shading.color_type="MATERIAL"
    shading.show_shadows=True
    if hasattr(shading,"shadow_intensity"):
        shading.shadow_intensity=.22
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.curvature_ridge_factor=.78
    shading.curvature_valley_factor=.66
    shading.cavity_ridge_factor=1.02
    shading.cavity_valley_factor=1.12
    shading.show_specular_highlight=True
    shading.background_type="WORLD"
    scene.world.color=(.861,.852,.829)
    studio_lights=bpy.context.preferences.studio_lights
    source=ROOT/"zijing_studio.sl"
    studio=studio_lights.load(str(source),"STUDIO")
    if studio:
        shading.studio_light=studio.name
    scene.display.render_aa="16"
    scene.display.shadow_shift=.12
    scene.display.shadow_focus=.96
    scene.display.light_direction=(-.55,-.41,.72)


def camera(scene,name,position,look,value,ortho,top_down=False):
    mount=bpy.data.collections.new("Review camera")
    scene.collection.children.link(mount)
    data=bpy.data.cameras.new(name)
    ob=bpy.data.objects.new(name,data)
    mount.objects.link(ob)
    ob.location=world(position)
    if top_down:
        ob.rotation_euler=(0,0,ANGLE)
    else:
        ob.rotation_euler=(Vector(world(look))-ob.location).to_track_quat("-Z","Y").to_euler()
    data.type="ORTHO" if ortho else "PERSP"
    data.lens=value if not ortho else 37
    data.ortho_scale=value if ortho else 20
    data.clip_start=.04
    data.clip_end=250
    scene.camera=ob
    return mount


def box_range(ob,axis):
    return tuple(local(ob.matrix_world@Vector(v))[axis] for v in ob.bound_box)


def cut_object(ob,coordinate,axis,keep_positive,fill=True):
    slices=box_range(ob,axis)
    cut_value=0.0002
    side=min(slices)<coordinate-cut_value and max(slices)>coordinate+cut_value
    if not side:
        ob.hide_render=max(slices)<coordinate+cut_value if keep_positive else min(slices)>coordinate-cut_value
        return
    mesh=ob.data.copy()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    if axis==2:
        plane_world=Vector(world((0,0,coordinate)))
        direction=Vector((0,0,1))
    elif axis==1:
        plane_world=Vector(world((0,coordinate,0)))
        direction=Vector((-SIN,COS,0))
    else:
        plane_world=Vector(world((coordinate,0,0)))
        direction=Vector((COS,SIN,0))
    plane=ob.matrix_world.inverted()@plane_world
    direction=ob.matrix_world.to_3x3().transposed()@direction
    geo=bm.verts[:]+bm.edges[:]+bm.faces[:]
    result=bmesh.ops.bisect_plane(bm,geom=geo,dist=.0001,plane_co=plane,plane_no=direction,
                                   clear_inner=keep_positive,clear_outer=not keep_positive)
    caps=[e for e in result.get("geom_cut",[]) if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    if caps and fill:
        face=bmesh.ops.holes_fill(bm,edges=caps,sides=0)
        for face_ in face.get("faces",[]):
            face_.material_index=0
    bm.to_mesh(mesh)
    bm.free()
    old=ob.data
    ob.data=mesh
    return old,mesh


def prepare(scene,name):
    objs=[o for o in bpy.data.collections["Campus_Model"].all_objects if o is not None and o.type=="MESH"]
    cleanup=[]
    if name.startswith("floor") or name=="west_foyer_ground":
        level=1 if name=="west_foyer_ground" else int(name[-1])
        base=FLOOR_Z[level-1]
        for ob in objs:
            same_level=ob.get("view_level")==level
            risers_below=ob.get("scope")=="stair" and ob.get("view_level")==level-1 and level>1
            front_steps=name=="west_foyer_ground" and (ob.name.startswith("west-hotel-porch") or ob.name.startswith("west-dining-porch"))
            if same_level or risers_below or front_steps:
                changed=cut_object(ob,base+1.24,2,False)
                if changed:
                    cleanup.append((ob,*changed))
            else:
                ob.hide_render=True
        cx,cy,breadth=(20.8,5.85,47.2)
        if level==1:
            cx,cy,breadth=(20.7,13.15,77.4)
        if level==2:
            cx,cy,breadth=(20.7,17.75,53.1)
        if level==5:
            cx,breadth=11.34,27.4
        if name=="west_foyer_ground":
            return cleanup,((6.15,.80,100),(6.15,.80,0),50.5),True,(1460,1170)
        return cleanup,((cx,cy,100),(cx,cy,0),breadth),True,(1520,1320 if level<3 else 710)
    if name=="west_foyer_section":
        for ob in objs:
            layer=ob.get("view_level")
            keep_entrance_cover=(ob.name.startswith("roof-annex") or ob.name.startswith("hotel-canopy") or ob.name.startswith("restaurant-canopy"))
            site_detail=ob.get("scope")=="site" and ob.get("role")=="site" and ob.name!="site-v01-adjustment"
            if (isinstance(layer,int) and layer>1) or (ob.get("scope")=="roof" and not keep_entrance_cover) or min(box_range(ob,1))>21.05 or site_detail or ob.name.startswith("downspout-"):
                ob.hide_render=True
                continue
            changed=cut_object(ob,4.91,0,True,fill=ob.get("role")!="site")
            if changed:
                cleanup.append((ob,*changed))
    if name=="west_bays_cut":
        for ob in objs:
            if min(box_range(ob,0))>17.9 or min(box_range(ob,1))>17.4 or ob.get("scope")=="site" and ob.get("role")!="site":
                ob.hide_render=True
                continue
            changed=cut_object(ob,9.49,1,True,fill=ob.get("role")!="site")
            if changed:
                cleanup.append((ob,*changed))
    if name=="section":
        for ob in objs:
            if ob.get("scope") in ("site","stair") and ob.get("role")!="site":
                if ob.get("scope")=="site":
                    ob.hide_render=True
                    continue
            changed=cut_object(ob,7.57,1,True,fill=ob.get("role")!="site")
            if changed:
                cleanup.append((ob,*changed))
    size=(1400,720) if name=="west_foyer_section" else (1400,960)
    if name in ("roof","court"):
        size=(1320,1120)
    if name in ("west_entry_front","west_entry_oblique"):
        data=json.loads((ROOT/"west_entry_reference_cameras.json").read_text("utf8"))["cameras"][name.split("_")[-1]]
        return cleanup,reference_pose(data),False,tuple(data["native"])
    return cleanup,POSES[name],name not in {"west_entry","court","interior","guest","guest_bath","restaurant_stair","lobby"},size


def reference_pose(data):
    x,y,z,yaw,pitch,roll,pixel_focal=data["parameters"]
    dx,dy=math.cos(yaw),math.sin(yaw)
    look=Vector((dx*math.cos(pitch),dy*math.cos(pitch),math.sin(pitch)))
    return ((x,y,z),(x+look.x,y+look.y,z+look.z),pixel_focal*36/data["native"][0])


def reference_roll(camera_obj,radians):
    # The track quaternion already preserves the photographic world-up axes.
    from mathutils import Quaternion
    local_roll=Quaternion((0,0,1),radians)
    camera_obj.rotation_euler=(camera_obj.rotation_euler.to_quaternion()@local_roll).to_euler()


def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--views",nargs="+",choices=VIEWS,default=VIEWS)
    parser.add_argument("--out",type=Path,default=ROOT/"visual")
    options=parser.parse_args(args)
    options.out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    config(scene)
    photo_cameras=json.loads((ROOT/"west_entry_reference_cameras.json").read_text("utf8"))["cameras"]
    for name in options.views:
        scene.display.shading.show_shadows=name not in {"west_entry_front","west_entry_oblique","west_foyer_section","west_bays_cut"}
        scene.display.shading.show_cavity=name!="west_foyer_section"
        changed,pose,ortho,size=prepare(scene,name)
        position,look,value=pose
        block=camera(scene,name,position,look,value,ortho,name=="roof" or name.startswith("floor") or name=="west_foyer_ground")
        if name in ("west_entry_front","west_entry_oblique"):
            rec=photo_cameras[name.split("_")[-1]]
            scene.camera.data.sensor_fit="HORIZONTAL"
            scene.camera.data.sensor_width=36
            reference_roll(scene.camera,rec["parameters"][5])
        scene.render.resolution_x,scene.render.resolution_y=size
        scene.render.resolution_percentage=100
        scene.render.filepath=str((options.out/f"{name}.png").resolve())
        bpy.ops.render.render(write_still=True)
        for ob,original,temp in changed:
            ob.data=original
            bpy.data.meshes.remove(temp)
        for obj in bpy.data.collections["Campus_Model"].all_objects:
            if obj is not None:
                obj.hide_render=False
        camera_object=scene.camera
        camera_data=camera_object.data
        bpy.data.objects.remove(camera_object,do_unlink=True)
        bpy.data.cameras.remove(camera_data)
        bpy.data.collections.remove(block)


if __name__=="__main__":
    main()
