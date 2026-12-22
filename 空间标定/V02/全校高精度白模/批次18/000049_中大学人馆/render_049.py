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
from plan_049 import LEVELS, ENTRY, ROOF, label, world

VIEWS={
    "east":((195,57,34),(0,57,34),137,0),
    "west":((-189,59,32),(0,59,32),137,0),
    "north":((2,228,35),(2,68,35),82,0),
    "south":((9,-133,35),(9,46,35),82,0),
    "exterior":((137,156,89),(2,64,32.1),136,0),
    "wall_site":((38,112,12.2),(20.8,55,9.2),36,1),
    "lake_main_portal":((41.9,ENTRY+7.1,7.6),(20.35,ENTRY-2.4,10.4),40,1),
    "northeast_crown":((55,143,40.9),(7.5,110,40.0),48,1),
    "southwest_return":((-59,-31,24.2),(3.4,28.8,27.3),43,1),
    "east_recess":((76,89,36.2),(15.6,69,35.1),61,1),
    "match_air_421":((132,57.6,39.9),(20.85,61.3,38.67),129,0),
    "roof":((0,59,173),(0,59,12),135,0),
    "section":((150,57,33),(0,57,33),131,5),
    "section_lobby":((148,67.3,12.4),(0,67.3,12.4),36,6),
    "interior":((14.18,62.32,5.98),(16.91,72.0,8.87),24,1),
    "front_desk":((19.05,65.25,5.78),(16.18,75.52,7.05),27,1),
    "western_restaurant":((12.1,14.6,5.83),(16.9,24.1,5.62),26,1),
    "chinese_restaurant":((17.95,26.4,10.75),(12.82,42.3,10.75),28,1),
    "conference_1":((11.4,40.45,15.90),(15.1,22.1,15.84),26,1),
    "guest_room":((9.4,50.97,28.63),(14.4,52.0,27.97),24,1),
    "guest_bath":((8.36,57.08,32.01),(7.36,55.07,31.4),19,1),
    "guest_terrace":((21.0,79.7,42.82),(19.17,80.1,43.3),32,1),
    "stairs":((5.55,13.8,28.45),(5.3,10.70,25.7),22,1),
}
for n,z in LEVELS.items():
    VIEWS["floor_"+label(n)]=((.25,58,167),(.25,58,1),136,10+n)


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
    opt.curvature_ridge_factor=1.12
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
        scene.display.shading.show_shadows=(tag=="east_recess")
        for obj in model:
            obj.hide_render=False
        if mode in (5,6):
            data.clip_start=position[0]-(7.6 if mode==5 else 14.33)
            for j in model:
                if j.get("role")=="site" and mode==6:
                    j.hide_render=True
        upper_cut=None
        if tag=="roof" or mode>=10:
            camera.rotation_euler.rotate_axis("Z",math.radians(81))
        if mode>=10:
            number=mode-10
            for obj in model:
                floor=obj.get("model_level")
                obj.hide_render=floor not in {"",label(number)} or obj.get("role") in {"roof","roof_detail","roof_equipment","site","site_path","foundation","lighting"}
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

