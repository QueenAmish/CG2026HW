"""重开最终保存版白模，生成验收视图与派生剖切。"""
import argparse
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.dont_write_bytecode=True
from geo162 import ANGLE, LEVELS, ROOF, world, local_xy

META=json.loads((ROOT/"model.json").read_text(encoding="utf8"))
REF=META["physical_measures"]["reference_suite"]
ref_x=REF["center_u"]
balc=REF["balcony_wall_v"]
L1=LEVELS["L1"]
L3=LEVELS["L3"]
L7=LEVELS["L7"]

def setup(scene,draft):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.image_settings.color_depth="8"
    scene.render.image_settings.compression=40
    scene.render.resolution_percentage=100
    scene.display.render_aa="8"
    scene.world=bpy.data.worlds.new("浅灰色验收背景")
    scene.world.color=(.66,.68,.66)
    d=scene.display.shading
    d.light="STUDIO"
    d.studio_light="studio.sl"
    d.color_type="MATERIAL"
    d.background_type="WORLD"
    d.show_cavity=True
    d.cavity_type="BOTH"
    d.cavity_ridge_factor=1.16
    d.cavity_valley_factor=.82
    d.curvature_ridge_factor=1.08
    d.curvature_valley_factor=.79
    d.show_shadows=True
    d.show_object_outline=False
    scene.view_settings.view_transform="Standard"
    scene.view_settings.exposure=.76
    scene.view_settings.gamma=1.075

def camera(scene):
    dat=bpy.data.cameras.new("验收相机")
    obj=bpy.data.objects.new("验收相机",dat)
    scene.collection.objects.link(obj)
    scene.camera=obj
    dat.clip_start=.045
    dat.clip_end=420
    return obj

def move(cam,eye,look,scale,lens=25):
    cam.location=world(eye)
    cam.rotation_euler=(Vector(world(look))-cam.location).to_track_quat("-Z","Y").to_euler()
    if abs(eye[0]-look[0])<1e-7 and abs(eye[1]-look[1])<1e-7:
        cam.rotation_euler=(0,0,ANGLE)
    cam.data.type="ORTHO" if scale is not None else "PERSP"
    if scale is not None:
        cam.data.ortho_scale=scale
    cam.data.lens=lens

def cut_mesh(obj,point,normal,cap):
    transform=obj.matrix_world
    signs=[(transform@Vector(corner)-point).dot(normal) for corner in obj.bound_box]
    if max(signs)<-.00015:
        obj.hide_render=True
        return None
    if min(signs)>.00015:
        return None
    raw=obj.data
    unit=transform.inverted().to_3x3()@normal
    local=transform.inverted()@point
    bm=bmesh.new()
    bm.from_mesh(raw)
    geom=list(bm.verts)+list(bm.edges)+list(bm.faces)
    result=bmesh.ops.bisect_plane(bm,geom=geom,dist=.00015,plane_co=local,plane_no=unit,
                                 clear_inner=True,clear_outer=False)
    if not bm.faces:
        obj.hide_render=True
        bm.free()
        return None
    allowed={"wall","foundation","stair","floor","roof","column","trim","portal"}
    edges=[e for e in result["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    if edges and obj.get("role") in allowed:
        try:
            caps=bmesh.ops.holes_fill(bm,edges=edges,sides=0)["faces"]
            for face in caps:
                face.material_index=len(raw.materials)
        except (RuntimeError,KeyError):
            pass
    out=bpy.data.meshes.new("验收切面")
    for material in raw.materials:
        out.materials.append(material)
    out.materials.append(cap)
    bm.to_mesh(out)
    bm.free()
    obj.data=out
    return raw

def specs():
    return {
        "north":((0,142,31.5),(0,0,31.5),121.5,25,(1600,880)),
        "south":((0,-142,31.5),(0,0,31.5),121.5,25,(1600,880)),
        "west":((-126,.0,30.1),(0,.0,30.1),58.5,25,(900,1110)),
        "east":((126,.0,30.1),(0,.0,30.1),58.5,25,(900,1110)),
        "exterior":((-112,91,81),(0,.0,29),143,25,(1600,1000)),
        "aerial_north_reference":((-88,66,73),(-4,0,31),135,25,(1600,990)),
        "south_court":((96,-95,56),(6,1,28),135,25,(1520,940)),
        "wall_site":((65,-22,17),(47,-9,12.4),27.8,27,(1250,850)),
        "corner_northwest":((-74,34,25),(-49,8,18),37.5,29,(1120,900)),
        "corner_southeast":((73,-25,28),(46,-7,19),41.0,29,(1120,900)),
        "entry":((11.5,26.1,14.8),(.0,12.4,12.69),27.0,23,(1340,850)),
        "south_arcade":((37,-14.6,13.5),(13,-10.88,12.95),25.6,21,(1340,850)),
        "roof_plan":((0,0,108),(0,0,52),122,25,(1520,620)),
        "roof_mechanical":((-58,22,70),(-22,3,54.82),54.5,27,(1300,870)),
        "section":((0,145,43),(0,1,29.0),122.0,25,(1600,920)),
        "section_core":((64,-34,31),(7.0,0,27.0),53.5,27,(1220,990)),
        "interior":((ref_x+.08,-2.95,L3+1.56),(ref_x-.12,balc-.74,L3+1.31),None,19,(1320,900)),
        "suite_341_cutaway":((ref_x+5.1,-1.55,L3+7.4),(ref_x,-6.50,L3+.78),13.65,25,(1220,900)),
        "ensuite":((ref_x+4.47,1.37,L3+5.2),(ref_x,-1.64,L3+.61),5.98,25,(1280,960)),
        "washroom_detail":((ref_x+1.72,-1.93,L3+1.55),(ref_x+1.15,-2.66,L3+.96),None,12,(1100,860)),
        "shower_detail":((ref_x-.97,-2.33,L3+1.42),(ref_x-1.26,-2.79,L3+1.24),None,12,(1120,860)),
        "south_balcony_341":((ref_x-.49,balc-.59,L3+1.55),(ref_x+1.48,balc-.66,L3+1.12),None,16,(1240,840)),
        "community_study":((-18.2,2.79,L1+1.64),(-18.42,8.9,L1+1.20),None,18.5,(1300,860)),
        "community_multipurpose":((-34.54,8.30,L1+1.74),(-34.58,-5.53,L1+1.56),None,21,(1350,870)),
        "community_party":((-11.38,-2.03,L1+1.77),(-11.2,-6.25,L1+1.26),None,18,(1280,850)),
        "atrium":((2.3,10.6,L1+1.69),(-.10,-.55,L1+1.84),None,18,(1300,850)),
        "stair_landing":((7.5,-2.4,L7+1.63),(11.96,-4.26,L7+1.58),None,17,(1280,890)),
        "garage_b1":((4.3,-10.51,LEVELS["B1"]+1.61),(24.0,-7.6,LEVELS["B1"]+1.49),None,17,(1380,850)),
    }

def floor_spec(level):
    z=ROOF if level=="RF" else LEVELS[level]
    return ((0,-16 if level=="B1" else 0,z+130),(0,-16 if level=="B1" else 0,z),
            122,25,(1550,1000) if level=="B1" else (1550,600))

def section_normal(which):
    if which=="section":
        return Vector(world((0,1,0)))-Vector(world((0,0,0)))
    if which=="section_core":
        return Vector(world((1,0,0)))-Vector(world((0,0,0)))
    return Vector((0,0,1))

def clip_config(name):
    if name=="section":
        return Vector(world((0,.31,0))),-section_normal(name)
    if name=="section_core":
        return Vector(world((11.43,0,0))),-section_normal(name)
    if name=="suite_341_cutaway":
        return Vector((0,0,L3+2.57)),Vector((0,0,-1))
    if name=="ensuite":
        return Vector((0,0,L3+1.43)),Vector((0,0,-1))
    if name.startswith("floor_"):
        level=name[6:]
        if level!="RF":
            return Vector((0,0,LEVELS[level]+(2.66 if level!="L1" else 2.32))),Vector((0,0,-1))
    return None

def perform(name,scene,cam,objects,cap,output,draft):
    original={}
    hidden={}
    definition=specs().get(name) or floor_spec(name[6:])
    eye,look,scale,lens,res=definition
    move(cam,eye,look,scale,lens)
    scene.render.resolution_x=res[0]
    scene.render.resolution_y=res[1]
    scene.render.resolution_percentage=63 if draft else 100
    floor_level=name[6:] if name.startswith("floor_") else None
    clip=clip_config(name)
    exterior_views={"north","south","west","east","exterior","aerial_north_reference","south_court",
                    "wall_site","entry","south_arcade","corner_northwest","corner_southeast",
                    "roof_plan","roof_mechanical"}
    scene.display.shading.show_shadows=name in {"exterior","aerial_north_reference","south_court",
                    "wall_site","entry","south_arcade","corner_northwest","corner_southeast","roof_mechanical"}
    scene.view_settings.exposure=.62 if name in {"north","south","east","west","roof_plan"} else .81
    shade=scene.display.shading
    scene.view_settings.exposure=.52 if floor_level else .76
    if floor_level:
        shade.show_shadows=True
        shade.cavity_valley_factor=1.25
        shade.curvature_valley_factor=1.08
        if hasattr(shade,"shadow_intensity"):
            shade.shadow_intensity=.22
    for obj in objects:
        hidden[obj]=obj.hide_render
        level=obj.get("model_level")
        if floor_level:
            visible={floor_level} if floor_level!="RF" else {"ROOF","L13"}
            obj.hide_render=level not in visible
        elif name in {"suite_341_cutaway","ensuite"}:
            dat=REF
            ss=dat["bay_start"]-.52
            SS=dat["bay_end"]+.52
            corners=[local_xy(obj.matrix_world@Vector(c)) for c in obj.bound_box]
            min_x,max_x=min(c[0] for c in corners),max(c[0] for c in corners)
            min_y,max_y=min(c[1] for c in corners),max(c[1] for c in corners)
            obj.hide_render=level!="L3" or max_x<ss or min_x>SS or min_y>-.02 or max_y<-12.7
            cid=obj.get("component_id","")
            if name=="suite_341_cutaway":
                obj.hide_render=(level!="L3" or (obj.get("role")!="floor"
                    and not cid.startswith(REF["room_id"]+"-")))
            if name=="ensuite":
                obj.hide_render=(level!="L3" or (obj.get("role")!="floor"
                    and not cid.startswith(REF["room_id"]+"-")))
                if "DOOR-FRAMES" in cid:
                    obj.hide_render=True
            if obj.get("role")=="floor":
                obj.hide_render=level!="L3"
        elif name=="garage_b1":
            obj.hide_render=level not in {"B1","L1"}
        elif name in exterior_views:
            ident=obj.get("component_id","")
            obj.hide_render=(level=="B1" and (not ident.startswith("B1-DRIVE") or
                                             name in {"north","south","east","west"}))

        planes=[clip] if clip else []
        if name=="ensuite" and obj.get("role")=="wall":
            planes=[(Vector((0,0,L3+1.18)),Vector((0,0,-1)))]
        if name in {"suite_341_cutaway","ensuite"} and not obj.hide_render:
            low=REF["bay_start"]-.30
            high=REF["bay_end"]+.30
            x_axis=(Vector(world((1,0,0)))-Vector(world((0,0,0)))).normalized()
            y_axis=(Vector(world((0,1,0)))-Vector(world((0,0,0)))).normalized()
            ymin,ymax=(-3.04,-.89) if name=="ensuite" else (-12.16,.17)
            planes.extend([(Vector(world((low,0,0))),x_axis),
                           (Vector(world((high,0,0))),-x_axis),
                           (Vector(world((0,ymin,0))),y_axis),
                           (Vector(world((0,ymax,0))),-y_axis)])
        for point,normal in planes:
            if obj.hide_render:
                break
            raw=cut_mesh(obj,point,normal,cap)
            if raw is not None:
                if obj not in original:
                    original[obj]=raw
                else:
                    bpy.data.meshes.remove(raw)
    scene.render.filepath=str(output/(name+".png"))
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        for obj,raw in original.items():
            dead=obj.data
            obj.data=raw
            bpy.data.meshes.remove(dead)
        for obj,state in hidden.items():
            obj.hide_render=state
    print("review view",name,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--views",nargs="+")
    p.add_argument("--output",type=Path,default=ROOT/"visual")
    p.add_argument("--draft",action="store_true")
    opts=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if Path(bpy.data.filepath).resolve()!=(ROOT/"model.blend").resolve():
        bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    scene=bpy.context.scene
    setup(scene,opts.draft)
    cam=camera(scene)
    objects=[o for o in scene.objects if o.type=="MESH"]
    cap=bpy.data.materials.get("section")
    dest=opts.output.resolve()
    dest.mkdir(exist_ok=True,parents=True)
    view_names=opts.views or list(specs()) + [f"floor_{key}" for key in (*LEVELS,"RF")]
    for name in view_names:
        if name not in specs() and not name.startswith("floor_"):
            raise ValueError(name)
        perform(name,scene,cam,objects,cap,dest,opts.draft)

if __name__=="__main__":
    main()
