"""Two occupiable lobby levels, documented meeting rooms and fitted back of house."""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon, box

from lq_common import (BAL12, L1, L2, STAGE, TECH, add_box, axis_rect, ellipse, face_strip, loft,
                       partition, pieces, prism, rail, sphere, stair_strip, tube, turned)
from lq_site import SERVICE_POS, SERVICE_Z
from lq_theatre import BACK_L1, TECH_WALK, UPPER_ACCESS_START, microphone


VESTIBULE_SOURCES=("LQ-NEWS24","LQ-HZ69","LQ-HEALTH26")
BACK_SOURCES=("LQ-HZ69","LQ-HEALTH26","LQ-NOPIT18")
PLAQUE_SOURCES=("LQ-FOUNDER24","LQ-NEWS24")
L2_CEILING=26.55
MEET_FRONT=21.63
MEET_BACK=29.48
MEET_OUTER=9.63
MEET_INNER=1.02
L1_AUX_NORTH_WC=(20.52,14.89,24.36,18.92)
ROOM_TWEAKS={
    "L1-FOYER":(20.19,-18.50,29.72,19.60),"L1-NORTH-WC":L1_AUX_NORTH_WC,
    "L1-AUD":(-11.84,-15.06,BACK_L1,15.06),"L1-STAGE":(-24.12,-10.6,-13.45,10.6),
    "L2-MEET1":(MEET_FRONT,-MEET_OUTER,MEET_BACK,-MEET_INNER),"L2-MEET2":(MEET_FRONT,MEET_INNER,MEET_BACK,MEET_OUTER),
    "L2-CIRC":(19.84,-18.45,29.49,18.76),"L2-CTRL":(18.36,-3.75,20.025,3.75),
    "L1-BACK-X":(-27.91,-15.03,-24.12,15.03),"TG":TECH_WALK,
}


def declare_rooms(hall):
    for r in hall.plan["spaces"]:
        room=r["id"]
        hall.room(room,r["name"],r["level"],r["use"],ROOM_TWEAKS.get(room,r["extent_uv"]),tuple(r["evidence_ids"]),r["status"])


def seat_groups_for_meetings(hall):
    components=[]
    c=lambda m,g:components.append((m,g))
    c("metal",turned(0.,0.,[(.05,.041),(.12,.041),(.337,.028),(.40,.039)],18))
    for j in range(5):
        a=j*math.tau/5
        x,y=math.cos(a)*.28,math.sin(a)*.28
        c("metal",tube([(0.,0.,.105),(x*.73,y*.73,.083),(x,y,.054)],.018,9))
        c("seat_shell",tube([(x,y-.018,.043),(x,y+.018,.043)],.040,14))
    add_box(c,"seat_shell",-.256,-.245,.243,.245,.403,.455,.030)
    add_box(c,"upholstery",-.249,-.234,.224,.234,.442,.518,.041)
    profile=Polygon([(.172,.481),(.263,.465),(.303,.888),(.279,.985),(.230,1.038),(.190,1.023),(.16,.922)])
    face_strip(c,"upholstery","y",0.,profile,.468)
    for sign in (-1,1):
        y=sign*.226
        c("metal",tube([(-.115,y,.429),(-.095,y,.547),(-.114,y,.637),(.172,y,.637),(.215,y,.569)],.018,10))
        add_box(c,"seat_pad",-.151,y-.033,.129,y+.033,.615,.661,.014)
    hall.instances_group("MEET-INNER",components)
    cparts=[]
    put=lambda m,g:cparts.append((m,g))
    for x in (-.177,.171):
        for y in (-.184,.184):
            put("metal",tube([(x*1.20,y*1.16,0.),(x,y,.435)],.016,9))
    add_box(put,"upholstery",-.208,-.215,.212,.215,.420,.490,.025)
    add_box(put,"desk",.148,-.208,.205,.208,.479,.793,.016)
    add_box(put,"upholstery",.122,-.197,.171,.197,.520,.781,.019)
    hall.instances_group("MEET-OUTER",cparts)


def seat(hall,room,prototype,ident,x,y,angle,allocation,z=L2):
    hall.instance(prototype,f"{room}.{ident}",room,(x,y,z),angle,role="furniture",
                  extra={"conference_seat_band":allocation},state="inferred")


def foyer_and_stairs(hall):
    tube_dir=("LQ-NEWS24","LQ-SEAT18","LQ-HZ69")
    lower=hall.component("foyer.L1.walk_floor","floor",VESTIBULE_SOURCES,level="L1",walk="support",group="foyer_floor")
    for g in pieces(hall.footprint.intersection(box(BACK_L1,-19.72,29.72,20.1))):
        lower("floor",prism(g,L1-.23,L1))
    upper=hall.component("foyer.L2.walk_floor","floor",VESTIBULE_SOURCES,level="L2",walk="support",group="foyer_floor")
    inner=hall.footprint.intersection(box(19.68,-19.42,29.72,19.74))
    for s in (-1,1):
        a,b=sorted((s*10.36,s*18.54))
        inner=inner.difference(box(24.64,a,29.08,b))
        y=s*14.43
        inner=inner.difference(box(19.67,y-.67,UPPER_ACCESS_START-.002,y+.67))
    for g in pieces(inner):
        upper("floor",prism(g,L2-.238,L2))
    partition(hall,"foyer.auditorium_passage","L1","x",BACK_L1,(-15.42,15.42),L1,22.61,
              [(-13.38,1.61,2.57),(-6.6,1.95,2.56),(6.60,1.95,2.56),(13.38,1.61,2.57)],VESTIBULE_SOURCES,thickness=.265)
    trim=hall.component("foyer.L1.soffit_and_wall_trim","ceiling",VESTIBULE_SOURCES,level="ceiling",group="foyer_ceiling")
    add_box(trim,"ceiling",20.38,-10.36,29.44,10.36,22.184,22.355,.025)
    fixtures=hall.fixture("L1-FOYER","lighting","hall_lights",role="light",walk=None,state="photo_estimated")
    for u in (21.76,24.25,26.6,28.56):
        for y in (-8.3,-4.5,0.,4.5,8.3):
            add_box(fixtures,"metal",u-.32,y-.132,u+.319,y+.132,22.093,22.186,.017)
            add_box(fixtures,"lamp",u-.264,y-.091,u+.264,y+.091,22.061,22.125,.012)
    for s in (-1,1):
        direction="south" if s<0 else "north"
        v0,v1,v2=s*11.22,s*16.80,s*10.16
        mez=(L1+L2)*.5
        first=hall.component("foyer.stair.lower."+direction,"stair",tube_dir,level="L1",walk="support",group="foyer_stairs")
        last=hall.component("foyer.stair.upper."+direction,"stair",tube_dir,level="L2",walk="support",group="foyer_stairs")
        lower_flight=stair_strip(first,"y",v0,v1,(27.04,28.87),L1,mez,13,"stone",.285)
        upper_flight=stair_strip(last,"y",v1,v2,(24.86,26.67),mez,L2,13,"stone",.285)
        a,b=sorted((s*16.80,s*18.41))
        add_box(first,"stone",24.86,a,28.87,b,mez-.32,mez,0.)
        rails=hall.component("foyer.stair.rails."+direction,"rail",tube_dir,level="L1",walk="obstacle",group="foyer_stairs")
        for x in (27.07,28.85):
            rail(rails,[(x,v0,L1),(x,(v0+v1)*.5,(L1+mez)*.5),(x,v1,mez)],.85)
        for x in (24.88,26.64):
            rail(rails,[(x,v1,mez),(x,(v1+v2)*.5,(mez+L2)*.5),(x,v2,L2)],.86)
        rail(rails,[(24.88,s*18.37,mez),(26.88,s*18.37,mez),(28.85,s*18.37,mez)],.89)
        rail(rails,[(26.95,s*17.91,mez),(26.95,s*18.28,mez)],.89)
        topguard=hall.component("foyer.stair.upper_guard."+direction,"rail",tube_dir,level="L2",walk="obstacle",group="foyer_stairs")
        for x in (24.67,29.04):
            rail(topguard,[(x,s*10.72,L2),(x,s*14.18,L2),(x,s*18.50,L2)],.96)
        rail(topguard,[(24.67,s*18.50,L2),(27.05,s*18.50,L2),(29.04,s*18.50,L2)],.96)
        rail(topguard,[(27.02,s*10.38,L2),(28.16,s*10.38,L2),(29.04,s*10.38,L2)],.91)
        hall.stairs.extend([dict(id="foyer.lower."+direction,steps=13,z0=L1,z1=mez),dict(id="foyer.upper."+direction,steps=13,z0=mez,z1=L2)])
        hall.path("L1-foyer-stair-"+direction,"L1",[(27.955,s*10.90,L1),*lower_flight,(27.955,s*17.34,mez),
                  (25.765,s*17.34,mez),*upper_flight,(25.765,s*10.10,L2),(24.19,s*10.10,L2)],.17)
        hall.path("L2-hall-to-balcony-branch-"+direction,"L2",[(24.19,s*10.10,L2),(22.53,s*10.10,L2),
                  (21.16,s*10.18,L2),(21.16,s*12.2,L2),(21.16,s*14.39,L2),(21.03,s*14.39,L2)],.152)
    hall.contact("east_threshold_inside",(29.55,0.,L1))
    hall.contact("east_threshold_middle",(29.72,0.,L1))
    hall.path("L1-arrival-East","L1",[*hall.east_path,(29.72,0.,L1),(29.54,0.,L1),(28.9,0.,L1),(26.27,0.,L1),
                  (25.45,1.64,L1),(22.14,1.64,L1),(22.14,6.60,L1),(20.19,6.60,L1),(19.70,6.60,L1)],.184)
    hall.path("L1-foyer-opposite-wing","L1",[(25.63,-1.39,L1),(22.15,-1.39,L1),(22.15,-6.6,L1),(19.69,-6.6,L1)],.172)
    hall.anchor("foyer.L1.walk_floor")
    hall.anchor("foyer.L2.walk_floor")


def foyer_furniture(hall):
    pedestal=hall.fixture("L1-FOYER","DONOR_BASE","replaceable_bronze_anchor_and_base",(23.76,0.,L1),state="inferred")
    add_box(pedestal,"stone",-.51,-.67,.51,.67,0.,.085,.027)
    add_box(pedestal,"fine",-.44,-.58,.44,.58,.08,1.085,.044)
    add_box(pedestal,"stone",-.47,-.61,.47,.61,1.028,1.105,.021)
    add_box(pedestal,"trim",-.437,-.529,.437,.529,1.096,1.123,.009)
    plate=hall.fixture("L1-FOYER","DONOR_PLATE","dedication_title_relief",(20.327,0.,L1),state="documented")
    add_box(plate,"stone",-.051,-1.08,.12,1.08,.82,2.61,.027)
    add_box(plate,"trim",.106,-1.03,.144,1.03,.875,2.55,.022)
    hall.sign("foyer.dedication.title","梁銶琚堂記",(20.494,0.,L1+2.2),math.pi*.5,.29,PLAQUE_SOURCES,"L1","L1-FOYER")
    hall.sign("foyer.dedication.year","一九八四年",(20.495,0.,L1+1.226),math.pi*.5,.17,PLAQUE_SOURCES,"L1","L1-FOYER")
    for i,s in enumerate((-1,1),1):
        stand=hall.fixture("L1-FOYER",f"RECEPTION_{i}","lobby_service_counter",(24.39,s*9.0,L1),state="inferred")
        add_box(stand,"desk",-.53,-1.17,.54,1.17,.045,.913,.031)
        add_box(stand,"trim",-.64,-1.28,.68,1.28,.902,1.006,.034)
        for v in (-.78,0.,.78):
            add_box(stand,"lining_cut",.529,v-.010,.546,v+.010,.085,.882,.0)
        add_box(stand,"metal",-.239,-.209,-.082,.195,1.002,1.055,.014)
        add_box(stand,"screen",-.214,-.287,-.163,.289,1.092,1.495,.021)
        micro=hall.fixture("L1-FOYER",f"BENCH_{i}","waiting_bench",(21.16,s*10.98,L1),state="inferred")
        bench(micro,3.09)
        display=hall.fixture("L1-FOYER",f"PANEL_{i}","lobby_temporary_exhibition_stand",(27.0,s*4.92,L1),state="inferred")
        for v in (-.48,.48):
            add_box(display,"metal",-.28,v-.035,.25,v+.035,0.,.058,.009)
            add_box(display,"metal",-.126,v-.027,-.080,v+.027,.047,1.857,.006)
        add_box(display,"stone",-.12,-.555,-.052,.555,.70,1.82,.014)
        add_box(display,"fine",-.053,-.496,-.04,.496,.821,1.76,.007)
    hall.transition_notes.append(dict(component_id="L1-FOYER.DONOR_BASE",slot="bronze_bust_asset_slot",loc_local=[23.76,0.,L1+1.123],
                                      exact_object_image_verified=False,status="Text-supported lobby installation; plinth form is inferred"))


def bench(put,length):
    for y in (-length*.38,length*.38):
        add_box(put,"metal",-.25,y-.049,.25,y+.049,0.,.432,.016)
        add_box(put,"metal",-.235,y-.082,.244,y+.080,0.,.032,.010)
    add_box(put,"desk",-.23,-length*.5,.233,length*.5,.412,.55,.035)
    add_box(put,"upholstery",-.195,-length*.5+.041,.198,length*.5-.04,.532,.603,.035)
    add_box(put,"stone",.190,-length*.49,.235,length*.49,.54,.927,.019)
    add_box(put,"upholstery",.171,-length*.472,.213,length*.472,.598,.918,.025)


def conf_walls(hall,room,sign):
    refs=tuple(hall.rooms[room]["sources"])
    ya,yb=sorted((sign*MEET_OUTER,sign*MEET_INNER))
    center=sign*4.67
    partition(hall,room+".entrance_wall","L2","x",MEET_FRONT,(ya,yb),L2,L2_CEILING,[(center,1.19,2.34)],refs)
    for name,y in (("side",sign*MEET_OUTER),("inner",sign*MEET_INNER)):
        partition(hall,room+"."+name,"L2","y",y,(MEET_FRONT,MEET_BACK),L2,L2_CEILING,[],refs)
    conf=hall.component(room+".ceiling","ceiling",refs,level="ceiling",group="meeting_ceiling_"+room)
    add_box(conf,"ceiling",MEET_FRONT,ya,MEET_BACK,yb,L2_CEILING-.118,L2_CEILING+.05,.018)
    wallbase=hall.component(room+".window_low_sill","wall_trim",refs,level="L2",group="meeting_detail")
    add_box(wallbase,"wall",29.40,ya,29.72,yb,L2,23.42,.022)
    add_box(wallbase,"stone",29.34,ya,29.72,yb,23.406,23.462,.013)
    for u in np.arange(MEET_FRONT+.38,MEET_BACK-.27,.48):
        add_box(wallbase,"trim",float(u),sign*MEET_INNER-.005,float(u)+.010,sign*MEET_INNER+.005,23.68,25.88,0.)
    hall.path(room+"-from-lobby","L2",[(20.98,center,L2),(21.68,center,L2),(22.18,center,L2),(22.99,center,L2),(23.65,center,L2)],.152)


def conference_asset(hall,room,sign):
    conf_walls(hall,room,sign)
    is_one=sign<0
    ym=sign*5.39
    table=hall.fixture(room,"CENTRAL_TABLE","continuous_boardroom_table" if is_one else "modular_conference_table",(25.56,ym,L2),state="photo_estimated" if is_one else "inferred")
    add_box(table,"desk",-.725,-3.11,.725,3.11,.694,.764,.032)
    add_box(table,"lining_cut",-.638,-3.01,.635,3.00,.622,.704,.017)
    for y in (-2.64,-.925,.925,2.64):
        add_box(table,"desk",-.41,y-.24,.42,y+.24,0.,.651,.025)
        add_box(table,"trim",-.477,y-.277,.479,y+.277,0.,.061,.014)
    if not is_one:
        for v in (-1.56,0.,1.56):
            add_box(table,"trim",-.689,v-.009,.689,v+.009,.766,.772,0.)
    n=20 if is_one else 9
    for index in range(n):
        sign_x=1 if index%2==0 else -1
        y=(index//2-(math.ceil(n/2)-1)*.5)*(.603 if is_one else 1.162)
        microphone(table,.526*sign_x,y,.768,0. if sign_x>0 else math.pi)
    hand=hall.fixture(room,"WIRELESS","handheld_microphone",(25.56,ym+sign*1.15,L2+.79),role="equipment",state="documented")
    hand("seat_metal",tube([(-.08,0,.02),(.098,0,.02)],.013,12));hand("equipment",tube([(.097,0,.02),(.161,0,.02)],.020,12))
    for i,y in enumerate(np.linspace(ym-2.69,ym+2.69,10),1):
        seat(hall,room,"MEET-INNER",f"IN_W{i:02}",24.18,float(y),math.pi,"inner")
        seat(hall,room,"MEET-INNER",f"IN_E{i:02}",26.94,float(y),0.,"inner")
    if is_one:
        for i,(x,y,a) in enumerate(((25.56,-8.984,-math.pi/2),(25.01,-1.81,math.pi/2),(26.09,-1.81,math.pi/2)),1):
            seat(hall,room,"MEET-INNER",f"IN_END{i}",x,y,a,"inner")
    west_available=[1.69,2.24,2.79,3.34,3.89,5.56,6.12,6.69,7.25,7.81,8.37]
    east_available=np.linspace(1.73,8.57,11 if is_one else 9).tolist()
    max_n=11 if is_one else 9
    west_available=west_available if is_one else [q for i,q in enumerate(west_available) if i not in (1,9)]
    for j,y in enumerate(west_available,1):
        seat(hall,room,"MEET-OUTER",f"EXT_W{j:02}",22.035,sign*y,math.pi,"outer")
    for j,y in enumerate(east_available,1):
        seat(hall,room,"MEET-OUTER",f"EXT_E{j:02}",28.819,sign*y,0.,"outer")
    if is_one:
        for j,(u,v,a) in enumerate(((22.978,-9.03,-math.pi/2),(28.1,-9.03,-math.pi/2),
                                    (22.956,-1.571,math.pi/2),(28.122,-1.564,math.pi/2)),1):
            seat(hall,room,"MEET-OUTER",f"EXT_END{j}",u,v,a,"outer")
        for j in range(4):
            seat(hall,room,"MEET-OUTER",f"SPARE{j+1}",22.38+.032*j,-9.05,-math.pi*.23,"reserve_candidate",L2+.077*j)
    counters=hall.fixture(room,"PERIMETER_TABLES","side_meeting_desks",state="photo_estimated" if is_one else "inferred")
    for x,ends in ((22.52,[(1.52,3.98),(5.46,8.6)]),(28.00,[(1.45,8.85)])):
        for a,b in ends:
            lo,hi=sorted((sign*a,sign*b))
            add_box(counters,"desk",x-.227,lo,x+.227,hi,L2+.665,L2+.732,.015)
            for y in np.linspace(lo+.15,hi-.15,math.ceil((hi-lo)/1.45)+1):
                add_box(counters,"lining_cut",x-.193,y-.034,x+.193,y+.034,L2,L2+.674,.006)
    av=hall.fixture(room,"AV","conference_projection_and_audio",role="equipment",state="documented")
    screen_facing=1 if is_one else sign
    wall_y=sign*(MEET_INNER+.18) if is_one else sign*(MEET_OUTER-.18)
    front=wall_y-screen_facing*.17
    av("metal",axis_rect("y",front,23.58,27.57,L2+1.01,L2+3.36,.115))
    av("screen",axis_rect("y",front-screen_facing*.085,23.70,27.43,L2+1.12,L2+3.25,.032))
    av("metal",tube([(25.56,ym+sign*.41,L2_CEILING-.08),(25.56,ym+sign*.41,L2+2.91)],.032,12))
    add_box(av,"equipment",25.289,ym-.13,25.824,ym+.61,L2+2.772,L2+3.016,.021)
    av("glass",tube([(25.56,ym+screen_facing*.613,L2+2.89),(25.56,ym+screen_facing*.661,L2+2.89)],.066,16))
    for x in (22.42,28.62):
        a,b=sorted((wall_y-screen_facing*.205,wall_y+screen_facing*.013))
        add_box(av,"equipment",x-.19,a,x+.19,b,L2+2.72,L2+3.17,.025)
        if is_one:
            av("metal",axis_rect("y",front-screen_facing*.055,x-.37,x+.37,L2+1.59,L2+2.21,.109))
            av("screen",axis_rect("y",front-screen_facing*.118,x-.33,x+.33,L2+1.64,L2+2.16,.02))
    lights=hall.fixture(room,"FIXED_LIGHTS_AND_DRAPE","meeting_room_lights_and_curtains",role="fixture",walk=None,state="photo_estimated" if is_one else "inferred")
    for y in (ym-2.21,ym,ym+2.21):
        add_box(lights,"metal",24.513,y-.73,26.64,y+.73,L2_CEILING-.158,L2_CEILING-.095,.019)
        add_box(lights,"lamp",24.58,y-.68,26.572,y+.68,L2_CEILING-.172,L2_CEILING-.142,.010)
        for x in (22.52,28.58):
            lights("lamp",turned(x,y,[(L2_CEILING-.175,.084),(L2_CEILING-.147,.118),(L2_CEILING-.104,.118)],18))
    curtain_groups=((1.26,2.30),(3.88,4.60),(8.04,9.39))
    for a,b in curtain_groups:
        ya,yb=sorted((sign*a,sign*b))
        coords=[(29.295+.044*math.sin(i*math.pi*.4),float(y)) for i,y in enumerate(np.linspace(ya,yb,38))]
        back=[(x+.018,y) for x,y in coords[::-1]]
        lights("curtain",prism(Polygon(coords+back),L2+.16,L2_CEILING-.27))
    lights("metal",tube([(29.33,sign*1.15,L2_CEILING-.259),(29.33,sign*9.43,L2_CEILING-.259)],.032,11))
    hall.transition_notes.append(dict(room_id=room,authored_inner=23 if is_one else 20,authored_outer=max_n*2+(4 if is_one else 0),
                  authored_spare=4 if is_one else 0,official_capacity_overview=53 if is_one else 38,
                  official_capacity_detail=49 if is_one else 38,official_capacity_older=50 if is_one else 36))


def closet_sink(put,x,y):
    rin=[(0.,.052),(.032,.073),(.117,.17),(.241,.221),(.414,.235),(.438,.22)]
    hull=[ellipse(x,y,z,rad*1.24,rad*.91,28) for z,rad in rin]
    hull.extend([ellipse(x,y,z,rad*1.24,rad*.91,28) for z,rad in ((.445,.202),(.426,.179),(.317,.091),(.298,.043))])
    put("porcelain",loft(hull))


def restroom(hall):
    x0,y0,x1,y1=L1_AUX_NORTH_WC
    ref=("LQ-HEALTH26",)
    for axis,t,span in (("x",x0,(y0,y1)),("x",x1,(y0,y1)),("y",y1,(x0,x1)),("y",y0,(x0,x1))):
        d=[(22.57,.99,2.08)] if axis=="y" and t==y0 else []
        partition(hall,f"sanitary.wall.{axis}.{t}","L1",axis,t,span,L1,L1+2.89,d,ref)
    for k,(x,y) in enumerate(((21.31,18.13),(22.52,18.13),(23.67,18.13)),1):
        add=hall.fixture("L1-NORTH-WC",f"WC_{k}","restroom_stall_with_toilet",(x,y,L1),state="inferred")
        closet_sink(add,.0,-.075)
        add_box(add,"porcelain",-.245,.097,.248,.355,.305,.763,.042)
        for v in (-.52,.51):
            add_box(add,"stone",v-.027,-.65,v+.027,.445,.07,1.93,.006)
        add_box(add,"trim",-.48,-.645,-.418,-.581,.12,1.794,.008)
        add_box(add,"metal",-.35,-.621,-.183,-.591,.83,.868,.006)
    b=hall.fixture("L1-NORTH-WC","BASINS","double_sink_and_mirrors",(20.872,16.1,L1),state="inferred")
    for yy in (0.,.76):
        add_box(b,"stone",-.17,yy-.275,.19,yy+.277,.70,.822,.019)
        b("porcelain",loft([ellipse(0.,yy,z,rx,ry,24) for z,rx,ry in ((.743,.144,.203),(.866,.204,.246),(.881,.193,.238),(.846,.170,.211),(.789,.079,.108))]))
        b("metal",tube([(-.106,yy,.881),(-.106,yy,1.024),(-.028,yy,1.042),(.041,yy,1.04),(.051,yy,1.003)],.012,10))
        add_box(b,"glass",-.197,yy-.286,-.174,yy+.286,1.044,1.811,.008)
    hall.path("L1-north-public-restroom","L1",[(22.57,13.73,L1),(22.57,14.90,L1),(22.57,15.71,L1),
              (22.84,16.51,L1),(22.84,17.12,L1)],.145)


def rack(put,w,d,h):
    for x in (-d*.5,d*.5):
        for y in (-w*.5,w*.5):
            add_box(put,"metal",x-.028,y-.028,x+.028,y+.028,0.,h,.006)
    for z in (.095,.493,.891,1.289,h-.059):
        add_box(put,"desk",-d*.5,-w*.5,d*.5,w*.5,z-.038,z,.012)
        for j,y in enumerate(np.linspace(-w*.38,w*.38,4)):
            if 2*j%3 and z<1.3:
                add_box(put,"equipment",-d*.38,y-.118,d*.36,y+.117,z,z+.205,.014)


def workbench(put,width):
    for y in (-width*.42,width*.42):
        for x in (-.25,.25):
            add_box(put,"metal",x-.027,y-.027,x+.027,y+.027,0.,.839,.006)
    add_box(put,"desk",-.32,-width*.5,.336,width*.5,.822,.893,.025)
    add_box(put,"lining_cut",.275,-width*.475,.333,width*.475,.884,1.086,.011)


def equipment_case(put,scale=1.):
    x,y=.359*scale,.477*scale
    add_box(put,"equipment",-x,-y,x,y,.079,.53,.039)
    for w in (-y+.035,y-.035):
        add_box(put,"metal",-x-.017,w-.034,x+.017,w+.034,.073,.558,.017)
        put("metal",tube([(.1,w,.556),(.1,w,.632),(-.114,w,.632),(-.114,w,.556)],.015,10))
        for u in (-x+.075,x-.075):
            put("shadow",tube([(u,w-.038,.069),(u,w+.037,.069)],.066,12))
    add_box(put,"metal",-x+.027,-y+.049,x-.026,y-.049,.519,.557,.012)


def backstage(hall):
    back=hall.component("backstage.west_service_floor","floor",BACK_SOURCES,level="L1",walk="support",group="backstage")
    service=box(-27.91,-15.03,-24.12,15.06).difference(box(-27.06,6.89,-24.12,9.05))
    for g in pieces(service):
        back("floor",prism(g,SERVICE_Z-.26,SERVICE_Z))
    stair=hall.component("backstage.west_to_stage","stair",BACK_SOURCES,level="L1",walk="support",group="backstage")
    points=stair_strip(stair,"x",-27.06,-24.12,(6.89,9.05),SERVICE_Z,STAGE,9,"floor",.35)
    sh=hall.component("backstage.west_stair_rail","rail",BACK_SOURCES,level="L1",walk="obstacle",group="backstage")
    for y in (6.96,8.98):
        rail(sh,[(-27.06,y,SERVICE_Z),(-25.59,y,(SERVICE_Z+STAGE)*.50),(-24.12,y,STAGE)],.79)
    hall.stairs.append(dict(id="backstage.west_to_stage",steps=9,z0=SERVICE_Z,z1=STAGE))
    hall.path("L1-service-West","L1",[*hall.west_path,(-27.91,SERVICE_POS[1],SERVICE_Z),(-27.455,SERVICE_POS[1],SERVICE_Z),
                  (-27.455,7.97,SERVICE_Z),*points,(-23.98,7.97,STAGE),(-22.79,7.42,STAGE)],.151)
    for index,side in enumerate((-1,1),1):
        name="S" if side<0 else "N"
        wing="L1-SOUTH-WING" if side<0 else "L1-NORTH-WING"
        room="L1-BACK-"+name
        ya,yb=sorted(((15.082 if side>0. else -15.045),side*(20.18 if side>0 else 21.6)))
        lo,hi=(-27.45,-17.62) if side>0 else (-26.95,-19.0)
        part=box(lo,ya,hi,yb).intersection(hall.footprint)
        slab=hall.component("backstage."+name+".dressing_service_floor","floor",BACK_SOURCES,level="L1",walk="support",group="backstage")
        for g in pieces(part):
            slab("floor",prism(g,STAGE-.237,STAGE))
        passage= -21.65 if side>0 else -21.07
        partition(hall,"backstage."+name+".wall","L1","y",side*15.21,(lo,hi),STAGE,STAGE+3.77,[(passage,1.12,2.31)],BACK_SOURCES)
        if side>0:
            for j,u in enumerate((-26.18,-24.85,-23.53),1):
                put=hall.fixture(room,f"MAKEUP_{j}","backstage_dressing_table",(u,19.35,STAGE),-math.pi/2)
                workbench(put,1.04)
                add_box(put,"glass",.274,-.39,.32,.39,1.08,1.70,.012)
                for y in (-.445,.445):
                    for z in (1.16,1.37,1.58):
                        put("lamp",sphere(.252,y,z,.032,.033,.038,12,6))
                seat(hall,room,"MEET-OUTER",f"DRESS_CHAIR_{j}",u,18.595,-math.pi/2,"dressing",STAGE)
            b=hall.fixture(room,"WARDROBE","dressing_wardrobe_and_clothes_hangers",(-18.26,18.98,STAGE),math.pi*.5)
            rack(b,1.26,.495,1.93)
            for y in (-.37,.03,.42):
                b("metal",tube([(-.071,y-.13,1.47),(-.071,y,1.55),(-.071,y+.13,1.47),(-.071,y-.13,1.47)],.011,9))
        else:
            for j,u in enumerate((-26.27,-25.30,-24.39),1):
                d=hall.fixture(room,f"RACK_{j}","mezzanine_storage_rack",(u,-20.96,STAGE),math.pi/2)
                rack(d,.86,.58,1.93)
            e=hall.fixture(room,"REHEARSAL_RAIL","rehearsal_mirror_and_barre",(-21.82,-21.11,STAGE))
            add_box(e,"glass",-1.85,-.073,1.74,-.036,.18,2.06,.011)
            e("metal",tube([(-1.82,.18,.91),(1.73,.18,.91)],.033,12))
            for x in (-1.7,-.32,1.49): e("metal",tube([(x,-.018,.91),(x,.18,.91)],.015,9))
        for key,u,v in (("WING_TABLE",-18.92,side*14.02),("WING_WORK_CASE",-22.91,side*13.89)):
            p=hall.fixture(wing,key,"production_worktable" if "TABLE" in key else "road_case",(u,v,STAGE))
            workbench(p,1.12) if "TABLE" in key else equipment_case(p)
        if side>0:
            path=[(passage,14.77,STAGE),(passage,15.28,STAGE),(passage,16.04,STAGE),(passage,17.28,STAGE)]
        else:
            path=[(passage,-14.67,STAGE),(passage,-15.22,STAGE),(passage,-16.30,STAGE),(passage,-17.40,STAGE)]
        hall.path("L1-backstage-room-"+name,"L1",path,.155)
    for j,y in enumerate((-10.7,-7.22,-3.91,.82,12.4),1):
        asset=hall.fixture("L1-BACK-X",f"SERVICE_BAY_{j}","equipment_holding_and_packing",(-26.42,y,SERVICE_Z))
        workbench(asset,1.12)
        for q in (-.45,.44):
            p=hall.fixture("L1-BACK-X",f"ROAD_CASE_{j}_{q}","mobile_road_case",(-25.14,y+q,SERVICE_Z))
            equipment_case(p,.81)


def control_and_tech(hall):
    ctl=hall.component("control.mezzanine.walk_slab","floor",("LQ-BALC24","LQ-STAGE24"),level="L2",walk="support",group="control")
    add_box(ctl,"floor",18.365,-3.75,20.02,3.75,BAL12-.225,BAL12,0.)
    # A narrow front stair landing joins the rear balcony without extending the control room across public rows.
    add_box(ctl,"floor",18.04,-3.72,18.365,3.72,BAL12-.226,BAL12,0.)
    refs=("LQ-BALC24","LQ-STAGE24")
    partition(hall,"control.front_wall","L2","x",18.52,(-3.75,1.53),BAL12,BAL12+1.06,[],refs)
    partition(hall,"control.front_entry","L2","x",18.52,(1.53,3.75),BAL12,BAL12+2.58,[(2.62,1.04,2.29)],refs)
    glazing=hall.component("control.sight_window","window",refs,level="L2",walk="obstacle",group="control")
    for a,b in ((-3.68,-2.43),(-2.38,-1.12),(-1.07,.18),(.223,1.48)):
        glazing("glass",axis_rect("x",18.52,a,b,BAL12+1.07,BAL12+2.28,.023))
        glazing("metal",axis_rect("x",18.52,b,b+.052,BAL12+1.02,BAL12+2.31,.096))
    partition(hall,"control.rear_partition","L2","x",20.04,(-3.75,3.75),BAL12,BAL12+2.58,[],refs)
    for y in (-3.75,3.75):
        partition(hall,"control.side_partition."+str(y),"L2","y",y,(18.36,20.04),BAL12,BAL12+2.58,[],refs)
    console=hall.fixture("L2-CTRL","OPERATIONS_CONSOLE","audio_and_lighting_console",(19.17,-.98,BAL12),role="equipment")
    workbench(console,3.95)
    add_box(console,"equipment",-.26,-1.91,.23,1.89,.896,1.037,.024)
    for y in np.linspace(-1.78,1.78,35):
        for a in (.00,.126):
            add_box(console,"shadow",-.207+a,float(y)-.006,-.107+a,float(y)+.007,1.036,1.041,.0)
            add_box(console,"trim",-.159+a,float(y)-.017,-.124+a,float(y)+.018,1.040,1.07,.004)
    for y in (-1.11,.97):
        add_box(console,"equipment",.20,y-.288,.353,y+.288,1.016,1.448,.016)
        add_box(console,"screen",.175,y-.251,.208,y+.251,1.061,1.404,.008)
    seat(hall,"L2-CTRL","MEET-OUTER","SEAT",19.68,-1.72,0.,"control",BAL12)
    hall.path("L2-control-booth","L2",[(17.3,2.62,BAL12),(18.52,2.62,BAL12),(18.96,2.62,BAL12),(19.52,2.62,BAL12)],.15)
    tech=hall.component("technical.raised_catwalk","floor",("LQ-HZ69","LQ-NOPIT18"),level="TECH",walk="support",group="technical")
    u0,v0,u1,v1=TECH_WALK
    add_box(tech,"equipment",u0,v0,u1,v1,TECH-.157,TECH,0.)
    for x in np.arange(u0+.09,u1-.08,.11):
        add_box(tech,"metal",float(x)-.011,v0+.049,float(x)+.011,v1-.049,TECH-.013,TECH-.002,0.)
    rail1=hall.component("technical.catwalk_guard","rail",("LQ-HZ69","LQ-NOPIT18"),level="TECH",walk="obstacle",group="technical")
    for y in (v0+.05,v1-.042):
        rail(rail1,[(float(x),y,TECH) for x in np.linspace(u0+.06,u1-.07,8)],1.05)
    boxes=hall.fixture("TG","MAINTENANCE_RACK","stage_lighting_technical_rack",(-24.54,12.88,TECH),role="equipment")
    rack(boxes,.59,.49,1.91)
    ladder=hall.fixture("TG","FIXED_LADDER","steel_rung_service_access",(-24.22,13.75,STAGE),role="equipment")
    for y in (-.255,.255):
        ladder("metal",tube([(0.,y,0.),(0.,y,TECH-STAGE+.45)],.027,10))
    for z in np.arange(.28,TECH-STAGE+.29,.28):
        ladder("metal",tube([(0.,-.255,float(z)),(0.,.255,float(z))],.018,10))
    hall.path("TECH-catwalk","TECH",[(float(x),11.99,TECH) for x in np.linspace(u0+.28,u1-.26,20)],.148)


def build_rooms(hall):
    seat_groups_for_meetings(hall)
    foyer_and_stairs(hall)
    foyer_furniture(hall)
    conference_asset(hall,"L2-MEET1",-1)
    conference_asset(hall,"L2-MEET2",1)
    restroom(hall)
    backstage(hall)
    control_and_tech(hall)
