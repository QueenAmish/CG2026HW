"""Walkable four-storey lodging and independent historic basement, with physical walls and stairs."""

import math

from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from rong_common import (CENTRAL_AISLE_Y, ENTRY_HALF, FLOORS, FOOTPRINT, N_ROOM_BOUNDARY, S_ROOM_BOUNDARY,
                         SIDE_AISLE_Y, SLAB, STAIR, STEP_END, WALL, XE, XW, YN, YS,
                         cuboid, eased_box, loft, polygons, prism, tube, turned)
from rong_furniture import (axis_box, basin, bed, bench, buffet, cabinet, chair, coffee_machine, console,
                            drawer_stack, guest, lamp, round_table, storage_rack, toilet)

Lodging=("RG-FOUND","RG-ALUMNI-GUEST","RG-STAY24","RG-MSE")
Ground=("RG-FOUND","RG-ALUMNI-GUEST","RG-INTERVIEW","RG-RENT")
Basement=("RG-ALUMNI-B1","RG-CE","RG-NW26")
Main=("RG-FOUND","RG-GATE21","RG-CE")
HEADROOM=2.064
WALL_W=.146
b1_box=box(-17.252,-15.418,17.352,-3.02)
WALL_LOFT_RIM=26.422


def wall_element(piece,axis,x0,x1,at,z0,z1,doors=(),width=WALL_W):
    cuts=[box(center-span*.5,z0-.002,center+span*.5,z0+HEADROOM) for center,span in doors]
    outline=polygons(box(x0,z0,x1,z1).difference(unary_union(cuts)))
    piece("plaster",prism(outline,-width*.5,width*.5,axis,at))
    base=polygons(box(x0,z0+.015,x1,z0+.127).difference(unary_union(cuts)))
    piece("trim",prism(base,-width*.5-.009,width*.5+.009,axis,at))


def portal(model,id,level,axis,at,center,width,inward,refs,leaf=True):
    z=FLOORS[level]
    door=model.group("doorways."+id,"door",refs,level=level,walk="obstacle",
                     extras={"open_for_navigation":leaf,"clear_width_m":width-.090})
    y0=center-width*.5
    y1=center+width*.5
    frame=unary_union([box(y0-.045,z,y0+.018,z+HEADROOM+.048),
        box(y1-.018,z,y1+.044,z+HEADROOM+.048),box(y0,z+HEADROOM-.021,y1,z+HEADROOM+.055)])
    door("frame",prism(frame,-.105,.105,axis,at))
    if leaf:
        fixed=y1-.018
        u0,u1=sorted((at+inward*.103,at+inward*(width-.034)))
        if axis=="xz":
            door("timber",eased_box(fixed-.032,u0,fixed+.015,u1,z+.012,z+2.033,.010))
            door("rest_panel",eased_box(fixed-.039,u0+.084,fixed-.029,u1-.096,z+.199,z+1.794,.007))
            door("metal",tube(((fixed-.045,at+inward*(width-.119),z+1.038),
                               (fixed-.073,at+inward*(width-.119),z+1.037),
                               (fixed-.088,at+inward*(width-.184),z+1.036)),.010,9))
        else:
            door("timber",eased_box(u0,fixed-.032,u1,fixed+.015,z+.012,z+2.031,.010))
            door("rest_panel",eased_box(u0+.088,fixed-.039,u1-.101,fixed-.029,z+.185,z+1.816,.007))
            door("metal",tube(((at+inward*(width-.119),fixed-.051,z+1.040),
                               (at+inward*(width-.119),fixed-.087,z+1.041),
                               (at+inward*(width-.173),fixed-.101,z+1.041)),.010,9))


def structure(model):
    opening=box(*STAIR)
    slabs={"B1":b1_box,"L1":FOOTPRINT.difference(box(-ENTRY_HALF,STEP_END,ENTRY_HALF,YN+.01).union(opening)),
           **{lv:WALL.difference(opening) for lv in ("L2","L3","L4")}}
    for lv,z in FLOORS.items():
        refs=Basement if lv=="B1" else Main
        plan=slabs[lv]
        model.add("building.floor."+lv,"inner_floor",prism(plan,z-SLAB,z),"floor",refs,level=lv,walk="support")
        model.anchor("building.floor."+lv,0)
        ceiling=z+(2.39 if lv=="B1" else 2.84 if lv=="L1" else 2.63 if lv=="L4" else 2.72)
        # Thin ceiling construction stays clear of the stair well and the split-level north foyer.
        ceiling_plan=plan
        model.add("building.ceiling."+lv,"ceiling",prism(ceiling_plan,ceiling,ceiling+.055),
                  "ceiling",refs,level=lv)
        if lv=="B1":
            foot=model.group("basement.ventilated_wall","wall",Basement,level=lv,walk="obstacle")
            stand=b1_box.boundary.buffer(.121,cap_style=2,join_style=2)
            foot("granite",prism(stand,10.18,12.908))
            for x in (-15.19,-11.97,-8.46,8.75,11.94,15.):
                foot("vent",cuboid(x-.424,-3.155,x+.424,-3.118,12.20,12.62))
                for ix in range(11):
                    xx=x-.381+ix*.075
                    foot("stone",cuboid(xx,-3.183,xx+.019,-3.121,12.22,12.597))


def stepped_stairs(model,lo,hi):
    bottom,top=FLOORS[lo],FLOORS[hi]
    rise=(top-bottom)/18.
    mid=bottom+9*rise
    front,back=-5.22,-10.27
    length=(front-back)/9.
    stairs=model.group(f"stairs.{lo}_{hi}","stair",Main+(("RG-ALUMNI-B1",) if lo=="B1" else ()),
                       level=lo,walk="support")
    rail=model.group(f"guard.{lo}_{hi}","railing",Main,level=lo,walk="obstacle")
    p0=[(-1.43,front+.17,bottom)]
    p1=[]
    north_profile=[]
    south_profile=[]
    for j in range(9):
        a=front-(j+1)*length
        b=a+length
        z=bottom+(j+1)*rise
        north_profile.extend(((b,z),(a,z)))
        p0.append((-1.43,(a+b)*.5,z))
        a2=back+j*length
        b2=a2+length
        z2=mid+(j+1)*rise
        south_profile.extend(((a2,z2),(b2,z2)))
        p1.append((1.43,(a2+b2)*.5,z2))
    north_profile.extend(((back,mid-.276),(front,bottom+rise-.276)))
    south_profile.extend(((front,top-.276),(back,mid+rise-.276)))
    stairs("stone",prism(Polygon(north_profile),-2.55,-.305,"yz"))
    stairs("stone",prism(Polygon(south_profile),.305,2.55,"yz"))
    stairs("stone",cuboid(-2.55,-11.708,2.55,back,mid-.263,mid))
    for x in (-2.548,-.307,.307,2.548):
        ascent=p0[1:] if x<0 else p1
        posts=[(x,y,z) for _,y,z in ascent]
        for xx,y,z in posts:
            rail("metal",tube(((xx,y,z+.015),(xx,y,z+.934)),.015,9))
        rail("timber",tube([(xx,y,z+.937) for xx,y,z in posts],.034,10),True)
        rail("metal",tube([(xx,y,z+.618) for xx,y,z in posts],.011,8),True)
    for x in (-2.543,2.543):
        for t in (-11.64,-11.23,-10.81,-10.31):
            rail("metal",tube(((x,t,mid+.017),(x,t,mid+.927)),.016,9))
        rail("timber",tube(((x,-11.64,mid+.928),(x,-10.31,mid+.928)),.034,9))
    for x in (-2.53,-1.79,-1.07,-.36,.36,1.07,1.79,2.53):
        rail("metal",tube(((x,-11.64,mid+.009),(x,-11.64,mid+.93)),.012,8))
    rail("timber",tube(((-2.548,-11.64,mid+.932),(2.548,-11.64,mid+.932)),.036,10))
    model.path(f"flight_{lo}_{hi}",lo,[*p0,(-1.43,-11.12,mid),(1.43,-11.12,mid),*p1,(1.43,front+.17,top)],
               .224,upper_level=hi)


def guest_floor(model,lv):
    z=FLOORS[lv]
    layouts=(
        ("north",(-17.252,-13.31,-9.36,-4.24),N_ROOM_BOUNDARY,-1.418,("twin","standard_single","large_double")),
        ("north",(4.24,8.145,12.07,17.352),N_ROOM_BOUNDARY,-1.418,("standard_single","twin","standard_single")),
        ("south",(-17.252,-10.62,-2.96),-15.422,S_ROOM_BOUNDARY,("twin","large_double")),
        ("south",(2.96,7.031,11.28,17.352),-15.422,S_ROOM_BOUNDARY,("standard_single","twin","standard_single")),
    )
    model.room(f"{lv}-FOYER",lv,"楼梯前厅与客房走廊","circulation",(-17.25,S_ROOM_BOUNDARY,17.35,-3.9),Lodging)
    pieces=model.group(f"{lv}.guest_partitions","wall",Lodging,level=lv,walk="obstacle")
    baths=model.group(f"{lv}.guest_bathrooms","wall",Lodging,level=lv,walk="obstacle")
    top=z+(2.635 if lv=="L4" else 2.725)
    n=0
    for side,xs,ya,yb,kinds in layouts:
        depth=(1. if side=="north" else -1.)
        boundary=ya if depth>0 else yb
        for x in xs:
            if abs(x)<17.:
                wall_element(pieces,"yz",ya,yb,x,z,top)
        doors=[]
        for (a,b),kind in zip(zip(xs[:-1],xs[1:],strict=True),kinds,strict=True):
            n+=1
            key=f"{lv}-G{n:02d}"
            door_x=a+.767
            model.room(key,lv,f"{lv[1]} 层客房 G{n:02d}","guest_room",(a,ya,b,yb),Lodging,"documented")
            model.rooms[key].update({"floor_z_m":z,"guest_count_scope":"documented building total; individual plan inferred"})
            portal(model,key,lv,"xz",boundary,door_x,.967,depth,Lodging)
            doors.append((door_x,.967))
            a_bath=b-1.58
            b_bath=boundary+depth*2.322
            wall_element(baths,"yz",*sorted((boundary+depth*.101,b_bath)),a_bath,z,top,
                         [(boundary+depth*1.15,.800)],.104)
            wall_element(baths,"xz",a_bath,b,b_bath,z,top,width=.104)
            portal(model,key+".bath",lv,"yz",a_bath,boundary+depth*1.15,.800,1.,Lodging,leaf=False)
            guest(model,key,(a,ya,b,yb),door_x,side,kind)
            approach_x=-3.51 if a<0 else 3.51
            start=[(0,CENTRAL_AISLE_Y,z),(approach_x,CENTRAL_AISLE_Y,z),
                   (approach_x,SIDE_AISLE_Y,z),(door_x,SIDE_AISLE_Y,z)]
            doorway=(door_x,boundary,z)
            inside=(door_x,boundary+depth*2.841,z)
            end=(door_x,boundary+depth*4.807,z)
            model.path("door_to_bedside_"+key,lv,[*start,doorway,inside,end],.217,
                       target_room=key,path_kind="guest_bedside")
            b_y=boundary+depth*1.15
            model.path("door_to_bath_"+key,lv,[doorway,(door_x,b_y,z),(a_bath+.317,b_y,z)],.153,
                       target_room=key,path_kind="guest_bath")
            if kind=="twin":
                gap_x=a+2.294
                model.path("twin_second_bed_"+key,lv,[inside,(gap_x,inside[1],z),(gap_x,end[1],z)],.119,
                           target_room=key,path_kind="twin_aisle")
            if lv=="L2" and key=="L2-G11":
                model.rooms[key]["balcony_access"]="L2 east display placement, inferred; no historic floor claim"
                model.path("L2_east_balcony_door","L2",[
                    doorway, (door_x,-12.976,z), (16.95,-12.976,z),
                    (16.95,-12.25,z),(XE-.11,-12.25,z),(XE+.483,-12.25,z)],.143,
                    placement_scope="inferred east exterior iron balcony option")
        wall_element(pieces,"xz",xs[0],xs[-1],boundary,z,top,doors)
    storage=model.room(f"{lv}-LINEN",lv,"房务柜和清洁器具","service",(-2.55,-4.36,-.8,-1.42),Lodging)
    rack=model.fixture(storage["id"],"linen_shelving","linen",point=(-1.70,-2.68,z))
    storage_rack(rack,1.17,1.76)
    seats=model.fixture(storage["id"],"small_cleaning_cabinet","cabinet",point=(-2.17,-3.544,z))
    cabinet(seats,.574,.303,1.034)


def make_spaces(model,level,rooms,refs):
    top=FLOORS[level]+(2.398 if level=="B1" else 2.840)
    z=FLOORS[level]
    walls=model.group(level+".public_walls","wall",refs,level=level,walk="obstacle")
    for id,name,use,bd,door_axis,door_side,c,width in rooms:
        x0,y0,x1,y1=bd
        model.room(id,level,name,use,bd,refs,"documented" if id in {"L1-CAFE","L1-HISTORY","L1-MEETING"} else "inferred")
        for side,a,b,at,axis,orient in (("south",x0,x1,y0,"xz",1),("north",x0,x1,y1,"xz",-1),
                ("west",y0,y1,x0,"yz",1),("east",y0,y1,x1,"yz",-1)):
            has_door=door_axis==axis and door_side==side
            exterior=level=="L1" and ((side=="west" and x0<-19.6) or (side=="east" and x1>17.3)
                    or (side=="north" and y1>-1.43) or (side=="south" and y0<-15.35))
            if not exterior:
                wall_element(walls,axis,a,b,at,z,top,[(c,width)] if has_door else ())
            if has_door:
                portal(model,id,level,axis,at,c,width,orient,refs)


def ground_spaces(model):
    z=FLOORS["L1"]
    rooms=(
      ("L1-HISTORY","荣光堂校史展示","exhibit",(2.63,-4.18,7.73,-1.418),"xz","south",3.826,1.185),
      ("L1-RECEPTION","前堂接待","reception",(-4.82,-3.79,-1.20,-1.418),"xz","south",-3.947,1.174),
      ("L1-DINING","历史餐叙和展示","dining",(-19.72,-7.27,-5.22,-1.418),"xz","south",-7.78,1.463),
      ("L1-MEETING","访谈会议室（平面复原）","meeting",(8.03,-7.27,17.352,-1.418),"xz","south",9.81,1.242),
      ("L1-CAFE","西侧大堂吧","cafe",(-19.72,-15.411,-12.41,-8.79),"xz","north",-16.84,1.205),
      ("L1-PREP","备餐洗涤间","back_of_house",(-12.13,-15.411,-7.70,-11.26),"xz","north",-9.00,1.142),
      ("L1-WC","首层公共洗手间","washroom",(-7.47,-15.411,-3.08,-11.26),"xz","north",-6.53,1.062),
      ("L1-SERV","保洁与收货","service",(6.63,-15.411,17.352,-9.77),"xz","north",7.89,1.175),
    )
    make_spaces(model,"L1",rooms,Ground)
    model.room("L1-PASSAGE","L1","入口、疏散路径与里外缓台","circulation",(-19.7,-11.26,17.35,-3.86),Ground)
    for key,points in (
        ("reception",[(-3.947,-4.63),(-3.947,-3.79),(-3.947,-3.02)]),
        ("history",[(3.826,-4.63),(3.826,-4.18),(3.826,-2.72),(4.42,-2.72)]),
        ("dining",[(-3.48,-4.63),(-3.48,-8.014),(-7.78,-8.014),(-7.78,-7.27),(-7.78,-6.26)]),
        ("meeting",[(3.62,-4.63),(3.62,-8.34),(9.81,-8.34),(9.81,-7.27),(9.81,-6.08)]),
        ("cafe",[(-3.48,-4.63),(-3.48,-8.014),(-16.84,-8.014),(-16.84,-8.79),(-16.84,-9.91)]),
        ("prep",[(-3.49,-4.63),(-3.49,-10.42),(-9.00,-10.42),(-9.00,-11.26),(-9.00,-12.31)]),
        ("wc",[(-3.49,-4.63),(-3.49,-10.42),(-6.53,-10.42),(-6.53,-11.26),(-6.53,-12.35)]),
        ("service",[(3.62,-4.63),(3.62,-8.34),(7.89,-8.34),(7.89,-9.77),(7.89,-10.92)]),
    ):
        model.path("L1_to_"+key,"L1",[(0.,-4.63,z),*[(x,y,z) for x,y in points]],.184)
    def asset(room,key,cat,x,y,height=0.,angle=0.,kind="furniture",walk="obstacle"):
        return model.fixture("L1-"+room,key,cat,point=(x,y,z+height),angle=angle,kind=kind,walk=walk)

    counter=asset("RECEPTION","front_counter","reception_desk",-2.50,-2.615)
    drawer_stack(counter,1.65,.614,1.064)
    chair(asset("RECEPTION","desk_stool","chair",-2.67,-1.78),1.,.45,.396)
    bell=asset("RECEPTION","reception_items","counter_items",-2.54,-2.44,1.08,kind="equipment")
    lamp(bell,-.55,0,0,.87)
    bell("metal",eased_box(.128,-.117,.370,.111,.008,.041,.008))
    bell("glass",eased_box(.161,-.085,.355,.079,.023,.086,.013))
    for i,(x,y) in enumerate(((-17.9,-5.53),(-15.24,-3.20),(-13.12,-5.81),(-9.48,-2.33),(-18.10,-2.25)),1):
        round_table(asset("DINING",f"round_table_{i}","dining_table",x,y),.638)
        for k in range(4):
            theta=k*math.pi*.5
            chair(asset("DINING",f"chair_{i}_{k}","chair",x-math.sin(theta)*.875,y+math.cos(theta)*.875,angle=theta))
    buffet(model,"L1-DINING",(-11.84,-2.18,z))
    for i,(x,y) in enumerate(((-18.53,-10.56),(-18.67,-13.19),(-14.04,-14.21)),1):
        round_table(asset("CAFE",f"bistro_table_{i}","bistro_table",x,y),.456)
        for k,dy in enumerate((-.688,.688),1):
            chair(asset("CAFE",f"bistro_chair_{i}_{k}","chair",x,y+dy,angle=math.pi if dy<0 else 0.))
    bar=asset("CAFE","service_counter","cafe_counter",-14.24,-10.12,angle=math.pi*.5)
    drawer_stack(bar,2.38,.792,.982)
    coffee_machine(asset("CAFE","espresso_machine","coffee_machine",-14.44,-10.0,.998,math.pi*.5,kind="equipment"))
    grinder=asset("CAFE","grinder","coffee_grinder",-14.37,-9.24,1.001,kind="equipment")
    grinder("metal",turned(0.,0.,[(0.,.114),(.044,.123),(.059,.092),(.231,.079),(.267,.092)],19))
    grinder("glass",turned(0.,0.,[(.259,.075),(.346,.136),(.399,.132)],22),True)
    serve=asset("CAFE","sink_workbench","work_sink",-13.11,-11.92, angle=-math.pi*.5,kind="equipment")
    drawer_stack(serve,1.52,.537,.854)
    basin(serve,0.,.21,.887,.68,.43)
    round_table(asset("MEETING","interview_round_table","conference_table",12.967,-4.30),1.438)
    for i in range(9):
        t=i*math.tau/9.
        chair(asset("MEETING",f"padded_chair_{i+1}","padded_chair",12.967-math.sin(t)*1.754,-4.30+math.cos(t)*1.754,
                    angle=t),1.,.476,.503)
    for i,x in enumerate((10.34,13.63,16.68)):
        frame=asset("MEETING",f"picture_{i}","wall_picture",x,-1.468,1.54,math.pi,kind="equipment",walk=None)
        axis_box(frame,"frame",-.393,-.032,.393,.009,-.302,.301,.017)
        axis_box(frame,"stone_light",-.362,-.036,.362,-.008,-.271,.269,.006)
        frame("trim",loft([[(-.151,-.039,-.14),(.196,-.039,-.121),(.12,-.039,.09),(-.139,-.039,.17)],
                         [(-.151,-.037,-.14),(.196,-.037,-.121),(.12,-.037,.09),(-.139,-.037,.17)]]))
    furniture=asset("MEETING","low_sideboard","sideboard",16.72,-4.01,angle=math.pi*.5)
    drawer_stack(furniture,2.08,.402,.916)
    for k,xx,yy,a,width in ((0,8.123,-4.28,math.pi*.5,5.66),(1,12.94,-1.485,math.pi,9.73)):
        panel=asset("MEETING",f"panelled_wall_{k}","meeting_wainscot",xx,yy,
                    angle=a,kind="architecture",walk=None)
        axis_box(panel,"timber",-width*.5,-.024,width*.5,.021,.009,.721,.012)
        for i in range(round(width/.43)):
            ax=-width*.5+.115+i*.413
            axis_box(panel,"rest_panel",ax,-.037,ax+.015,-.018,.055,.692,.004)
        for h in (.071,.720,.754):
            axis_box(panel,"trim",-width*.501,-.047,width*.501,-.019,h,h+.024,.007)
    ceiling=asset("MEETING","hanging_lights","display_lighting",13.063,-4.261,
                  kind="equipment",walk=None)
    for x in (-1.17,0.,1.17):
        ceiling("metal",tube(((x,0.,2.422),(x,0.,2.843)),.011,9))
        ceiling("stone_light",turned(x,0,[(2.387,.187),(2.432,.196),(2.531,.106),(2.542,.074)],28),True)

    history=asset("HISTORY","reading_bench","bench",6.46,-2.04,angle=math.pi)
    bench(history,1.59)
    papers=asset("HISTORY","wall_document_display","document_frame",6.16,-1.484,1.69,math.pi,
                 kind="exhibit",walk=None)
    axis_box(papers,"frame",-.69,-.03,.69,.045,-.28,.28,.023)
    for x in (-.42,.01,.42):
        axis_box(papers,"stone_light",x-.175,-.047,x+.172,-.027,-.211,.21,.007)
    for xx in (2.731,7.63):
        panel=asset("HISTORY",f"timber_wall_panel_{xx:.2f}","fluted_panel",xx,-2.814,.019,math.pi*.5,
                    kind="architecture",walk=None)
        axis_box(panel,"timber",-1.27,-.041,1.27,.021,-.019,.979,.017)
        for i in range(23):
            x=-1.21+i*.107
            axis_box(panel,"frame",x,-.059,x+.011,-.024,.032,.916,.004)
        axis_box(panel,"trim",-1.27,-.063,1.27,.024,.916,.979,.009)
    display=asset("HISTORY","study_wall_behind_bust","interpretive_wall_wainscot",5.695,-2.561,
                  kind="architecture",walk=None)
    axis_box(display,"rest_panel",-.99,-.032,.99,.101,.041,2.265,.016)
    axis_box(display,"timber",-.979,-.063,.978,-.018,.083,.907,.013)
    axis_box(display,"trim",-.992,-.092,.994,-.028,.861,.932,.015)
    axis_box(display,"trim",-.991,-.092,.992,-.032,.942,.978,.012)
    for i in range(26):
        u=-.915+i*.0735
        display("frame",tube(((u,-.067,.093),(u,-.067,.859)),.0053,7))
    for i in range(2):
        a=-.970+.98*i
        pts=((a,-.042,1.067),(a+.483,-.042,1.551),(a-.002,-.042,2.047))
        display("trim",tube(pts,.004,7))
        display("trim",tube(((a+.483,-.042,1.551),(a+.958,-.042,2.049)),.004,7))

    for room in ("PREP","SERV"):
        x,y=(-10.1,-14.63) if room=="PREP" else (13.59,-14.51)
        drawers=asset(room,"washbench","washbench",x,y,kind="equipment")
        drawer_stack(drawers,2.92,.549,.846)
        for t in (-.673,.685):
            basin(drawers,t,.183,.874,.659,.374)
        rx=x+.58 if room=="PREP" else x+1.21
        storage_rack(asset(room,"storage","open_storage",rx,y+1.78,angle=math.pi*.5),1.43)
    for i,x in enumerate((-6.53,-5.15,-3.86),1):
        cabinet(asset("WC",f"stall_partition_{i}","bathroom_partition",x+.47,-14.284),.177,1.12,1.84)
        toilet(asset("WC",f"wc_{i}","toilet",x,-14.426,kind="equipment"))
    wash=asset("WC","washstand","vanity",-4.72,-12.529,angle=math.pi*.5,kind="equipment")
    drawer_stack(wash,1.57,.520,.846)
    for v in (-.364,.381):
        basin(wash,v,.214,.882,.559,.375)


def basement_spaces(model):
    z=FLOORS["B1"]
    rooms=(
      ("B1-STAFF","历史接待职工宿舍（复原候选）","staff_quarters",(-16.95,-8.11,-4.24,-3.18),"xz","south",-6.84,1.18),
      ("B1-LINEN","布草仓储","storage",(-16.95,-15.24,-3.2,-10.02),"xz","north",-10.30,1.32),
      ("B1-WORK","后勤维修设备间","service",(4.06,-9.29,17.15,-3.18),"xz","south",7.39,1.18),
      ("B1-UTILITY","清洁材料及历史库房","storage",(3.36,-15.24,17.15,-11.02),"xz","north",9.01,1.22),
    )
    make_spaces(model,"B1",rooms,Basement)
    model.room("B1-PASSAGE","B1","历史层交通与主梯","circulation",(-17.25,-10.3,17.35,-3.21),Basement)
    for id,coords in (
      ("staff",[(0,-4.63),(-3.43,-4.63),(-3.43,-9.07),(-6.84,-9.07),(-6.84,-8.11),(-6.84,-7.18)]),
      ("linen",[(0,-4.63),(-3.43,-4.63),(-3.43,-9.07),(-10.30,-9.07),(-10.30,-10.02),(-10.30,-11.23)]),
      ("work",[(0,-4.63),(3.39,-4.63),(3.39,-10.09),(7.39,-10.09),(7.39,-9.29),(7.39,-8.26)]),
      ("utility",[(0,-4.63),(3.39,-4.63),(3.39,-10.09),(9.01,-10.09),(9.01,-11.02),(9.01,-12.01)]),
    ):
        model.path("B1_to_"+id,"B1",[(x,y,z) for x,y in coords],.177)
    for i,x in enumerate((-14.5,-11.27,-8.84),1):
        bed(model.fixture("B1-STAFF",f"older_staff_bed_{i}","staff_bed",point=(x,-5.70,z)),.93,1.907)
        drawer_stack(model.fixture("B1-STAFF",f"side_cupboard_{i}","nightstand",point=(x+.91,-4.22,z)),.462,.49,.59)
    for i in range(4):
        x=-15.66+i*2.44
        racks=model.fixture("B1-LINEN",f"shelf_{i}","linen",point=(x,-13.86,z))
        storage_rack(racks,1.833,1.969)
    for i in range(3):
        racks=model.fixture("B1-UTILITY",f"shelving_{i}","linen",point=(12.94+1.06*i,-13.70,z))
        storage_rack(racks,1.489,1.953)
    bench(model.fixture("B1-UTILITY","assembly_bench","bench",point=(6.34,-13.82,z)))
    console(model.fixture("B1-WORK","workbench","maintenance_desk",point=(12.05,-5.45,z)),2.92,.62,.865)
    service=model.fixture("B1-WORK","equipment","equipment",kind="equipment",point=(14.94,-6.21,z))
    axis_box(service,"equip",-.833,-.359,.808,.347,.064,1.118,.049)
    for i in range(8):
        axis_box(service,"inset",-.672,-.380,.667,-.353,.589+i*.052,.608+i*.052,.006)
    service("metal",tube(((-.609,.177,1.089),(-.609,.177,1.723),(-.422,.351,1.901),(.828,.351,1.901)),.035,12))


def interior(model):
    structure(model)
    for lo,hi in zip(tuple(FLOORS)[:-1],tuple(FLOORS)[1:],strict=True):
        stepped_stairs(model,lo,hi)
    basement_spaces(model)
    ground_spaces(model)
    for lv in ("L2","L3","L4"):
        guest_floor(model,lv)
