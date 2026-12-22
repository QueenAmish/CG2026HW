"""Render acceptance views by reopening the saved main file. Cuts are view-only."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry import EAVE_Z, NORTH, SOUTH, U, V, VP, Z, world


def plans():
    views={}
    target=world(20.68,5.26,23.67)
    for name,offset,w in [
        ("south",(0,-102,0),47.5),("north",(0,102,0),47.5),
        ("east",(102,0,0),27),("west",(-102,0,0),27),
    ]:
        views[name]={"eye":tuple(a+b for a,b in zip(target,offset)),"target":target,
                     "width":w,"size":[1536,920],"camera_orientation":"EPSG:32649 cardinal axis"}
    for name,eye,aim,width,size in [
        ("exterior",(43.5,-24.0,35.8),(20.1,4.16,23.15),47.5,[1550,968]),
        ("corner_ne",(48.5,21.0,38.9),(22.9,5.78,23.68),43,[1450,940]),
        ("corner_sw",(-12.2,-13.60,27.5),(14.75,3.9,23.65),46,[1450,940]),
        ("corner_nw",(-10.8,19.2,30.9),(13.9,8.95,23.8),43,[1450,940]),
        ("wall_site",(26.6,-9.65,21.13),(20.27,1.17,18.99),15.6,[1340,890]),
        ("roof",(20.68,5.55,67),(20.68,5.55,23.24),49.1,[1500,760]),
    ]:
        views[name]={"eye":world(*eye),"target":world(*aim),"width":width,"size":size}
        if name=="roof":
            views[name]["overhead_orientation"]=True
    for name,eye,aim,lens,size,ref in [
        ("ref_south_entry",(21.47,-13.0241,17.70),(21.8526,.0946,22.5736),20.1166,[1600,900],"507-S26"),
        ("ref_north_entry",(NORTH+.04,VP+5.34,19.10),(NORTH,VP+.02,21.52),21,[1150,1150],"507-N26"),
        ("ref_north_oblique",(34.991,26.4507,21.5),(29.5277,13.7726,23.8278),16.2835,[1600,900],"507-N26"),
        ("ref_east_1919",(52.8,-37.4,27.0),(21.4,4.40,24.5),36,[1500,980],"507-1919"),
        ("north_grazing",(42.05,14.44,20.35),(28.25,10.32,23.14),26,[1490,960],"507-N26-DETAIL-REVIEW"),
        ("north_pier_foot",(39.18,14.74,18.94),(37.02,10.325,18.39),38,[1310,935],"507-N26-DETAIL-REVIEW"),
        ("north_pier_head",(37.74,14.3,25.96),(36.87,10.354,27.62),35,[1280,970],"507-N26-DETAIL-REVIEW"),
        ("north_arch_window_detail",(NORTH+.18,VP+3.72,21.12),(NORTH,VP-.06,22.41),28,[1210,1260],
                "507-N26-DETAIL-REVIEW"),
        ("arcade_eave",(17.11,-2.31,23.5),(22.19,1.24,28.05),29,[1240,910],"507-S26"),
        ("alcove_north",(21.50,13.62,19.50),(20.57,11.73,21.6),28,[1280,980],"507-N26"),
        ("interior",(25.08,4.35,19.52),(29.55,7.83,19.06),21,[1440,920],"507-105"),
        ("interior_105_reverse",(30.95,9.39,19.56),(27.39,6.5,19.1),22,[1420,900],"507-105"),
        ("interior_L2",(13.03,5.24,22.99),(15.13,8.43,22.7),23,[1370,900],"507-IASH-USE"),
        ("interior_L3",(37.29,4.75,26.4),(38.25,8.72,26.05),24,[1370,900],"507-IASH-USE"),
        ("gallery_L3",(36.5,1.82,26.45),(22.0,1.95,26.12),25,[1440,910],"507-S26"),
        ("central_stair",(22.75,4.75,19.56),(19.81,7.05,20.4),22,[1340,935],"507-HIST-PLAN"),
    ]:
        views[name]={"eye":world(*eye),"target":world(*aim),"lens":lens,"size":size,"source_id":ref}
    for name in ("ref_south_entry","ref_north_oblique"):
        views[name]["source_comparison"]="根据所见墙角、窗列与层带拟合参考机位，模型尺度和机位均为估计"
    views["section"]={"eye":world(34.6,-32.7,31.7),"target":world(20.7,6.9,23.49),
                      "width":44.3,"size":[1510,914],"cuts":[("v",4.13,1)]}
    views["section_stair_cross"]={"eye":world(10.5,3.50,26.0),"target":world(20.01,5.12,23.65),
                      "width":18.7,"size":[1250,1050],"cuts":[("u",18.16,1),("u",22.48,-1)]}
    views["section_north_door"]={"eye":world(NORTH+11.60,VP+4.34,21.38),
                        "target":world(NORTH,VP-.004,20.20),
                        "width":6.55,"size":[1350,1040],
                        "cuts":[("u",NORTH-.41,1),("u",NORTH+.961,-1)],"source_id":"507-N26-DETAIL-REVIEW"}
    views["section_north_bay"]={"eye":world(52.75,12.47,24.73),"target":world(35.13,10.15,22.99),
                        "width":5.82,"size":[1060,1210],
                        "cuts":[("u",34.67,1),("u",36.46,-1)],"source_id":"507-N26-DETAIL-REVIEW"}
    for index,z in enumerate(Z,1):
        views[f"floor_L{index}"]={
            "eye":world(20.65,5.41,z+68),"target":world(20.65,5.41,z),
            "width":44.7,"size":[1640,830],"floor":f"L{index}",
            "cuts":[("z",z+1.57,-1)],"floor_z":z,"overhead_orientation":True,
        }
    return views


def initialize(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.render_aa="8"
    shading=scene.display.shading
    shading.studio_light="paint.sl"
    shading.light="STUDIO"
    shading.color_type="MATERIAL"
    shading.studiolight_rotate_z=.42
    shading.show_cavity=True
    shading.cavity_type="BOTH"
    shading.cavity_ridge_factor=1.24
    shading.cavity_valley_factor=1.16
    shading.curvature_ridge_factor=.81
    shading.curvature_valley_factor=.90
    shading.show_shadows=True
    shading.show_object_outline=False
    shading.show_specular_highlight=True
    shading.background_type="WORLD"
    scene.world.color=(.755,.775,.780)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=36
    scene.render.resolution_percentage=100


def set_camera(camera,view):
    camera.location=view["eye"]
    if view.get("overhead_orientation"):
        camera.rotation_euler=(0.,0.,math.atan2(U.y,U.x))
    else:
        camera.rotation_euler=(Vector(view["target"])-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.clip_start=.034
    if "lens" in view:
        camera.data.type="PERSP"
        camera.data.lens=view["lens"]
    else:
        camera.data.type="ORTHO"
        camera.data.ortho_scale=view["width"]


def clipping(radius):
    axis,coordinate,direction=radius
    if axis=="z":
        return Vector((0,0,1))*direction,Vector((0,0,coordinate))
    if axis=="u":
        return U*direction,Vector(world(coordinate,0,0))
    return V*direction,Vector(world(0,coordinate,0))


def bisect(obj,normal,point,material):
    old=obj.data
    clip=old.copy()
    mesh=bmesh.new()
    mesh.from_mesh(clip)
    result=bmesh.ops.bisect_plane(mesh,geom=[*mesh.verts,*mesh.edges,*mesh.faces],dist=.00006,
                       plane_co=obj.matrix_world.inverted() @ point,
                       plane_no=obj.matrix_world.to_3x3().transposed() @ normal,clear_inner=True,clear_outer=False)
    edges=[x for x in result["geom_cut"] if isinstance(x,bmesh.types.BMEdge) and x.is_valid and x.is_boundary]
    if len(edges)>=3:
        clip.materials.append(material)
        for face in bmesh.ops.holes_fill(mesh,edges=edges,sides=0).get("faces",[]):
            face.material_index=len(clip.materials)-1
    mesh.to_mesh(clip)
    mesh.free()
    if not clip.polygons:
        bpy.data.meshes.remove(clip)
        return None
    return clip


def clip_view(objects,view):
    if not view.get("cuts"):
        return []
    cut_mat=bpy.data.materials.get("cut") or bpy.data.materials.new("cut")
    cut_mat.diffuse_color=(.846,.807,.735,1.)
    clips=[clipping(rule) for rule in view["cuts"]]
    changes=[]
    for obj in objects:
        if view.get("floor") and (obj.get("role") in {"site","site_fixture","site_path","foundation"}
                                 or (obj.get("level") is not None and obj.get("level")!=view["floor"]
                                     and view["floor"] not in obj.get("spans_levels","").split(","))):
            obj.hide_render=True
            changes.append((obj,None,[]))
            continue
        original=obj.data
        copies=[]
        for norm,co in clips:
            distances=[norm.dot(obj.matrix_world @ Vector(point)-co) for point in obj.bound_box]
            if max(distances)<-.00005:
                obj.hide_render=True
                break
            if min(distances)>=.00005:
                continue
            clipped=bisect(obj,norm,co,cut_mat)
            if clipped is None:
                obj.hide_render=True
                break
            obj.data=clipped
            copies.append(clipped)
        if copies or obj.hide_render:
            changes.append((obj,original,copies))
    return changes


def reset(changes):
    for obj,original,copies in changes:
        if original is not None:
            obj.data=original
        obj.hide_render=False
        for copy in copies:
            bpy.data.meshes.remove(copy)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("views",nargs="*",help="Names of views to render, or omit for all")
    options=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    model=ROOT/"model.blend"
    digest=hashlib.sha256(model.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False)
    scene=bpy.context.scene
    initialize(scene)
    cameras=plans()
    names=options.views or list(cameras)
    out=ROOT/"visual"
    out.mkdir(exist_ok=True)
    index_file=ROOT/"visual_index.json"
    index={"model_sha256":digest,"generated_from_saved_model":True,"views":{}}
    if index_file.exists():
        old=json.loads(index_file.read_text(encoding="utf-8"))
        if old.get("model_sha256")==digest:
            index=old
    objects=[obj for obj in bpy.data.collections["Campus_Model"].all_objects if obj.type=="MESH"]
    for name in names:
        view=cameras[name]
        set_camera(scene.camera,view)
        changes=clip_view(objects,view)
        scene.render.resolution_x,scene.render.resolution_y=view["size"]
        img=out/f"{name}.png"
        scene.render.filepath=str(img)
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        reset(changes)
        index["views"][name]={**view,"relative_file":f"visual/{name}.png",
                              "sha256":hashlib.sha256(img.read_bytes()).hexdigest()}
        index_file.write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("Saved view",name,flush=True)


if __name__=="__main__":
    main()
