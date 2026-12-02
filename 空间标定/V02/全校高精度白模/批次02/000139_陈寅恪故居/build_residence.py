"""Build the editable Chen Yinke Former Residence scene and independent review views."""

from __future__ import annotations

import argparse
import gzip
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

FOLDER=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(FOLDER))

from metric_geometry import Builder, MeshBuffer, materials
from residence_dimensions import (BASE, CELLAR_STAIR, CONTEXT, COORDS, DOOR_X, EAST, EAVE, L0, L1, L2,
                                  NORTH, PORCH_FOOT, PORCH_N, RIDGE, SPIRAL, STATUE, STATUE_FACING, STUDY, world)
from residence_furnishings import furnishings
from residence_roof_site import detached, grounds, roof, stairs
from residence_structure import measured_partitions, outer_walls, portal, slabs
from residence_sculpture import indoor, outdoor


LEVELS={"B1":L0,"L1":L1,"L2":L2}
SCENE_NAME="陈寅恪故居 309 · 高精度白模"


def read_site():
    with gzip.open(FOLDER/"site_model_input.json.gz","rt",encoding="utf-8") as stream:
        return json.load(stream)


def settings(scene):
    scene.render.engine="BLENDER_WORKBENCH"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.render.resolution_percentage=100
    scene.render.film_transparent=False
    scene.display.render_aa="32"
    s=scene.display.shading
    s.light="STUDIO"
    s.studio_light="paint.sl"
    s.color_type="MATERIAL"
    s.show_shadows=True
    s.show_cavity=True
    s.cavity_type="BOTH"
    s.curvature_ridge_factor=1.37
    s.curvature_valley_factor=1.16
    s.cavity_ridge_factor=1.22
    s.cavity_valley_factor=1.14
    s.shadow_intensity=.468
    s.background_type="WORLD"
    if scene.world is None:
        scene.world=bpy.data.worlds.new("309 模型白背景")
    scene.world.color=(.83,.852,.864)
    scene.view_settings.view_transform="Standard"
    scene.display.shadow_shift=.14


def xyz(p):
    return (*world(*p[:2]),p[2])


def camera(scene,key,pos,target,ortho=None,lens=35,folder=None):
    data=bpy.data.cameras.new(key)
    obj=bpy.data.objects.new(key,data)
    (folder if folder is not None else scene.collection).objects.link(obj)
    obj.location=xyz(pos)
    obj.rotation_euler=(Vector(xyz(target))-obj.location).to_track_quat("-Z","Y").to_euler()
    data.clip_start=.035
    data.clip_end=360.
    if ortho:
        data.type="ORTHO"
        data.ortho_scale=ortho
    else:
        data.lens=lens
    return obj


def establish_views(site):
    southern_y=-6.29
    base_views={
        "north":((.8,44.8,27.0),(.8,6.,27.0),31.9,40),
        "south":((-.8,-40.,26.8),(-.8,southern_y,26.8),32.8,40),
        "east":((51.,1.67,26.85),(8.4,1.67,26.85),20.2,40),
        "west":((-46.,.29,26.65),(-8.3,.29,26.65),23.9,40),
        "exterior":((28.4,32.9,36.5),(.47,3.02,26.0),40.7,32),
        "south_corner":((22.4,-24.7,33.1),(3.1,-3.5,26.1),31.2,32),
        "wall_site":((21.6,12.57,25.58),(2.,6.1,23.56),22.97,33),
        "north_portal":((10.72,13.62,25.01),(3.6,6.62,24.4),None,27),
        "white_road_east":((35.9,12.2,24.8),(10.42,8.67,23.4),None,25),
        "white_road_west":((-25.95,13.16,23.12),(-5.7,8.6,24.52),None,23),
        "interior":((4.61,4.6,L1+1.60),(3.901,-1.49,L1+1.60),None,23),
        "main_stair":((3.62,4.41,L1+1.40),(-.67,4.19,L1+1.82),None,22),
        "secondary_stair":((-5.25,2.6,L1+1.34),(-6.88,4.62,L1+2.14),None,17),
        "east_fireplace":((8.53,-1.26,L1+1.42),(10.08,1.49,L1+1.12),None,18),
        "bedroom":((10.83,4.55,L2+1.56),(7.58,-.34,L2+.91),None,22),
        "living_room":((2.03,-1.52,L2+1.48),(4.98,.89,L2+1.21),None,21),
        "study":((6.95,-4.81,L2+1.47),(10.34,-4.22,L2+1.33),None,24),
        "classroom":((.197,-3.45,L2+1.47),(-5.78,-4.66,L2+1.21),None,21),
        "manuscript_gallery":((-.085,2.53,L2+1.53),(-3.08,-.82,L2+1.18),None,20),
        "cellar":((-8.05,-3.298,L0+1.61),(-3.89,-2.67,L0+1.03),None,20),
        "indoor_bust":((4.07,.67,L1+1.72),(3.82,-1.57,L1+1.55),None,45),
    }
    h=site["statue_ground_z_m"]+.047
    c,s=math.cos(STATUE_FACING),math.sin(STATUE_FACING)

    def statue_point(p):
        x,y,z=p
        return (STATUE[0]+c*x-s*y, STATUE[1]+s*x+c*y, h+z)

    sculpt_views={
        "statue_front":((0.,3.48,1.17),(0,.021,.762),46),
        "statue_threequarter":((2.71,2.92,1.31),(0.,.01,.731),50),
        "statue_profile":((-3.77,.24,1.21),(.02,.013,.715),49),
        "statue_back":((.95,-2.82,1.31),(0.,-.06,.744),42),
        "statue_face":((.418,.91,1.345),(.028,.026,1.30),67),
        "statue_face_front":((0.,.942,1.345),(.019,.030,1.297),66),
        "statue_face_profile":((-.936,.012,1.330),(.019,-.023,1.297),66),
    }
    for key,(p,q,f) in sculpt_views.items():
        base_views[key]=(statue_point(p),statue_point(q),None,f)
    return base_views


def plaques(builder):
    m=MeshBuffer()
    x=DOOR_X-1.43
    m.box(x-.135,x+.13,NORTH-.022,NORTH+.048,L1+.98,L1+2.72,"frame")
    m.box(DOOR_X+1.27,DOOR_X+1.65,NORTH-.021,NORTH+.027,L1+2.26,L1+2.42,"post")
    builder.emit("ENTRY-PLAQUE-BOARDS","北门右侧竖匾、左上旧门牌",m,"equipment",("CY-01","CY-02","CY-03"),
                 "documented","L1",group="外壳")
    fonts=[Path("C:/Windows/Fonts/simkai.ttf"),Path("C:/Windows/Fonts/msyh.ttc"),Path("C:/Windows/Fonts/simsun.ttc")]
    font=next((p for p in fonts if p.exists()),None)
    if font is None:
        return
    fs=bpy.data.fonts.load(str(font),check_existing=True)
    readable=MeshBuffer()
    dep=bpy.context.evaluated_depsgraph_get()
    for index,glyph in enumerate("陳寅恪故居"):
        data=bpy.data.curves.new(f"竖匾{index}","FONT")
        data.body=glyph
        data.font=fs
        data.size=.209
        data.extrude=.0045
        data.bevel_depth=.0015
        data.align_x="CENTER"
        obj=bpy.data.objects.new("书法基本字形",data)
        builder.scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        e=obj.evaluated_get(dep)
        g=e.to_mesh()
        pts=[(x-a.co.x,L1+2.467-index*.301+a.co.y,NORTH+.052+a.co.z) for a in g.vertices]
        if pts:
            readable.add([(a,c,b) for a,b,c in pts],[tuple(reversed(p.vertices[:])) for p in g.polygons],"ivory")
        e.to_mesh_clear()
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.curves.remove(data)
    if readable.faces:
        builder.emit("ENTRY-PLAQUE-GLYPHS","陈寅恪故居·汉字形体浮雕近似",readable,"equipment",("CY-01","CY-03"),
                     "photo_estimated","L1",group="外壳")
    bpy.data.fonts.remove(fs)


def floors_and_control(builder):
    for name,index in (("NORTH-1",1),("SOUTH-ARCHES",3),("EAST-1",0),("ROOF-CHIMNEYS",1),
                       ("ENTRY-STAIRS",2),("NORTH-PORCH-DECK",4),("STAIR-PRIMARY-TREADS",2)):
        builder.control(name,index)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name=SCENE_NAME
    settings(scene)
    site=read_site()
    scene["project_crs"]="EPSG:32649"
    scene["world_origin_json"]=json.dumps(CONTEXT["coordinates"]["origin_v01"],ensure_ascii=False)
    scene["part_id"]=CONTEXT["part_id"]
    scene["geometry_status"]="RESIDENCE309-SURVEY-PREVIEW-01 / review_pending_display_hypothesis"
    scene["vertical_datum"]="EGM2008 / campus display datum"
    builder=Builder(scene,CONTEXT,{"transformation":COORDS},materials())
    outer_walls(builder)
    measured_partitions(builder)
    slabs(builder,site)
    portal(builder)
    stairs(builder,site)
    roof(builder)
    grounds(builder,site)
    detached(builder,site)
    furnishings(builder,site)
    plaques(builder)
    outdoor(builder,site["statue_ground_z_m"])
    indoor(builder)
    floors_and_control(builder)
    model=builder.records
    model.update({field:CONTEXT[field] for field in ("part_id","entity_id","geometry_revision")})
    model.update({"scene":SCENE_NAME,"collection":"Campus_Model",
                  "site_contacts":[{"id":p["id"],"xyz":xyz(p["xyz"])} for p in site["site_contacts"]],
                  "levels":[{"id":key,"floor_z_m":value,"state":"inferred"} for key,value in LEVELS.items()],
                  "display_geometry_revision":STUDY["candidate_id"],
                  "display_scope":"photo-constrained survey guide preview",
                  "layout_measurements_approved":False,"surveyed_height_m":None,"surveyed_foundation_m":None,
                  "source_model_notes":{"previous_gba_candidate_m":6.794,"current_l1_l2_ridge_z_m":[L1,L2,RIDGE],
                                        "relative_ridge_above_approach_m":RIDGE-PORCH_FOOT},
                  "outline_reference_comparison":STUDY["statistics"],
                  "road_connections":site["road_connections"],
                  "site_patch_outer_geojson":site["site_patch_outer_geojson"],
                  "maximum_white_road_profile_grade_fraction":site["maximum_white_road_profile_grade_fraction"],
                  "display_earthworks_m3":site["display_earthworks_m3"]})
    (FOLDER/"model.json").write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    shots=bpy.data.collections.new("验收机位")
    scene.collection.children.link(shots)
    for key,args in establish_views(site).items():
        c=camera(scene,key,*args,folder=shots)
        if key=="exterior":
            scene.camera=c
    bpy.context.preferences.filepaths.save_version=0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.region_3d.view_perspective="CAMERA"
    bpy.ops.wm.save_as_mainfile(filepath=str(FOLDER/"model.blend"),compress=True)
    print(json.dumps({"components":len(builder.objects),"rooms":len(model["rooms"]),"levels":list(LEVELS)},ensure_ascii=False))


def sliced(obj,key,planes):
    mesh=bmesh.new()
    mesh.from_mesh(obj.data)
    for co,norm in planes:
        if not mesh.faces:
            break
        hit=bmesh.ops.bisect_plane(mesh,geom=[*mesh.verts,*mesh.edges,*mesh.faces],dist=.00006,plane_co=co,plane_no=norm,
                                   clear_outer=False,clear_inner=True)
        edges=[e for e in hit.get("geom_cut",[]) if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if 2<len(edges)<2400:
            bmesh.ops.holes_fill(mesh,edges=edges,sides=0)
    if not mesh.faces:
        mesh.free()
        return None
    target=bpy.data.meshes.new(key+" · "+obj.name)
    for mat in obj.data.materials:
        target.materials.append(mat)
    mesh.to_mesh(target)
    mesh.free()
    return bpy.data.objects.new(key+" · "+obj.name,target)


def diagnostic(which):
    active=bpy.data.scenes.new("诊断图 / "+which)
    settings(active)
    collection=bpy.data.collections["Campus_Model"]
    if which=="secondary_stair":
        sx,sy,r=SPIRAL
        planes=[(xyz((sx-1.78,0,0)),(*COORDS["u"],0)),(xyz((sx+1.6,0,0)),(-COORDS["u"][0],-COORDS["u"][1],0)),
                (xyz((0,sy+1.35,0)),(-COORDS["v"][0],-COORDS["v"][1],0)),
                (xyz((0,sy+.32,0)),(*COORDS["v"],0)),((0,0,L1-.29),(0,0,1)),((0,0,L2+1.34),(0,0,-1))]
        for obj in collection.all_objects:
            if obj.get("component_id","").startswith("STAIR-SECONDARY"):
                active.collection.objects.link(obj)
            elif obj.type=="MESH" and obj.get("component_id") in {"FLOOR-L1","FLOOR-L2","NORTH-1","NORTH-2",
                                                                  "NORTH-1-OPENINGS","NORTH-2-OPENINGS","L2-SERVICE"}:
                dest=sliced(obj,which,planes)
                if dest:
                    active.collection.objects.link(dest)
        active.camera=camera(active,which,(sx+5.9,sy-8.0,L1+4.94),(sx,sy,L1+2.07),6.57)
        return active
    if which=="section":
        N=(*COORDS["v"],0)
        plane_co=xyz((0.,-2.65,BASE))
        for obj in collection.all_objects:
            if obj.get("component_group") in {"北草坪纪念像","庭院接地"} or obj.type!="MESH":
                continue
            extent=[(v.co-Vector(plane_co)).dot(Vector(N)) for v in obj.data.vertices]
            if min(extent)>0:
                active.collection.objects.link(obj)
            elif max(extent)>0:
                piece=sliced(obj,which,[(plane_co,N)])
                if piece:
                    active.collection.objects.link(piece)
        active.camera=camera(active,which,(15.6,-41.9,35.5),(.3,.4,25.24),30.9)
        return active
    level=which.split("_",1)[1]
    z=LEVELS[level]
    if level=="B1":
        focus=(-7.4,-3.15)
        size=13.4
    elif level=="L1":
        focus=(-2.69,-.77)
        size=34.8
    else:
        focus=(-1.25,-.27)
        size=31.5
    for obj in collection.all_objects:
        if obj.type!="MESH" or obj.get("role")=="ceiling":
            continue
        key=obj.get("component_id","")
        roles={"wall","door","window","stair","rail"}
        if obj.get("model_level") != level and (obj.get("role") not in roles or key not in {"STAIR-PRIMARY-TREADS","STAIR-SECONDARY-TREADS"}):
            continue
        if obj.get("role") not in roles:
            active.collection.objects.link(obj)
            continue
        if level=="B1" and key=="B1-OUTSIDE-STAIR":
            active.collection.objects.link(obj)
            continue
        if not any(z-.30<=v.co.z<=z+1.19 for v in obj.data.vertices):
            continue
        mesh=sliced(obj,which,[((0,0,z-.29),(0,0,1)),((0,0,z+1.18),(0,0,-1))])
        if mesh:
            active.collection.objects.link(mesh)
    active.camera=camera(active,which,(focus[0],focus[1]-6.8,z+36.2),(*focus,z+.23),size)
    return active


def render(names):
    bpy.ops.wm.open_mainfile(filepath=str(FOLDER/"model.blend"),load_ui=False)
    base=bpy.data.scenes[SCENE_NAME]
    out=FOLDER/"visual"
    out.mkdir(exist_ok=True)
    directions={
        "north":((-2.72,47.,26.80),(-2.72,6.,26.80),35.8),
        "south":((-2.72,-46.,26.80),(-2.72,-6.,26.80),35.8),
        "east":((54.,.55,26.80),(7.,.55,26.80),22.66),
        "west":((-51.,.55,26.80),(-9.,.55,26.80),22.66),
    }
    selected=names or [*establish_views(read_site()),"section","floor_B1","floor_L1","floor_L2",
                       *("site_"+key for key in directions)]
    for key in selected:
        active=diagnostic(key) if key in {"section","secondary_stair"} or key.startswith("floor_") else base
        temporarily_hidden=[]
        if active==base:
            camera_key=key[5:] if key.startswith("site_") else key
            active.camera=bpy.data.objects[camera_key]
        if key in directions:
            active.camera=camera(active,"纯立面 "+key,*directions[key])
            for obj in list(bpy.data.collections["Campus_Model"].all_objects):
                if obj is None:
                    continue
                if obj.get("model_level")=="B1" or obj.get("component_group") in {"庭院接地","北草坪纪念像"}:
                    temporarily_hidden.append((obj,obj.hide_render))
                    obj.hide_render=True
        if key=="wall_site":
            # This review camera stays in the render process. The saved building remains read-only.
            active.camera=camera(active,"柱脚与白路接缝近视",(13.9,15.0,PORCH_FOOT+1.54),
                                 (2.18,7.05,PORCH_FOOT+1.08),lens=29)
        s=active.display.shading
        s.curvature_ridge_factor=.78 if key.startswith("statue_") or key=="indoor_bust" else 1.37
        s.curvature_valley_factor=.93 if key.startswith("statue_") or key=="indoor_bust" else 1.16
        bpy.context.window.scene=active
        active.render.resolution_x=1536 if key in {"north","south"} else (1480 if key in {"exterior","section","statue_face"} else 1280)
        active.render.resolution_y=766 if key in {"north","south"} else (1000 if key in {"exterior","section","statue_face"} else 871)
        active.render.filepath=str(out/(key+".png"))
        try:
            bpy.ops.render.render(write_still=True,scene=active.name)
        finally:
            for obj,hidden in temporarily_hidden:
                obj.hide_render=hidden
        print("VIEW",key,flush=True)
        if active!=base:
            bpy.context.window.scene=base
            bpy.data.scenes.remove(active)


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument("action",choices=("build","render"))
    arg.add_argument("--views",nargs="*")
    cfg=arg.parse_args(sys.argv[sys.argv.index("--")+1:])
    if cfg.action=="build":
        build()
    else:
        render(cfg.views)
