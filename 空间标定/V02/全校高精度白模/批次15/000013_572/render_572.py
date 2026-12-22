"""Render all 572 review images by reopening one saved Blender file."""
from pathlib import Path
import argparse
import json
import math
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent


def bisect_object(obj,co,normal,material):
    mesh=obj.data.copy()
    bm=bmesh.new()
    bm.from_mesh(mesh)
    result=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.00002,
                                 plane_co=co,plane_no=normal,clear_outer=True)
    edges=[item for item in result["geom_cut"] if isinstance(item,bmesh.types.BMEdge)
           and item.is_valid and item.is_boundary]
    if edges and obj.get("role")!="site":
        caps=bmesh.ops.holes_fill(bm,edges=edges,sides=0)["faces"]
        mesh.materials.append(material)
        for face in caps:
            face.material_index=len(mesh.materials)-1
    bm.to_mesh(mesh)
    bm.free()
    original=obj.data
    obj.data=mesh
    return original,mesh


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir",type=Path,default=ROOT)
    parser.add_argument("views",nargs="*")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    folder=args.model_dir.resolve()
    data=json.loads((folder/"model.json").read_text(encoding="utf-8"))
    levels={r["id"]:r["floor_z_m"] for r in data["levels"]}
    z=levels["L1"]
    l2=levels["L2"]
    l3=levels["L3"]
    rotation=data["transform"]
    u=Vector((*rotation["u"],0))
    v=Vector((*rotation["v"],0))

    def world(point):
        a,b,c=point
        return Vector((*rotation["translation"],c))+a*u+b*v

    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    parent=bpy.data.collections.new("Visual review")
    scene.collection.children.link(parent)
    camera_data=bpy.data.cameras.new("Saved mesh inspection")
    camera=bpy.data.objects.new(camera_data.name,camera_data)
    parent.objects.link(camera)
    scene.camera=camera
    scene.render.engine="BLENDER_WORKBENCH"
    shading=scene.display.shading
    shading.light="STUDIO"
    studio=ROOT/"neutral_white_model.sl"
    if bpy.context.preferences.studio_lights.get(studio.name) is None:
        bpy.context.preferences.studio_lights.load(str(studio),"STUDIO")
    shading.studio_light=studio.name
    shading.color_type="MATERIAL"
    shading.background_type="WORLD"
    shading.show_shadows=True
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.cavity_ridge_factor=1.05
    shading.cavity_valley_factor=1.13
    shading.curvature_ridge_factor=1.14
    shading.curvature_valley_factor=1.15
    shading.show_specular_highlight=True
    scene.display.shadow_shift=.092
    scene.display.shadow_focus=.72
    scene.display.render_aa="16"
    scene.world=bpy.data.worlds.new("Neutral review environment")
    scene.world.color=(.872,.884,.885)
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_percentage=100
    scene.render.film_transparent=False
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    cap=bpy.data.materials.new("Section cuts")
    cap.diffuse_color=(.385,.418,.407,1)
    meshes=list(bpy.data.collections["Campus_Model"].all_objects)
    image_dir=folder/"visual"
    image_dir.mkdir(exist_ok=True)

    # Eye, target, orthographic width, lens, and optional cut.
    scenes={
        "south":((22.3,-74,17.45),(22.3,6.2,17.45),52.4,38,None),
        "east":((99,10.00,17.57),(44.6,10,17.57),32.9,38,None),
        "north":((22.3,82,17.38),(22.3,14.8,17.38),52.4,38,None),
        "west":((-70,9.95,17.50),(0,9.95,17.50),32.9,38,None),
        "exterior":((67.0,-43.4,53.0),(22.5,9.90,17.26),62.9,40,None),
        "roof":((22.28,10.02,85),(22.28,10.02,23.2),50.2,38,"roof"),
        "entry":((22.66,4.10,15.62),(22.70,11.35,15.47),None,26,None),
        "porch_detail":((17.41,6.01,15.58),(23.41,10.77,15.43),None,24,None),
        "porch_narrow_west":((21.98,10.64,15.59),(20.27,11.91,15.47),None,21,None),
        "porch_narrow_east":((23.60,10.63,15.59),(25.40,11.91,15.48),None,21,None),
        "porch_brackets":((23.81,8.42,15.92),(21.09,10.41,16.33),None,37,None),
        "wall_site":((31.06,4.23,16.37),(24.03,10.04,14.54),None,27,None),
        "corner_sw":((-14.87,-13.72,26.77),(10.74,6.75,17.26),32.0,36,None),
        "corner_ne":((62.5,38.75,27.2),(38.1,15.11,17.53),33.0,38,None),
        "section":((22.3,-66,18.02),(22.3,11.63,18.02),49.6,36,"cross-long"),
        "section_stairs":((50,10.3,17.91),(9.29,10.3,17.91),27.0,36,"cross-stairs"),
        "stairs":((8.72,13.96,z+1.64),(7.73,9.48,z+1.95),None,20,None),
        "interior":((36.77,8.20,l2+1.62),(39.95,2.27,l2+1.48),None,24,None),
        "meeting_110":((8.83,8.25,z+1.60),(4.51,3.14,z+1.30),None,24,None),
        "seminar_306_1":((42.71,8.45,l3+1.62),(38.7,3.10,l3+1.32),None,23,None),
    }
    for level,height in levels.items():
        scenes[f"floor_{level}"]=((22.30,9.97,75),(22.30,9.97,height+.3),49.8,40,level)
    unknown=set(args.views).difference(scenes)
    if unknown:
        raise ValueError(f"unknown views: {sorted(unknown)}")

    for name,(eye,target,ortho,lens,cut) in scenes.items():
        if args.views and name not in args.views:
            continue
        camera.location=world(eye)
        if cut=="roof" or cut in levels:
            angle=math.atan2(u.y,u.x)
            camera.rotation_euler=(0,0,angle)
        else:
            camera.rotation_euler=(world(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera_data.type="ORTHO" if ortho else "PERSP"
        camera_data.ortho_scale=ortho or 48
        camera_data.lens=lens
        camera_data.clip_start=.051
        camera_data.clip_end=275
        shading.show_shadows=cut is None and name not in {"stairs","interior","meeting_110","seminar_306_1"}
        scene.render.resolution_x=1430
        scene.render.resolution_y=1030
        modified=[]
        for obj in meshes:
            obj.hide_render=False
            level=obj.get("model_level","")
            role=obj.get("role","")
            component=obj.get("component_id","")
            if cut in levels:
                below=f"L{int(cut[1:])-1}"
                preceding_flight=(level==below and role in {"guard","stair"} and "-to-" in component)
                obj.hide_render=level!=cut and not preceding_flight
                if not obj.hide_render:
                    modified.append((obj,*bisect_object(obj,Vector((0,0,levels[cut]+1.32)),Vector((0,0,1)),cap)))
            elif cut in ("cross-long","cross-stairs"):
                co=world((0,11.66,0)) if cut=="cross-long" else world((9.29,0,0))
                direction=-v if cut=="cross-long" else u
                modified.append((obj,*bisect_object(obj,co,direction,cap)))
        scene.render.filepath=str(image_dir/(name+".png"))
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        for obj,original,temp in modified:
            obj.data=original
            bpy.data.meshes.remove(temp)


if __name__=="__main__":
    main()
