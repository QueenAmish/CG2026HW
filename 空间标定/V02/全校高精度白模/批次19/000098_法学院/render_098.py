"""Reopen the saved campus model and render evidence-aligned elevations and cutaways."""

import argparse
from pathlib import Path
import sys

import bpy
import bmesh
import math
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from plan_098 import FLOORS as LEVELS, PORT, N, RIDGE as ROOF, label, world

VIEWS={'exterior': ((63, 53, 45), (20.5, 6.1, 22.2), 63, 0), 'north': ((20.53, 109, 23.51), (20.53, 0, 23.51), 52, 0), 'south': ((20.52, -81, 22.52), (20.52, 12, 22.52), 52, 0), 'east': ((90, 6.53, 23.5), (0, 6.53, 23.5), 30, 0), 'west': ((-68, 6.53, 23.5), (40, 6.53, 23.5), 30, 0), 'wall_site': ((-0.14, 17.8, 18.21), (6.01, 11.7, 17.14), 33, 1), 'entry': ((21.66, 23.45, 19.65), (20.69, 11.8, 19.85), 40, 1), 'corner_north_east': ((48.9, 21.86, 23.77), (36.32, 11.65, 23.06), 37, 1), 'corner_west_south': ((-11.12, -14.6, 20.84), (5.22, 3.01, 23.1), 36, 1), 'history_side_view': ((56.5, -29.6, 22.2), (24.07, 4.1, 22.49), 58, 0), 'roof_details': ((49.9, 20.35, 37.34), (32.4, 6.22, 29.66), 47, 1), 'roof': ((20.38, 6.71, 80), (20.38, 6.71, 5.6), 54, 0), 'section': ((20.55, 75, 22.11), (20.55, 0, 22.11), 53, 5), 'interior': ((7.67, 7.42, 22.23), (6.69, 2.12, 21.68), 23, 1), 'seminar': ((26.26, 8.83, 22.27), (27.59, 4.48, 21.62), 22, 1), 'north_gallery': ((17.01, 9.98, 22.42), (6.19, 10.99, 21.11), 24, 1), 'stair_close': ((17.55, 8.61, 22.27), (22.13, 6.41, 20.8), 23, 1), 'archive_basement': ((6.52, 8.23, 15.83), (6.25, 2.58, 15.27), 24, 1)}
for n,zc in LEVELS.items():
    VIEWS["floor_"+label(n)]=((20.54,6.28,90),(20.54,6.28,1),51,10+n)


def configure(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.display.render_aa="16"
    scene.render.film_transparent=False
    opt=scene.display.shading
    opt.light="STUDIO"
    lighting=ROOT/"neutral_white_model.sl"
    lights=bpy.context.preferences.studio_lights
    if not lights.get(lighting.name):
        lights.load(str(lighting),"STUDIO")
    opt.studio_light=lighting.name
    opt.color_type="MATERIAL"
    opt.show_shadows=True
    opt.shadow_intensity=.23
    opt.show_cavity=True
    opt.cavity_type="BOTH"
    opt.curvature_ridge_factor=1.08
    opt.curvature_valley_factor=.73
    opt.cavity_ridge_factor=1.28
    opt.cavity_valley_factor=1.13
    opt.show_specular_highlight=True
    opt.background_type="WORLD"
    if scene.world is None:
        scene.world=bpy.data.worlds.new("Neutral project sky")
    scene.world.color=(.83,.84,.814)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.view_settings.exposure=-.23


def wall_cut_caps(objects,scene,floor_z):
    material=bpy.data.materials.get("Inspection wall section") or bpy.data.materials.new("Inspection wall section")
    material.diffuse_color=(.20,.225,.227,1)
    vertices=[]
    faces=[]
    for source in objects:
        if source.hide_render or source.get("role") not in {"wall","door","foundation"}:
            continue
        if source.get("role")=="door":
            continue
        buf=bmesh.new()
        buf.from_mesh(source.data)
        buf.transform(source.matrix_world)
        elements=list(buf.verts)+list(buf.edges)+list(buf.faces)
        cut=bmesh.ops.bisect_plane(buf,geom=elements,dist=1e-5,plane_co=(0,0,floor_z),
                                   plane_no=(0,0,1),clear_outer=False,clear_inner=False)
        edges=[item for item in cut["geom_cut"] if isinstance(item,bmesh.types.BMEdge)]
        if edges:
            result=bmesh.ops.triangle_fill(buf,edges=edges,use_beauty=True)
            for face in result["geom"]:
                if isinstance(face,bmesh.types.BMFace):
                    xyz=[(v.co.x,v.co.y,floor_z-.011) for v in face.verts]
                    xy=list(range(len(vertices),len(vertices)+len(xyz)))
                    vertices.extend(xyz)
                    faces.append(tuple(xy))
        buf.free()
    result=bpy.data.meshes.new("Inspection cut wall top faces")
    result.from_pydata(vertices,[],faces)
    cap=bpy.data.objects.new("Temporary floor section caps",result)
    result.materials.append(material)
    scene.collection.objects.link(cap)
    return cap


def render(folder,out,labels):
    bpy.ops.wm.open_mainfile(filepath=str(folder/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    configure(scene)
    data=bpy.data.cameras.new("White model inspection optic")
    data.clip_end=580
    camera=bpy.data.objects.new("White model inspection camera",data)
    scene.collection.objects.link(camera)
    scene.camera=camera
    model=list(bpy.data.collections["Campus_Model"].all_objects)
    print("Loaded",len(model),flush=True)
    out.mkdir(parents=True,exist_ok=True)
    for tag in labels:
        position,look,width,mode=VIEWS[tag]
        camera.location=Vector(world(*position))
        camera.rotation_euler=(Vector(world(*look))-camera.location).to_track_quat("-Z","Y").to_euler()
        data.type="PERSP" if mode==1 else "ORTHO"
        if mode==1:
            data.lens=width
        else:
            data.ortho_scale=width
        data.clip_start=.06
        scene.display.shading.show_shadows=mode not in (5,6) and mode<10
        for obj in model:
            obj.hide_render=False
        if mode in (5,6):
            data.clip_start=position[1]-7.38
            for j in model:
                if j.get("role")=="site" and mode==6:
                    j.hide_render=True
        upper_cut=None
        if tag=="roof" or mode>=10:
            camera.rotation_euler.rotate_axis("Z",math.radians(-9.514))
        if mode>=10:
            number=mode-10
            for obj in model:
                floor=obj.get("model_level")
                obj.hide_render=floor not in {"",label(number)} or obj.get("role") in {"roof","roof_detail","roof_equipment","roof_tile","site","site_path","foundation","lighting"}
            upper_cut=LEVELS[number]+1.28
            data.clip_start=position[2]-upper_cut
            cap=wall_cut_caps(model,scene,upper_cut)
            scene.render.resolution_x=1550
            scene.render.resolution_y=820
        else:
            scene.render.resolution_x=1360
            scene.render.resolution_y=950 if mode in (1,6) else 880
        scene.render.resolution_percentage=100
        bpy.context.view_layer.update()
        scene.render.filepath=str(out/(tag+".png"))
        print("Rendering",tag,flush=True)
        bpy.ops.render.render(write_still=True)
        print("VIEW",tag,flush=True)
        if upper_cut is not None:
            storage=cap.data
            bpy.data.objects.remove(cap,do_unlink=True)
            bpy.data.meshes.remove(storage)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--building",type=Path,default=ROOT)
    parser.add_argument("--out",type=Path,default=ROOT/"visual")
    parser.add_argument("--views",nargs="+",choices=VIEWS,default=list(VIEWS))
    cli=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    render(cli.building,cli.out,cli.views)

