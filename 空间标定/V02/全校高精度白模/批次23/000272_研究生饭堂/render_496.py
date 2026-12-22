"""Render acceptance views, each independently reopened from the saved model."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector


ROOT=Path(__file__).resolve().parent
MODEL=ROOT/"model.blend"
VISUAL=ROOT/"visual"


VIEWS={
    "north":{"cardinal":(0,1),"target":(6.0,21.6,16.65),"scale":47.8},
    "east":{"cardinal":(1,0),"target":(6.1,21.9,16.58),"scale":56.0},
    "south":{"cardinal":(0,-1),"target":(6.0,20.8,15.8),"scale":48.8},
    "west":{"cardinal":(-1,0),"target":(6.0,20.1,16.05),"scale":56.9},
    "exterior":{"eye":(-52,-43,38),"target":(6.1,20.7,15.4),"scale":65.4},
    "aerial_SW_0335":{"eye":(-55,2,45),"target":(6.7,19.8,16.4),"lens":36},
    "roof":{"eye":(6.0,18.6,85),"target":(6.0,18.6,15.8),"scale":75.5,"top":True},
    "wall_site":{"eye":(-28,-22,23.4),"target":(6.0,5.1,13.7),"scale":38.8},
    "section":{"eye":(56,-17,28.0),"target":(4.1,18.2,15.7),"scale":59,"cut":("u",21.80)},
    "interior":{"eye":(4.67,41.0,15.93),"target":(-4.9,28.1,15.75),"lens":23,"inside":True},
    "floor_B1":{"eye":(7,10.8,67),"target":(7,12.5,12.1),"scale":68.0,"floor":"B1","top":True},
    "floor_L1":{"eye":(6.6,20.1,73),"target":(6.6,21.8,14.9),"scale":66.7,"floor":"L1","top":True},
    "floor_L2":{"eye":(6.6,23.8,74),"target":(6.6,25.45,18.4),"scale":58.5,"floor":"L2","top":True},
    "entry_north_2019":{"eye":(10.65,49.82,15.82),"target":(14.85,43.88,15.99),"lens":19.5},
    "entry_north_2023":{"eye":(14.86,49.62,15.84),"target":(14.64,43.89,15.97),"lens":22.0},
    "corner_northwest":{"eye":(-28.4,54.8,20.5),"target":(-7.1,37.5,17.16),"scale":27.5},
    "corner_southwest":{"eye":(-22.4,-2.8,20.65),"target":(-1.5,18.65,17.2),"scale":31.5},
    "kitchen_L1":{"eye":(15.25,22.53,15.95),"target":(15.36,16.0,15.63),"lens":18.6,"inside":True},
    "flavor_B1":{"eye":(15.28,6.59,13.03),"target":(21.20,17.8,12.86),"lens":24.5,"inside":True},
    "self_service_L2":{"eye":(10.5,34.40,19.46),"target":(18.17,38.62,19.42),"lens":22.5,"inside":True},
    "stair_midlanding":{"eye":(21.83,26.69,19.46),"target":(19.6,32.87,16.00),"lens":19.4,"inside":True},
    "south_courtyard":{"eye":(22.67,-12.40,16.8),"target":(13.4,-1.41,12.6),"lens":25.0},
}


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def clip_mesh(obj, axis, limit, keep_lower=True):
    bb=[p[axis] for p in obj.bound_box]
    if (keep_lower and min(bb)>limit) or (not keep_lower and max(bb)<limit):
        obj.hide_render=True
        return
    if (keep_lower and max(bb)<=limit) or (not keep_lower and min(bb)>=limit):
        return
    vec=[int(i==axis) for i in range(3)]
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    res=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],dist=.000085,
        plane_co=[n*limit for n in vec],plane_no=vec,clear_outer=keep_lower,clear_inner=not keep_lower)
    borders=[e for e in res["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    if borders and obj.get("role") not in {"site","terrain","site_finish"}:
        try:
            fill=bmesh.ops.holes_fill(bm,edges=borders,sides=0)
            for face in fill["faces"]:
                face.material_index=0
        except (RuntimeError,ValueError):
            pass
    if not bm.faces:
        obj.hide_render=True
    else:
        bm.to_mesh(obj.data)
        obj.data.update()
    bm.free()


def floor_cut(level,design):
    z=design["floors_m"][level]
    objects=list(bpy.data.collections["Campus_Model"].all_objects)
    for obj in objects:
        shared_stair=obj.name.startswith("496.Stair.")
        special_b1=level=="B1" and obj.name in {"496.Site.B1OpenCourtyardFloor","496.B1.ExteriorSeatingRows",
                                               "496.Site.B1OutdoorStair","496.Site.B1RetainingWallsStairCheeks"}
        if not special_b1 and not shared_stair and obj.get("level_id")!=level:
            obj.hide_render=True
        elif obj.get("role") in {"beam","roof","canopy","roof_equipment"} or obj.name.endswith(("LightPanels","LightBatten")):
            obj.hide_render=True
        elif obj.get("role") in {"wall","retaining_wall","window","window_frame","door_frame","door_leaf","trim","guardrail","stair"}:
            clip_mesh(obj,2,z-1.1,keep_lower=False)
            if not obj.hide_render:
                clip_mesh(obj,2,z+1.25)


def setup(scene,name,spec,frame):
    eye=spec.get("eye")
    target=frame@Vector(spec["target"])
    if "cardinal" in spec:
        dx,dy=spec["cardinal"]
        position=target+Vector((dx*110,dy*110,0))
    else:
        position=frame@Vector(eye)
    cam_data=bpy.data.cameras.new("496 acceptance")
    cam=bpy.data.objects.new("496 acceptance",cam_data)
    bpy.data.collections["参照及相机"].objects.link(cam)
    cam.location=position
    cam.rotation_euler=(target-position).to_track_quat("-Z","Y").to_euler()
    if spec.get("top"):
        north=(frame.to_3x3()@Vector((0,1,0))).normalized()
        forward=(position-target).normalized()
        lateral=north.cross(forward).normalized()
        north=forward.cross(lateral).normalized()
        cam.rotation_euler=Matrix((lateral,north,forward)).transposed().to_euler()
    if "scale" in spec:
        cam_data.type="ORTHO"
        cam_data.ortho_scale=spec["scale"]
    else:
        cam_data.lens=spec["lens"]
    cam_data.clip_start=.035
    cam_data.clip_end=430.
    scene.camera=cam
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.resolution_x=1440
    scene.render.resolution_y=1060 if spec.get("floor") or spec.get("top") else 920
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.film_transparent=False
    scene.render.filepath=str(VISUAL/f"{name}.png")
    scene.view_settings.view_transform="Standard"
    shade=scene.display.shading
    shade.light="STUDIO"
    shade.studio_light="studio.sl" if spec.get("inside") else "paint.sl"
    shade.type="SOLID"
    shade.color_type="MATERIAL"
    shade.background_type="WORLD"
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.cavity_ridge_factor=1.04
    shade.cavity_valley_factor=1.23
    shade.curvature_ridge_factor=.46
    shade.curvature_valley_factor=.63
    shade.show_shadows=not (spec.get("floor") or spec.get("inside"))
    shade.show_object_outline=False
    shade.show_specular_highlight=True
    scene.display.render_aa="16"


def render_one(name,spec,design,frame):
    bpy.ops.wm.open_mainfile(filepath=str(MODEL),load_ui=False)
    scene=bpy.context.scene
    if spec.get("floor"):
        floor_cut(spec["floor"],design)
        tones={"wall":(.58,.57,.55),"masonry":(.53,.51,.48),"band":(.53,.51,.48),
               "plaster":(.65,.64,.61),"slab":(.80,.79,.75),"wood":(.54,.51,.45),
               "seat":(.51,.53,.52),"frame":(.38,.39,.38),"steel":(.52,.55,.55),
               "glass":(.23,.29,.30),"prep":(.62,.62,.57)}
        for name_hint,value in tones.items():
            material=bpy.data.materials.get(f"496 {name_hint}")
            if material:
                material.diffuse_color=(*value,1)
    elif spec.get("cut"):
        _,limit=spec["cut"]
        for obj in list(bpy.data.collections["Campus_Model"].all_objects):
            clip_mesh(obj,0,limit)
    setup(scene,name,spec,frame)
    bpy.ops.render.render(write_still=True)
    return {"path":f"visual/{name}.png","sha256":sha(VISUAL/f"{name}.png"),"camera":spec}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("views",nargs="*",metavar="VIEW")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if unknown:=set(args.views)-VIEWS.keys():
        parser.error(f"unknown view(s): {', '.join(sorted(unknown))}")
    VISUAL.mkdir(exist_ok=True)
    design=json.loads((ROOT/"design_496.json").read_text(encoding="utf-8"))
    f=design["local_frame"]
    a,b,o=f["u_unit"],f["v_unit"],f["origin_xy_m"]
    frame=Matrix(((a[0],b[0],0,o[0]),(a[1],b[1],0,o[1]),(0,0,1,0),(0,0,0,1)))
    signature=sha(MODEL)
    sidecar=ROOT/"渲染来源.json"
    report={"saved_model":"model.blend","saved_model_sha256":signature,"coordinate_frame":"496 local axes in V01",
            "method":"每张重开模型。剖、分层图在内存对保存网格作裁切。","views":{}}
    if sidecar.exists() and args.views:
        prior=json.loads(sidecar.read_text(encoding="utf-8"))
        if prior.get("saved_model_sha256")==signature:
            report["views"]=prior["views"]
    for name in (args.views or VIEWS):
        report["views"][name]=render_one(name,VIEWS[name],design,frame)
        sidecar.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
