"""Sectionable historic service base, three furnished dorm levels and roof-maintenance access."""

import math

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from gh_common import (BASEMENT, BODY, DORM_REFS, LEVELS, MASONRY, SLAB, SPEC, STAIR_BOX, TOP, XW, YS, XE, YN,
                       cuboid, eased_box, polygons, prism, tube, turned)
from gh_furnishings import (block, box_desk, chair, dorm, kitchen_hood, lamp, narrow_cabinet, open_storage,
                             pinpong, shower, table, toilet, wash_bowl)
from gh_roof import CHIMNEY, breadth, high_z, t_of

B1_REFS=("GH-CIV","GH-HOSPITAL","GH-1930S","GH-MEMOIR")
CIRCULATION=("GH-MEMOIR","GH-CIV","GH-FEE-26")
ATTIC_REFS=("GH-CIV","GH-HOSPITAL","GH-2026-CIVIC","GH-W-ARCH")
DOOR_HEAD=2.178
HALL_HALF=1.18
WIDTH=.153
HEADS={"B1":2.807,"L1":3.419,"L2":2.971,"L3":3.179}


def wall(put,axis,where,a,b,bottom,high,doors=(),thick=WIDTH):
    blanks=[box(c-w*.5,bottom-.012,c+w*.5,bottom+DOOR_HEAD) for c,w in doors]
    outer=box(a,bottom,b,high)
    put("plaster",prism(polygons(outer.difference(unary_union(blanks))),-thick*.50,thick*.50,axis,where))
    skirting=box(a,bottom+.026,b,bottom+.139).difference(unary_union(blanks))
    put("trim",prism(polygons(skirting),-thick*.5-.010,thick*.5+.010,axis,where))


def door(hall,name,level,axis,at,s,width,direction,refs,leaf=True):
    z=LEVELS[level]
    ap=box(s-width*.5,z,s+width*.5,z+DOOR_HEAD)
    a,_,b,h=ap.bounds
    surround=ap.buffer(.05,join_style=2).difference(ap).intersection(box(a-.08,z,b+.08,h+.10))
    put=hall.group("interior_portal."+name,"door",refs,level=level,walk="obstacle",
                       extra={"walkthrough_leaf":"open" if leaf else "frame_only","clear_opening_width_candidate_m":width})
    put("frame",prism(surround,-.109,.109,axis,at))
    leaf_s=b-.026
    r0,r1=sorted((at+.098*direction,at+(width-.09)*direction))
    if leaf:
        if axis=="xz":
            put("timber",eased_box(leaf_s-.035,r0,leaf_s+.021,r1,z+.024,h-.047,.011))
            put("panel",eased_box(leaf_s-.040,r0+.075,leaf_s-.033,r1-.074,z+.264,h-.261,.007))
            y=at+(width-.192)*direction
            put("metal",tube(((leaf_s-.039,y,z+.984),(leaf_s-.065,y,z+1.033),
                               (leaf_s-.071,y-.086*direction,z+1.031)),.0102,9))
        else:
            put("timber",eased_box(r0,leaf_s-.036,r1,leaf_s+.020,z+.024,h-.045,.011))
            put("panel",eased_box(r0+.075,leaf_s-.039,r1-.074,leaf_s-.033,z+.263,h-.258,.008))
            x=at+(width-.181)*direction
            put("metal",tube(((x,leaf_s-.038,z+.987),(x,leaf_s-.069,z+1.024),
                              (x-.072*direction,leaf_s-.074,z+1.026)),.010,9))


def slabs(hall):
    void=box(*STAIR_BOX)
    models={"B1":BASEMENT,"L1":BODY.difference(void),"L2":BODY.difference(void),"L3":TOP.difference(void),
            "A1":box(-18.65,-1.18,18.65,1.523)}
    for lv,area in models.items():
        z=LEVELS[lv]
        refs=B1_REFS if lv=="B1" else ATTIC_REFS if lv=="A1" else DORM_REFS
        hall.add("building.floor."+lv,"indoor",prism(area,z-SLAB,z),"floor",refs,level=lv,walk="support")
        hall.control("building.floor."+lv,0)
        if lv!="A1":
            top=z+HEADS[lv]
            ceil=area if lv!="B1" else area.difference(void)
            hall.add("building.ceiling."+lv,"ceiling",prism(ceil,top,top+.062),"ceiling",refs,level=lv)
    outside=BODY.difference(TOP)
    hall.add("upper_masonry_bearing_ring","stone",prism(outside,LEVELS["L3"]-.204,LEVELS["L3"]-.031),
              "foundation",("GH-CIV","GH-1930S"),level="shell")


def flights(hall,lo,hi,step_count):
    z=LEVELS[lo]
    top=LEVELS[hi]
    riser=(top-z)/step_count
    n=step_count//2
    half=z+n*riser
    front=STAIR_BOX[3]
    attic_route=hi=="A1"
    back=-4.974 if attic_route else -5.284
    turning=-5.48 if attic_route else -5.993
    south_guard=-6.021 if attic_route else -6.378
    runway=(front-back)/n
    a=[]
    b=[]
    lower=[(-1.21,front+.17,z)]
    upper=[]
    for i in range(n):
        h0=z+(i+1)*riser
        h1=half+(i+1)*riser
        edges=(front-i*runway,front-(i+1)*runway)
        b_edges=(back+i*runway,back+(i+1)*runway)
        a.extend(((edges[0],h0),(edges[1],h0)))
        b.extend(((b_edges[0],h1),(b_edges[1],h1)))
        lower.append((-1.21,sum(edges)*.5,h0))
        upper.append((1.21,sum(b_edges)*.5,h1))
    a.extend(((back,half-.243),(front,z+riser-.243)))
    b.extend(((front,top-.243),(back,half+riser-.243)))
    put=hall.group(f"stairs.{lo}_to_{hi}","stair",CIRCULATION,level=lo,walk="support",
                    extra={"risers":step_count,"mean_riser_m":riser})
    put("stone",prism(Polygon(a),-2.128,-.242,"yz"))
    put("stone",prism(Polygon(b),.242,2.131,"yz"))
    put("stone",cuboid(-2.128,south_guard-.062,2.130,back,half-.240,half))
    hand=hall.group(f"stair_guard.{lo}_to_{hi}","railing",CIRCULATION,level=lo,walk="obstacle")
    for x in (-2.084,-.283,.283,2.088):
        arr=lower[1:] if x<0 else upper
        pt=[]
        for _,y,level in arr:
            hand("metal",tube(((x,y,level+.018),(x,y,level+.921)),.014,9))
            pt.append((x,y,level+.930))
        hand("timber",tube(pt,.035,10),True)
        hand("metal",tube([(x,y,h-.278) for x,y,h in pt],.011,8))
    xs=np.linspace(-2.089,2.089,19)
    for x in xs:
        hand("metal",tube(((float(x),south_guard,half+.013),(float(x),south_guard,half+.928)),.014,9))
    for dz in (.36,.939):
        hand("timber" if dz>.5 else "metal",tube(((-2.089,south_guard,half+dz),(2.089,south_guard,half+dz)),
                                                .033 if dz>.5 else .012,10))
    points=[*lower,(-1.21,turning,half),(1.21,turning,half),*upper,(1.21,front+.188,top)]
    hall.path(f"cross_level_stair_{lo}_{hi}",lo,points,.216,path_kind="cross_level",upper_level=hi)
    hall.stair_flights.append({"id":f"stairs.{lo}_to_{hi}.stone","lower":lo,"upper":hi,"count":step_count,
                             "riser_m":riser,"tread_m":runway,"local_mid_landing_xyz":[0.,turning,half]})


def bath_core(hall,lv,tag,x0,x1,y0,y1):
    north=tag=="wash"
    side=1. if north else -1.
    z=LEVELS[lv]
    edge=y0 if north else y1
    depth=y1-y0
    top=z+HEADS[lv]
    key=lv+("-SHOWER" if north else "-WC")
    hall.room(key,lv,("西端公共浴室" if north else "西端公共洗手间"),("shared_shower" if north else "shared_toilet"),
              (x0,y0,x1,y1),DORM_REFS,"documented", layout_state="inferred_from_historical_west_and_current_shared")
    partition=hall.group(f"apartments.{lv}.{tag}_walls","wall",DORM_REFS,level=lv,walk="obstacle")
    entrance=x0+1.287
    wall(partition,"xz",edge,x0,x1,z,top,((entrance,.976),))
    wall(partition,"yz",x1,y0,y1,z,top)
    door(hall,key,lv,"xz",edge,entrance,.976,-side,DORM_REFS)
    ix=x1-1.639
    steps=min(1.170,(depth-.572)/4)
    stalls=[(edge+side*(.24+steps*i),edge+side*(.24+steps*(i+1))) for i in range(4)]
    mouths=[((a+b)*.5,.753) for a,b in stalls]
    wall(partition,"yz",ix,*sorted((stalls[0][0],stalls[-1][1])),z,z+2.254,mouths,.081)
    for i,(a,b) in enumerate(stalls,1):
        t=(a+b)*.5
        wall(partition,"xz",a,ix,x1,z,z+2.211,thick=.082)
        if i==len(stalls):
            wall(partition,"xz",b,ix,x1,z,z+2.211,thick=.082)
        door(hall,key+f"_stall{i}",lv,"yz",ix,t,.753,1.,DORM_REFS,leaf=False)
        if north:
            shower(hall.fixture(key,"shower_"+str(i),"shower",role="equipment",at=(x1-.644,t,z),angle=-math.pi*.5))
        else:
            toilet(hall.fixture(key,"wc_"+str(i),"toilet",role="equipment",at=(x1-.651,t,z),angle=-math.pi*.5))
        points=[(0.,0.,z),(entrance,0.,z),(entrance,edge,z),(entrance,t,z),(ix+.176,t,z)]
        hall.path(key+f"_stall_{i}",lv,points,.137,path_kind="shared_sanitary",room_id=key,station=i)
    vanity=hall.fixture(key,"counter_sinks","washing_counter",role="equipment",at=(x0+.320,edge+side*depth*.568,z),
                        angle=math.pi*.5,reflect_y=(side<0))
    box_desk(vanity,.405,min(1.78,depth-2.),.822)
    for a in (-.48,.475):
        wash_bowl(vanity,a,.061,.845,.434)
        block(vanity,"glass",a-.249,.161,a+.244,.192,1.133,1.805,.014)
    supply=hall.fixture(key,"extractor","bathroom_extraction",role="equipment",walk=None,
                        at=(x1-.346,edge+side*(depth-.451),z),reflect_y=(side<0))
    block(supply,"equipment",-.212,-.194,.210,.190,2.484,2.592,.019)
    for x in np.linspace(-.161,.166,11):
        block(supply,"metal",x,-.158,x+.010,.141,2.476,2.491,.004)


def common_rooms(hall,lv,ymax):
    z=LEVELS[lv]
    top=z+HEADS[lv]
    key=lv+"-COMMON"
    purpose={"L1":("临湖门厅和接待","reception"),"L2":("公共间厅和桌球","shared_activity"),"L3":("共享学习间","study")}[lv]
    hall.room(key,lv,purpose[0],purpose[1],(-2.26,HALL_HALF,2.29,ymax),("GH-CIV","GH-MEMOIR","GH-FEE-26"),
              layout_state="inferred")
    p=hall.group(f"common_geometry.{lv}","wall",("GH-CIV","GH-MEMOIR"),level=lv,walk="obstacle")
    if lv=="L1":
        counter=hall.fixture(key,"reception","reception_counter",at=(1.65,3.943,z))
        block(counter,"shelf",-.506,-.283,.505,.309,.014,.937,.021)
        block(counter,"trim",-.522,-.299,.524,.327,.924,.979,.021)
        lamp(counter,.226,.094,.972)
        chair(hall.fixture(key,"reception_stool","chair",at=(1.57,4.73,z)),.389,.448)
        bench=hall.fixture(key,"bench","bench",at=(-1.65,3.98,z),angle=math.pi*.5)
        block(bench,"timber",-1.024,-.209,1.025,.210,.337,.462,.029)
        for x in (-.923,.918):
            block(bench,"frame",x-.062,-.150,x+.063,.137,.002,.371,.020)
        info=hall.fixture(key,"glazed_campus_notice","info_case",role="equipment",walk=None,at=(2.17,2.60,z),angle=math.pi*.5)
        block(info,"frame",-1.031,-.015,1.033,.031,1.149,2.091,.024)
        block(info,"glass",-.977,-.030,.977,-.013,1.199,2.046,.016)
    elif lv=="L2":
        wall(p,"xz",HALL_HALF,-2.25,2.29,z,top,((-.116,1.319),))
        door(hall,key,lv,"xz",HALL_HALF,-.116,1.319,1.,("GH-CIV","GH-MEMOIR"))
        pinpong(hall.fixture(key,"ping_pong","table_tennis",at=(.34,3.779,z)))
        for i,y in enumerate((2.05,5.33),1):
            chair(hall.fixture(key,"bench_seat_"+str(i),"chair",at=(1.726,y,z),angle=math.pi*.5))
        hall.path(lv+"_common_room_access",lv,[(-.116,0,z),(-.116,HALL_HALF,z),(-.116,1.98,z),(-1.144,2.049,z),
                            (-1.144,4.579,z)],.186,path_kind="public_room")
    else:
        wall(p,"xz",HALL_HALF,-2.25,2.29,z,top,((-.301,1.208),))
        door(hall,key,lv,"xz",HALL_HALF,-.301,1.208,1.,("GH-CIV","GH-ANALOG"))
        desk=hall.fixture(key,"communal_study","study_table",at=(.405,3.61,z))
        table(desk,1.949,1.242,.754)
        for i,y in enumerate((3.08,4.232),1):
            for side in (-1,1):
                x=.405+side*.922
                chair(hall.fixture(key,f"chair_{i}_{side}","chair",at=(x,y,z),angle=side*math.pi*.5))
        shelf=hall.fixture(key,"bookcase","bookcase",at=(-1.58,4.84,z),angle=math.pi*.5)
        open_storage(shelf,1.668,1.846)
        hall.path(lv+"_common_room_access",lv,[(-.301,0.,z),(-.301,HALL_HALF,z),(-.301,2.19,z),(-1.32,2.19,z),
                            (-1.32,2.94,z)],.177,path_kind="public_room")


def sleeping_level(hall,lv):
    z=LEVELS[lv]
    head=HEADS[lv]
    xs,ys,xe,yn=(TOP.bounds if lv=="L3" else BODY.bounds)
    x0,x1=xs+MASONRY,xe-MASONRY
    y0,y1=ys+MASONRY+.018,yn-MASONRY-.015
    west=x0+4.155
    centerW,centerE=-2.275,2.287
    wings=(np.linspace(west,centerW,5),np.linspace(centerE,x1,5))
    layout=SPEC["typical_dorm"]["illustrative_bed_mix"][lv]
    hall.room(lv+"-CORRIDOR",lv,"宿舍双列通廊","circulation",(x0,-HALL_HALF,x1,HALL_HALF),DORM_REFS)
    boards=hall.group(f"apartments.{lv}.dorm_partitions","wall",DORM_REFS,level=lv,walk="obstacle")
    for tag,lo,hi in (("north",HALL_HALF,y1),("south",y0,-HALL_HALF)):
        side=1. if tag=="north" else -1.
        edge=lo if side>0 else hi
        offset=0
        for xcuts in wings:
            items=[]
            for a,b in zip(xcuts[:-1],xcuts[1:],strict=True):
                offset+=1
                c=(a+b)*.50
                occupancy=layout[tag][offset-1]
                id=lv+"-"+tag[0].upper()+f"{offset:02d}"
                hall.room(id,lv,f"{lv[1]}层{('北' if side>0 else '南')}列候选宿舍{offset:02d}",
                          "dorm", (a,lo,b,hi),DORM_REFS,"documented", layout_state="inferred",
                          occupancy_class=occupancy)
                items.append((c,.965))
                door(hall,id,lv,"xz",edge,c,.965,side,DORM_REFS)
                stations=dorm(hall,id,(a,lo,b,hi),edge,tag,occupancy,head)
                inpt=(c,edge+side*.619,z)
                hall.path(id+"_door_to_room",lv,[(0.,0.,z),(c,0.,z),(c,edge,z),inpt,
                       (c,edge+side*(hi-lo-.944),z)],.189,path_kind="dorm_entry",room_id=id)
                for i,(x,y,height) in stations:
                    t=abs(y-edge)
                    clear_turn=edge+side*1.071
                    around=(t<.91 and x>c+.34)
                    route=[inpt,(c,clear_turn,z),(x,clear_turn,z),(x,y,height)] if around else [inpt,(c,y,z),(x,y,height)]
                    hall.path(id+f"_bedside_{i}",lv,route,.118,
                              path_kind="dorm_bedside",room_id=id,bed_number=i)
            wall(boards,"xz",edge,float(xcuts[0]),float(xcuts[-1]),z,z+head,items)
            for value in xcuts:
                if value in (west,x1):
                    continue
                wall(boards,"yz",float(value),lo,hi,z,z+head)
    bath_core(hall,lv,"wash",x0,west,HALL_HALF,y1)
    bath_core(hall,lv,"wc",x0,west,y0,-HALL_HALF)
    common_rooms(hall,lv,y1)


def basement(hall):
    lv="B1"
    z=LEVELS[lv]
    groups=(
       ("KITCHEN","历史厨房","kitchen",(-19.84,HALL_HALF,-2.42,6.05),-13.81,1),
       ("DINING","历史膳堂","dining",(2.48,HALL_HALF,19.87,6.041),10.47,1),
       ("WASH","备餐洗消","wash_service",(-19.84,-6.59,-10.40,-HALL_HALF),-15.171,-1),
       ("PANTRY","布草与食材库","storage",(-10.16,-6.59,-2.42,-HALL_HALF),-7.42,-1),
       ("MECH","历史设备间候选","equipment",(2.48,-6.59,10.24,-HALL_HALF),6.31,-1),
       ("STORE","后勤储存","storage",(10.43,-6.59,19.86,-HALL_HALF),14.33,-1),
    )
    hall.room("B1-CORRIDOR","B1","基座后勤通道","circulation",(-19.85,-HALL_HALF,19.85,HALL_HALF),B1_REFS)
    walls=hall.group("basement.independent_rooms","wall",B1_REFS,level=lv,walk="obstacle")
    for tag,name,use,(a,b,c,d),px,side in groups:
        key="B1-"+tag
        hall.room(key,lv,name,use,(a,b,c,d),B1_REFS,"documented" if tag in {"KITCHEN","DINING"} else "inferred",
                   current_use="unresolved", layout_state="inferred")
        entry=b if side>0 else d
        tf=d if side>0 else b
        wall(walls,"xz",entry,a,c,z,z+HEADS[lv],((px,1.113),))
        wall(walls,"xz",tf,a,c,z,z+HEADS[lv])
        for x in (a,c):
            if abs(x)<19.70:
                wall(walls,"yz",x,b,d,z,z+HEADS[lv])
        door(hall,key,lv,"xz",entry,px,1.113,side,B1_REFS)
        hall.path(key+"_service_entry",lv,[(0.,0.,z),(px,0.,z),(px,entry,z),(px,entry+side*1.092,z)],
                  .151,path_kind="historic_basement_service",room_id=key)

    def asset(room,key,kind,x,y,angle=0.,role="furniture"):
        return hall.fixture("B1-"+room,key,kind,at=(x,y,z),angle=angle,role=role)
    for i,x in enumerate((-17.11,-9.74),1):
        kitchen_hood(asset("KITCHEN","hood_and_stove_"+str(i),"stove_exhaust",x,4.452,role="equipment"))
        table(asset("KITCHEN","food_preparation_"+str(i),"preparation_table",x,2.321,math.pi*.5),1.81,.628,.854)
    for x in (-18.31,-10.00):
        aid=asset("WASH",f"washing_{x:.2f}","dish_washing",x,-5.39,role="equipment")
        box_desk(aid,.660,1.17,.864)
        for p in (-.277,.288):
            wash_bowl(aid,p,.024,.887,.465)
    for i,x in enumerate((4.79,8.746,12.766,16.778),1):
        for j,y in enumerate((3.51,5.431),1):
            t=asset("DINING",f"table_and_long_bench_{i}_{j}","dining_table_bench",x,y,math.pi*.5)
            table(t,2.707,.713,.752,True)
    for tag,start in (("PANTRY",-9.05),("STORE",11.32)):
        for i in range(4):
            open_storage(asset(tag,"rack_"+str(i),"storage_shelving",start+i*1.36,-5.977),1.197,1.954)
    cooler=asset("MECH","historic_service_system","display_service_equipment",8.338,-5.202,role="equipment")
    block(cooler,"equipment",-.771,-.453,.762,.447,.041,1.31,.035)
    for q in np.linspace(.561,1.221,12):
        block(cooler,"dark",-.545,-.462,.549,-.437,q,q+.023,.010)
    cooler("metal",tube(((-.386,.285,1.29),(-.386,.285,2.284),(-.222,.511,2.442),(-.222,1.04,2.442)),
                         .066,15))
    narr=asset("MECH","benchtop","repair_bench",4.873,-5.37,math.pi*.5)
    table(narr,1.569,.697,.877)


def attic(hall):
    lv="A1"
    z=LEVELS[lv]
    key="A1-ACCESS"
    hall.room(key,lv,"屋架检修空间","roof_maintenance",(-18.54,-5.96,18.61,5.51),ATTIC_REFS,"documented",
              layout_state="inferred")
    f=hall.fixture(key,"wood_roof_frames","primary_roof_structure",role="structure",walk="obstacle",at=(0.,0.,z))
    for x in (-15.97,-12.84,-10.37,-6.91,-3.46,3.46,6.91,10.37,12.84,15.97):
        pts=[(x,float(y),high_z(x,t_of(y))-z-.306) for y in np.linspace(-6.52,6.32,28)]
        f("beam",tube(pts,.114,13))
        for material,ends,radius in (
            ("timber",((-5.507,.891),(-1.643,.891)),.086),("timber",((1.629,.891),(5.412,.891)),.086),
            ("beam",((-6.147,.58),(-1.731,2.305)),.079),("beam",((6.077,.580),(1.819,2.383)),.079),
            ("trim",((-3.054,2.14),(3.191,2.140)),.081),
        ):
            a,b=ends
            beam=[]
            for t in np.linspace(0.,1.,11):
                y=a[0]+(b[0]-a[0])*t
                at=a[1]+(b[1]-a[1])*t
                beam.append((x,float(y),min(at,high_z(x,t_of(y))-z-.275)))
            f(material,tube(beam,radius,11))
    f=hall.fixture(key,"roof_purlins","purlins",role="structure",walk=None,at=(0.,0.,z))
    for y in (-5.71,-4.351,-2.90,-.731,.811,2.564,4.34,5.728):
        offset=t_of(y)
        margin=min(17.42,breadth(offset)-.24)
        a,b,c,d=CHIMNEY.bounds
        spans=((-margin,a-.13),(c+.13,margin)) if b-.11<y<d+.11 else ((-margin,margin),)
        for left,right in spans:
            verts=[(float(x),y,high_z(x,offset)-z-.267) for x in np.linspace(left,right,28)]
            f("beam",tube(verts,.093,13))
    guard=hall.fixture(key,"maintenance_catwalk_rails","maintenance_rail",role="railing",walk="obstacle",at=(0.,0.,z))
    for y in (-1.047,1.422):
        size=((-18.57,-2.29),(2.32,18.56)) if y<0 else ((-18.57,18.55),)
        for a,b in size:
            for xx in np.linspace(a,b,max(3,int((b-a)/.85))):
                guard("metal",tube(((xx,y,.013),(xx,y,.963)),.012,8))
            guard("metal",tube(((a,y,.962),(b,y,.962)),.026,10))
    for i,x in enumerate((-13.32,-7.982,8.181,13.03),1):
        vent=hall.fixture(key,"inspection_air_equipment_"+str(i),"ventilation_equipment",role="equipment",
                           at=(x,1.024,z))
        block(vent,"equipment",-.337,-.199,.337,.076,.081,.642,.024)
        block(vent,"timber",-.337,-.203,.337,.086,.016,.094,.013)
        for ii in range(12):
            h=.19+ii*.031
            block(vent,"dark",-.279,-.208,.278,-.191,h,h+.012,.004)
        vent("metal",tube(((-.118,-.081,.614),(-.118,-.081,.991),(-.118,.366,1.183)),.039,13))
    support=hall.fixture(key,"inspection_strip_lights","light_system",role="equipment",walk=None,at=(0.,0.,z))
    for x in (-15.2,-9.2,-4.5,4.7,9.2,15.1):
        support("metal",tube(((x,.572,2.173),(x,.572,2.51)),.014,8))
        block(support,"stone_light",x-.283,.515,x+.283,.627,2.125,2.214,.019)
    hall.path("A1_roof_walk","A1",[(1.21,-.995,z),(1.21,.027,z),(0,.027,z),( -7.0,.027,z),
              (-15.66,.027,z)],.196,path_kind="roof_maintenance")
    hall.path("A1_roof_walk_east","A1",[(.123,.027,z),(6.05,.027,z),(15.64,.027,z)],.196,path_kind="roof_maintenance")


def build_interior(hall):
    slabs(hall)
    for lo,hi,count in (("B1","L1",18),("L1","L2",24),("L2","L3",20),("L3","A1",20)):
        flights(hall,lo,hi,count)
    basement(hall)
    for lv in ("L1","L2","L3"):
        sleeping_level(hall,lv)
    attic(hall)
