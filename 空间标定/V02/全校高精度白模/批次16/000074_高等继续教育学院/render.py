"""Open model.blend from disk and produce the acceptance views."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from exterior import PORTAL_Y
from geometry import ANGLE, DISPLAY_Z_OFFSET, EAST, NORTH, Z, world


def camera_views():
    views={}
    midpoint=world(15.0,17.5,27.3)
    for name,dx,dy,width in (("south",0,-112,48),("east",104,0,68),
                             ("north",0,112,48),("west",-105,0,68)):
        views[name]={"eye":(midpoint[0]+dx,midpoint[1]+dy,midpoint[2]),
                     "target":midpoint,"width":width,"size":(1260,780)}
    for key,eye,target,width,aspect in (
        ("exterior",(-60,-34,53),(11,17.5,27.5),69,(1380,1020)),
        ("corner_ne",(62,64,44),(20,35,28),46,(1240,900)),
        ("corner_se",(56,-34,43),(15,8,27),54,(1260,950)),
        ("wall_site",(25,-31.0,21.5),(11.2,-4.2,18.8),28,(1240,850)),
        ("court_overview",(71,22.6,49),(13,23,27.4),62,(1370,980)),
        ("roof",(15,18,122),(15,18,24),61,(1170,1210)),
        ("roof_oblique",(-29,-16,76),(12,20,37),56,(1340,960)),
        ("west_full",(-82,PORTAL_Y,32),(0,PORTAL_Y,28),51,(1340,1100)),
    ):
        views[key]={"eye":world(*eye),"target":world(*target),"width":width,"size":aspect}
    for key,eye,target,lens,source in (
        ("reference_686",(-48.3,PORTAL_Y-.42,30.42),(-.43,PORTAL_Y-.42,30.25),55,"FRONT104"),
        ("reference_839",(-8.66,PORTAL_Y,21.16),(-.93,PORTAL_Y,24.03),23,"ENTRY104"),
        ("arcade_arch_detail",(-5.32,27.64,22.86),(.75,29.65,22.93),28,"ENTRY104"),
        ("canopy_detail",(-5.92,20.58,24.26),(-.58,22.54,24.35),31,"ENTRY104"),
        ("west_grazing_from_south",(-5.70,13.10,27.66),(-.35,25.50,29.24),24,"FRONT104"),
        ("west_grazing_from_north",(-5.70,33.07,27.66),(-.35,20.61,29.24),24,"FRONT104"),
        ("west_ribbon_soffit",(-8.92,29.12,22.92),(-.54,27.08,30.64),23,"FRONT104"),
        ("court_seal",(-15.27,19.74,22.0),(-9.33,PORTAL_Y,20.58),27,"COURT104"),
        ("north_court_air21_match",(-8.75,-40.0,65.2),(13.8,36.50,33.55),54,"AIR104-21"),
        ("east_court_ground",(34.1,23.35,17.62),(8.1,23.35,24.65),21,"AIR104-24"),
        ("east_court_from_north_gallery",(24.7,35.25,31.44),(20.25,11.55,27.82),23,"AIR104-21"),
        ("east_court_from_south_gallery",(22.6,10.91,28.0),(18.2,34.7,28.82),24,"AIR104-24"),
        ("interior",(12.00,7.82,21.40),(32.62,7.62,21.18),27,"AUD206"),
        ("reference_206_2022",(17.95,7.83,21.62),(32.6,7.61,21.42),30,"AUD206"),
        ("stage_detail",(26.27,7.51,21.50),(32.3,7.53,21.63),23,"AUD206-24"),
        ("electric_301",(9.51,40.96,24.82),(22.15,39.96,24.25),22,"ROOMS104"),
        ("rehearsal_303",(10.20,6.98,24.75),(20.22,6.95,24.68),20,"REH303"),
        ("rehearsal_303_from_door",(11.18,9.44,24.68),(18.46,6.89,24.67),19,"REH303"),
        ("east_north_threshold",(23.55,29.7,17.76),(24.16,35.46,17.40),24,"AIR104-21"),
        ("east_south_threshold",(25.03,16.15,17.79),(25.52,10.58,17.39),24,"AIR104-24"),
        ("recording_701",(21.64,38.12,38.03),(16.54,40.0,37.55),19,"ROOMS104"),
        ("control_702",(28.85,38.24,38.08),(25.24,40.03,37.44),20,"ROOMS104"),
        ("stair_south",(7.72,9.87,21.24),(7.03,6.49,20.92),17,"EXAM104"),
        ("stair_north",(4.27,35.39,21.29),(4.95,38.87,20.82),18,"EXAM104"),
    ):
        views[key]={"eye":world(*eye),"target":world(*target),"lens":lens,"source":source,"size":(1340,900)}
    views["reference_686"]["size"]=(1340,1005)
    views["reference_686_wide"]={**views["reference_686"],"lens":33,"size":(1340,1005)}
    views["north_court_elevation"]={"eye":world(20.65,-85,28.25),
                                    "target":world(20.65,34.63,28.25),"width":38,
                                    "cut":("y",33.92),"size":(1420,1050),"source":"AIR104-21"}
    views["section"]={"eye":world(15,-116,34),"target":world(15,7.43,27.9),
                       "width":53,"cut":("y",7.43),"size":(1380,850)}
    views["section_cores"]={"eye":world(100,18,33.2),"target":world(7.85,18,27.5),
                             "width":63,"cut":("x",7.85),"size":(1440,860)}
    views["section_entry"]={"eye":world(2,-62,24.4),"target":world(2,23.05,23.5),
                             "width":28,"cut":("y",23.05),"size":(1280,840)}
    views["section_court_gallery"]={"eye":world(110,22.5,30.0),"target":world(21.02,22.5,26.0),
                                     "width":61,"cut":("x",21.02),"size":(1380,900),"source":"AIR104-24"}
    views["west_depth_section"]={"eye":world(-.05,-65,25.18),
                                  "target":world(-.05,17.12,25.18),"width":17,
                                  "cut":("y",17.12),"slice_back":17.29,
                                  "size":(1370,1060),"source":"FRONT104"}
    views["west_eave_section"]={"eye":world(-2.73,-50.0,37.58),"target":world(-.43,21.3,36.77),
                                "width":6.7,"cut":("y",21.3),
                                "size":(1250,920),"source":"FILM104-22"}
    views["west_site_section"]={"eye":world(-13.10,-84,21.6),"target":world(-13.10,23.0,20.4),
                                "width":49,"cut":("y",23.0),"size":(1370,875)}
    views["east_site_section"]={"eye":world(20,-77,20.0),"target":world(20,23.0,18.7),
                                "width":44,"cut":("y",23.0),"size":(1370,875)}
    for i,z in enumerate(Z,1):
        views[f"floor_L{i}"]={"eye":world(16.3,17.4,z+99),"target":world(16.3,17.4,z),
                              "width":65,"floor":f"L{i}","elevation":z+DISPLAY_Z_OFFSET,"size":(980,1250)}
    views["plan_overlay"]={"eye":world(16.1,17.5,108),"target":world(16.1,17.5,16.4),
                           "width":65,"overlay":True,"floor":"L1","elevation":Z[0]+DISPLAY_Z_OFFSET,"size":(1050,1250)}
    return views


def install_camera(scene):
    camera=scene.camera
    cut = bpy.data.materials.get("cut") or bpy.data.materials.new("cut")
    cut.diffuse_color=(.40,.40,.375,1)
    scene.render.engine="BLENDER_WORKBENCH"
    shading=scene.display.shading
    shading.light="STUDIO"
    shading.studiolight_rotate_z=.50
    shading.studio_light="paint.sl"
    shading.color_type="MATERIAL"
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.cavity_ridge_factor=1.04
    shading.cavity_valley_factor=.85
    shading.curvature_ridge_factor=.48
    shading.curvature_valley_factor=.68
    shading.show_shadows=True
    shading.show_object_outline=False
    shading.show_specular_highlight=True
    shading.background_type="WORLD"
    scene.world.color=(.79,.81,.81)
    scene.display.render_aa="16"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=40
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    camera.data.clip_start=.036
    camera.data.clip_end=440
    return camera


def bounds(obj,normal,point):
    distances=[normal.dot((obj.matrix_world @ Vector(v))-point) for v in obj.bound_box]
    return min(distances),max(distances)


def cut_object(obj,normal,plane,cut_material):
    lower,upper=bounds(obj,normal,plane)
    if upper<-.0001:
        obj.hide_render=True
        return None
    if lower>.0001:
        return None
    old=obj.data
    mesh=old.copy()
    obj.data=mesh
    edit=bmesh.new()
    edit.from_mesh(mesh)
    result=bmesh.ops.bisect_plane(edit,geom=[*edit.verts,*edit.edges,*edit.faces],
                                   dist=.00006,
                                   plane_co=obj.matrix_world.inverted() @ plane,
                                   plane_no=obj.matrix_world.to_3x3().transposed() @ normal,
                                   clear_inner=True,clear_outer=False)
    if cut_material and len(edit.faces):
        mesh.materials.append(cut_material)
        edges=[e for e in result["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if len(edges)>2:
            for face in bmesh.ops.holes_fill(edit,edges=edges,sides=0).get("faces",()):
                face.material_index=len(mesh.materials)-1
    edit.to_mesh(mesh)
    edit.free()
    if not mesh.polygons:
        obj.hide_render=True
    return old


def set_visibility(objects,view):
    originals={}
    floor=view.get("floor")
    if floor:
        z=view["elevation"]
        normal,point=Vector((0,0,-1)),Vector((0,0,z+1.62))
        cut_roles={"wall","foundation","window","window_frame","window_reveal","stringcourse",
                   "pilaster","guardrail","stair","handrail","door_frame","door"}
        cut_material=bpy.data.materials.get("cut")
        for obj in objects:
            level=obj.get("level")
            role=obj.get("role")
            if level!=floor and floor not in obj.get("spans_levels","").split(","):
                obj.hide_render=True
                continue
            if role in cut_roles:
                old=cut_object(obj,normal,point,cut_material)
                if old: originals[obj]=old
            elif role=="equipment" and min((obj.matrix_world @ Vector(v)).z for v in obj.bound_box)>z+2.73:
                obj.hide_render=True
            if view.get("overlay") and role in {"equipment","furniture","door","window_frame"}:
                obj.hide_render=True
    if "cut" in view:
        axis,value=view["cut"]
        # Keep the side away from the camera after cutting in the local building axes.
        if axis=="y":
            normal,plane=NORTH,Vector(world(0,value,0))
        else:
            normal,plane=-EAST,Vector(world(value,0,0))
        planes = [(normal,plane)]
        if "slice_back" in view:
            planes.append((-normal,Vector(world(0,view["slice_back"],0))))
        for obj in objects:
            for half, boundary in planes:
                if obj.hide_render:
                    break
                old=cut_object(obj,half,boundary,bpy.data.materials.get("cut"))
                if old:
                    if obj in originals:
                        bpy.data.meshes.remove(old)
                    else:
                        originals[obj]=old
    return originals


def render(scene,camera,view,name):
    camera.location=view["eye"]
    if view.get("floor"):
        camera.rotation_euler=(0,0,ANGLE)
    else:
        camera.rotation_euler=(Vector(view["target"])-camera.location).to_track_quat("-Z","Y").to_euler()
    if "width" in view:
        camera.data.type="ORTHO"
        camera.data.ortho_scale=view["width"]
    else:
        camera.data.type="PERSP"
        camera.data.lens=view["lens"]
    scene.display.shading.show_shadows = not (view.get("floor") or name in ("roof",
        "interior","reference_206_2022","stage_detail","electric_301","rehearsal_303","rehearsal_303_from_door",
        "recording_701","control_702","stair_south","stair_north","reference_686"))
    scene.render.resolution_x,scene.render.resolution_y=view["size"]
    scene.render.filepath=str(ROOT/"visual"/(name+".png"))
    bpy.ops.render.render(write_still=True)


def main(args):
    blend=ROOT/"model.blend"
    source=hashlib.sha256(blend.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    scene=bpy.context.scene
    camera=install_camera(scene)
    objects=list(bpy.data.collections["Campus_Model"].all_objects)
    outline=bpy.data.objects["V01-FROZEN-FOOTPRINT-TRACE"]
    views=camera_views()
    for name in args.views or list(views):
        view=views[name]
        for obj in objects:
            obj.hide_render=False
        outline.hide_render=not view.get("overlay")
        originals=set_visibility(objects,view)
        try:
            render(scene,camera,view,name)
        finally:
            for obj,old in originals.items():
                current=obj.data
                obj.data=old
                bpy.data.meshes.remove(current)
        print(f"{name}  {source}",flush=True)
    index_path=ROOT/"visual_index.json"
    if not args.views:
        record={"saved_blend_sha256":source,"views":views}
    elif index_path.is_file():
        record=json.loads(index_path.read_text(encoding="utf8"))
        if record["saved_blend_sha256"]!=source:
            return
        record["views"].update({name:views[name] for name in args.views})
    else:
        return
    index_path.write_text(json.dumps(record,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("views",nargs="*")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    main(args)
