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
from plan_550 import FLOORS as LEVELS, U, V, label, world

VIEWS={
 "exterior":((80,-31,44),(28.5,6.92,25.9),74,0),
 "south":((29-U[1]*80,7.45-V[1]*80,25.1),(29,7.45,25.1),69,0),
 "east":((29+U[0]*106,7.45+V[0]*106,25.1),(29,7.45,25.1),41,0),
 "north":((29+U[1]*86,7.45+V[1]*86,25.1),(29,7.45,25.1),69,0),
 "west":((29-U[0]*107,7.45-V[0]*107,25.1),(29,7.45,25.1),41,0),
 "roof":((29.45,7.40,105),(29.45,7.40,0),69,0),
 "wall_site":((42,-11,19.7),(34,-.73,18.9),32,1),
 "south_entry":((31.1,-8.21,19.72),(29.2,.75,19.67),29,1),
 "west_door":((-5.82,3.64,19.55),(.20,7.17,19.2),31,1),
 "south_roof_eave":((25,-12.5,29.6),(31,0,31.6),40,1),
 "south_ceramic_inset":((38.91,-4.09,24.6),(40.55,.10,25.2),42,1),
 "corner_se":((76,-15,29.3),(52.8,3.27,24.5),36,1),
 "corner_nw":((-17,29,34),(7,10.38,26.58),34,1),
 "interior":((43.43,7.86,23.67),(27.67,4.03,23.00),27,1),
 "lecture_close":((32.91,2.13,23.45),(26.29,4.33,23.47),28,1),
 "public_lab":((38.23,5.16,19.68),(40.52,1.66,19.47),24,1),
 "lab_assembly":((43.82,3.78,19.93),(40.44,1.69,19.71),27,1),
 "posters":((18.44,13.46,23.54),(22.36,12.04,23.27),22,1),
 "stair_close":((48.05,11.59,26.83),(50.95,10.61,25.99),22,1),
 "section":((31,99,25.7),(31,6.7,25.7),69,5),
}
for n,z in LEVELS.items():
    VIEWS["floor_"+label(n)]=((29.61,7.42,100),(29.61,7.42,0),69,10+n)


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
            data.clip_start=position[1]-7.54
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
    render(cli.building.resolve(),cli.out.resolve(),cli.views)

