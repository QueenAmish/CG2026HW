"""Build the editable 302 Yingdong Gymnasium and save the corresponding campus contract."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))

from mesh_tools import Geometry, Model
from gym_shell import build_envelope
from gym_site import build_site
from gym_rooms import build_rooms
from gym_fitout import build_fitout


def json_write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")


def json_read(path):
    return json.loads(path.read_text(encoding="utf8"))


def rear_ramp(m,site):
    x0,x1=-1.17,1.17
    v0,v1=23.53,26.06
    z0,z1=16.60,site.height(0,v1)
    a=[(x0,v0,z0-.18),(x1,v0,z0-.18),(x1,v1,z1-.18),(x0,v1,z1-.18)]
    b=[(x0,v0,z0),(x1,v0,z0),(x1,v1,z1),(x0,v1,z1)]
    shape=Geometry()
    shape.extrude(a,b)
    m.save_mesh("302-B-NORTH-RAMP",shape,"site_access","stone","stairs",("CAD-24","NEW-PLAN"),walk="support")
    return z0,z1,v0,v1


def side_emergency_step(m,site):
    u=14.45
    outer,inner=18.2,16.24
    grade=site.height(u,outer)
    sources=("VID-23","VID-25","NEW-PLAN")
    m.stair_flight("302-B-NE-EGRESS-RUN","v",outer,inner,(u-1.18,u+1.18),grade,16.60,3,"stairs",sources,rails=False)
    m.box("302-B-NE-EGRESS-LANDING",(u-1.22,u+1.22,15.38,inner,16.365,16.60),
          "landing","stone","stairs",sources,walk="support")


def subfloor_supports(m,site):
    footing,pads=Geometry(),Geometry()
    for u in (-28.8,-18.23,-11.9,-3.05,3.05,11.9,18.23,28.8):
        for v in (-13.8,-8.2,-2.52,3.04,8.61,13.78):
            h=site.height(u,v)
            pads.box(u-.39,u+.39,v-.37,v+.37,h-.242,min(16.339,h+.099))
            footing.box(u-.212,u+.212,v-.24,v+.24,h-.143,16.405 if abs(u)>18.19 else 16.374)
    for side in (-1,1):
        for u in (side*5.8,side*1.88):
            h=site.height(u,21.10)
            pads.box(u-.31,u+.31,20.72,21.48,h-.225,min(16.352,h+.100))
            footing.box(u-.199,u+.199,20.89,21.31,h-.096,16.365)
    m.save_mesh("302-L1-FOOTING-PADS",pads,"foundation","stone","L1",("NEW-PLAN","FZ-V01"))
    m.save_mesh("302-L1-SLAB-SUPPORTS",footing,"foundation","base","L1",("NEW-PLAN","FZ-V01"))


def paths(m,site,outdoor,indoor,rear):
    L1,L2=16.60,20.20

    def to_south(side):
        if side=="E":
            ground=[(6.95,-45.1),(8.50,-39.7),(8.62,-33.7),(9.20,-26.95),(20.17,-23.76),
                    (22.,-21.52),(22.,-19.14)]
            u=22.
        else:
            ground=[(6.95,-45.1),(-8.70,-40.),(-10.14,-34.0),(-11.70,-28.3),(-21.25,-24.62),
                    (-22.03,-21.41),(-22.03,-18.90)]
            u=-22.03
        tr=[site.point(*p) for p in ground]
        tr.extend(m.walk_profiles[f"302-ENTRY-{side}-RUN"])
        tr.extend([(u,-16.38,L1),(u,-15.39,L1),(u,-13.69,L1)])
        return tr

    z0,z1,a,b=rear
    out=[]
    def add(key,level,points,clearance=.23):
        out.append({"id":key,"level":level,"clearance_m":clearance,
                    "points":[[round(v,7) for v in m.wp(p)] for p in points],
                    "local_waypoints_uvz":[[round(v,6) for v in p] for p in points]})
    entry_e=to_south("E")
    entry_w=to_south("W")
    add("ENTRY_E_TO_COURT","L1",entry_e+[(22.,-11.65,L1),(19.31,-11.65,L1),(17.01,-11.65,L1),(15.48,-10.86,L1)])
    add("ENTRY_W_TO_COURT","L1",entry_w+[(-22.03,-11.63,L1),(-19.19,-11.63,L1),(-17.0,-11.63,L1),(-15.49,-10.88,L1)])
    east_hall=[(19.63,-12.65,L1),(19.63,-9.10,L1)]
    west_hall=[(-19.63,-12.64,L1),(-19.63,-9.27,L1)]
    add("ENTRY_E_TO_L2_PINGPONG","L2",entry_e+east_hall+indoor["E"])
    add("ENTRY_W_TO_L2_TRAINING","L2",entry_w+west_hall+indoor["W"])
    add("ENTRY_W_TO_TEAM","L1",entry_w+west_hall+[(-19.63,-6.76,L1),(-19.69,1.07,L1),(-20.00,4.99,L1),(-20.0,5.68,L1),(-19.6,8.05,L1)])
    for side,s,way in [("E",1,[(36.51,-17.51),(34.69,-12.45)]),("W",-1,[(-33.68,-17.30),(-32.85,-12.09)])]:
        prefix=[site.point(*p) for p in way]
        add(f"SIDE_{side}_TO_L2","L2",prefix+outdoor[side],.22)
    north=[site.point(*p) for p in [(12.1,35.95),(11.75,32.1),(8.1,29.1),(4.0,26.93),(0.,26.35)]]
    x=(a+b)*.5
    add("NORTH_SERVICE_TO_HALL","L1",north+[(0,b-.10,z1+(z0-z1)*.10/(b-a)),(0,x,(z0+z1)*.5),
                                          (0,23.60,z0-.006),(0,22.92,L1),(0,17.15,L1),
                                          (0,15.11,L1),(0,13.48,L1)],.22)
    egress=[site.point(14.45,20.49),site.point(14.45,18.30)]
    egress+=m.walk_profiles["302-B-NE-EGRESS-RUN"]
    egress+=[(14.45,15.71,L1),(14.45,14.47,L1)]
    add("NE_SIDE_EXIT","L1",egress,.22)
    return out


def room_probes(m):
    rows=[]
    zlevels={"L1":16.60,"L2":20.20}
    for room in m.design["rooms"]:
        if room["use"]=="circulation" or not room.get("doors_uv_m"):
            continue
        u0,u1,v0,v1=room["uv_box_m"]
        for x,y,w in room["doors_uv_m"][:1]:
            axis="v" if min(abs(x-u0),abs(x-u1))<.27 else "u"
            z=zlevels[room["level"]]
            dl=.37 if "FOY" not in room["id"] else .22
            offset=(dl,0) if axis=="v" else (0,dl)
            rows.append({
                "room":room["id"],"center_uvz":[x,y,z],"width_m":w,"axis":axis,
                "start_xyz":list(m.wp((x-offset[0],y-offset[1],z))),
                "end_xyz":list(m.wp((x+offset[0],y+offset[1],z))),
            })
    return rows


def metadata(m,site,routes):
    rooms=[]
    for r in m.design["rooms"]:
        ids=m.fixture_ids[r["id"]]
        if not ids and r["use"]!="circulation":
            raise ValueError(f"Fixture geometry missing for {r['id']}")
        rooms.append({
            "id":r["id"],"level":r["level"],"name":r["name"],"use":r["use"],
            "state":r["location_state"],"use_fact_state":r["use_state"],
            "source_ids":r["source_ids"],"uv_box_m":r["uv_box_m"],
            "fixture_ids":ids,
        })
    contacts=[]
    for k,item in enumerate(m.design["site"]["points"],1):
        u,v=item["uv_m"]
        if not site.u[0]<u<site.u[-1] or not site.v[0]<v<site.v[-1]:
            continue
        xyz=m.wp(site.point(u,v))
        # For the under-stair local reference the sampling ray starts at the finished ground, below the landing.
        if item["name"]=="北副翼出口":
            v=26.40
            xyz=m.wp(site.point(0.,v))
        contacts.append({"id":f"302-SITE-{k:02d}","name":item["name"],"xyz":[round(d,7) for d in xyz],
                         "source_ids":["CAD-24","FZ-V01","NEW-PLAN"],"state":"inferred"})
    info=m.inputs
    return {
        "part_id":info["part_id"],"entity_id":info["entity_id"],"geometry_revision":info["geometry_revision"],
        "design_revision":m.design["proposal_geometry_revision"],"scene":m.scene.name,"collection":"Campus_Model",
        "coordinates":info["coordinates"],"levels":m.design["levels"],"rooms":rooms,
        "control_points":m.controls,"paths":routes,"site_contacts":contacts,"room_threshold_checks":room_probes(m),
        "world_axis_anchor_m":m.origin,"axis_rotation_from_east_deg":m.design["axis_rotation_from_east_deg"],
        "frozen_reference":m.design["outline_metrics"],
        "capacity":{"documented_fixed_seats":None,"designed_fixed_seats":0,"existing_reference":"活动座凳和无看台主厅见 VID-25、INT-25-W及HIST-1988。"},
        "minimum_floor_access_points":8,
        "records":["开工与补证记录.json","场地挖填与剖面.json"],
    }


def set_default_view(m):
    root=bpy.data.collections.new("Review_Context")
    m.scene.collection.children.link(root)
    world=bpy.data.worlds.new("302 Neutral Studio")
    m.scene.world=world
    world.color=(.77,.79,.775)
    dc=bpy.data.cameras.new("302 Camera")
    cam=bpy.data.objects.new("302 Camera",dc)
    root.objects.link(cam)
    cam.location=m.wp((72.,-96.,61.))
    direction=Vector(m.wp((0.,-3.,19.55)))-cam.location
    cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    dc.lens=34
    dc.clip_end=350
    m.scene.camera=cam
    m.scene.render.engine="BLENDER_WORKBENCH"
    m.scene.display.shading.color_type="MATERIAL"
    m.scene.display.shading.light="STUDIO"
    m.scene.display.shading.cavity_type="BOTH"
    m.scene.display.shading.show_cavity=True
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=="VIEW_3D":
                region=a.spaces.active.region_3d
                region.view_location=m.wp((0.,-1.,19.4))
                region.view_distance=77.
                region.view_rotation=direction.to_track_quat("-Z","Y")
                a.spaces.active.shading.color_type="MATERIAL"


def build(out_dir:Path):
    timer=time.perf_counter()
    inputs=json_read(out_dir/"campus_input.json")
    design=json_read(out_dir/"建模骨架.json")
    with gzip.open(out_dir/"terrain_input.json.gz","rt",encoding="utf8") as f:
        terrain=json.load(f)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type="NONE"
    m=Model(inputs,design)
    site,_,outdoor=build_site(m,terrain)
    rear=rear_ramp(m,site)
    side_emergency_step(m,site)
    subfloor_supports(m,site)
    print("302 display site seconds",round(time.perf_counter()-timer,2),flush=True)
    build_envelope(m,site)
    print("302 envelope seconds",round(time.perf_counter()-timer,2),flush=True)
    indoor=build_rooms(m)
    build_fitout(m)
    set_default_view(m)
    routes=paths(m,site,outdoor,indoor,rear)
    scene_meta=metadata(m,site,routes)
    bpy.context.view_layer.update()
    destination=out_dir/"model.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True)
    json_write(out_dir/"model.json",scene_meta)
    json_write(out_dir/"场地挖填与剖面.json",site.profile())
    value={
        "part_id":inputs["part_id"],"generation_seconds":round(time.perf_counter()-timer,3),
        "component_count":len(m.objects),"room_count":len(scene_meta["rooms"]),
        "blend_sha256":hashlib.sha256(destination.read_bytes()).hexdigest(),
        "input_sha256":{key:hashlib.sha256((out_dir/key).read_bytes()).hexdigest()
                          for key in ("campus_input.json","terrain_input.json.gz","建模骨架.json","evidence.json")},
    }
    json_write(out_dir/"制作记录.json",value)
    print(json.dumps(value,ensure_ascii=False))


if __name__=="__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("output_directory",type=Path)
    options=arg.parse_args(sys.argv[sys.argv.index("--")+1:])
    build(options.output_directory.resolve())

