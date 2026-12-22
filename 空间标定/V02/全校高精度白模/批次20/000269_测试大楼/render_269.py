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
from plan_269 import FLOORS as LEVELS, ENTRY, level as label, world

VIEWS={
  "exterior": ((-92,47,76),(26,24,23),97,0),
  "south": ((23,-124,25.55),(23,10,25.55),77,0),
  "east": ((126,24,25.40),(32,24,25.40),66,0),
  "north": ((27,115,24.39),(27,32,24.39),82,0),
  "west": ((-78,23.75,24.74),(22,23.75,24.74),66,0),
  "roof": ((26,23,102),(26,23,0),80,0),
  "wall_site": ((10,14.1,20.8),(2,.43,17.2),32,1),
  "entry": ((27.82,19.29,19.1),(34.5,31.05,22.1),29,1),
  "entry_same_view": ((26.2,18.17,18.59),(34.0,31.92,23.45),22,1),
  "door_close": ((33.18,24.78,18.7),(34.22,31.03,19.8),27,1),
  "east_link_corner": ((70.25,32.1,24.2),(51.14,31.2,25.1),40,1),
  "low_wing_corner": ((-11.53,26.56,23.81),(7.51,32.27,20.91),33,1),
  "interior": ((16.79,8.34,28.27),(1.43,6.82,27.91),24,1),
  "lecture_reverse": ((1.94,8.56,28.4),(12.8,5.72,27.90),24,1),
  "lecture_seats": ((9.86,8.4,27.49),(11.93,7.16,27.31),29,1),
  "foyer": ((35.9,33.01,18.51),(39.72,35.96,18.64),24,1),
  "lab_setup": ((4.94,10.33,21.69),(5.02,2.66,21.18),23,1),
  "roof_steps": ((68.9,3.5,54.12),(34.2,26.2,27.67),31,1),
  "stair_close": ((36.45,12.20,22.03),(40.44,9.51,20.6),24,1),
  "section": ((26,106,25.32),(26,6,25.32),73,5),
  "section_north_wing": ((26,108,25.32),(26,21,25.32),73,6),
}
for n,z in LEVELS.items():
    VIEWS["floor_"+label(n)]=((26,23.4,105),(26,23.4,3),77.0,10+n)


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
        pending=set(edges)
        while pending:
            seed=pending.pop()
            loop={seed}
            stack=[seed]
            while stack:
                current=stack.pop()
                for vertex in current.verts:
                    for neighbor in vertex.link_edges:
                        if neighbor in pending:
                            pending.remove(neighbor)
                            loop.add(neighbor)
                            stack.append(neighbor)
            if len(loop)<3:
                continue
            result=bmesh.ops.triangle_fill(buf,edges=list(loop),use_beauty=True)
            for face in result["geom"]:
                if isinstance(face,bmesh.types.BMFace):
                    coords=[(v.co.x,v.co.y,floor_z-.011) for v in face.verts]
                    xy=list(range(len(vertices),len(vertices)+len(coords)))
                    vertices.extend(coords)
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
            data.clip_start=position[1]-(9.40 if mode==5 else 43.15)
            for j in model:
                if j.get("role")=="site" and mode==6:
                    j.hide_render=True
        upper_cut=None
        if tag=="roof" or mode>=10:
            camera.rotation_euler.rotate_axis("Z",math.radians(-11.067))
        if mode>=10:
            number=mode-10
            for obj in model:
                floor=obj.get("model_level")
                obj.hide_render=floor not in {"",label(number)} or obj.get("role") in {"roof","roof_detail","roof_equipment","roof_tile","site","site_path","foundation","lighting","sign"}
            upper_cut=LEVELS[number]+1.28
            data.clip_start=position[2]-upper_cut
            cap=wall_cut_caps(model,scene,upper_cut)
            scene.render.resolution_x=1550
            scene.render.resolution_y=1190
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

