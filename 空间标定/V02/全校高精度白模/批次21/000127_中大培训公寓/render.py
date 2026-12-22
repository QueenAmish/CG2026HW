"""Acceptance views rendered from the saved white model.

Only unsaved inspection copies are bisected for sections and floor plans.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import argparse
import json
import math
import sys
from tempfile import TemporaryDirectory

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from layout import LEVELS, PLAN, ROOF

@dataclass(frozen=True)
class View:
    name: str
    eye: tuple
    target: tuple
    width: float = 0.
    lens: float = 32.
    size: tuple = (1350,850)
    cut: tuple | None = None
    floor: int | None = None
    overhead: bool = False
    registered_photo: bool = False
    cut_top: float = 1.35


floor2=LEVELS[1]
floor3=LEVELS[2]
floor7=LEVELS[6]
floor1=LEVELS[0]
VIEWS=[
    View("north",(25.3,105,25.25),(25.3,8,25.25),58.5,size=(1540,850)),
    View("south",(25.3,-100,25.25),(25.3,5.5,25.25),58.5,size=(1540,850)),
    View("east",(109,7.24,25.45),(26,7.24,25.45),39.5,size=(1250,930)),
    View("west",(-64,7.25,25.45),(26,7.25,25.45),39.5,size=(1250,930)),
    View("exterior",(62.,51.8,43.8),(25.75,8.1,24.9),56.5,size=(1510,995)),
    View("corner_nw",(-25.,53.0,40.4),(13.3,8.0,24.5),53.,size=(1450,950)),
    View("corner_se",(71.5,-37.8,36.6),(32.1,5.7,24.7),53.,size=(1450,950)),
    View("roof",(25.3,8.0,110.),(25.3,8.0,30.),57.0,size=(1510,695),overhead=True),
    View("roof_core",(34.4,23.6,46.),(23.5,10.0,35.55),lens=36.,size=(1380,890)),
    View("wall_site",(23.8,31.7,20.42),(32.4,10.9,17.55),38.5,size=(1460,970)),
    View("main_entry",(22.6,24.04,18.2),(27.75,14.48,16.72),lens=28.,size=(1330,930)),
    View("shop_entry",(34.55,16.45,17.27),(41.2,10.67,16.85),lens=27.,size=(1360,900)),
    View("section",(25.3,95.,26.5),(25.3,6.96,26.5),58.,size=(1540,925),cut=("v",7.06,-1)),
    View("section_stairs",(49.,28.2,27.1),(21.1,11.3,25.1),33.7,size=(1350,1070),cut=("u",22.44,-1)),
    View("interior",(39.96,9.55,floor1+1.54),(33.84,4.56,floor1+1.16),lens=19.,size=(1550,990)),
    View("dining_room",(32.61,5.4,floor1+1.59),(40.14,9.87,floor1+1.19),lens=21.,size=(1450,925)),
    View("kitchen",(44.85,2.63,floor1+1.64),(48.32,1.60,floor1+1.03),lens=21.,size=(1370,930)),
    View("office",(7.36,9.75,floor1+1.62),(9.79,3.1,floor1+1.13),lens=25.,size=(1370,930)),
    View("office_meeting",(5.46,8.27,floor1+1.56),(2.76,4.20,floor1+1.10),lens=24.,size=(1370,930)),
    View("hallway",(19.9,5.30,floor2+1.54),(37.3,5.41,floor2+1.33),lens=24.,size=(1450,925)),
    View("room_double",(1.49,6.887,floor3+1.51),(4.9,9.25,floor3+1.04),lens=19.,size=(1480,930)),
    View("room_single",(42.45,6.89,floor7+1.54),(45.05,9.26,floor7+1.00),lens=19.,size=(1480,930)),
    View("bath",(6.63,6.64,floor3+1.67),(7.13,7.75,floor3+.84),lens=15.,size=(1330,945)),
    View("bath_section",(6.32,6.53,floor3+5.06),(7.12,7.43,floor3+.48),
         3.48,size=(1290,1110),cut=("u",5.70,1),floor=3,cut_top=1.23),
    View("stair",(23.57,12.79,floor1+1.66),(19.01,12.35,floor1+2.07),lens=21.,size=(1420,980)),
    View("reference_2024_ne",(65.,31.,48.),(23.2,8.8,27.6),lens=30.,size=(1470,910)),
    View("reference_2024_raw_camera",(0.,0.,0.),(25.,8.,24.),size=(1920,1080),registered_photo=True),
]
for i,z in enumerate(LEVELS,1):
    VIEWS.append(View(f"floor_L{i}",(25.3,7.4,z+70.),(25.3,7.4,z),55.6,
                      size=(1510,680),floor=i,overhead=True))


def render(root,requested):
    model=root/"model.blend"
    digest=sha256(model.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(model),load_ui=False)
    scene=bpy.context.scene
    camera=scene.camera
    meshes=[o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"]
    bounds={o:[o.matrix_world@Vector(v) for v in o.bound_box] for o in meshes}
    vertical=Vector((0.,0.,1.))
    origin=Vector((*PLAN["axis"]["xy_origin"],0.0))
    uaxis=Vector((*PLAN["axis"]["u_xy"],0.0))
    vaxis=Vector((*PLAN["axis"]["v_xy"],0.0))
    def world(a,b,z):
        return origin+uaxis*a+vaxis*b+vertical*z

    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.render_aa="16"
    look=scene.display.shading
    look.light="STUDIO"
    studio_dir=TemporaryDirectory(prefix="sysu103-studio-")
    studio_file=Path(studio_dir.name)/"neutral103.sl"
    studio_lines=["version 1"]
    studio_lines.extend(f"light_ambient.{axis} 0.16" for axis in "xyz")
    emitters=((.68,.31,.45,(-.47,.48,.74)),(.24,.07,.65,(.58,.40,.71)),
              (.22,.06,.63,(-.03,-.56,.83)),(.19,.04,.75,(.21,-.61,-.76)))
    for i,(color,spec,smooth,direction) in enumerate(emitters):
        tag=f"light[{i}]"
        studio_lines.extend((f"{tag}.flag 1",f"{tag}.smooth {smooth}"))
        for axis,component in zip("xyz",direction):
            studio_lines.extend((f"{tag}.col.{axis} {color}",f"{tag}.spec.{axis} {spec}",f"{tag}.vec.{axis} {component}"))
    studio_file.write_text("\n".join(studio_lines)+"\n",encoding="ascii")
    neutral=bpy.context.preferences.studio_lights.load(str(studio_file),"STUDIO")
    look.studio_light=neutral.name
    look.studiolight_rotate_z=.11
    look.color_type="MATERIAL"
    look.background_type="WORLD"
    look.show_cavity=True
    look.cavity_type="BOTH"
    look.cavity_ridge_factor=1.08
    look.cavity_valley_factor=1.02
    look.curvature_ridge_factor=.68
    look.curvature_valley_factor=.62
    look.show_object_outline=False
    look.show_specular_highlight=True
    scene.world.color=(.813,.838,.845)
    scene.view_settings.view_transform="Standard"
    scene.view_settings.look="None"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.compression=35
    scene.render.film_transparent=False
    scene.render.resolution_percentage=100
    material=bpy.data.materials.get("103 cut")
    index=root/"visual_index.json"
    prev=json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
    records=prev.get("views",{}) if prev.get("source_model_sha256")==digest else {}
    output=root/"visual"
    output.mkdir(exist_ok=True)

    def bisect(obj,plane,normal,old_meshes):
        distances=[normal.dot(p-plane) for p in bounds[obj]]
        if max(distances)<-1e-5:
            obj.hide_render=True
            return
        if min(distances)>1e-5:
            return
        old=obj.data
        temporary=old.copy()
        old_meshes.setdefault(obj,old)
        editable=bmesh.new()
        editable.from_mesh(temporary)
        cut=bmesh.ops.bisect_plane(editable,geom=[*editable.verts,*editable.edges,*editable.faces],dist=.00004,
           plane_co=obj.matrix_world.inverted()@plane,plane_no=obj.matrix_world.to_3x3().transposed()@normal,
           clear_inner=True,clear_outer=False)
        edges=[e for e in cut["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if len(edges)>2 and material and obj.get("role") not in ("guardrail", "handrail", "site", "equipment","furniture"):
            temporary.materials.append(material)
            for face in bmesh.ops.holes_fill(editable,edges=edges,sides=0).get("faces",[]):
                face.material_index=len(temporary.materials)-1
        editable.to_mesh(temporary)
        editable.free()
        obj.data=temporary
        if old is not old_meshes[obj] and old.users==0:
            bpy.data.meshes.remove(old)
        if not temporary.polygons:
            obj.hide_render=True

    names={v.name for v in VIEWS}
    if not set(requested).issubset(names):
        raise ValueError(set(requested)-names)
    indoor={"interior","dining_room","kitchen","office","office_meeting","hallway","room_double","room_single","bath","stair"}
    for view in VIEWS:
        if requested and view.name not in requested:
            continue
        older={}
        for o in meshes:
            o.hide_render=False
        if view.floor:
            z=LEVELS[view.floor-1]
            group=f"L{view.floor}"
            for o in meshes:
                role=o.get("role")
                zmin=min(v.z for v in bounds[o])
                zmax=max(v.z for v in bounds[o])
                other=o.get("level") and o.get("level")!=group
                stands=z-.232<zmax and zmin<z+view.cut_top
                whole_role=role in {"wall","stair","handrail","floor","window","window_frame","door","door_frame","guardrail"}
                if not stands or (other and not whole_role) or role=="site" or role.startswith("roof"):
                    o.hide_render=True
                    continue
                if zmin<z-.232:
                    bisect(o,world(0,0,z-.232),vertical,older)
                if not o.hide_render and zmax>z+view.cut_top:
                    bisect(o,world(0,0,z+view.cut_top),-vertical,older)
        if view.cut:
            axis,index_at,side=view.cut
            plane=world(index_at,0,0) if axis=="u" else world(0,index_at,0)
            direction=uaxis*side if axis=="u" else vaxis*side
            for o in meshes:
                if not o.hide_render:
                    bisect(o,plane,direction,older)
        eye,target=world(*view.eye),world(*view.target)
        camera.location=eye
        camera.data.sensor_width=36.
        camera.data.sensor_fit="HORIZONTAL"
        camera.data.shift_x,camera.data.shift_y=0.,0.
        if view.overhead:
            camera.rotation_euler=(0.0,0.0,math.atan2(uaxis.y,uaxis.x))
        else:
            camera.rotation_euler=(target-eye).to_track_quat("-Z","Y").to_euler()
        camera.data.type="ORTHO" if view.width else "PERSP"
        camera.data.ortho_scale=view.width or 74.0
        camera.data.lens=view.lens
        source=None
        if view.registered_photo:
            source=json.loads((root/"照片机位.json").read_text(encoding="utf-8"))
            eye=Vector(source["eye_world_xyz_m"])
            yaw=math.radians(source["look_yaw_deg_from_east"])
            pitch=math.radians(source["pitch_down_deg"])
            sight=Vector((math.cos(yaw)*math.cos(pitch),math.sin(yaw)*math.cos(pitch),-math.sin(pitch)))
            camera.location=eye
            camera.rotation_euler=sight.to_track_quat("-Z","Y").to_euler()
            camera.data.lens=source["lens_mm"]
        look.show_shadows=not (view.name in indoor or view.floor or view.cut or view.name in
                              ("north","south","east","west","wall_site","shop_entry","main_entry","reference_2024_raw_camera"))
        scene.view_settings.exposure=.22 if view.name in indoor else (.11 if view.cut else .13)
        scene.render.resolution_x,scene.render.resolution_y=view.size
        path=output/(view.name+".png")
        scene.render.filepath=str(path.resolve())
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        records[view.name]={
            "file":"visual/"+path.name,"eye_world_xyz_m":list(eye),
            "target_world_xyz_m":list(target) if source is None else None,
            "camera_euler_rad":list(camera.rotation_euler),"projection":camera.data.type,
            "lens_mm":camera.data.lens if not view.width else None,"width_m":view.width or None,
            "cut":view.cut,"floor":view.floor,"photo_camera":source,"size":view.size,
            "sha256":sha256(path.read_bytes()).hexdigest(),
        }
        index.write_text(json.dumps({"source_model_sha256":digest,"views":records},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        for o,old in older.items():
            tmp=o.data
            o.data=old
            if tmp is not old and not tmp.users:
                bpy.data.meshes.remove(tmp)
    studio_dir.cleanup()
    if sha256(model.read_bytes()).hexdigest()!=digest:
        raise RuntimeError("Saved source changed during the render.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("views",nargs="*")
    parser.add_argument("--output",type=Path,default=ROOT)
    opts=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    render(opts.output.resolve(),opts.views)
