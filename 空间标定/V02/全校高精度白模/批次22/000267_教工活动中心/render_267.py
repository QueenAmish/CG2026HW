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
from plan_267 import FLOORS as LEVELS, U, V, label, world

VIEWS={
 "exterior":((54,-32,35),(11,13,18.9),51,0),
 "south":((11-80*U[1],16-80*V[1],19.4),(11,16,19.4),53,0),
 "east":((11+80*U[0],16+80*V[0],19.4),(11,16,19.4),52,0),
 "north":((11+80*U[1],16+80*V[1],19.4),(11,16,19.4),53,0),
 "west":((11-80*U[0],16-80*V[0],19.4),(11,16,19.4),51,0),
 "roof":((11.4,17.7,95),(11.4,17.7,0),68,0),
 "east_entry":((38.2,5.9,15.54),(28.95,9.55,15.22),27,1),
 "corner_se":((41,-4,25),(21.0,5.0,18.0),40,1),
 "corner_nw":((-21,43,25),(-.31,28,17.81),39,1),
 "wall_site":((-13.1,-5.2,15.61),(.18,5.8,15.31),32,1),
 "lake_octagon":((-24,4.15,24.52),(4,10.1,20.0),42,1),
 "interior":((7.85,15.84,22.58),(1.02,10.72,21.86),22,1),
 "keyboard":((21.66,12.9,22.63),(26.15,7.55,21.65),22,1),
 "salon":((6.05,14.0,15.43),(2.50,16.17,14.73),28,1),
 "salon_wash":((3.75,9.55,15.53),(.80,7.42,14.60),35,1),
 "calligraphy_detail":((6.65,13.14,22.52),(3.98,14.0,21.75),32,1),
 "training":((7.85,15.84,19.05),(1.2,9.87,18.18),24,1),
 "reception":((24.6,11.45,15.48),(24.1,14.03,14.66),22,1),
 "stair_close":((.42,28.30,19.34),(4.49,27.52,17.89),25,1),
 "section":((12,92,19.55),(12,10,19.55),49,5),
}
for n,z in LEVELS.items():
    VIEWS["floor_"+label(n)]=((11,17.56,100),(11,17.56,0),49,10+n)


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
            data.clip_start=position[1]-26.1
            for j in model:
                if j.get("role")=="site" and mode==6:
                    j.hide_render=True
        upper_cut=None
        if tag=="roof" or mode>=10:
            camera.rotation_euler.rotate_axis("Z",math.atan2(U[1], U[0]))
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

