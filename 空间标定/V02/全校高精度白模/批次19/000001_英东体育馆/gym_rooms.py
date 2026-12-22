"""Room-specific wall layout and interior circulation for the two 302 wings."""
from __future__ import annotations

import math

from mesh_tools import Geometry
from gym_shell import HALL, cut, roof_z

L1,L2=16.60,20.20
DESIGN=("NEW-PLAN","CAD-24")
TEAM=("TEAM-21","NEW-PLAN")


def slab_rectangle(m,key,x,y,z,layer,sources):
    return m.box(key,(*x,*y,z-.21,z),"floor","plaster",layer,sources,walk="support")


def floors(m):
    slab_rectangle(m,"302-A-COURT-SUBFLOOR",(-18.195,18.195),(-15.45,15.45),L1-.027,"L1",HALL)
    m.box("302-A-COURT-FINISH",(-18.195,18.195,-15.449,15.449,16.560,L1),
          "floor","court","L1",HALL,walk="support",state="photo_estimated")
    for side,s,inner,outer in [("E",1,23.24,28.58),("W",-1,23.17,28.60)]:
        x=tuple(sorted((s*18.195,s*30.15)))
        hole=tuple(sorted((s*inner,s*outer)))
        ys=(-9.22,-4.48) if s>0 else (-9.42,-4.56)
        slab_rectangle(m,f"302-L1-{side}-SLAB",x,(-15.450,15.450),L1,"L1",DESIGN)
        slab_rectangle(m,f"302-L2-{side}-SLAB-S",x,(-15.450,ys[0]),L2,"L2",DESIGN)
        slab_rectangle(m,f"302-L2-{side}-SLAB-N",x,(ys[1],15.450),L2,"L2",DESIGN)
        for label,a,b in [("RIGHT",x[0],hole[0]),("LEFT",hole[1],x[1])]:
            slab_rectangle(m,f"302-L2-{side}-SLAB-{label}",(a,b),ys,L2,"L2",DESIGN)
        m.control(f"302-L2-{side}-SLAB-N",6)
        header=Geometry()
        for y in ys:
            header.box(x[0]+.06,x[1]-.06,y-.117,y+.117,19.88,20.05)
        m.save_mesh(f"302-L2-{side}-SLAB-HEADERS",header,"floor_edge","base","L2",DESIGN)
    shape=Geometry()
    shape.slab(m.design["volume_roofs"]["north"]["polygon_uv_m"],16.35,L1)
    m.save_mesh("302-B-FLOOR",shape,"floor","plaster","L1",DESIGN,walk="support")
    m.control("302-B-FLOOR",11)


def division(m,name,axis,at,span,level,centres,*,sources=DESIGN,top=None,locs=None,open_mask=()):
    z=L1 if level=="L1" else L2
    limit=top or (19.99 if level=="L1" else 25.39)
    cuts=[cut(q,w,z,z+2.195) for q,w,*_ in centres]
    m.wall(name,axis,at,span,(z,limit),.145,cuts+list(open_mask),level,sources,material="plaster")
    for i,(slot,door_def) in enumerate(zip(cuts,centres),1):
        _,_,*extra=door_def
        opening,hinge=(extra+[1,0])[:2] if extra else (1,0)
        m.door(f"{name}-D{i}",axis,at,slot,level,sources,into=opening,hinge=hinge,shade="wood")
    # Low impact-resistant skirting stops at each threshold.
    stripes=Geometry()
    a0,a1=span
    spans=[(a0+.012,a1-.012)]
    for a,b,_,_ in cuts:
        newer=[]
        for l,r in spans:
            if a>=r or b<=l:
                newer.append((l,r))
            else:
                if a-.02>l:
                    newer.append((l,a-.02))
                if b+.02<r:
                    newer.append((b+.02,r))
        spans=newer
    for a,b in spans:
        for n0,n1 in [(at-.101,at-.065),(at+.065,at+.101)]:
            m.bar(stripes,axis,a,b,n0,n1,z+.01,z+.151)
    m.save_mesh(name+"-SKIRT",stripes,"base_trim","base",level,sources)


def court_sides(m):
    upper=m.design["hall_program"]["upper_short_end_observation_windows"]
    lower=m.design["rooms"][0]["doors_uv_m"]
    for side,s in [("W",-1),("E",1)]:
        u=s*18.19
        related=HALL if s>0 else (*HALL,"TEAM-21")
        windows=[(*pair,21.60,22.89) for pair in upper["east_v_panels" if s>0 else "west_v_panels"]]
        if s<0:
            windows.append((7.25,10.12,17.72,19.32))
        doors=[(p[1],p[2]) for p in lower if abs(p[0]-u)<.02]
        apertures=[cut(x,w,L1,19.11) for x,w in doors]
        name=f"302-A-{side}-INNER-STRUCTURE"
        m.wall(name,"v",u,(-15.252,15.252),(L1-.08,28.41),.345,windows+apertures,"L1",related,material="plaster",
               state="photo_estimated")
        for i,(a,b,z0,z1) in enumerate(windows):
            room="L1-W-TEAM" if s<0 and i==len(windows)-1 else None
            win=f"302-A-{side}-OBS-{i+1:02d}"
            m.window(win,"v",u-.016*s,(a,b,z0,z1),6 if room else 5,"L1",related,
                     sill=(u-.181*s,-s),room=room,state="documented" if room else "photo_estimated")
            if room:
                m.fixture_ids[room].append(win+"-F")
        for i,slot in enumerate(apertures,1):
            m.door(f"302-A-{side}-ACCESS-{i:02d}","v",u,slot,"L1",related,leaves=2,into=s,state="photo_estimated")
        closure=Geometry()
        a,b=sorted((u-.130,u+.130))
        closure.wall_prism("v",a,b,[(-15.245,28.34),(15.245,28.34),
                 (15.245,roof_z(15.245)-.115),(.1,roof_z(.1)-.120),(-15.245,roof_z(-15.245)-.115)])
        m.save_mesh(f"302-A-{side}-ATTIC-GABLE",closure,"wall","plaster","roof",related,state="photo_estimated")
        # Structural wall pilasters inside the clear court and the wing.
        collars=Geometry()
        for v in (-14.75,-8.45,-2.20,4.11,10.91,14.77):
            x0,x1=sorted((u,u-s*.294))
            collars.box(x0,x1,v-.158,v+.158,L1,25.37)
            collars.box(x0-.018,x1+.018,v-.205,v+.205,25.37,26.14)
        m.save_mesh(f"302-A-{side}-INSET-PIERS",collars,"column","plaster","L1",related,state="photo_estimated")
        # High supply-air duct spans the visible clear wall above the second-level windows.
        openings=[(float(v)-.140,float(v)+.140,23.93,24.214) for v in [k*.96-12.48 for k in range(27)]]
        duct=f"302-A-{side}-AIR-BAND"
        m.wall(duct,"v",s*17.56,(-13.6,13.6),(23.59,24.63),.445,openings,"hall_high",HALL,
               material="plaster",state="photo_estimated")
        lips,throats=Geometry(),Geometry()
        for a,b,z0,z1 in openings:
            t,h=(a+b)*.5,(z0+z1)*.5
            face=s*(17.56-.241)
            inner=s*(17.56-.052)
            n=18
            outer=[(face,t+math.cos(math.tau*k/n)*.152,h+math.sin(math.tau*k/n)*.152) for k in range(n)]
            gap=[(face,t+math.cos(math.tau*k/n)*.105,h+math.sin(math.tau*k/n)*.105) for k in range(n)]
            inside=[(inner,y,z) for _,y,z in gap]
            i=len(lips.vertices)
            lips.add(outer+gap,[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)])
            throats.add(gap+inside,[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)])
        m.save_mesh(duct+"-RIMS",lips,"air_outlets","coping","hall_high",HALL,state="photo_estimated",room="L1-HALL")
        m.save_mesh(duct+"-BORES",throats,"air_outlets","frame","hall_high",HALL,state="photo_estimated",room="L1-HALL")
    tracks=Geometry()
    for v in (-14.98,14.98):
        for a,b in [(-16.8,-1.2),(1.2,16.8)]:
            tracks.tube((a,v,23.67),(b,v,23.67),.075,12)
            for x in [a+.2,(a+b)*.5,b-.2]:
                tracks.tube((x,v,23.68),(x,v+(.24 if v>0 else -.24),23.85),.035,8)
    m.save_mesh("302-A-BASELINE-AIR-DUCTS",tracks,"air_equipment","frame","hall_high",HALL,state="photo_estimated",room="L1-HALL")


def build_partitions(m):
    division(m,"302-L1-E-CORRIDOR","v",21.12,(-9.43,15.1),"L1",
             [(-6.83,1.32,1,1),(-1.02,1.40,1,1),(4.77,1.26,1,0),(11.32,1.32,1,1)])
    for i,v in enumerate((-9.43,-4.22,2.04,8.43),1):
        division(m,f"302-L1-E-CROSS-{i}","u",v,(21.13,29.99),"L1",[])
    division(m,"302-L1-W-CORRIDOR","v",-21.16,(-9.64,5.53),"L1",
             [(-6.76,1.36,-1,1),(-.46,1.38,-1,1),(4.51,1.37,-1,0)])
    for i,v in enumerate((-9.64,-4.32,3.61),1):
        division(m,f"302-L1-W-CROSS-{i}","u",v,(-29.99,-21.15),"L1",[])
    division(m,"302-L1-TEAM-FRONT","u",5.53,(-29.98,-18.2),"L1",[(-20.00,1.38,1,1)],sources=TEAM)
    division(m,"302-L1-TEAM-REAR","u",11.16,(-25.80,-18.2),"L1",[(-23.10,1.22,1,0)],sources=TEAM)
    division(m,"302-L1-TEAM-LOCKER","v",-25.80,(5.53,15.20),"L1",
             [(7.49,1.16,-1,0),(12.61,1.16,-1,1)],sources=TEAM)
    division(m,"302-L1-TEAM-WET","u",10.29,(-29.98,-25.80),"L1",[(-27.91,1.13,1,0)],sources=TEAM)
    for suffix,s,x,center in [("E",1,2.65,20.48),("W",-1,-2.86,20.03)]:
        division(m,f"302-L1-B-{suffix}-SIDE","v",x,(17.13,23.24),"L1",[(center,1.25,s,0)],top=20.065)
        limits=(2.65,8.54) if s>0 else (-9.005,-2.86)
        division(m,f"302-L1-B-{suffix}-RETURN","u",17.13,limits,"L1",[],top=20.065)
    for suffix,s,lo,hi,entry_u in [
        ("E",1,-9.43,-4.22,22.06),("W",-1,-9.64,-4.32,-22.42)
    ]:
        span=tuple(sorted((s*18.285,s*29.986)))
        division(m,f"302-L2-{suffix}-SOUTH-USAGE","u",lo,span,"L2",[(entry_u,1.30,-1,0)])
        division(m,f"302-L2-{suffix}-NORTH-USAGE","u",hi,span,"L2",[(entry_u,1.66,1,1)])


def inside_stairs(m):
    returns={}
    for key,s,b0,b1,outer,ystart,yhigh,door in [
        ("E",1,23.24,26.66,28.58,(-9.16,-7.03),(-6.86,-4.57),-6.83),
        ("W",-1,23.17,26.61,28.60,(-9.37,-7.13),(-6.89,-4.67),-6.76),
    ]:
        x0,x1,x2=s*b0,s*b1,s*outer
        ref=("NEW-PLAN","CAD-24","INT-26-PP")
        low=f"302-IN-{key}-LOW"
        high=f"302-IN-{key}-HIGH"
        m.stair_flight(low,"u",x0,x1,ystart,L1,18.40,11,"L1",ref,room=f"L1-{key}-STAIR")
        m.stair_flight(high,"u",x1,x0,yhigh,18.40,L2,11,"L1",ref,room=f"L1-{key}-STAIR")
        m.box(f"302-IN-{key}-MID",(*sorted((x1,x2)),ystart[0],yhigh[1],18.18,18.40),
              "landing","stone","L1",ref,walk="support",room=f"L1-{key}-STAIR")
        posts=Geometry()
        line=x2-s*.085
        posts.tube((line,ystart[0]+.04,19.44),(line,yhigh[1]-.04,19.44),.037)
        for k in range(8):
            y=ystart[0]+.08+(yhigh[1]-ystart[0]-.16)*k/7
            posts.tube((line,y,18.41),(line,y,19.44),.019,8)
        rim=outer-.015
        r=s*rim
        for v in (ystart[0]-.045,yhigh[1]+.035):
            posts.tube((s*(b0+.10),v,21.24),(r,v,21.24),.034)
            for u in [b0+.10,b0+1.0,b0+2.0,b0+3.1,b0+4.2,rim]:
                posts.tube((s*u,v,L2+.027),(s*u,v,21.24),.019,8)
        posts.tube((r,ystart[0]-.045,21.24),(r,yhigh[1]+.035,21.24),.034)
        for y in (ystart[0]+.1,-8.1,-7.2,-6.2,-5.3,yhigh[1]-.07):
            posts.tube((r,y,L2+.027),(r,y,21.24),.019,8)
        m.save_mesh(f"302-IN-{key}-LANDING-GUARDS",posts,"rail","steel","L2",ref,walk="obstacle",room=f"L2-{key}-STAIR")
        start_y=sum(ystart)*.5
        end_y=sum(yhigh)*.5
        top_u=s*(b0-.44)
        middle=s*(b1+.85)
        room_u=22.05 if key=="E" else -22.42
        boundary=-4.22 if key=="E" else -4.32
        route=[(s*19.63,door,L1),(s*22.12,door,L1),(s*(b0-.31),start_y,L1)]
        route+=m.walk_profiles[low]+[(middle,start_y,18.40),(middle,end_y,18.40)]
        route+=m.walk_profiles[high]+[(top_u,end_y,L2),(room_u,boundary-.26,L2),(room_u,boundary+.63,L2),(room_u,4.7,L2)]
        returns[key]=route
    return returns


def wing_ceilings(m):
    for side,s,z in [("E",1,25.49),("W",-1,25.56)]:
        girders,hangers,fixtures=Geometry(),Geometry(),Geometry()
        a,b=sorted((s*18.28,s*30.005))
        soffit=z-.219
        for v in (-14.9,-10.6,-6.4,-2.1,2.2,6.5,10.8,14.8):
            girders.box(a,b,v-.137,v+.137,soffit-.422,soffit+.025)
        for x in (s*21.22,s*26.92):
            girders.box(x-.092,x+.092,-15.28,15.28,soffit-.194,soffit+.024)
            for v in (-12.41,-8.68,-4.35,-.08,4.28,8.58,12.78):
                hangers.box(x-.136,x+.136,v-.627,v+.627,soffit-.312,soffit-.147)
                fixtures.box(x-.103,x+.103,v-.590,v+.590,soffit-.333,soffit-.308)
        src=("INT-16-PP","INT-26-PP","NEW-PLAN") if s>0 else ("NEW-PLAN",)
        section=f"302-L2-{side}-SOFFIT"
        m.save_mesh(section+"-CAST-BEAMS",girders,"ceiling_beam","plaster","roof",src,state="photo_estimated" if s>0 else "inferred")
        m.save_mesh(section+"-LIGHT-CASINGS",hangers,"light_fixture","steel","roof",src)
        m.save_mesh(section+"-LIGHTS",fixtures,"light_fixture","light","roof",src)


def build_rooms(m):
    floors(m)
    court_sides(m)
    build_partitions(m)
    wing_ceilings(m)
    return inside_stairs(m)



