"""Render inspection views from a fresh reopen of the saved 371 white model."""
from math import cos, radians, sin
from pathlib import Path
import argparse
import json
import sys
import bpy
import bmesh
from mathutils import Quaternion, Vector

ROOT=Path(__file__).resolve().parent
spec=json.loads((ROOT/"腔体与通行草图.json").read_text(encoding="utf-8-sig"))
manifest=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
W=spec["wall_length_east_m"];D=spec["wall_width_north_m"];F=spec["elevations_z_m"]["floor"]
theta=radians(spec["grid_azimuth_east_ccw_deg"])
c=cos(theta);s=sin(theta)
center=spec["centroid_v01_xy"]
origin=(center[0]-c*W/2+s*D/2,center[1]-s*W/2-c*D/2)

def world(uvz):
    u,v,z=uvz
    return Vector((origin[0]+c*u-s*v,origin[1]+s*u+c*v,z))

VIEWS={
    "south":((W/2,-31,14.03),(W/2,D/2,12.36),23.3,"ortho"),
    "east":((W+32,D/2,13.02),(W/2,D/2,12.5),20.5,"ortho"),
    "north":((W/2,D+33,13.0),(W/2,D/2,12.48),22.9,"ortho"),
    "west":((-31,D/2,12.92),(W/2,D/2,12.47),20.6,"ortho"),
    "exterior":((-24,-19,24.2),(W*.46,D*.49,11.6),27.8,"ortho"),
    "wall_site":((23.8,3.2,11.15),(16.21,6.21,10.38),43,"perspective"),
    "west_photo":((-16.5,6.86,11.29),(.14,6.44,12.31),38,"perspective"),
    "south_photo":((7.4,-19.55,11.98),(8.28,.08,11.98),31,"perspective"),
    "east_photo":((33.6,5.1,11.25),(16.35,6.26,12.36),39,"perspective"),
    "north_photo":((11.2,34.0,11.22),(8.22,12.0,12.35),39,"perspective"),
    "west_entry":((-4.65,9.62,11.34),(.0,8.29,10.89),28,"perspective"),
    "corner_se":((21.96,-4.67,13.04),(13.36,2.65,11.81),30,"perspective"),
    "corner_ne":((24.55,19.24,15.10),(13.42,8.55,11.72),31,"perspective"),
    "porch_pier":((19.11,-2.46,11.84),(14.7,.33,11.03),28,"perspective"),
    "roof":((11.12,-8.8,26.7),(8.1,5.46,13.58),22.7,"ortho"),
    "roof_nodes":((13.5,-4.38,20.6),(8.3,5.6,14.82),63,"perspective"),
    "floor_L1":((W*.395,D*.50,39),(W*.395,D*.50,10),23.0,"plan"),
    "section":((5.60,-26,18.13),(8.00,6.43,11.86),22.7,"section"),
    "interior":((6.53,8.25,11.35),(11.39,5.60,10.93),22,"perspective"),
    "gallery":((.85,5.34,11.35),(4.56,1.97,10.63),23,"perspective"),
    "reception":((4.94,9.20,11.32),(1.32,7.41,10.94),24,"perspective"),
    "lounge_and_pantry":((6.79,8.87,14.0),(3.6,10.69,10.14),9.3,"lounge"),
    "porch_interior":((15.95,1.75,11.32),(7.64,1.11,10.81),23,"perspective"),
}

def setup(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.view_settings.exposure=.64
    settings=scene.display.shading
    settings.light="STUDIO"
    settings.studiolight_rotate_z=.49
    settings.color_type="MATERIAL"
    settings.show_shadows=True
    settings.show_specular_highlight=False
    settings.show_cavity=True
    settings.cavity_type="BOTH"
    settings.cavity_ridge_factor=1.25
    settings.cavity_valley_factor=1.06
    settings.curvature_ridge_factor=1.01
    settings.curvature_valley_factor=.94
    settings.show_object_outline=False
    settings.background_type="WORLD"
    scene.world.color=(.72,.74,.758)
    scene.display.matcap_ssao_distance=.42
    scene.display.matcap_ssao_attenuation=1.05
    scene.display.matcap_ssao_samples=16
    scene.render.resolution_x=1500
    scene.render.resolution_y=1020
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False

def bisect_mesh(obj,point,normal,side):
    testing=[normal.dot(v.co-point) for v in obj.data.vertices]
    if not testing:
        return None
    if side=="upper":
        if min(testing)>=-.0001:
            return None
        if max(testing)<=.0001:
            return obj.data
    else:
        if max(testing)<=.0001:
            return None
        if min(testing)>=-.0001:
            return obj.data
    result=obj.data.copy()
    edit=bmesh.new();edit.from_mesh(result)
    geometry=list(edit.verts)+list(edit.edges)+list(edit.faces)
    section=bmesh.ops.bisect_plane(edit,geom=geometry,dist=.0006,plane_co=point,plane_no=normal,
                                   clear_outer=side=="upper",clear_inner=side=="lower")
    if obj.get("role") in {"wall","floor","ceiling","roof","eave","foundation","column","stair","door","platform"}:
        edges=[edge for edge in section["geom_cut"] if isinstance(edge,bmesh.types.BMEdge) and edge.is_valid and edge.is_boundary]
        if edges:
            created=bmesh.ops.holes_fill(edit,edges=edges,sides=0)["faces"]
            if created:
                mat=bpy.data.materials.get("Cut tissue") or bpy.data.materials.new("Cut tissue")
                mat.diffuse_color=(.33,.35,.35,1.)
                result.materials.append(mat)
                for face in created:
                    face.material_index=len(result.materials)-1
    edit.normal_update()
    edit.to_mesh(result);edit.free()
    return result if result.polygons else None

def section_prepare(collection,mode):
    originals=[]
    models=list(collection.all_objects)
    for obj in models:
        if obj.type!="MESH":
            continue
        role=obj.get("role")
        group=obj.get("display_group")
        if mode not in ("section","plan","lounge"):
            continue
        if mode in ("plan","lounge") and group=="Roof":
            originals.append((obj,None));obj.hide_render=True
            continue
        if mode=="section":
            coordinates=Vector((0,4.55,0));normal=Vector((0,1,0));clear="lower"
        elif mode=="lounge":
            coordinates=Vector((0,9.38,0));normal=Vector((0,1,0));clear="lower"
        else:
            coordinates=Vector((0,0,F+1.09));normal=Vector((0,0,1));clear="upper"
            if group in ("Furnishings","Site"):
                continue
        previous=obj.data
        new=bisect_mesh(obj,coordinates,normal,clear)
        if new==previous:
            continue
        originals.append((obj,previous if new else None))
        if new:
            obj.data=new
        else:
            obj.hide_render=True
    return originals

def render(path):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    setup(scene)
    asset=bpy.data.collections[manifest["collection"]]
    diag=bpy.data.collections.get("371 Views and Reference")
    cam_data=bpy.data.cameras.new("Render inspector")
    camera=bpy.data.objects.new("Render inspector",cam_data)
    diag.objects.link(camera);scene.camera=camera
    directory=ROOT/"visual"
    directory.mkdir(exist_ok=True)
    for name in path:
        loc,target,scale,mode=VIEWS[name]
        camera.location=world(loc)
        if mode=="plan":
            camera.rotation_euler=Quaternion((0,0,1),theta).to_euler()
        else:
            camera.rotation_euler=(world(target)-camera.location).to_track_quat("-Z","Y").to_euler()
        if mode=="perspective":
            cam_data.type="PERSP";cam_data.lens=scale
        else:
            cam_data.type="ORTHO";cam_data.ortho_scale=scale
        cam_data.clip_start=.026
        cam_data.clip_end=160
        records=section_prepare(asset,mode)
        if name in ("south","south_photo"):
            patch=next(o for o in asset.all_objects if o.get("component_id")=="site-grade")
            previous=patch.data
            patch.data=bisect_mesh(patch,Vector((0,-3.7,0)),Vector((0,1,0)),"lower")
            records.append((patch,previous))
        scene.display.shading.show_shadows=mode not in ("plan","section","lounge")
        scene.render.resolution_y=850 if mode=="section" else 1020
        scene.render.filepath=str(directory/f"{name}.png")
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        for obj,previous in records:
            if previous:
                changed=obj.data
                obj.data=previous
                if changed.users==0:
                    bpy.data.meshes.remove(changed)
            else:
                obj.hide_render=False

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only",nargs="+",choices=VIEWS)
    argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    args=parser.parse_args(argv)
    render(args.only or VIEWS)


