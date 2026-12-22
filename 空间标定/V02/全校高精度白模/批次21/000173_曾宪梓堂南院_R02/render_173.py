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
from plan_173 import FLOORS as LEVELS, MAIN as ENTRY, level as label, world

VIEWS={
  "exterior": ((80,91,60),(26,12,22.38),79,0),
  "south": ((27.3,-98,22.73),(27.3,9.0,22.73),72,0),
  "east": ((104,11.37,23.03),(21,11.37,23.03),45,0),
  "north": ((27.17,100,23.96),(27.17,9.0,23.96),73,0),
  "west": ((-92,11.66,23.26),(28,11.66,23.26),45,0),
  "roof": ((27.72,9.47,96),(27.72,9.47,0),68,0),
  "wall_site": ((45.5,30.2,18.64),(38.89,18.42,14.2),31,1),
  "entry": ((25.44,31.12,14.23),(25.44,19.0,15.49),32,1),
  "entry_same_view": ((58.1,47.7,15.9),(26.75,17.39,22.95),36,1),
  "porch_reveal": ((25.36,21.67,15.1),(25.36,14.38,14.62),24,1),
  "east_side_entry": ((66.2,26.5,19.44),(55.53,12.48,15.7),32,1),
  "north_piers_and_wall": ((49.83,24.35,21.25),(44.8,18.51,23.95),28,1),
  "north_pier_head": ((47.4,26.6,27.5),(42.92,18.58,29.35),38,1),
  "east_cornice_return": ((77.9,36,43.28),(44.6,17.21,29.66),44,1),
  "corner_sw": ((-25,-20,32.22),(6.5,5.52,22.57),35,1),
  "interior": ((33.66,12.84,15.13),(35.73,16.71,14.91),24,1),
  "teaching_lab": ((12.22,5.57,18.37),(13.73,1.22,17.79),24,1),
  "upper_office": ((24.87,13.29,31.55),(24.64,15.44,30.87),23,1),
  "stair_close": ((24.79,7.82,18.52),(29.83,5.1,17.09),23,1),
  "section": ((27.33,105,22.75),(27.33,6,22.75),70,5),
  "section_entry": ((-58,14.07,21.3),(23,14.07,21.3),45,8),
}
for n,z in LEVELS.items():
    center=(27.6,9.93) if n!=6 else (27.7,9.29)
    VIEWS["floor_"+label(n)]=((*center,100),(*center,0),67.0 if n!=6 else 27.0,10+n)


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
        scene.display.shading.show_shadows=mode not in (5,6,8) and mode<10
        for obj in model:
            obj.hide_render=False
        if mode in (5,6,8):
            data.clip_start=position[1]-5.8 if mode in (5,6) else 58+25.44
            for j in model:
                if j.get("role")=="site" and mode==6:
                    j.hide_render=True
        upper_cut=None
        if tag=="roof" or mode>=10:
            camera.rotation_euler.rotate_axis("Z",math.radians(-12.5996))
        if mode>=10:
            number=mode-10
            for obj in model:
                floor=obj.get("model_level")
                role=obj.get("role")
                active=floor==label(number)
                if number>1 and role in {"stair","railing"}: active=active or floor==label(number-1)
                obj.hide_render=not active or role in {"roof","roof_detail","roof_equipment","roof_tile","site","site_path","foundation","lighting","sign"}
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

