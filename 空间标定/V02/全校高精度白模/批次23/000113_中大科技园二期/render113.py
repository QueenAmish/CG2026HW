"""Reopen the saved model and produce the approved inspection viewpoints.

Blender -b --python render113.py -- [optional view names]
"""
from pathlib import Path
import hashlib
import json
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry113 import EAST, NORTH, LEVELS, ORDER, ROOF, uv, xyz

BLEND=ROOT/"model.blend"
DIR=ROOT/"visual"
DIR.mkdir(exist_ok=True)


def selected(obj,levels=(),no_site=False):
    if no_site and obj.get("role") in {"site","reference"}:
        return False
    return not levels or obj.get("level_id") in levels


def bisect(obj,axis,dist,sign=1.):
    direction=NORTH if axis=="v" else EAST
    plane=Vector(xyz(0.,dist,0.) if axis=="v" else xyz(dist,0.,0.))
    normal=sign*Vector((*direction,0.))
    extent=[normal.dot(v.co-plane) for v in obj.data.vertices]
    if max(extent,default=0)<.002:
        obj.hide_render=True
        return None
    if min(extent,default=0)>.002:
        return None
    original=obj.data
    copied=original.copy()
    bm=bmesh.new()
    bm.from_mesh(copied)
    result=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
        dist=.0005,plane_co=plane,plane_no=normal,clear_inner=True,clear_outer=False)
    cut=[e for e in result["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
    if cut:
        try:
            filled=bmesh.ops.holes_fill(bm,edges=cut,sides=0)
            for f in filled["faces"]:
                f.material_index=0
        except RuntimeError:
            pass
    bm.to_mesh(copied)
    copied.update()
    bm.free()
    obj.data=copied
    return obj,copied,original


def configure(scene,position,look,width,screen,perspective=False,up=False):
    cam=scene.camera
    cam.location=Vector(xyz(*position))
    aim=Vector(xyz(*look))
    if up:
        cam.rotation_euler=Matrix(((EAST[0],EAST[1],0.),(NORTH[0],NORTH[1],0.),(0.,0.,1.))).transposed().to_euler()
    else:
        cam.rotation_euler=(aim-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="PERSP" if perspective else "ORTHO"
    if perspective:
        cam.data.lens=width
    else:
        cam.data.ortho_scale=width
    cam.data.clip_start=.035
    cam.data.clip_end=600.
    scene.render.resolution_x,scene.render.resolution_y=screen


def view_records():
    full=(1480,1160)
    detail=(1440,1030)
    plan=(1680,770)
    levels=lambda a,b: set(ORDER[ORDER.index(a):ORDER.index(b)+1])
    return [
        ("south",(41.,-215.,50.4),(41.,10.5,50.4),116.,full,{"at_grade":True}),
        ("east",(229.,11.,50.0),(41.,11.,50.0),110.,full,{"at_grade":True}),
        ("north",(40.1,198.,50.4),(40.1,10.5,50.4),116.,full,{"at_grade":True}),
        ("west",(-194.,12.,50.0),(40.,12.,50.0),110.,full,{"at_grade":True}),
        ("exterior",(170.,-131.,116.),(41.,8.9,50.),130.,full,{"at_grade":True}),
        ("wall_site",(105.,-34.,25.4),(75.5,2.2,17.2),32.,detail,{"at_grade":True}),
        ("section",(50.,-143.,68.),(41.3,12.7,47.0),121.,full,
         {"cut":("v",5.15),"exclude":["REFERENCE-FROZEN-OUTSIDE-PAD"]}),
        ("interior",(26.92,2.67,16.08),(32.0,7.53,15.95),16.,detail,{"persp":True}),
        ("section_east_core",(123.,-15.8,42.3),(66.2,14.5,40.9),36.,detail,{"cut":("u",68.07,-1.),"levels":levels("L04","L11"),"no_site":True}),
        ("roof",(102.,-40.,132.),(41.3,12.,81.2),104.,plan,{}),
        ("roof_plan",(41.10,12.43,196.0),(41.10,12.43,79.33),96.,plan,
         {"top":True,"levels":{"RF"},"no_site":True}),
        ("roof_crown",(53.4,-11.7,86.8),(40.,13.8,83.7),51.,detail,{}),
        ("corner_sw",(-58.,-73.3,46.4),(19.8,8.3,49.6),95.,full,{}),
        ("corner_ne",(113.1,77.4,77.9),(57.5,13.3,48.8),93.,full,{}),
        ("entry_office",(90.4,-18.6,20.),(76.15,1.65,16.6),27.,detail,{"at_grade":True}),
        ("entry_transfer",(24.2,-25.9,22.2),(24.6,.96,18.2),34.,detail,{"at_grade":True}),
        ("entry_transfer_detail",(24.30,-23.9,21.45),(24.30,.51,18.35),24.5,detail,
         {"at_grade":True}),
        ("patent_stair",(25.47,8.79,20.44),(24.75,2.92,16.20),14.5,detail,{"persp":True}),
        ("patent_guard_detail",(24.09,1.98,17.83),(25.03,5.78,17.61),16.4,detail,
         {"persp":True,"expose_metal_frame":True}),
        ("lobby_east",(77.84,2.53,15.76),(73.79,7.95,15.89),21.4,detail,{"persp":True}),
        ("high_recess",(63.9,-33.8,71.9),(57.2,1.58,65.6),39.,detail,{}),
        ("high_recess_section",(96.,-61.3,76.),(61.,5.,68.3),38.,detail,
         {"cut":("v",2.12),"levels":levels("L15","L19"),"no_site":True}),
        ("east_garden",(94.,-7.4,49.3),(71.58,8.63,47.05),22.8,detail,{}),
        ("lease_f16_north",(26.1,14.7,67.86),(23.5,24.28,67.91),16.8,detail,{"persp":True}),
        ("north_egress",(87.8,34.5,19.2),(74.65,19.6,15.92),24.,detail,{"at_grade":True}),
        ("south_same_view",(41.,-113.,15.85),(41.,8.2,49.9),39.,full,{"persp":True,"at_grade":True}),
        ("basement_parking",(34.7,10.6,12.15),(53.33,14.25,11.96),21.,detail,{"persp":True}),
        *[(f"floor_{l}",(41.4,12.8,LEVELS[l]+121.),(41.4,12.8,LEVELS[l]),96.,plan,
           {"levels":{l},"no_site":True,"top":True,"roof_lift":l=="RF"}) for l in ORDER],
    ]


def main():
    sha=hashlib.sha256(BLEND.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(BLEND),load_ui=False)
    s=bpy.context.scene
    s.view_settings.view_transform="Standard"
    s.world.color=(.63,.65,.65)
    s.display.shading.background_type="WORLD"
    s.display.shading.show_specular_highlight=True
    s.render.image_settings.color_mode="RGB"
    s.render.image_settings.compression=29
    s.render.resolution_percentage=100
    s.render.film_transparent=False
    all_objs=[o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"]
    fixture_context=bpy.data.objects.get("REFERENCE-FROZEN-OUTSIDE-PAD")
    spec=view_records()
    names=set(sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else set()
    records={}
    baseline={key:tuple(bpy.data.materials[key].diffuse_color) for key in ("floor","concrete","tile","wall","wood","fabric","equipment")}
    for name,eye,target,width,screen,options in spec:
        if names and name not in names:
            continue
        for obj in all_objs:
            show=selected(obj,options.get("levels",()),options.get("no_site",False))
            if options.get("at_grade") and (obj.get("level_id") in {"B1","B2"} or obj.get("feature")=="parking_ramps"):
                show=False
            if options.get("expose_metal_frame") and obj.get("feature")=="patent_guard_glass":
                show=False
            if options.get("roof_lift") and (obj.get("component_id","").startswith("RF-CROWN-") and obj.get("feature")!="roof_parapet" or obj.get("component_id","").endswith("HEADHOUSE-ROOF")):
                show=False
            obj.hide_render=not show
        if fixture_context:
            fixture_context.hide_render=bool(options.get("levels") or options.get("cut") or options.get("no_site"))
            fixture_context.hide_set(False)
        changes=[]
        cut=options.get("cut")
        if cut:
            for obj in all_objs:
                if obj.hide_render:
                    continue
                change=bisect(obj,*cut)
                if change is not None:
                    changes.append(change)
        configure(s,eye,target,width,screen,options.get("persp",False),options.get("top",False))
        s.display.shading.show_shadows=name=="roof_plan" or not options.get("top",False) and name not in {
            "interior","patent_stair","patent_guard_detail","lobby_east","lease_f16_north"
        }
        s.display.shading.show_object_outline=name=="entry_transfer_detail"
        s.display.shading.object_outline_color=(.24,.25,.25)
        bpy.data.materials["floor"].diffuse_color=(.47,.48,.48,1.) if name=="roof_plan" else baseline["floor"]
        s.render.filepath=str(DIR/(name+".png"))
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        for obj,current,original in changes:
            obj.data=original
            bpy.data.meshes.remove(current)
        records[name]={"camera_uvz_m":list(eye),"target_uvz_m":list(target),"dimensions":list(screen),
                       "cut":list(cut) if cut else None,"plan_view":bool(options.get("top")),
                       "patent_glass_hidden_for_frame_reading":bool(options.get("expose_metal_frame")),
                       "sha256":hashlib.sha256((DIR/(name+".png")).read_bytes()).hexdigest()}
        print(f"rendered {name} from {sha[:12]}",flush=True)
    metadata=DIR/"views.json"
    past={}
    if metadata.is_file():
        old=json.loads(metadata.read_text(encoding="utf-8"))
        if old["model_blend_sha256"]==sha:
            past=old["views"]
    past.update(records)
    metadata.write_text(json.dumps({"model_blend_sha256":sha,"views":past},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
