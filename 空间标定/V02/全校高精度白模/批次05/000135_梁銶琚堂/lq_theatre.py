"""Raked stalls, stepped balcony, 1,443 physical seats and operational stage."""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon, box

from lq_common import (BAL1, BAL12, FRONT, L1, L2, LIGHT_SOURCES, PLAN, STAGE, STAIRS_SOURCES, add_box,
                       face_strip, pieces, prism, rail, shifted, slope_slab, stair_strip, tube, turned)


STAIRS1 = np.asarray(PLAN["auditorium"]["L1"]["row_u_preview_m"],dtype=float)
STAIRS2 = np.asarray(PLAN["auditorium"]["L2"]["row_u_preview_m"],dtype=float)
BACK_L1 = 20.19
SIDE_STALLS = 15.06
BALCONY_HALFWIDTH = 14.91
STAGE_EDGE = -13.45
STAGE_BACK = -24.12
STAGE_FIRST = -11.81
AUD_LEVELS={"L1":STAIRS1,"L2":STAIRS2}
BANK_EDGES=((-13.95,-7.2),(-6.,6.),(7.2,13.95))
AISLE_Y=6.60
WALK_SIDE=14.43
HOLES=(box(8.53,-9.74,12.03,-7.46),box(8.53,7.46,12.03,9.74))
UPPER_ACCESS_START=20.85
UPPER_ACCESS_END=16.78
TECH_WALK=(-25.51,11.3,-15.7,13.25)


def seat_numbers(count,level):
    centre=22 if count>=38 or level=="L2" else (20 if count>=34 else 18)
    sides=count-centre
    return sides//2,centre,sides-sides//2


def curve(y,level):
    return (.54 if level=="L1" else .37)*(y/14.0)**2


def row_strip(start,end,lo,hi,level):
    marks=np.linspace(lo,hi,max(3,round((hi-lo)*1.4)+1))
    return Polygon([(start-curve(t,level),float(t)) for t in marks]+
                   [(end-curve(t,level),float(t)) for t in marks[::-1]])


def raked_height(x):
    return float(np.interp(x,[-13.22,-11.07,13.87,14.66,20.5],[FRONT,FRONT,L1-.062,L1,L1]))


def stalls_floor(hall):
    refs=("LQ-SEAT18","LQ-ROUTE18","LQ-STAGE24","LQ-PROJECT")
    deck=hall.component("auditorium.stalls.raked_walk_surface","floor",refs,level="L1",walk="support",group="stalls_floor")
    base=box(STAGE_EDGE,-SIDE_STALLS,-11.06,SIDE_STALLS)
    for y in (-7.18,7.18):
        base=base.difference(box(STAGE_EDGE,y-.81,STAGE_FIRST,y+.81))
    for g in pieces(base):
        deck("floor",prism(g,FRONT-.28,FRONT))
    for a,b in ((-11.06,-10.2),(-10.2,3.1),(3.1,4.40),(4.40,13.87),(13.87,14.66)):
        footprint=row_strip(a,b,-SIDE_STALLS,SIDE_STALLS,"L1")
        if a==-11.06:
            footprint=footprint.intersection(box(-11.06,-SIDE_STALLS,20.3,SIDE_STALLS))
        for g in pieces(footprint):
            deck("floor",slope_slab(g,lambda x,y:raked_height(x+curve(y,"L1")),.22))
    tail=row_strip(14.66,BACK_L1+.62,-SIDE_STALLS,SIDE_STALLS,"L1").intersection(box(12,-SIDE_STALLS,BACK_L1+.44,SIDE_STALLS))
    for g in pieces(tail):
        deck("floor",prism(g,L1-.24,L1))
    seats=hall.component("auditorium.stalls.row_platforms","floor",refs,level="L1",walk="support",group="stalls_floor")
    for k,u in enumerate(STAIRS1,1):
        z=raked_height(u)+.048
        for vmin,vmax in BANK_EDGES:
            edge=row_strip(u-.39,u+.40,vmin-.045,vmax+.047,"L1")
            seats("floor",prism(edge,z-.16,z))
            nose=row_strip(u-.407,u-.391,vmin+.01,vmax-.01,"L1")
            seats("risers",prism(nose,z-.029,z-.003))
    hall.anchor("auditorium.stalls.raked_walk_surface")


def balcony_floor(hall):
    refs=("LQ-SEAT18","LQ-FACILITY26","LQ-BALC24")
    deck=hall.component("auditorium.balcony.treads","floor",refs,level="L2",walk="support",group="balcony_deck")
    for k,u in enumerate(STAIRS2,1):
        z=BAL1+(k-1)*(BAL12-BAL1)/11.
        start=u-.455 if k>1 else u-.64
        end=u+.455 if k<12 else u+.64
        profile=row_strip(start,end,-BALCONY_HALFWIDTH,BALCONY_HALFWIDTH,"L2")
        for hole in HOLES:
            profile=profile.difference(hole)
        for g in pieces(profile):
            deck("floor",prism(g,z-.245,z))
        for v in (-AISLE_Y,AISLE_Y):
            strip=row_strip(start+.018,start+.043,v-.51,v+.51,"L2")
            deck("trim",prism(strip,z-.018,z-.002))
    nose=hall.component("auditorium.balcony.front_nose","rail",refs,level="L2",walk="obstacle",group="balcony_deck")
    xy=[(STAIRS2[0]-.65-curve(t,"L2"),float(t)) for t in np.linspace(-BALCONY_HALFWIDTH,BALCONY_HALFWIDTH,71)]
    trim=row_strip(STAIRS2[0]-.81,STAIRS2[0]-.61,-BALCONY_HALFWIDTH,BALCONY_HALFWIDTH,"L2")
    nose("lining",prism(trim,BAL1-.64,BAL1+.52))
    for z in (BAL1-.61,BAL1-.37,BAL1+.54):
        nose("trim",tube([(*p,z) for p in xy],.035,10))
    nose("metal",tube([(*p,BAL1+1.025) for p in xy],.043,12))
    for p in xy[::2]:
        nose("metal",tube([(*p,BAL1+.51),(*p,BAL1+1.025)],.021,9))
    rear=hall.component("auditorium.balcony.rear_concourse","floor",refs,level="L2",walk="support",group="balcony_deck")
    for b in pieces(row_strip(STAIRS2[-1]+.639,18.37,-BALCONY_HALFWIDTH,BALCONY_HALFWIDTH,"L2").intersection(box(14.5,-14.91,19.1,14.91))):
        # The side stair openings are left as complete editable voids.
        for g in pieces(b.intersection(box(14.3,-13.74,19.2,13.74))):
            rear("floor",prism(g,BAL12-.28,BAL12))
        for g in pieces(b.intersection(box(14.24,-14.92,UPPER_ACCESS_END,14.92))):
            for outside in (box(14.1,-14.92,19.,-13.74),box(14.1,13.74,19.,14.92)):
                for h in pieces(g.intersection(outside)):
                    rear("floor",prism(h,BAL12-.28,BAL12))
    for sign in (-1,1):
        tag="south" if sign<0 else "north"
        strip=hall.component("auditorium.balcony.access."+tag,"stair",STAIRS_SOURCES,level="L2",walk="support",group="balcony_deck")
        low,high=sign*14.43-.66,sign*14.43+.66
        steps=stair_strip(strip,"x",UPPER_ACCESS_START,UPPER_ACCESS_END,(low,high),L2,BAL12,13,"floor",.31)
        side=hall.component("auditorium.balcony.access_rail."+tag,"rail",STAIRS_SOURCES,level="L2",walk="obstacle",group="balcony_deck")
        # Handrail on the building-side edge. The other side has the slab edge and guard continuation.
        y=sign*14.97
        rail(side,[(UPPER_ACCESS_START,y,L2),(18.81,y,(L2+BAL12)*.5),(UPPER_ACCESS_END,y,BAL12)],.84)
        hall.stairs.append(dict(id="balcony.access."+tag,steps=len(steps),z0=L2,z1=BAL12))
        y=sign*14.39
        hall.path("L2-access-"+tag,"L2",[(21.02,y,L2),*[(x,y,z) for x,_,z in steps],(16.73,y,BAL12),(16.80,sign*12.825,BAL12),(17.11,sign*10.70,BAL12)],.155)
        center=sign*8.60
        interior=hall.component("auditorium.balcony.local_stair."+tag,"stair",STAIRS_SOURCES,level="L2",walk="support",group="balcony_deck")
        for j in range(5):
            q,p=8.53+j*.70,8.53+(j+1)*.70
            height=BAL1+(.54+j*.188)
            p=min(p,12.03)
            add_box(interior,"floor",q,center-1.14,p,center+1.14,height-.24,height,0.)
        hand=hall.component("auditorium.balcony.local_stair_rail."+tag,"rail",refs,level="L2",walk="obstacle",group="balcony_deck")
        y=center+sign*1.00
        rail(hand,[(8.62,y,BAL1+.54),(10.09,y,BAL1+.925),(11.9,y,BAL1+1.292)],.79)
        hall.stairs.append(dict(id="balcony.local_stair."+tag,steps=5,z0=BAL1+.54,z1=BAL1+1.292))
    hall.anchor("auditorium.balcony.treads")


def seat_asset(hall):
    parts=[]
    put=lambda m,g:parts.append((m,g))
    for sign in (-1,1):
        y=sign*.217
        add_box(put,"seat_metal",-.115,y-.034,.229,y+.034,0.,.021,.007)
        add_box(put,"seat_shell",-.083,y-.031,.199,y+.031,.019,.485,.014)
        add_box(put,"seat_metal",.13,y-.017,.172,y+.016,.43,.666,.006)
        add_box(put,"seat_shell",-.245,y-.047,.218,y+.047,.65,.704,.024)
        add_box(put,"seat_pad",-.249,y-.044,.172,y+.044,.686,.726,.018)
    # A folded seat pan clears the row when no spectator is present.
    pan=Polygon([(-.098,.535),(-.03,.547),(.173,.476),(.215,.421),(.186,.394),(-.005,.451),(-.13,.507)])
    face_strip(put,"seat_shell","y",0.,pan,.394)
    pad=Polygon([(-.128,.519),(-.121,.564),(-.084,.600),(-.015,.603),(.152,.549),(.195,.501),(.173,.477),(-.03,.526)])
    face_strip(put,"seat_pad","y",0.,pad,.381)
    back=Polygon([(.152,.454),(.257,.428),(.325,.841),(.313,.946),(.267,1.032),(.207,1.071),(.143,1.034),(.142,.825)])
    face_strip(put,"seat_shell","y",0.,back,.466)
    cushion=Polygon([(.154,.496),(.199,.510),(.232,.824),(.220,.972),(.193,1.050),(.158,1.073),(.111,1.036),(.104,.931),(.101,.681)])
    face_strip(put,"seat_pad","y",0.,cushion,.435)
    add_box(put,"metal",.292,-.083,.311,.083,.82,.873,.011)
    add_box(put,"trim",.308,-.063,.313,.063,.832,.861,.003)
    hall.instances_group("AUDIT-2024-FOLD",parts)


def install_seats(hall):
    seat_asset(hall)
    for level,room in (("L1","L1-AUD"),("L2","L2-BALCONY")):
        row_counts=PLAN["auditorium"][level]["row_counts_preview"]
        n=0
        for row,(u,count) in enumerate(zip(AUD_LEVELS[level],row_counts,strict=True),1):
            z=raked_height(float(u))+.048 if level=="L1" else BAL1+(row-1)*(BAL12-BAL1)/11.
            for index,((y0,y1),bank,m) in enumerate(zip(BANK_EDGES,("S","M","N"),seat_numbers(count,level),strict=True)):
                ymid=(y0+y1)*.5
                if level=="L2" and index!=1 and row in PLAN["auditorium"]["L2"]["stair_relief_rows_preview"]:
                    ymid+=(index-1)*(10-m)*.54*.50
                for position in range(1,m+1):
                    y=ymid+(position-1-(m-1)*.5)*.54
                    x=float(u-curve(y,level))
                    yaw=math.atan2(y,33.0)*.20
                    ident=f"LQ-{level}-R{row:02}-{bank}{position:02}"
                    hall.instance("AUDIT-2024-FOLD",ident,room,(x,y,z),yaw,
                                  extra={"seat_id":ident,"seat_row":row,"seat_bank":bank,"seat_position":position,"arrangement":"proposed; 2026 counts"})
                    hall.seat_checks.append(dict(id=ident,level=level,row=row,bank=bank,local_xyz=[x,y,z],raw_rotation=yaw))
                    n+=1
        if n!=PLAN["auditorium"][level]["official_count"]:
            raise ValueError((level,n))


def stage_surfaces(hall):
    refs=("LQ-FACILITY26","LQ-STAGE24","LQ-NOPIT18","LQ-ROUTE18")
    platform=hall.component("stage.fixed_shallow_deck","floor",refs,level="L1",walk="support",group="stage_geometry")
    add_box(platform,"stage",STAGE_BACK,-15.045,STAGE_EDGE,15.082,STAGE-.36,STAGE,0.)
    p=hall.component("stage.apron_profile","wall_trim",refs,level="L1",walk="obstacle",group="stage_geometry")
    for u0,u1 in ((-15.10,-8.05),(-6.35,6.35),(8.05,15.10)):
        add_box(p,"lining_cut",STAGE_EDGE-.05,u0,STAGE_EDGE+.026,u1,FRONT,STAGE-.037,.007)
    for sign in (-1,1):
        y=sign*7.18
        key="south" if sign<0 else "north"
        stair=hall.component(f"stage.access.{key}","stair",refs,level="L1",walk="support",group="stage_geometry")
        points=stair_strip(stair,"x",STAGE_FIRST,STAGE_EDGE,(y-.81,y+.81),FRONT,STAGE,6,"stage",.33)
        guard=hall.component(f"stage.access_rail.{key}","rail",refs,level="L1",walk="obstacle",group="stage_geometry")
        yp=y+sign*.76
        rail(guard,[(STAGE_FIRST,yp,FRONT),((STAGE_FIRST+STAGE_EDGE)*.5,yp,(FRONT+STAGE)*.5),(STAGE_EDGE,yp,STAGE)],.78)
        hall.path(f"L1-stage-access-{key}","L1",[(STAGE_FIRST+.087,y,FRONT),*points,(STAGE_EDGE-.17,y,STAGE),
                  (STAGE_EDGE-.17,sign*4.95,STAGE),(STAGE_EDGE-1.02,sign*4.57,STAGE)],.167)
        hall.stairs.append({"id":f"stage.access.{key}","steps":len(points),"z0":FRONT,"z1":STAGE})
    frame=hall.component("stage.proscenium.mirror_frame","wall",refs,level="L1",walk="obstacle",group="stage_geometry")
    for sign in (-1,1):
        for origin,depth,height,tone in ((8.30,.42,26.46,"lining"),(8.73,.58,27.18,"lining_cut"),(9.31,1.15,28.52,"lining")):
            a,b=sorted((sign*origin,sign*(origin+depth)))
            add_box(frame,tone,-13.72,a,-13.22,b,STAGE-.066,height,.035)
    add_box(frame,"lining_cut",-13.72,-8.33,-13.20,8.33,25.92,26.44,.035)
    add_box(frame,"lining",-13.73,-10.46,-13.20,10.46,26.44,28.53,.042)
    acoustics=hall.component("stage.side_screen_backing_and_speaker_piers","wall_lining",refs,level="L1",walk="obstacle",group="auditorium_lining")
    for side in (-1,1):
        for y0,y1 in zip(np.arange(10.26,14.9,.97),np.arange(10.26,15.87,.97)[1:]):
            y1=min(y1,15.052)
            x0,x1=-13.319+(.125*(y0-10.26)),-13.319+(.125*(y1-10.26))
            panel=Polygon([(x0-.23,side*y0),(x1-.23,side*y1),(x1,side*y1),(x0,side*y0)])
            for z0,z1 in zip((19.18,20.87,22.45,23.93,25.54,27.08), (20.86,22.44,23.92,25.53,27.07,28.69)):
                acoustics("lining" if y0>12.17 else "lining_cut",prism(panel,z0+.017,z1-.012))
        for y in (10.89,13.55):
            v=side*y
            for z in (20.72,22.16):
                acoustics("metal",tube([(-13.32,v,z),(-12.69,v,z)],.032,12))
    hall.anchor("stage.fixed_shallow_deck")


def display_screen(hall,id,x,y,z,w,h,band,detail):
    put=hall.fixture("L1-STAGE",id,"stage_led_screen",role="equipment",state="documented")
    add_box(put,"shadow",x-.115,y-w*.5-band,x+.069,y+w*.5+band,z-band,z+h+band,.026)
    add_box(put,"screen",x+.072,y-w*.5,x+.084,y+w*.5,z,z+h,.004)
    for p in (-1,1):
        q=y+p*(w*.5+.04)
        put("metal",tube([(x-.14,q,z-.13),(x-.14,q,z+h+.18)],.033,13))
    if detail:
        for yy in np.linspace(y-w*.48,y+w*.48,11):
            put("metal",tube([(x-.109,yy,z+.16),(x-.109,yy,z+h-.16)],.016,8))
    hall.screen_checks.append(dict(component_id="L1-STAGE."+id,screen_plane_u_m=x+.084,screen_face_width_m=w,
                                   screen_face_height_m=h,material="screen",loc_local=[x,y,z],state="documented_dimensions"))


def curtain(hall,key,x0,y0,y1,z,top,cycles):
    put=hall.fixture("L1-STAGE",key,"operable_curtain",role="fixture",walk="obstacle",state="photo_estimated")
    points=np.linspace(y0,y1,cycles*9+1)
    P=np.array([(x0+.061*math.sin(j*math.tau/9),float(y)) for j,y in enumerate(points)])
    P2=P.copy();P2[:,0]+=.023
    ring=Polygon(np.r_[P,P2[::-1]])
    put("curtain",prism(ring,z,top))
    put("metal",tube([(x0-.06,y0,top+.12),(x0-.06,y1,top+.12)],.045,12))
    for y in np.linspace(y0+.05,y1-.05,cycles+1):
        put("metal",tube([(x0-.06,y,top+.12),(x0,y,top-.022)],.011,8))


def microphone(put,x,y,z,angle=0.):
    parts=[]
    temp=lambda m,g:parts.append((m,g))
    add_box(temp,"equipment",-.064,-.047,.076,.047,0.,.033,.015)
    temp("metal",tube([(0.,0.,.028),(.005,0.,.092),(-.077,0.,.225),(-.137,0.,.258)],.010,9))
    temp("shadow",tube([(-.138,0.,.258),(-.179,0.,.267)],.015,12))
    for mat,mesh in parts:
        put(mat,shifted(mesh,x,y,z,angle))


def performance_equipment(hall):
    display_screen(hall,"LED_MAIN",-23.24,0.,17.99,10.,6.,.13,True)
    display_screen(hall,"LED_LEFT",-12.71,-12.22,20.62,3.,1.68,.082,False)
    display_screen(hall,"LED_RIGHT",-12.71,12.22,20.62,3.,1.68,.082,False)
    for i,s in enumerate((-1,1),1):
        y1,y2=sorted((s*6.63,s*8.77))
        curtain(hall,"MAIN_CURTAIN_"+str(i),-14.05,y1,y2,STAGE+.075,25.89,17)
        for j,x in enumerate([-17.22,-19.62,-22.32],1):
            y1,y2=sorted((s*7.98,s*10.63))
            curtain(hall,f"WING_LEG_{i}{j}",x,y1,y2,STAGE+.068,26.06,16)
    curtain(hall,"VALANCE",-14.06,-8.45,8.45,25.19,26.08,74)
    lights=hall.fixture("L1-STAGE","STAGE_LIGHT_BARS","rigged_scenic_lights",role="equipment",walk="obstacle",state="photo_estimated")
    for i,x in enumerate((-23.1,-19.9,-16.45,-12.42)):
        lo,hi=-10.05,10.05
        z=27.15 if i<3 else 27.80
        for dx,dz in ((-.12,-.13),(.12,-.13),(0.,.13)):
            lights("metal",tube([(x+dx,lo,z+dz),(x+dx,hi,z+dz)],.047,10))
        for y in np.arange(lo,hi,.49):
            lights("equipment",tube([(x-.12,y,z-.12),(x+.12,y+.24,z-.12),(x,y+.374,z+.13),(x-.12,y+.49,z-.12)],.018,7))
        for y in np.linspace(lo+.7,hi-.7,11):
            q=(x,y,z-.31);r=(x+.13,y,z-.62)
            lights("metal",tube([(x,y,z-.02),q],.023,9))
            lights("equipment",tube([q,r],.148,16))
            lights("lamp",tube([r,(r[0]+.019,y,r[2]-.038)],.123,16))
        for y in (-8.5,-2.77,2.77,8.5):
            lights("reveal",tube([(x,y,z+.135),(x,y,29.4)],.012,8))
    pa=hall.fixture("L1-STAGE","PA_AND_MONITORS","speakers_and_monitor_wedges",role="equipment",state="photo_estimated")
    for sign in (-1,1):
        y=sign*13.76
        for j in range(5):
            hi=24.81+.48*j
            add_box(pa,"equipment",-12.91-j*.038,y-.327,-12.322-j*.038,y+.327,hi-.41,hi,.044)
            for z in (hi-.102,hi-.303):
                pa("shadow",tube([(-12.31-j*.038,y,z),(-12.293-j*.038,y,z)],.082,15))
        for v in (sign*3.76,sign*6.08):
            body=Polygon([(-14.23,STAGE),(-13.77,STAGE),(-13.77,STAGE+.28),(-14.16,STAGE+.42),(-14.27,STAGE+.33)])
            face_strip(pa,"equipment","y",v,body,.52)
    podium=hall.fixture("L1-STAGE","LECTERN","lecture_lectern",(-15.36,-5.2,STAGE),state="inferred")
    add_box(podium,"desk",-.36,-.36,.32,.364,0.,.058,.025)
    add_box(podium,"desk",-.21,-.24,.218,.24,.057,1.07,.024)
    add_box(podium,"trim",-.326,-.39,.343,.39,1.06,1.156,.021)
    microphone(podium,.08,-.19,1.154)
    desk=hall.fixture("L1-STAGE","CEREMONY_TABLE","modular_ceremony_desk",(-20.52,0.,STAGE),state="inferred")
    for y in (-3.20,-1.06,1.06,3.20):
        add_box(desk,"desk",-.451,y-1.00,.445,y+1.00,.699,.76,.023)
        add_box(desk,"lining_cut",-.414,y-.97,-.328,y+.97,.21,.701,.012)
        for v in (y-.84,y+.84):
            add_box(desk,"metal",-.339,v-.031,.354,v+.031,0.,.709,.006)
        if y<3.2:
            microphone(desk,-.08,y+.249,.76)
    wireless=hall.fixture("L1-STAGE","WIRELESS_SET","four_handheld_microphones",(-20.52,0.,STAGE+.765),role="equipment",state="documented")
    for y in (-.43,-.13,.17,.47):
        wireless("metal",tube([(-.03,y,.032),(.155,y,.032)],.012,11))
        wireless("equipment",tube([(.155,y,.032),(.205,y,.032)],.018,12))


def auditorium_treatment(hall):
    lining=hall.component("auditorium.acoustic_wall_panels","wall_lining",LIGHT_SOURCES,level="L1",walk="obstacle",group="auditorium_lining")
    for sign in (-1,1):
        y=sign*15.15
        door=-4.05 if sign>0 else 4.58
        ext_floor=17.045 if sign>0 else raked_height(door+curve(-15.06,"L1"))
        opening=box(door-.728,ext_floor-.08,door+.728,ext_floor+2.40)
        rhythm=np.r_[np.linspace(-13.12,-7,4),np.linspace(-7.,18.3,12)[1:]]
        for i,(x0,x1) in enumerate(zip(rhythm,rhythm[1:])):
            for j,(lo,hi) in enumerate(zip(np.linspace(19.52,29.40,8),np.linspace(19.52,29.40,8)[1:])):
                out=.046 if (i+j)%3==0 else .025
                profile=box(x0+.029,lo+.018,x1-.034,hi-.025)
                tone="lining" if (i+2*j)%5 else "lining_cut"
                if profile.intersects(opening):
                    face_strip(lining,tone,"y",y,profile.difference(opening),.4+out*2)
                else:
                    add_box(lining,tone,x0+.029,y-.20-out,x1-.034,y+.20+out,lo+.018,hi-.025,.020)
        base=box(-13.17,18.17,18.37,19.44).difference(opening)
        face_strip(lining,"reveal","y",y,base,.386)
    ceiling=hall.component("auditorium.floating_ceiling_bays","ceiling",LIGHT_SOURCES,level="ceiling",group="auditorium_ceiling")
    fittings=hall.component("auditorium.ceiling_downlights","light",LIGHT_SOURCES,level="ceiling",group="auditorium_ceiling")
    for u0,u1,z in ((-13.2,-8.20,28.82),(-8.20,-2.95,29.35),(-2.95,2.18,29.63),
                    (2.18,7.88,29.84),(7.88,13.36,29.54),(13.36,19.48,29.11)):
        for k,(a,b) in enumerate(((-14.5,-9.48),(-9.45,-4.73),(-4.70,0.),(.03,4.70),(4.73,9.45),(9.48,14.5))):
            cut=.16 if k in (0,5) else .06 if k in (1,4) else 0.
            add_box(ceiling,"ceiling",u0+.018,a,u1-.022,b,z-cut,z+.18-cut,.023)
            for yy in (a+(b-a)*.29,a+(b-a)*.70):
                x=(u0+u1)*.5
                fittings("metal",turned(x,yy,[(z-cut-.046,.131),(z-cut-.018,.143),(z-cut+.018,.143)],20))
                fittings("lamp",turned(x,yy,[(z-cut-.057,.085),(z-cut-.035,.102),(z-cut-.027,.108)],20))
    acoustic=hall.component("auditorium.portal_acoustic_intakes","equipment",LIGHT_SOURCES,level="ceiling",group="auditorium_ceiling")
    for yy in (-4.2,4.2):
        add_box(acoustic,"reveal",-10.71,yy-1.27,-9.7,yy+1.27,28.74,28.818,.014)
        for j in np.linspace(yy-1.22,yy+1.22,16):
            add_box(acoustic,"lining_cut",-10.73,j-.015,-9.68,j+.015,28.704,28.757,.004)


def audience_paths(hall):
    for s,side in ((-1,"south"),(1,"north")):
        y=s*AISLE_Y
        hill=[(float(u-curve(y,"L1")),y,raked_height(float(u))) for u in np.linspace(14.85,-10.72,39)]
        hall.path("L1-audience-"+side,"L1",[(19.7,y,L1),(17.5,y,L1),*hill,(-11.37,y,FRONT)],.177)
        y2=s*AISLE_Y
        tier=[(float(u-curve(y2,"L2")),y2,BAL1+(i-1)*(BAL12-BAL1)/11.) for i,u in enumerate(STAIRS2,1)]
        hall.path("L2-balcony-"+side,"L2",[(17.45,y2,BAL12),(16.77,y2,BAL12),*tier[::-1]],.166)
        hole_path=[(8.76+.70*j,s*8.60,BAL1+.54+.188*j) for j in range(5)]
        hall.path("L2-hole-"+side,"L2",hole_path,.18)
    cross_u=3.76
    hall.path("L1-middle-cross-15-16","L1",[(cross_u-curve(v,"L1"),float(v),raked_height(cross_u))
              for v in np.linspace(-13.78,13.78,32)],.158)
    hall.path("L1-stage-front-cross","L1",[(-11.66-.233*max(0.,abs(v)-8.1)/4.3,float(v),FRONT)
              for v in np.linspace(-12.4,12.4,43)],.090)


def build_theatre(hall):
    stalls_floor(hall)
    balcony_floor(hall)
    install_seats(hall)
    stage_surfaces(hall)
    performance_equipment(hall)
    auditorium_treatment(hall)
    audience_paths(hall)
