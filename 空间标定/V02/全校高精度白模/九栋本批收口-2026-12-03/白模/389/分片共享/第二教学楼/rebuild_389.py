"""Build the evidence-led 389 campus model from data and mesh constructors."""

import gzip
import json

import bpy
from mathutils import Vector

from plan_access_389 import approach, stair
from envelope_389 import build_level, podium, roof, slab
from fitout_389 import furnish
from geometry import BuildingMeshes, Geometry, collection
from interior_389 import boundary
from lift_389 import add_lift, lift_manifest
from layout_389 import (COURT_PLAN, Frame, GROUND, MAIN_ROOF, NAMES, NORTH_CORE, OUTLINE,
                        ROOM_SOURCE_ADD, UPPER_PLAN, UPPER_ROOF, floor_z, ring, room_rows, walk_to_room)
from plan_389 import SOURCE_PLAN, STAIRS, WEST_ENTRY_V, WEST_WALL, u, v, xy
from teaching_389 import lecture_circulation


def configure(scene, rig):
    scene.name="Teaching_Building_389"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.display.render_aa="16"
    scene.world=bpy.data.worlds.new("389 neutral ground")
    scene.world.color=(.81,.83,.86)
    shade=scene.display.shading
    shade.light="STUDIO"
    shade.studio_light="studio.sl"
    shade.background_type="WORLD"
    shade.color_type="MATERIAL"
    shade.show_shadows=True
    shade.show_cavity=True
    shade.cavity_type="BOTH"
    shade.cavity_valley_factor=.89
    shade.cavity_ridge_factor=1.09
    shade.curvature_valley_factor=.87
    shade.curvature_ridge_factor=1.11
    shade.show_object_outline=False
    scene.view_settings.view_transform="Standard"
    palette={
        "plaster":(.71,.71,.70),"pilaster":(.66,.66,.65),"stone":(.84,.84,.82),
        "court_masonry":(.64,.63,.60),
        "base":(.56,.55,.52),"window":(.36,.39,.40),"pane":(.53,.60,.64),
        "metal":(.44,.47,.47),"steel":(.51,.53,.54),"floor":(.78,.78,.76),
        "desk_surface":(.74,.72,.67),"upholstery":(.50,.52,.54),"cloth":(.57,.59,.61),
        "interior":(.87,.86,.83),"ceramic":(.91,.90,.88),"board":(.42,.48,.48),
        "screen":(.27,.31,.34),"lamp":(.98,.98,.96),"ground":(.68,.69,.66),
        "paving":(.74,.75,.73),"roof":(.66,.67,.66),"door":(.62,.62,.60),
    }
    for name, rgb in palette.items():
        if name not in rig.materials:
            rig.materials[name]=bpy.data.materials.new(name)
        rig.materials[name].diffuse_color=(*rgb,1.)
    glass=rig.materials["pane"]
    glass.use_nodes=True
    principled=glass.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value=(.76,.81,.84,1.)
    principled.inputs["Roughness"].default_value=.21
    principled.inputs["Alpha"].default_value=.28
    cam=bpy.data.cameras.new("389 campus overview")
    cam.type="ORTHO"
    cam.ortho_scale=100.
    cam.clip_end=300.
    obj=bpy.data.objects.new(cam.name,cam)
    rig.rig.objects.link(obj)
    anchor=Vector(rig.frame.xyz((36.,34.,17.25)))
    eye=Vector(rig.frame.xyz((96.,-55.,64.)))
    obj.location=eye
    obj.rotation_euler=(anchor-eye).to_track_quat("-Z","Y").to_euler()
    scene.camera=obj
    scene.render.resolution_x=1500
    scene.render.resolution_y=1000
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                area.spaces.active.clip_end=500.
                area.spaces.active.region_3d.view_perspective="CAMERA"


def terrain(rig,site):
    site_mesh=Geometry()
    site_mesh.push(site["site"]["vertices"],site["site"]["faces"])
    obj=rig.create("SITE-graded-surface",site_mesh,"site","ground",layer=rig.site,world=True,
                   walk="support",src=[rig.inputs["frozen_source_ids"][-1],"389-DESIGN"])
    obj.data.materials.append(rig.materials["paving"])
    for poly, material in zip(obj.data.polygons,site["site"]["groups"]):
        poly.material_index=int(material=="paving")
    mesh=bpy.data.meshes.new("Frozen ground beyond local patch")
    mesh.from_pydata(site["context"]["vertices"],[],site["context"]["faces"])
    mesh.update()
    mesh.materials.append(rig.materials["ground"])
    context=bpy.data.objects.new(mesh.name,mesh)
    rig.context.objects.link(context)


def storey_slab(rig,level,z):
    if level==7:
        geom=slab(UPPER_PLAN,[ring(NORTH_CORE)],z-.28,z)
    else:
        holes=[COURT_PLAN]
        if level>1:
            holes += [ring(bounds) for bounds,_,_ in STAIRS.values()]
        geom=slab(OUTLINE,holes,z-.27,z)
    sources=[SOURCE_PLAN,"389-DESIGN"] if level<=3 else ["389-DESIGN"]
    obj,points=rig.add(f"L{level}-slab",geom,"floor","floor",walk="support",src=sources)
    if level in (1,4,7):
        rig.add_checks(obj,points,[4])


def west_lobby(rig,z):
    column,ceiling,light,guard,panes,fixture=(Geometry() for _ in range(6))
    bounds=(u(613),u(788),v(759),v(503))
    a,b,c,d=bounds
    for px in (674,783):
        for py in (590,676):
            x,y=xy(px,py)
            column.chamfer_box(x-.29,x+.29,y-.28,y+.28,z,z+3.13,corner=.033)
    ceiling.box(a,b,c,d,z+3.12,z+3.30)
    for x in (a+.39,b-.37):
        ceiling.box(x-.071,x+.071,c+.29,d-.34,z+2.97,z+3.13)
    for j in range(4):
        for k in range(6):
            x=a+.98+(b-a-1.96)*j/3
            y=c+.96+(d-c-1.92)*k/5
            light.tube((x,y,z+3.096),(x,y,z+3.120),.087,16)
    guard.box(b-.19,b+.04,c,d,z,z+.92)
    guard.box(b-.23,b+.05,c,d,z+.909,z+.998)
    # Side panels leave the central sightline through the documented lobby to the court.
    for low,high in ((c+.19,WEST_ENTRY_V-1.66),(WEST_ENTRY_V+1.66,d-.18)):
        panes.box(b-.112,b-.093,low,high,z+1.03,z+2.69)
    for x,y in (xy(747,643),xy(705,718)):
        fixture.chamfer_box(x-.55,x+.55,y-.24,y+.24,z+.420,z+.477,corner=.043)
        for i in (-1,1):
            fixture.box(x+i*.41-.038,x+i*.41+.038,y-.185,y+.201,z,z+.428)
    ids=[]
    for suffix,geom,role,mat,walk in [("piers",column,"column","stone","obstacle"),
       ("coffer",ceiling,"ceiling","interior",None),("lights",light,"equipment","lamp",None),
       ("court-guard",guard,"rail","base","obstacle"),("side-glazing",panes,"window","pane","obstacle"),
       ("benches",fixture,"furniture","desk_surface","obstacle")]:
        tag=f"L1-LOBBY-{suffix}"
        rig.create(tag,geom,role,mat,room="L1-LOBBY",walk=walk,src=[SOURCE_PLAN,"SSSE-2023"])
        ids.append(tag)
    return {"id":"L1-LOBBY","level":"L1","name":"西入口大堂","use":"foyer","state":"documented",
            "geometry_state":"documented","sources":[SOURCE_PLAN,"SSSE-2023"],"fixture_ids":ids}


def path(frame,identifier,level,steps,clearance=.22):
    return {"id":identifier,"level":f"L{level}","clearance_m":clearance,
            "points":[frame.xyz(p) for p in steps]}


def generate(root):
    survey=json.loads((root/"campus_input.json").read_text(encoding="utf-8"))
    with gzip.open(root/"site_display.json.gz","rt",encoding="utf-8") as source:
        site=json.load(source)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    frame=Frame()
    scene=bpy.context.scene
    rig=BuildingMeshes(scene,frame,survey,"389")
    configure(scene,rig)
    terrain(rig,site)
    podium(rig)
    chain,ramps=approach(rig,site)
    entrance=[frame.xyz(p) for p in chain]
    routes=[path(frame,f"ramp_{name}",1,points,.24) for name,points in ramps]
    rooms,levels=[],[]
    for level in range(1,8):
        z=floor_z(level)
        next_z=UPPER_ROOF if level==7 else floor_z(level+1)
        ceiling=next_z-.27
        rig.active_floor=collection(rig.model, f"L{level}")
        storey_slab(rig,level,z)
        build_level(rig,level,z)
        add_lift(rig,level,z)
        levels.append({"id":f"L{level}","floor_z_m":z,"state":"inferred"})
        routes.append(path(frame,f"entry_to_L{level}",level,chain))
        rows=list(room_rows(level))
        for room,code,kind,count,source in rows:
            key=f"L{level}-{code}"
            follows=any(other.lo==room.hi and other.axis==room.axis and other.inward==room.inward and
                        other.wall==room.wall and other.depth==room.depth for other,*_ in rows)
            ids=[source, *ROOM_SOURCE_ADD.get(code, ())]
            boundary(rig,room,z,ceiling,key,kind,code,ids,follows)
            seats,fitted=furnish(rig,room,z,key,kind,count,ids,ceiling-z)
            room_record={"id":key,"level":f"L{level}","name":f"{code} {NAMES[kind]}","use":kind,
                         "state":"documented" if source!="389-DESIGN" else "inferred",
                         "geometry_state":"documented" if level<=3 else "inferred",
                         "sources":ids,"fixture_ids":fitted,"seat_count_model":seats,
                         "door_uv":room.xy(room.door,0.),"prototype_bay":room.bay}
            if key == "L3-301":
                room_record.update({"state": "inferred", "name": "301 办公试显", "fitout_scope": "2026 procurement plan symbols",
                    "fitout_state": "inferred", "model_seat_count_definition": "three task chairs; sofa separate",
                    "door_swing_source": "CCGP-389-301-PLAN-2026"})
            if any(item in ("ZWC-2026","JWB-2026") for item in ids) and count:
                room_record["seat_count_documented"]=count
            rooms.append(room_record)
            routes.append(path(frame,f"door_to_{key}",level,[(*p,z) for p in walk_to_room(room, level)],.18))
            if kind == "lecture_tiered":
                for number,local,clearance in lecture_circulation(room):
                    routes.append(path(frame,f"{key}_aisle_{number}",level,[(x,y,z+h) for x,y,h in local],clearance))
        if level==1:
            rooms.append(west_lobby(rig,z))
        if level<6:
            for key in STAIRS:
                if key != "main":
                    stair(rig,level,z,next_z,key)
        if level<7:
            flight=stair(rig,level,z,next_z,"main")
            chain=[*chain,*flight[1:]]
    roof(rig)
    footprint={"type":"Polygon","coordinates":[[frame.xy(*p) for p in UPPER_PLAN]]}
    model={**{k:survey[k] for k in ("part_id","entity_id","geometry_revision")},
           "name":"第二教学楼（389栋，原地环大楼）","scene":scene.name,"collection":"Campus_Model",
           "model_period":"2023改造后，106以2026同室活动照复核","access_lift_review":lift_manifest(),"levels":levels,"rooms":rooms,"paths":routes,
           "control_points":rig.verify_points,"site_contacts":site["contacts"],"site_surface_component_ids":["SITE-graded-surface"],
           "design_ground_outline":site["design_ground_outline"],"site_replacement_outline":site["replacement_outline"],
           "entry_approach":{"side":"west","threshold_world_xyz":frame.xyz((WEST_WALL,WEST_ENTRY_V,GROUND)),
                             "plan_evidence":SOURCE_PLAN,"state":"documented",
                             "route_world_xyz":entrance},
           "design_display_elevations_m":{"ground_floor":GROUND,"main_roof":MAIN_ROOF,"partial_upper_roof":UPPER_ROOF,
                                        "partial_seventh_floor":floor_z(7),"max_parapet":UPPER_ROOF+.677},
           "geometry_design_variant":{"status":"photo_estimated","revision":"000289-V02-389-REBUILD-R03-106-ACCESS-LIFT-301-CLOSURE-CANDIDATE",
                "frozen_area_m2":survey["frozen_plan_area_m2"],"design_area_m2":site["design_area_m2"],
                "frozen_overlap_m2":site["frozen_overlap_m2"],"partial_seventh_floor":"inferred",
                "upper_display_outline":footprint,"west_entry_compass_state":"documented",
                "first_three_floor_plan":SOURCE_PLAN}}
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/"model.blend"),compress=True)
    (root/"model.json").write_text(json.dumps(model,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
