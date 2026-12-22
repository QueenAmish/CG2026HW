"""Render acceptance views by reopening the final 106 Blender file."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from exterior import ENTRY_V, L1, L2, L3


def render(root, wanted):
    plan=json.loads((root/"骨架与通行草图.json").read_text(encoding="utf-8"))
    builder_origin=Vector((*plan["base_origin_xy_m"],0.))
    u_axis=Vector((*plan["local_unit_U"],0.))
    v_axis=Vector((*plan["local_unit_V"],0.))
    vertical=Vector((0.,0.,1.))
    def world(u,v,z):
        return builder_origin+u_axis*u+v_axis*v+vertical*z

    path=root/"model.blend"
    visible_hash=sha256(path.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    scene=bpy.context.scene
    camera=scene.camera
    meshes=[obj for obj in bpy.data.collections["Campus_Model"].all_objects if obj.type=="MESH"]
    bounds={ob:[ob.matrix_world@Vector(vertex) for vertex in ob.bound_box] for ob in meshes}
    output=root/"visual"
    output.mkdir(exist_ok=True)
    scene.render.engine="BLENDER_WORKBENCH"
    workbench=scene.display.shading
    workbench.light="STUDIO"
    workbench.studio_light="paint.sl"
    workbench.studiolight_rotate_z=.49
    workbench.color_type="MATERIAL"
    workbench.show_cavity=True
    workbench.cavity_type="BOTH"
    workbench.cavity_ridge_factor=.98
    workbench.cavity_valley_factor=1.1
    workbench.curvature_ridge_factor=.74
    workbench.curvature_valley_factor=.71
    workbench.show_shadows=True
    workbench.show_object_outline=False
    workbench.show_specular_highlight=True
    workbench.background_type="WORLD"
    scene.world.color=(.84,.855,.845)
    scene.display.render_aa="16"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=38
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.render.film_transparent=False
    cut_material=bpy.data.materials.get("106 cut")
    open_sheet_components={"SITE.TIN.patch"}

    def pick(which, eye, target, size=(1400,900), width=None, lens=None, clip=None, floor=None, photo=None, roof=False):
        return {"name":which,"eye":eye,"target":target,"size":size,"width":width,"lens":lens,
                "clip":clip,"floor":floor,"photo":photo,"roof":roof}

    views = [
        pick("south",(24.8,-78,20.65),(24.8,6.0,20.65),width=62),
        pick("east",(111,10.6,21.24),(25,10.6,21.24),width=31),
        pick("north",(24.8,98,20.75),(24.8,5.5,20.75),width=61),
        pick("west",(-93,10.5,21.24),(20,10.5,21.24),width=31),
        pick("exterior",(81.0,-38.0,48),(23,9.7,20.85),width=67,size=(1480,1010)),
        pick("corner_ne",(78.7,56,39.8),(39.9,14.5,23.58),width=45,size=(1400,960)),
        pick("corner_nw",(-23,44,36.8),(12.5,12.65,22.55),width=39,size=(1300,950)),
        pick("wall_site",(56.7,1.8,20.54),(49.5,8.07,17.06),width=21,size=(1380,965)),
        pick("entry_canopy",(56.4,3.4,19.76),(50.07,7.9,17.62),lens=31,size=(1400,930)),
        pick("east_horizontal_windows",(62.1,13.9,25.8),(49.42,10.8,22.02),width=23,size=(1410,910)),
        pick("north_court_detail",(36.1,30.2,27.81),(30.0,14.49,22.55),lens=35,size=(1400,950)),
        pick("roof",(24.82,10.4,125),(24.82,10.4,27.42),width=60,size=(1460,950),roof=True),
        pick("roof_detail",(33.3,20.32,35.9),(22.0,7.42,27.63),lens=45,size=(1320,920)),
        pick("reference_2024_ne",(110.91498,119.01438,91.64453),(22.3,10.6,23.34),
             lens=59,size=(1510,940),photo="G04 / 02:44.88 height and northeast viewing direction"),
        pick("section",(24.82,94.0,22.28),(24.82,10.13,22.28),width=60,size=(1470,890),clip=("v",10.08,-1)),
        pick("section_entry",(47.85,-68,19.45),(47.85,8.16,19.45),width=24,size=(1420,950),clip=("v",8.05,1)),
        pick("section_court",(20.7,50,35.2),(21.2,12.02,20.8),width=54,size=(1420,960),clip=("v",12.79,-1)),
        pick("interior",(43.82,4.62,L1+1.61),(26,5.17,L1+1.27),lens=24,size=(1510,920)),
        pick("lab_108",(4.02,4.72,L1+1.63),(20.3,5.67,L1+1.29),lens=27,size=(1410,910)),
        pick("lab_206",(8.25,10.35,L2+1.63),(21.87,4.21,L2+1.40),lens=25,size=(1410,925)),
        pick("lab_307",(2.07,4.58,L3+1.60),(15.20,5.37,L3+1.40),lens=24,size=(1420,925)),
        pick("lab_308",(29.65,10.31,L3+1.63),(18.88,4.01,L3+1.31),lens=24,size=(1440,925)),
        pick("desk_detail",(31.7,4.65,L1+1.66),(29.4,3.11,L1+.95),lens=32,size=(1320,950)),
        pick("stairs",(37.6,10.79,L1+1.58),(34.1,11.02,L2-.39),lens=20,size=(1350,990)),
    ]
    for i,z in enumerate((L1,L2,L3),1):
        views.append(pick(f"floor_L{i}",(24.8,10.4,z+83),
                          (24.8,10.4,z),width=55.10,
                          size=(1500,900),floor=(f"L{i}",z),roof=True))
    names={view["name"] for view in views}
    if wanted and not set(wanted).issubset(names):
        raise ValueError(set(wanted)-names)
    index_path=root/"visual_index.json"
    found={}
    if index_path.is_file():
        previous=json.loads(index_path.read_text(encoding="utf-8"))
        if previous.get("source_model_sha256")==visible_hash:
            found=previous.get("views",{})

    def cut(obj, plane, normal, original, upper=True):
        distances=[normal.dot(point-plane) for point in bounds[obj]]
        if max(distances)<-1e-5:
            obj.hide_render=True
            return
        if min(distances)>1e-5:
            return
        old=obj.data
        temporary=old.copy()
        if obj not in original:
            original[obj]=old
        bm=bmesh.new()
        bm.from_mesh(temporary)
        result=bmesh.ops.bisect_plane(
            bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.000045,plane_co=obj.matrix_world.inverted()@plane,
            plane_no=obj.matrix_world.to_3x3().transposed()@normal,clear_inner=True,clear_outer=False)
        edges=[item for item in result["geom_cut"] if isinstance(item,bmesh.types.BMEdge) and item.is_valid and item.is_boundary]
        if len(edges)>2 and cut_material and obj.get("component_id") not in open_sheet_components and obj.get("role")!="guardrail":
            temporary.materials.append(cut_material)
            for face in bmesh.ops.holes_fill(bm,edges=edges,sides=0).get("faces",[]):
                face.material_index=len(temporary.materials)-1
        bm.to_mesh(temporary)
        bm.free()
        obj.data=temporary
        if old is not original[obj] and old.users==0:
            bpy.data.meshes.remove(old)
        if not temporary.polygons:
            obj.hide_render=True

    for view in views:
        name=view["name"]
        if wanted and name not in wanted:
            continue
        interior_view=name.startswith("lab_") or name in ("interior","desk_detail","stairs")
        shaded_detail=name in ("north_court_detail","reference_2024_ne","north","east","east_horizontal_windows",
                               "section_entry","wall_site","entry_canopy","west","roof")
        workbench.show_shadows=not (interior_view or shaded_detail or view["floor"])
        scene.view_settings.exposure=.46 if interior_view else (.28 if shaded_detail or view["floor"] else .11)
        if view["clip"]:
            scene.view_settings.exposure=-.09
        original={}
        for obj in meshes:
            obj.hide_render=False
        if view["floor"]:
            level,z=view["floor"]
            low,high=z-.242,z+1.38
            for obj in meshes:
                role=obj.get("role")
                bound=bounds[obj]
                zmin=min(vertex.z for vertex in bound)
                zmax=max(vertex.z for vertex in bound)
                other_floor=obj.get("level") and obj.get("level")!=level
                if ((other_floor and role not in {"wall","window","window_frame","window_sill","window_reveal","stair","stair_stringer","handrail"})
                    or zmax < low+1e-5 or zmin > high or role.startswith("roof")
                    or obj.get("component_id","").startswith("SITE.")):
                    obj.hide_render=True
                    continue
                if zmin<low:
                    cut(obj,world(0,0,low),vertical,original)
                if not obj.hide_render and zmax>high:
                    cut(obj,world(0,0,high),-vertical,original)
        if view["clip"]:
            axis,value,sign=view["clip"]
            plane,normal=(world(0,value,0),v_axis*sign) if axis=="v" else (world(value,0,0),u_axis*sign)
            for obj in meshes:
                if not obj.hide_render:
                    cut(obj,plane,normal,original)
        eye,target=world(*view["eye"]),world(*view["target"])
        camera.location=eye
        if view["roof"]:
            camera.rotation_euler=(target-eye).to_track_quat("-Z","Y").to_euler()
            camera.rotation_euler=(0.0,0.0,math.atan2(u_axis.y,u_axis.x))
        else:
            camera.rotation_euler=(target-eye).to_track_quat("-Z","Y").to_euler()
        camera.data.shift_x,camera.data.shift_y=0.,0.
        if view["width"] is not None:
            camera.data.type="ORTHO"
            camera.data.ortho_scale=view["width"]
        else:
            camera.data.type="PERSP"
            camera.data.lens=view["lens"]
        scene.render.resolution_x,scene.render.resolution_y=view["size"]
        if view["photo"]:
            yaw,pitch=math.radians(230.55587),math.radians(13.63236)
            ray=(math.cos(yaw)*math.cos(pitch))*u_axis+(math.sin(yaw)*math.cos(pitch))*v_axis-math.sin(pitch)*vertical
            camera.rotation_euler=ray.to_track_quat("-Z","Y").to_euler()
            bpy.context.view_layer.update()
            base=world_to_camera_view(scene,camera,target)
            camera.data.shift_x=.05
            camera.data.shift_y=.05
            shifted=world_to_camera_view(scene,camera,target)
            camera.data.shift_x=.05*(.48-base.x)/(shifted.x-base.x)
            camera.data.shift_y=.05*(.51-base.y)/(shifted.y-base.y)
        scene.render.filepath=str(output/(name+".png"))
        bpy.ops.render.render(write_still=True)
        found[name]={"file":f"visual/{name}.png","eye_xyz_m":list(eye),
                     "axis_target_xyz_m":list(target),"camera_euler_rad":list(camera.rotation_euler),
                     "projection":camera.data.type,"lens_mm":view["lens"],"width_m":view["width"],
                     "size_px":list(view["size"]),"photo_source":view["photo"],
                     "crop":view["clip"],"floor":view["floor"],
                     "sha256":sha256(Path(scene.render.filepath).read_bytes()).hexdigest()}
        index_path.write_text(json.dumps({"source_model_sha256":visible_hash,"views":found},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        for obj,old in original.items():
            temp=obj.data
            obj.data=old
            if temp is not old and temp.users==0:
                bpy.data.meshes.remove(temp)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=ROOT)
    parser.add_argument("views",nargs="*")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    render(args.output,args.views)
