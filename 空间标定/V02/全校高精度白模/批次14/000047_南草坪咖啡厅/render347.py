"""Render the submitted white-model views from an independently reopened Blender file."""

import argparse
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix,Vector


def visible(obj,level,mode):
    group=obj.get("view_layer_group","")
    datum=obj.get("level","")
    if mode in {"roof","exterior"}:
        return mode=="exterior" or group!="site"
    if mode=="section":
        return group!="site"
    if mode=="section_site":
        return True
    if group in {"site","roof","foundation","facade_detail"}:
        return False
    if group in ("stair_L1_L2","stair_L2_L3"):
        return group.endswith(level) or (mode!="interior" and group.startswith("stair_"+level))
    return not datum or datum==level


def slice_objects(objects,matrix,anchor,direction,crop):
    normal=matrix.to_3x3()@Vector(direction)
    plane=matrix@Vector(anchor)
    for obj in objects:
        if obj.hide_render or obj.type!="MESH":
            continue
        inverse=obj.matrix_world.inverted()
        position=inverse@plane
        local_normal=obj.matrix_world.to_3x3().transposed()@normal
        projections=[(vertex.co-position).dot(local_normal) for vertex in obj.data.vertices]
        if (
            (crop=="positive" and max(projections)<=.0001) or
            (crop=="negative" and min(projections)>=-.0001)
        ):
            continue
        if (
            (crop=="positive" and min(projections)>=-.0001) or
            (crop=="negative" and max(projections)<=.0001)
        ):
            obj.hide_render=True
            continue
        mesh=obj.data.copy()
        obj.data=mesh
        obj.modifiers.clear()
        bm=bmesh.new()
        bm.from_mesh(mesh)
        result=bmesh.ops.bisect_plane(
            bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.0001,
            plane_co=position,plane_no=local_normal,
            clear_outer=crop=="positive",clear_inner=crop=="negative")
        bounds=[edge for edge in result["geom_cut"] if isinstance(edge,bmesh.types.BMEdge)
                and edge.is_valid and edge.is_boundary]
        cap=bpy.data.materials.get("frame")
        if cap and cap.name not in mesh.materials:
            mesh.materials.append(cap)
        if bounds and cap:
            filled=bmesh.ops.holes_fill(bm,edges=bounds,sides=0)
            for face in filled["faces"]:
                face.material_index=mesh.materials.find(cap.name)
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()


def camera_for(scene,matrix,key,point,target,zoom,perspective=False,absolute=False):
    cam=bpy.data.cameras.new(key)
    camera=bpy.data.objects.new(key,cam)
    scene.collection.objects.link(camera)
    place=Vector(point) if absolute else matrix@Vector(point)
    center=Vector(target) if absolute else matrix@Vector(target)
    camera.location=place
    if key=="roof" or key.startswith("floor_"):
        camera.rotation_euler=matrix.to_quaternion().to_euler()
    else:
        camera.rotation_euler=(center-place).to_track_quat("-Z","Y").to_euler()
    scene.camera=camera
    cam.type="PERSP" if perspective else "ORTHO"
    cam.clip_start=.045
    cam.clip_end=3000
    if perspective:
        cam.lens=zoom
    else:
        cam.ortho_scale=zoom


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--only",nargs="*")
    parser.add_argument("--preview",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    root=args.folder.resolve()
    manifest=json.loads((root/"model.json").read_text(encoding="utf-8"))
    matrix=Matrix(manifest["building_local_frame"])
    out=root/"visual"
    out.mkdir(exist_ok=True)
    shots={
        "south":((-4.2,9.,22.7),(0,-1,0),41.,False,"exterior",""),
        "east":((-4.2,9.9,22.7),(1,0,0),42.,False,"exterior",""),
        "north":((-4.2,10.3,22.7),(0,1,0),41.,False,"exterior",""),
        "west":((-4.2,9.9,22.7),(-1,0,0),42.,False,"exterior",""),
        "exterior":((-44,-34,39.5),(-4.8,10.6,22.2),42.,True,"exterior",""),
        "photo_2019_match":((-21.3,-7.10,19.32),(-4.8,9.22,22.08),30.,True,"exterior",""),
        "aerial_2021_match":((-36,3.3,46.2),(-5.4,13.7,23.8),35.0,False,"exterior",""),
        "roof":((-4.15,12.0,71),(-4.15,12.,23),39.,False,"roof",""),
        "southwest_corner":((-30,-15.5,25.2),(-9.0,9.8,23.1),36.,True,"exterior",""),
        "northeast_corner":((27,36,36.3),(6.8,21.,23.4),26.,True,"exterior",""),
        "north_seam":((-10.7,35.9,25.2),(-13.8,21.8,22.5),24.,True,"exterior",""),
        "entrance":((-9.4,1.28,20.05),(-3.67,8.05,20.35),29.,True,"exterior",""),
        "terrace":((-24,-2.6,24.9),(-8.5,4.9,18.75),28.5,True,"exterior",""),
        "interior":((-17.3,11.72,19.71),(-9.8,12.3,19.37),24.,True,"interior","L1"),
        "cafe_photo_match":((-20.0,10.76,19.70),(-14.4,10.88,19.69),24.5,True,"interior","L1"),
        "kitchen":((2.65,16.26,23.06),(4.65,22.45,22.28),29.3,True,"interior","L2"),
        "self_service":((2.22,9.18,22.84),(7.72,10.96,22.36),25.,True,"interior","L2"),
        "l2_dining":((-7.70,12.09,22.96),(-17.5,15.89,22.46),28.,True,"interior","L2"),
        "upper_dining":((2.57,10.20,25.95),(7.85,3.83,25.18),24.6,True,"interior","L3"),
        "stair":((-5.15,11.70,19.75),(-2.1,17.6,20.17),29.,True,"stair","L1"),
        "floor_L1":((-4.9,12.1,57.0),(-4.9,12.099,18.0),38.,False,"floor","L1"),
        "floor_L2":((-4.9,12.1,57.0),(-4.9,12.099,21.2),38.,False,"floor","L2"),
        "floor_L3":((-4.9,12.1,57.0),(-4.9,12.099,24.3),38.,False,"floor","L3"),
        "section":((-44.,8.9,26.3),(-2.865,12.37,22.6),35.,False,"section",""),
        "wall_site":((-22.4,-4.9,24.45),(-4.6,12.,19.7),26.,False,"section_site",""),
    }
    if args.only:
        shots={name:shots[name] for name in args.only}
    for key,(point,target,zoom,perspective,mode,level) in shots.items():
        bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
        scene=bpy.context.scene
        model=bpy.data.collections[manifest["collection"]]
        objects=list(model.all_objects)
        for obj in objects:
            obj.hide_render=not visible(obj,level,mode)
            if mode=="floor" and obj.get("role") in {"lighting","glazing"}:
                obj.hide_render=True
            if mode=="interior" and obj.get("role")=="lighting":
                obj.hide_render=obj.get("level")!=level
            if mode=="interior":
                ceiling={"L1":"347-SLAB-L2","L2":"347-SLAB-L3","L3":"347-ATTIC-DECK"}
                if obj.get("component_id")==ceiling[level]:
                    obj.hide_render=False
        if mode=="section":
            slice_objects(objects,matrix,(-2.865,0.,0.),(1,0,0),"negative")
        if mode=="section_site":
            slice_objects(objects,matrix,(0,10.6,0),(0,1,0),"negative")
        if key in ("south","north","east","west"):
            center=matrix@Vector(point)
            eye=tuple(center+74*Vector(target))
            camera_for(scene,matrix,key,eye,tuple(center),zoom,absolute=True)
        else:
            camera_for(scene,matrix,key,point,target,zoom,perspective)
        scene.render.engine="BLENDER_WORKBENCH"
        shade=scene.display.shading
        shade.light="STUDIO"
        shade.studiolight_rotate_z=.321
        shade.studio_light="paint.sl"
        shade.color_type="MATERIAL"
        shade.show_shadows=True
        shade.show_cavity=True
        shade.cavity_type="BOTH"
        shade.cavity_ridge_factor=.54
        shade.cavity_valley_factor=1.18
        shade.curvature_ridge_factor=1.15
        shade.curvature_valley_factor=.93
        shade.show_object_outline=False
        shade.show_xray=False
        shade.background_type="WORLD"
        if scene.world is None:
            scene.world=bpy.data.worlds.new("347 Studio")
        scene.world.color=(.077,.080,.080)
        scene.view_settings.view_transform="Standard"
        scene.render.resolution_x=1280
        scene.render.resolution_y=1024 if mode in ("floor","roof") else 832
        scene.render.resolution_percentage=55 if args.preview else 100
        scene.render.image_settings.file_format="PNG"
        scene.render.image_settings.color_mode="RGB"
        scene.render.film_transparent=False
        scene.render.filepath=str(out/f"{key}.png")
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {key}",flush=True)


if __name__=="__main__":
    main()
