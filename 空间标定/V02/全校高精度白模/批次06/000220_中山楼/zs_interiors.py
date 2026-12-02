"""Seven linked, furnished floors. A candidate layout is kept separate from published functions."""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from zs_common import (ATRIUM, CROSS_REFS, L1, LEVELS, N_DOOR_U, NORTH_WALL, PLAN, PORTAL_CENTRE, S_DOOR_U,
                       SOCIAL_REFS, SOUTH_WALL, STRUCTURE_REFS, floor_top, partition, pieces, prism, rail,
                       shifted, stair_strip, tube, turned)
from zs_fixtures import (B, activity, arc_desk, conference, display_board, dressed_lamp, dressed_sofa,
                         lavatory, low_table, seats, service_pod, service_terminal, storage, workstation)


S_CORRIDOR=-19.02
N_CORRIDOR=23.90
E_CORRIDOR=13.29
STAIRS={
    "north":(-34.79,-27.32,25.13,31.68),
    "south_west":(-33.21,-25.54,-17.42,-10.21),
    "south_east":(17.01,24.62,-17.42,-10.26),
}
LIFT=box(8.52,15.14,11.14,20.63)
LEVEL_REFS={r["level"]:tuple(r["evidence_ids"]) for r in PLAN["floors"]}


def floor_geometry(hall):
    for level,z in LEVELS.items():
        index=int(level[1:])
        rim=hall.footprint
        if index>1:
            openings=[box(x0+.11,y0+.62,x1-.07,y1-.06) for x0,x1,y0,y1 in STAIRS.values()]
            rim=rim.difference(unary_union(openings+[LIFT]))
        if index in (4,5,6,7):
            rim=rim.difference(ATRIUM)
        floor=hall.component(level+".load_bearing_floor","floor",STRUCTURE_REFS+LEVEL_REFS[level],
                            state="inferred",level=level,walk="support",group="slab")
        for g in pieces(rim):
            floor("floor",prism(g,z-(.36 if index==1 else .255),z))
        if index==1:
            for side,u0,u1,v0,v1 in (
                ("east",24.83,25.24,PORTAL_CENTRE-2.07,PORTAL_CENTRE+2.07),
                ("north",N_DOOR_U-1.38,N_DOOR_U+1.38,NORTH_WALL-.29,NORTH_WALL+.047),
                ("south",S_DOOR_U-.95,S_DOOR_U+.95,SOUTH_WALL-.046,SOUTH_WALL+.32),
            ):
                # End the landing at the source wall line. A single sill only fills the residual tolerance strip.
                for g in pieces(box(u0,v0,u1,v1).difference(hall.footprint)):
                    floor("stone",prism(g,z-.122,z))
        if index in (4,5,6,7):
            g=hall.component(level+".tall_glazing_void_railing","rail",LEVEL_REFS[level]+("ZS-FRONT23",),level=level,
                             walk="obstacle",group="interior_atrium")
            x0,y0,x1,y1=ATRIUM.bounds
            for x,y,xx,yy in ((x0,y0,x0,y1),(x0,y1,x1,y1),(x0,y0,x1,y0)):
                rail(g,[(float(a),float(b),z) for a,b in zip(np.linspace(x,xx,7),np.linspace(y,yy,7))],1.04)
                g("metal",tube([(x,y,z+.19),(xx,yy,z+.19)],.022,10))
                g("metal",tube([(x,y,z+.58),(xx,yy,z+.58)],.019,10))
        hall.anchor(level+".load_bearing_floor",0)


def access_stairs(hall):
    for key,(x0,x1,y0,y1) in STAIRS.items():
        center=(x0+x1)*.5
        y_from,y_to=y0+.62,y1-1.70
        bands=((x0+.63,center-.33),(center+.34,x1-.45))
        xa,xb=[(lo+hi)*.5 for lo,hi in bands]
        land=y1-.88
        for (level,z),(upper,h) in zip(LEVELS.items(),list(LEVELS.items())[1:]):
            mid=(z+h)*.5
            r=hall.component(f"{level}.{key}.two_flights","stair",CROSS_REFS,level=level,
                             walk="support",group="stair_structure")
            a=stair_strip(r,"y",y_from,y_to,bands[0],z,mid,11,material="stone",body_depth=.222)
            b=stair_strip(r,"y",y_to,y_from,bands[1],mid,h,11,material="stone",body_depth=.23)
            B(r,"stone",x0+.22,y_to,x1-.09,y1-.22,mid-.254,mid,.004)
            # Retain small approach strips at every slab edge, independent of the structural runs.
            for lo,hi,datum in ((*bands[0],z),(*bands[1],h)):
                B(r,"stone",lo,y_from-.12,hi,y_from,datum-.245,datum,0.)
            cr=hall.component(f"{level}.{key}.flights_guardrails","rail",CROSS_REFS,level=level,walk="obstacle",
                              group="stair_railing")
            for (lo,hi),zlo,zhi in ((bands[0],z,mid),(bands[1],h,mid)):
                for u in (lo+.065,hi-.065):
                    rail(cr,[(u,y_from,zlo),(u,(y_from+y_to)*.5,(zlo+zhi)*.5),(u,y_to,zhi)],.978)
            rail(cr,[(x0+.43,y1-.31,mid),(center,y1-.31,mid),(x1-.21,y1-.31,mid)],1.03)
            paths=[(xa,y_from-.29,z),*a,(xa,land,mid),(xb,land,mid),*b,(xb,y_from-.29,h)]
            hall.path(f"{key}.{level}_to_{upper}",upper,paths,.207,stair=key)
            hall.stairs.append(dict(id=f"{level}.{key}.two_flights",from_level=level,to_level=upper,
                                    from_z=z,to_z=h,treads=len(a)+len(b),state="inferred",
                                    plan_source="ZS-L1-CAD21" if key.startswith("south") else "geometry_candidate"))
        # The bays connect to each hall through a real north-flying opening.
        for level,z in LEVELS.items():
            clear=floor_top(level)-.26
            partition(hall,level+"."+key+".approach",level,"y",y0,(x0+.09,x1-.035),z,clear,
                      [(xa,1.71,2.33),(xb,1.69,2.33)],CROSS_REFS,group="stair_partition")
            partition(hall,level+"."+key+".left_spandrel",level,"x",x0+.16,(y0,y1-.09),z,clear,[],CROSS_REFS,group="stair_partition")
            partition(hall,level+"."+key+".right_spandrel",level,"x",x1-.11,(y0,y1-.09),z,clear,[],CROSS_REFS,group="stair_partition")
            if level=="L7":
                cr=hall.component("L7."+key+".landing_safety_guard","rail",CROSS_REFS,level=level,walk="obstacle",
                                  group="stair_railing")
                rail(cr,[(x0+.23,y_from+.07,z),(xa+.05,y_from+.07,z),(center-.06,y_from+.07,z)],1.02)
            if level!="L7":
                yy=N_CORRIDOR if key=="north" else S_CORRIDOR
                hall.path(f"{level}.{key}.stair_approach",level,[(xa,yy,z),(xa,y0-.235,z),(xa,y_from-.29,z)],.207)
            if level!="L1":
                yy=N_CORRIDOR if key=="north" else S_CORRIDOR
                hall.path(f"{level}.{key}.stair_exit",level,[(xb,y_from-.29,z),(xb,y0-.25,z),(xb,yy,z)],.207)


def functional_use(kind):
    return {"office":"office","research":"laboratory_office","media":"office","archive":"archive","service":"public_service",
            "printer":"equipment_room","training":"meeting","meeting":"meeting","conference":"conference","lounge":"lounge",
            "staff":"staff_recreation","pantry":"pantry","restroom":"restroom","pods":"public_lounge"}[kind]


def workstation_set(hall,room,key,x,y,z,kind="office",angle=0.):
    desk=hall.fixture(room,key,"staff_workstation",(x,y,z),angle)
    workstation(desk,kind)
    dx,dy=math.sin(angle)*.682,-math.cos(angle)*.682
    hall.instance("swivel",room+"."+key+".rolling_chair",room,(x+dx,y+dy,z),angle+math.pi,state="inferred")


def storage_set(hall,room,key,x,y,z,files=False,angle=0.,width=1.36):
    f=hall.fixture(room,key,"archive_and_door_cabinet" if files else "door_storage",(x,y,z),angle)
    storage(f,width=width,open_file=files)


def generic_fit(hall,room,kind,bounds,z,entry_side):
    x0,y0,x1,y1=bounds
    cx,cy=(x0+x1)*.5,(y0+y1)*.5
    width=x1-x0
    far=y0+.66 if entry_side=="north" else y1-.67
    direction=1. if entry_side=="north" else -1.
    against=0. if direction>0. else math.pi
    # Light fitting above the centre of the checking zone is suspended below the plaster lid.
    level=hall.rooms[room]["level"]
    if kind not in {"service","pods","conference","staff"}:
        l=hall.fixture(room,"diffused_ceiling_light","linear_ceiling_light",(cx,cy,floor_top(level)-.521),role="light",walk=None)
        dressed_lamp(l)
    if kind in {"office","research","media","service"}:
        cols=min(4,max(1,int((width-1.31)/2.01)))
        for j,x in enumerate(np.linspace(x0+1.16,x1-1.26,cols) if cols>1 else (cx,)):
            workstation_set(hall,room,f"desk{j+1:02}",x,far+direction*.81,z,kind,angle=against+math.pi)
        if y1-y0>6.34 and width>9.2:
            for j,x in enumerate(np.linspace(x0+1.32,x1-1.31,3)):
                workstation_set(hall,room,f"collaboration{j+1:02}",float(x),far+direction*2.73,z,kind,against+math.pi)
        storage_set(hall,room,"records",cx,far,z,files=kind in {"research","service"},angle=(math.pi if direction>0. else 0.))
        if width>8.1:
            visitor=hall.fixture(room,"side_consultation_table","reading_and_consultation",(x1-1.14,far+direction*3.41,z))
            low_table(visitor)
    elif kind in {"archive","printer"}:
        bands=min(9,max(2,int((width-1.)/1.04)))
        for j,x in enumerate(np.linspace(x0+.83,x1-.83,bands)):
            if kind=="printer" and j%2==0:
                up=hall.fixture(room,f"print_{j:02}","multi_function_print_terminal",(float(x),far+.29*direction,z),against,role="equipment")
                service_terminal(up,True)
            else:
                storage_set(hall,room,f"file_{j:02}",float(x),far-.22*direction,z,True,width=.94,angle=(math.pi if direction>0. else 0.))
        if kind=="archive" and width>7.4:
            workstation_set(hall,room,"indexing",x0+1.17,cy-.49*direction,z,"research",angle=math.pi if direction>0. else 0.)
    elif kind in {"meeting","training","conference"}:
        span=min(11.6,max(2.8,width-2.71))
        p=hall.fixture(room,"table_and_microphone_array","conference_table",(cx,cy,z))
        conference(p,span,1.49 if kind!="conference" else 1.88)
        chair_y=1.24 if kind=="conference" else 1.04
        seat_count=max(3,int(span/.91))
        for j,x in enumerate(np.linspace(cx-span*.455,cx+span*.455,seat_count)):
            for side in (-1.,1.):
                hall.instance("visitor",room+f".chair_{j+1:02}_{int(side)}",room,(float(x),cy+side*chair_y,z),
                              (0. if side>0 else math.pi),state="inferred")
        panel=hall.fixture(room,"display_and_trim","conference_display",(x1-.295,cy,z),-math.pi/2.,role="equipment")
        display_board(panel,w=min(3.46,y1-y0-1.08))
        if kind=="conference":
            for j,x in enumerate(np.linspace(cx-span*.426,cx+span*.426,4)):
                l=hall.fixture(room,f"pendants{j:02}","conference_strip_light",(float(x),cy,floor_top(level)-.600),role="light",walk=None)
                dressed_lamp(l)
    elif kind in {"lounge","pods","staff"}:
        count=2 if width>5.6 else 1
        for j,x in enumerate(np.linspace(x0+1.32,x0+min(width-1.52,4.05),count) if count==2 else (cx,)):
            a=hall.fixture(room,f"sofa{j:02}","stitched_lounge_sofa",(float(x),far,z),against)
            dressed_sofa(a,1.99)
            b=hall.fixture(room,f"magazine_{j:02}","magazines_and_lounge_table",(float(x),far+direction*1.23,z))
            low_table(b)
        if kind=="staff":
            for j,x in enumerate(np.linspace(cx+.22,x1-.88,3)):
                a=hall.fixture(room,f"exercise_{j:02}","treadmill" if j==1 else "floor_mounted_stationary_cycle",
                               (float(x),cy+.42,z),.07 if j%2==0 else -.048,role="equipment")
                activity(a,bike=j!=1)
            storage_set(hall,room,"staff_books",x1-.64,far,z,True,width=.96,angle=math.pi)
            for j,x in enumerate((cx-2.82,cx+2.60)):
                l=hall.fixture(room,f"warm_clearing_strip{j}","linear_ceiling_light",(x,cy,floor_top(level)-.525),role="light",
                               walk=None,state="photo_estimated")
                dressed_lamp(l)
        elif width>7.5:
            storage_set(hall,room,"magazine_storage",x1-.83,far,z,True,width=1.02,angle=math.pi if direction>0. else 0.)
    elif kind=="pantry":
        a=hall.fixture(room,"wet_counter_and_crockery","staff_tea_service",(cx,far,z),against,role="fixture")
        for x in (-1.14,0.,1.14):
            B(a,"desk",x-.55,-.31,x+.55,.34,.041,.861)
            B(a,"trim",x-.55,-.335,x+.55,.345,.846,.914,.012)
            B(a,"shadow",x-.311,-.337,x+.24,-.320,.628,.656,.006)
        B(a,"porcelain",-.272,-.19,.27,.237,.911,.953)
        B(a,"metal",-.237,-.162,.239,.215,.941,.963)
        a("metal",tube([(0,.18,.968),(0,.188,1.174),(0,.041,1.174)],.024,12))
        B(a,"equipment",.815,-.07,1.405,.246,.914,1.239)
        B(a,"glass",.847,-.094,1.24,-.071,.957,1.194)
        storage_set(hall,room,"supplies",x1-.92,far,z,False,angle=math.pi if direction>0. else 0.,width=1.08)
    elif kind=="restroom":
        case=hall.fixture(room,"frosted_partition_and_cubicle_doors","wc_cubicle_partition",(cx,cy,z),role="fixture")
        far_c=far+direction*.218
        for j,x in enumerate(np.linspace(cx-1.16,cx+1.29,3)):
            q=hall.fixture(room,f"cubicle_{j+1:02}","wc_with_flush_and_seat",(float(x),far_c,z),against,role="fixture")
            lavatory(q,True)
            xx=float(x)-cx-.59
            lo,hi=sorted((far-cy-direction*.27,far-cy+direction*1.29))
            B(case,"lining",xx-.039,lo,xx+.040,hi,.112,1.984)
            B(case,"metal",xx-.052,hi-.030,xx+.053,hi+.008,.09,2.04)
        for j,x in enumerate((x0+.65,x1-.68)):
            q=hall.fixture(room,f"handwash_{j+1:02}","basin_with_tap_and_mirror",
                           (x,far+direction*1.45,z),against,role="fixture")
            lavatory(q)


NORTH_PROGS={
    "L2":(("财务业务与综合接待","service"),("集中核算工作间","office"),("财务文件室","archive"),("对外业务会商","meeting"),("公共卫生间","restroom")),
    "L3":(("电梯侧文化阅览区","lounge"),("科研协调工作室","research"),("科研文件阅览","archive"),("项目会谈间","meeting"),("洁具与保洁间","restroom")),
    "L4":(("机关职工小家","staff"),("职工活动会谈","meeting"),("机关办公组","office"),("公共阅读和等候","lounge"),("洗手与设备","restroom")),
    "L5":(("人员服务与材料接收","service"),("人事工作室","office"),("保密文件存放","archive"),("审计接待会商","meeting"),("卫生间","restroom")),
    "L6":(("六楼会议室","conference"),("会前等候暨窗边坐席","lounge"),("会议会务间","office"),("会议耗材及印务","printer"),("卫生间","restroom")),
    "L7":(("宣传与出版编辑","media"),("图文审校会议","meeting"),("编辑素材存档","archive"),("茶水与清洁补给","pantry"),("卫生间","restroom")),
}

SOUTH_PROGS={
    "L1":(("南翼首层开敞办公","office"),("档案收发","archive"),("行政办公室组甲","office"),("行政办公室组乙","office"),
          ("行政办公室组丙","office"),("行政办公室组丁","office"),("首层南翼卫生间","restroom")),
    "L2":(("财务文件核对","archive"),("集中核算办公","office"),("财务业务会谈","meeting"),("报账与协作","service"),
          ("备品和设备处","printer"),("公共卫生间","restroom")),
    "L3":(("科研资料收录","archive"),("科研项目办公","research"),("科研专题讨论","training"),("项目评审办公","research"),
          ("科研办公室","office"),("公共卫生间","restroom")),
    "L4":(("部门文件档案","archive"),("行政协作办公室","office"),("小组讨论室","meeting"),("业务接待","lounge"),
          ("职工备品与茶水","pantry"),("公共卫生间","restroom")),
    "L5":(("人事档案","archive"),("行政办公室","office"),("人员工作会谈","meeting"),("审计办公","research"),
          ("审计文件与印务","printer"),("公共卫生间","restroom")),
    "L6":(("会议资料柜及印务","printer"),("六楼行政办公","office"),("小型会议","meeting"),("六楼接待办公","office"),
          ("会务准备处","pantry"),("公共卫生间","restroom")),
    "L7":(("稿件档案","archive"),("宣传编辑办公","media"),("七楼会议室","meeting"),("编辑协同间","media"),
          ("办公茶水间","pantry"),("公共卫生间","restroom")),
}


def room_envelope(hall,key,level,name,kind,extent,entry,*,style="inferred",fit=True,close=True):
    refs=LEVEL_REFS[level]
    z=LEVELS[level]
    top=floor_top(level)-.268
    x0,y0,x1,y1=extent
    mid=(x0+x1)*.5
    wall=y1 if entry=="north" else y0
    hall.room(key,name,level,functional_use(kind),extent,refs,style)
    if close:
        width=1.72 if kind in {"conference","service","staff"} else 1.22
        partition(hall,key+".corridor_screen",level,"y",wall,(x0,x1),z,top,[(mid,width,2.34)],refs)
        for label,u in (("left",x0),("right",x1)):
            shell=hall.component(key+".side_"+label,"wall",refs,level=level,walk="obstacle",group="partition")
            B(shell,"fine",u-.055,y0,u+.055,y1,z,top,0.)
        nearby=wall+.69 if entry=="north" else wall-.69
        deep=wall-.67 if entry=="north" else wall+.67
        # The south office furniture starts beyond this verified doorway and circulation envelope.
        hall.path(key+".clear_doorway",level,[(mid,nearby,z),(mid,wall,z),(mid,deep,z)],.20)
        hall.transition_notes.append(dict(room_id=key,level=level,wall_axis="y",door_center_local_m=[mid,wall],clear_width_m=width))
    if fit:
        generic_fit(hall,key,kind,extent,z,entry)


def south_rooms(hall,level):
    if level=="L1":
        bay=[(-33.83,-20.76),(-20.57,-15.29),(-15.08,-9.92),(-9.70,-4.83),(-4.63,.145),(2.38,8.33),(8.57,24.55)]
    else:
        bay=[(-33.87,-26.01),(-25.80,-16.59),(-16.36,-6.72),(-6.53,4.35),(4.57,14.14),(14.36,24.55)]
    for j,((a,b),(name,kind)) in enumerate(zip(bay,SOUTH_PROGS[level]),1):
        if level=="L1" and j==7:
            room_envelope(hall,"L1-S07",level,name,"restroom",(15.42,-28.10,b,-21.73),"north",style="documented_zone")
            room_envelope(hall,"L1-S08",level,"南翼文件与复印","printer",(a,-28.10,15.21,-21.73),"north",style="inferred")
        else:
            room_envelope(hall,f"{level}-S{j:02}",level,name,kind,(a,-28.105,b,-21.735),"north",
                          style="documented_zone" if level=="L1" else "documented_use_inferred_position")
    # The inner side of the wide southern hall has additional staffed bays between the two stairs.
    kind="printer" if level in {"L1","L5"} else "meeting"
    room_envelope(hall,level+"-SWING",level,"协作与备品" if kind=="printer" else "庭院侧协作间",kind,
                  (-24.80,-16.96,-11.83,-10.13),"south")
    room_envelope(hall,level+"-SEWING",level,"共享阅览等候","lounge",(-11.64,-16.96,6.98,-10.14),"south")


def north_service(hall):
    z=L1
    for key,name,kind,extent in (
        ("L1-USC-PODS","大学服务中心太空舱候办","pods",(-26.65,26.46,-19.44,31.97)),
        ("L1-USC-PRINT","大学服务中心线下自助区","printer",(-19.29,26.42,-7.05,31.97)),
        ("L1-USC-DESK","大学服务中心弧形办事台","service",(-3.80,26.43,7.32,31.97)),
        ("L1-USC-READ","大学服务中心刊物等候区","lounge",(7.50,26.46,15.42,31.97)),
        ("L1-USC-HELP","人工帮办与办事区","service",(15.63,26.46,24.61,31.97)),
    ):
        open_fit=key.endswith("-READ") or key.endswith("-HELP")
        room_envelope(hall,key,"L1",name,kind,extent,"south",
                      style="photo_documented_furniture_unverified_wing_allocation",fit=open_fit,close=key.endswith("-HELP"))
    pods="L1-USC-PODS"
    for i,(x,w) in enumerate(((-24.68,True),(-22.22,False),(-20.31,False))):
        p=hall.fixture(pods,f"pod_{i+1:02}","curved_acoustic_pod_seat",(x,30.53,z),state="photo_estimated")
        service_pod(p,wide=w)
    t=hall.fixture(pods,"reading_low_table","periodical_table",(-24.65,28.80,z),state="photo_estimated")
    low_table(t,long=True)
    storage_set(hall,pods,"periodical_back_case",-23.55,31.52,z,True)
    for j,x in enumerate(np.linspace(-18.45,-8.32,9)):
        p=hall.fixture("L1-USC-PRINT",f"terminal_{j:02}","campus_card_and_print_terminal",(float(x),30.89,z),
                       role="equipment",state="photo_estimated")
        service_terminal(p,print_unit=j in (0,3,5,8))
    storage_set(hall,"L1-USC-PRINT","ink_door_cabinet",-18.50,27.17,z,False,angle=math.pi)
    d=hall.fixture("L1-USC-DESK","arcuate_desk","two_tier_casework_service_counter",(4.51,28.56,z),role="fixture",
                   state="photo_estimated")
    arc_desk(d)
    for j,x in enumerate((3.11,4.51,5.88)):
        hall.instance("swivel",f"L1-USC-DESK.attendant_{j+1}","L1-USC-DESK",(x,29.74,z),math.pi)
    k=hall.fixture("L1-USC-DESK","status_board","electronic_service_status_wall",(1.76,31.45,z),role="equipment",
                   state="photo_estimated")
    display_board(k,4.65)
    hall.sign("L1-USC-DESK.raised_letters","SYSUSC",(1.33,30.61,z+.313),0.,.84,SOCIAL_REFS,"L1","L1-USC-DESK")
    sign_stand=hall.fixture("L1-USC-DESK","low_raised_letter_foot","freestanding_letters_floor_plinth",(1.33,30.61,z),
                            role="fixture",state="inferred")
    B(sign_stand,"stone",-1.60,-.162,1.60,.17,.005,.079,.017)
    for id,x in (("queue_west",2.69),("queue_east",6.58)):
        p=hall.fixture("L1-USC-DESK",id,"barrier_rope_stanchion",(x,26.56,z),role="fixture",state="inferred")
        p("metal",turned(0,0,((.006,.145),(.034,.135),(.061,.089),(.853,.029),(.928,.046)),22))
    for group in (pods,"L1-USC-PRINT","L1-USC-DESK","L1-USC-READ"):
        xb,_,xe,_=hall.rooms[group]["bounds_local_m"]
        for k,x in enumerate(np.linspace(xb+1.18,xe-1.18,max(2,int((xe-xb)/2.85)))):
            l=hall.fixture(group,f"light_band_{k:02}","suspended_linear_light",(float(x),28.68,z+2.86),role="light",walk=None,
                           state="photo_estimated")
            dressed_lamp(l)
    for key,x in (("pods",-24.63),("print",-13.23),("concierge",4.51),("reading",11.69)):
        stop=26.97 if key=="concierge" else 27.79 if key!="reading" else 26.59
        hall.path("L1.USC_"+key,"L1",[(x,N_CORRIDOR,z),(x,stop,z)],.23)


def north_rooms(hall,level):
    if level=="L1":
        north_service(hall)
        return
    bay=[(-26.77,-12.38),(-12.17,-2.62),(-2.40,7.52),(7.72,15.44),(15.65,24.58)]
    for i,((a,b),(name,kind)) in enumerate(zip(bay,NORTH_PROGS[level]),1):
        room_envelope(hall,f"{level}-N{i:02}",level,name,kind,(a,26.02,b,32.012),"south",
                      style="interior_photographs_supplemented" if (level,i) in {("L4",1),("L6",1)} else "documented_use_inferred_position")


def elevator_and_spine(hall,level):
    z=LEVELS[level];ceil=floor_top(level)-.26
    refs=LEVEL_REFS[level]
    x0,y0,x1,y1=LIFT.bounds
    lift=hall.component(level+".elevator.shaft_surround_and_landing","wall",refs,level=level,walk="obstacle",
                       group="interior_elevator")
    B(lift,"wall",x0-.11,y0-.12,x1+.05,y0+.043,z,ceil,0.)
    B(lift,"wall",x0-.11,y1-.032,x1+.05,y1+.119,z,ceil,0.)
    B(lift,"wall",x0-.131,y0,x0+.047,y1,z,ceil,0.)
    for a,b in ((y0,16.08),(17.36,18.05),(19.40,y1)):
        B(lift,"wall",x1-.03,a,x1+.148,b,z,ceil,0.)
    for a,b in ((16.08,17.36),(18.05,19.40)):
        B(lift,"wall",x1-.03,a,x1+.151,b,z+2.29,ceil,0.)
        B(lift,"metal",x1+.087,a+.024,x1+.102,b-.024,z+.04,z+2.269,.006)
        B(lift,"shadow",x1+.098,(a+b)*.5-.008,x1+.111,(a+b)*.5+.008,z+.055,z+2.225,.003)
        B(lift,"equipment",x1+.151,b+.079,x1+.193,b+.186,z+1.05,z+1.495,.010)
        B(lift,"glass",x1+.153,(a+b)*.5-.214,x1+.207,(a+b)*.5+.215,z+2.37,z+2.518,.006)
    # Mechanical shaft is left closed. The verified routes use the physical stairs.
    a,b=((17.41,-8.88,24.55,-3.45),(17.41,6.43,24.58,13.56))
    r={"L1":(("门厅咨询等候","lounge"),("楼梯侧办事咨询","service")),
       "L2":(("表单与复印","printer"),("财务简谈","meeting")),
       "L3":(("项目支持工作室","research"),("电梯侧小型阅览","lounge")),
       "L4":(("公共展陈和候访","lounge"),("机关会谈","meeting")),
       "L5":(("部门项目会谈","meeting"),("文件周转窗口","service")),
       "L6":(("会务与接待","lounge"),("会议设备与打印","printer")),
       "L7":(("图文设备和印务","printer"),("小型编辑办公室","media"))}
    for i,((name,kind),extent) in enumerate(zip(r[level],(a,b)),1):
        key=f"{level}-E{i:02}"
        u0,v0,u1,v1=extent
        if level=="L7":
            u1=23.49
            extent=u0,v0,u1,v1
        hall.room(key,name,level,functional_use(kind),extent,refs,"functional_infill")
        for j,y in enumerate((v0,v1)):
            part=hall.component(key+f".end_partition{j}","wall",refs,level=level,walk="obstacle",group="partition")
            B(part,"fine",u0,y-.051,u1,y+.054,z,ceil,0.)
        center=(v0+v1)*.5
        partition(hall,key+".west_screen",level,"x",u0,(v0,v1),z,ceil,[(center,1.53,2.32)],refs)
        generic_fit(hall,key,kind,extent,z,"south")
        hall.path(key+".entry",level,[(u0-.72,center,z),(u0,center,z),(u0+.53,center,z)],.187)
    if level=="L1":
        key="L1-CENTRAL-FOYER"
        hall.room(key,"三拱门厅与服务导览","L1","lounge",(8.32,-2.48,24.62,5.98),refs,"documented_main_entry_with_inferred_furniture")
        bench=hall.fixture(key,"reception_lounge","paired_waiting_bench",(9.8,4.40,z),math.pi)
        dressed_sofa(bench,2.04)
        bench=hall.fixture(key,"second_waiting_bench","paired_waiting_bench",(9.90,-1.41,z))
        dressed_sofa(bench,2.03)
        sign=hall.fixture(key,"campus_service_map_panel","map_and_directions",(24.32,5.04,z),math.pi/2.,role="equipment")
        display_board(sign,1.41)
    for v in (-15.47,-12.99,-10.19,-7.42,-4.58,-1.38,1.57,4.54,7.71,10.54,13.03,15.79,18.39,21.17,23.81):
        k=hall.component(f"{level}.hallway.light.{v:+06.2f}","light",refs,level=level,group="interior_lighting")
        dressed_lamp(lambda m,g:k(m,shifted(g,E_CORRIDOR,v,ceil-.175,angle=math.pi/2.)))


def routes_and_controls(hall):
    for level,z in LEVELS.items():
        hall.path(f"{level}.cross_campus_hall",level,[(-32.,S_CORRIDOR,z),(-25.4,S_CORRIDOR,z),(-14.5,S_CORRIDOR,z),(1.26,S_CORRIDOR,z),
                  (E_CORRIDOR,S_CORRIDOR,z),(E_CORRIDOR,-8.9,z),(E_CORRIDOR,PORTAL_CENTRE,z),(E_CORRIDOR,14.11,z),
                  (E_CORRIDOR,N_CORRIDOR,z),(-5.38,N_CORRIDOR,z),(-16.45,N_CORRIDOR,z),(-32.0,N_CORRIDOR,z)],.255)
    hall.path("L1.east_steps_vestibule_to_hall","L1",hall.entry_routes["east"]+[(24.90,PORTAL_CENTRE,L1),(22.66,PORTAL_CENTRE,L1),
              (19.,PORTAL_CENTRE,L1),(E_CORRIDOR,PORTAL_CENTRE,L1)],.242)
    hall.path("L1.north_road_steps_to_service","L1",hall.entry_routes["north"]+[(N_DOOR_U,NORTH_WALL-.32,L1),(N_DOOR_U,27.47,L1),
              (N_DOOR_U,N_CORRIDOR,L1),(1.69,N_CORRIDOR,L1)],.242)
    hall.path("L1.south_ecological_lot_steps_to_hall","L1",hall.entry_routes["south"]+[(S_DOOR_U,SOUTH_WALL+.31,L1),
              (S_DOOR_U,-23.71,L1),(S_DOOR_U,S_CORRIDOR,L1)],.227)
    hall.path("site.west_courtyard","L1",hall.entry_routes["courtyard"],.242)
    for key,points in hall.entry_routes.items():
        if key=="courtyard":
            continue
        if key=="east":
            more=[(24.85,PORTAL_CENTRE,L1),(23.44,PORTAL_CENTRE,L1)]
        elif key=="north":
            more=[(N_DOOR_U,NORTH_WALL-.09,L1),(N_DOOR_U,NORTH_WALL-1.1,L1)]
        else:
            more=[(S_DOOR_U,SOUTH_WALL+.09,L1),(S_DOOR_U,SOUTH_WALL+1.1,L1)]
        for i,q in enumerate([points[-3],points[-2],points[-1],*more]):
            hall.contact(f"{key}_threshold_sample_{i+1}",q)


def build_interiors(hall):
    floor_geometry(hall)
    seats(hall)
    access_stairs(hall)
    for level in LEVELS:
        south_rooms(hall,level)
        north_rooms(hall,level)
        elevator_and_spine(hall,level)
    routes_and_controls(hall)
