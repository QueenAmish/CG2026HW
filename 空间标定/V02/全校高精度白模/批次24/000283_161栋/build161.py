"""Build the 161 dormitory from the documented plan and its own distinct facade evidence.

Blender --background --factory-startup --python build161.py -- [output directory]
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))

from facade161 import SOUTH,arcade,balcony_row,endwall,entrance,middle
from geom161 import Assembly,Form,rect_grid
from roof161 import lift_bank,roof
from rooms161 import commons,suite,wall
from sitecore161 import Core,foundation


def storeys(data):
    z=data["slabs"]
    return [z["entry_z"]]+[z["entry_z"]+z["ground_floor_rise"]+z["typical_floor_rise"]*i
                            for i in range(12)]


def partition(m,key,lid,x,a,b,z,top,opening=None):
    cuts=[] if not opening else [(opening[0],opening[1],z,z+2.12)]
    wall(m,key,(a,b),(x-.103,x+.103),z,top,cuts,axis="YZ",level=lid,
         group="Room partitions",feature="interior_partitions")


def wings_for(data):
    wings={}
    for entry in data["wings_typical_bays"]:
        start=entry["x0"]
        pitch=(entry["x1"]-start)/entry["count"]
        wings[entry["name"]]=[(start+pitch*i,start+pitch*(i+1)) for i in range(entry["count"])]
    return wings


def ground_program(m,z,ceil,west,east,cores,ramp,north_path):
    lid="L1"
    config=m.design["entry"]
    entry=config["glazed_door_center_x"]
    room_a=west[-2][1]
    room_b=east[1][0]
    w,e=west[-1][1],east[0][0]
    a,b=config["porch_span_x"]
    m.box("L1-S-PORCH-DECK","floor",a-.009,b+.009,-config["canopy_projection_m"],0.,
                z-.235,z,"paving",level=lid,group="South entry",walk="support",sources=SOUTH,
                feature="entry_threshold_platform")
    entrance(m,z,ceil)
    middle(m,lid,z,ceil,w,e,first=True)
    arcade(m,z,ceil,m.design["arcade"]["column_centres_x"])
    m.route("north_arcade_to_L1",lid,north_path+[(64.40,18.48,z),(64.40,15.55,z),(64.40,11.96,z),
                                               (63.9,11.45,z),(63.9,9.57,z)],.19)
    m.route("south_road_to_L1",lid,ramp+[(entry,2.66,z),(59.10,2.66,z),(59.10,8.2,z),
                                        (59.10,9.57,z),(62.04,9.57,z)],.23)
    for x,bays,wing in ((room_a,west[:-1],"west"),(room_b,east[1:],"east")):
        partition(m,f"{lid}-GROUND-LOBBY-DIV-{wing}",lid,x,0,8.49,z,ceil)
        for i,(s,t) in enumerate(bays):
            if i:
                partition(m,f"L1-S-{wing}-DIV-{i:02d}",lid,s,.254,8.396,z,ceil)
            suite(m,lid,z,ceil,s,t,"S",f"{wing[0].upper()}{i+1:02d}",
                  accessible=wing=="west" and i in (9,10))
        balcony_row(m,lid,z,ceil,"S",wing,bays)
    # Main accessible suite. Keep the center walkway clear from the hall to the balcony.
    u0,u1=west[10]
    key=u1-.89
    m.route("L1-ACCESSIBLE-SUITE-INTERIOR","L1",
            [(key,9.57,z),(key,8.50,z),(key,7.76,z),(u0+2.48,6.5,z),
             (u0+2.34,5.45,z),(u0+2.21,3.78,z),(u0+1.96,3.12,z),
             (u0+1.12,2.20,z),(u0+1.12,1.55,z),(u0+1.12,1.13,z)],.18)
    public=[
        (west[0][0],west[1][1],"janitor"),(west[2][0],west[3][1],"equipment"),
        (cores[0].x1,west[7][1],"study"),(west[8][0],west[10][1],"lounge"),
        (west[11][0],w,"bike"),(e,east[1][1],"study"),
        (east[2][0],east[3][1],"laundry"),(east[4][0],cores[2].x0,"janitor"),
        (cores[2].x1,east[9][1],"lounge"),(east[10][0],east[-1][1],"equipment"),
    ]
    dividers={round(edge,4) for c in (cores[0],cores[2]) for edge in (c.x0,c.x1)}
    for j,(a,b,use) in enumerate(public):
        for x in (a,b):
            if round(x,4) not in dividers and .32<x<120.82:
                partition(m,f"L1-N-PUBLIC-DIV-{x:.3f}",lid,x,10.746,15.41,z,ceil)
                dividers.add(round(x,4))
        commons(m,lid,z,ceil,f"L1-N-PUBLIC-{j+1:02d}",a,b,10.65,15.55,"N",use)
    for p,q,k in ((room_a,config["porch_span_x"][0],"W"),
                  (config["porch_span_x"][1],room_b,"E")):
        if q-p>.008:
            wall(m,f"L1-S-PORCH-SHOULDER-{k}",(p,q),(-.093,.098),z,ceil,
                 mat="brick",level=lid,group="South entry",sources=SOUTH)


def typical_program(m,lid,index,z,ceil,west,east,cores):
    w,e=west[-1][1],east[0][0]
    middle(m,lid,z,ceil,w,e)
    for wing,bays,shaft in (("west",west,cores[0]),("east",east,cores[2])):
        for side in ("N","S"):
            a,b=(10.753,18.888) if side=="N" else (.257,8.394)
            for i,(s,t) in enumerate(bays):
                in_core=side=="N" and s>=shaft.x0-.003 and t<=shaft.x1+.003
                at_interface=side=="N" and abs(s-shaft.x1)<.001
                if i and not in_core and not at_interface:
                    partition(m,f"{lid}-{side}-{wing}-DIV-{i:02d}",lid,s,a,b,z,ceil)
                if not in_core:
                    suite(m,lid,z,ceil,s,t,side,f"{wing[0].upper()}{i+1:02d}")
            balcony_row(m,lid,z,ceil,side,wing,bays,shaft if side=="N" else None)
    central=cores[1]
    for a,b,program,tag in ((w,central.x0,"laundry" if index in (1,2,8,12) else "study","W"),
                            (central.x1,e,"janitor" if index%3 else "equipment","E")):
        commons(m,lid,z,ceil,f"{lid}-S-CENTRAL-SERVICE-{tag}",a,b,.74,8.50,"S",program)
    partition(m,f"{lid}-S-CENTRE-DIV-W",lid,w,.54,8.395,z,ceil)
    partition(m,f"{lid}-S-CENTRE-DIV-E",lid,e,.54,8.395,z,ceil)
    partition(m,f"{lid}-S-GALLERY-DIV",lid,central.x0,.57,3.898,z,ceil,(2.0,3.24))
    partition(m,f"{lid}-S-SERVICE-DIV",lid,central.x1,.56,3.898,z,ceil)
    m.room(lid+"-FACADE-MAINTENANCE",lid,"Maintenance circulation behind southern center windows",
           "circulation",[central.x0,central.x1,.64,3.9])
    for j,station in enumerate((w,e)):
        partition(m,f"{lid}-N-MIDDLE-WING-END-{j}",lid,station,10.75,18.25,z,ceil)
    for c in (cores[0],cores[2]):
        for j,x in enumerate((c.x0,c.x1)):
            partition(m,f"{lid}-{c.key}-BALCONY-SEPARATION-{j}",lid,x,15.43,18.89,z,ceil)
    m.room(lid+"-NORTH-LIGHT-LOBBY",lid,"Window and lift maintenance gallery",
           "circulation",[w,e,16.73,18.15])
    m.route(lid+"-NORTH-LIGHT-LOBBY-ACCESS",lid,[(64.38,9.57,z),(64.38,12.88,z),
            (64.38,15.88,z),(64.38,17.12,z)],.25)


def main(root):
    m=Assembly(root)
    d=m.design
    L,W=d["length_m"],d["width_m"]
    levels=storeys(d)
    R=d["slabs"]["main_roof_z"]
    F=[*levels,R]
    wings=wings_for(d)
    west,east=wings["west"],wings["east"]
    cores=(Core("WEST-STAIR",west[4][0],west[5][1],10.65,15.35,"N"),
           Core("CENTRAL-STAIR",61.22,70.68,4.0,8.5,"S"),
           Core("EAST-STAIR",east[6][0],east[7][1],10.65,15.35,"N"))
    shafts=[(60.12,62.72,13.31,16.61),(65.05,67.69,13.31,16.61),
            (69.96,72.59,13.31,16.61)]
    ramp,north=foundation(m,L,W,F[0])
    m.meta["north_shared_approach"]={"world_xyz":tuple(m.xyz(north[0])),
                                    "unmodified_context_boundary_v_m":23.0}
    for ix,z in enumerate(F):
        lid=f"L{ix+1}" if ix<13 else "RF"
        first=ix==0
        service=lid=="RF"
        level_use="roof_plant_maintenance" if service else ("main_entry_and_housing" if first else "dormitory")
        m.levels.append({"id":lid,"floor_z_m":round(z,4),"state":"inferred",
                         "level_use":level_use,"source_ids":["S161-fit"] if service else ["S161-permit","S161-fit"]})
        holes=[] if first else [c.stair_void for c in cores]
        if not first:
            holes.extend((a+.127,b-.127,c+.118,v-.112) for a,b,c,v in shafts)
        slab=rect_grid((.022,L-.022,0,W),holes,z-.238,z,"XY","floor")
        m.add(lid+"-STRUCTURAL-SLAB","floor",slab,level=lid,group="Floor decks",walk="support",
              feature="floor_deck_with_core_openings")
        if service:
            break
        ceiling=F[ix+1]-.238
        if first:
            ground_program(m,z,ceiling,west,east,cores,ramp,north)
        else:
            typical_program(m,lid,ix,z,ceiling,west,east,cores)
        for side,u in (("W",0.),("E",L)):
            endwall(m,lid,z,F[ix+1],u,side)
        for c in cores:
            c.shaft_walls(m,lid,z,ceiling)
            target=f"L{ix+2}" if ix<12 else "RF"
            points=c.run(m,lid,z,F[ix+1],target)
            if target=="RF":
                if c.key=="CENTRAL-STAIR":
                    points.extend([(c.door[0],7.15,R),(58.1,7.15,R),(56.28,7.15,R)])
                else:
                    u=14.2 if c.key=="WEST-STAIR" else 96.1
                    points.extend([(c.door[0],14.36,R),(u,14.36,R),(u-.71,14.36,R)])
            elif c.key=="CENTRAL-STAIR":
                points.extend([(c.door[0],9.57,F[ix+1]),(58.89,9.57,F[ix+1])])
            else:
                points.extend([(c.door[0],9.57,F[ix+1]),(c.door[0]+1.16,9.57,F[ix+1])])
            m.route(f"{lid}-{c.key}-to-{target}",target,points,.20)
        lift_bank(m,lid,z,ceiling,shafts)
        m.room(lid+"-CORRIDOR",lid,"Cross-wing corridor","corridor",[.267,L-.266,8.5,10.65])
        m.route(lid+"-CORRIDOR-SPINE",lid,[(.68,9.57,z),(cores[0].door[0],9.57,z),
                (cores[1].door[0],9.57,z),(cores[2].door[0],9.57,z),(L-.68,9.57,z)],.24)
        lights=Form()
        for x in range(5,120,6):
            lights.box(x-.63,x+.63,9.34,9.72,ceiling-.064,ceiling,"equipment")
        m.add(lid+"-OVERHEAD-STRIP-LIGHTS","equipment",lights,level=lid,group="Services",
              feature="corridor_luminaires")
    roof(m,R,L,W,shafts)
    for comp,index in (("L1-STRUCTURAL-SLAB",0),("L1-S-PORCH-DECK",6),("L9-E-END-WALL",10),
                       ("RF-CENTRAL-HEADHOUSE-ROOF",6),("L8-N-west-BALCONY-MASONRY",12)):
        m.anchor(comp,index)
    m.meta["candidate_heights_m"]={"state":"inferred","display_FFL":F[0],
                                    "wing_main_roof":R,"wing_parapet":R+1.0,
                                    "centre_penthouse_roof":R+3.1,"peak_roof_plant":R+3.82,
                                    "finished_height_m":None,"plan_licensed_ground_floors":13}
    m.meta["stair_core_bounds_uv_m"]={c.key:[c.x0,c.x1,c.y0,c.y1] for c in cores}
    m.meta["interior_representatives"]={"first_floor_accessible_suite":"L1-S-W11",
                                        "typical_doctoral_dormitory":"L6-S-W08"}
    m.finalize()


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path,nargs="?",default=ROOT)
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    main(args.root.resolve())

