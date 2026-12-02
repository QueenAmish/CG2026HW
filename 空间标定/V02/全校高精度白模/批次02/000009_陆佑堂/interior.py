"""The five finished floorplates, purpose-furnished rooms and walkable twin stairs."""

import math

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from demo import DEMO_BOUNDS, DEMO_DOOR_X, DEMO_SPINE_V, demo_room, fifth_experiment, fifth_library, science_gallery
from design import (A, B, DEMO_SOURCES, ENTRY, FIFTH_SOURCES, FOOTPRINT, INNER_X, INNER_Y,
                    L1, L2, L3, L4, L5, OCCUPIED_X, OCCUPIED_Y, STAIR_CENTRES, STAIR_HALF_WIDTH,
                    STAIR_TURN, STAIR_V0, STAIR_V1, Z)
from fixtures import cabinet, chair, monitor, room_furniture, table
from kit import Plane, cube, eased, prism, rod


CORR = 1.067
ROOM_SOURCES=("LY-03","LY-12","LY-13","LY-15")


def component(g,id,desc,role,level,refs=ROOM_SOURCES,state="inferred",walk="obstacle",room=None,group=None):
    return g.component(id,desc,role,level,group or level,state,refs,walk=walk,room=room)


def floorplates(g):
    cuts=unary_union([box(x-STAIR_HALF_WIDTH,STAIR_V0,x+STAIR_HALF_WIDTH,STAIR_V1) for x in STAIR_CENTRES])
    plans={}
    for level,z in Z.items():
        outline=box(-OCCUPIED_X,-OCCUPIED_Y,OCCUPIED_X,OCCUPIED_Y) if level=="L5" else FOOTPRINT
        full=outline.difference(cuts) if level!="L1" else outline.union(ENTRY)
        plans[level]=full
        add=component(g,"floor-"+level,level+"｜闭合楼板、入口与楼梯真实洞口","floor",level,
                      ("LY-01","LY-03","LY-12"),walk="support")
        add("stone_soft" if level in ("L1","L3","L4") else "plaster",prism(full,z-.221,z))
    return plans


def wall(g,add,a,b,z,head,doors=(),thick=.147):
    a=np.asarray(a)
    b=np.asarray(b)
    direction=(b-a)/np.linalg.norm(b-a)
    length=float(np.linalg.norm(b-a))
    n=(direction[1],-direction[0])
    plane=Plane(tuple(a),tuple(direction),n)
    opening=[box(p-w*.5,z-.019,p+w*.5,z+h) for p,w,h in doors]
    aperture=box(0.,z-.012,length,head)
    if doors:
        aperture=aperture.difference(unary_union(opening))
    add("wall",plane.extrude(aperture,-thick*.5,thick*.5))
    sill=box(0.,z+.025,length,z+.131)
    if doors:
        sill=sill.difference(unary_union(opening))
    add("stone",plane.extrude(sill,-thick*.5-.016,-thick*.5+.013))
    add("stone",plane.extrude(sill,thick*.5-.013,thick*.5+.016))
    for p,w,h in doors:
        for t in (-1,1):
            x=p+t*w*.5
            add("wood",plane.block(x-.041,z+.012,x+.041,z+h,-.095,.093))
        add("wood",plane.block(p-w*.5,z+h-.061,p+w*.5,z+h+.031,-.094,.093))


def level_rooms(level):
    xlim,vlim=((19.14,7.68) if level in ("L1","L2") else
               (18.16,6.52) if level=="L5" else (17.826,6.08))
    west_lo,west_hi=[STAIR_CENTRES[0]+a*STAIR_HALF_WIDTH for a in (-1,1)]
    east_lo,east_hi=[STAIR_CENTRES[1]+a*STAIR_HALF_WIDTH for a in (-1,1)]
    service={
        "L1":("机械与运动学实验","mechanics","基础物理教学办公室","office","仪器准备与借用","prep"),
        "L3":("光学暗室教学","optics","声学实验","acoustics","教师值班","office"),
        "L4":("电学插接教学","electrical","热学传感实验","thermal","组内项目交流","meeting"),
    }
    left=[(-xlim,west_lo,"西侧设备储放","storage")]
    right=[(east_hi,xlim,"楼层配套和清洁工具","service")]
    if level=="L2":
        centre=[(west_hi,DEMO_BOUNDS[2],"物理演示实验厅","demo"),
                (DEMO_BOUNDS[2],east_lo,"科普讲解与教具准备","prep")]
    elif level=="L5":
        centre=[(west_hi,-6.73,"开放实验工作区","open"),(-6.73,5.55,"阅览讨论室","library"),
                (5.55,east_lo,"实验二区","experiment")]
    else:
        a,ak,b,bk,c,ck=service[level]
        centre=[(west_hi,-5.4,a,ak),(-5.4,4.4,b,bk),(4.4,east_lo,c,ck)]
    south_lists={
        "L1":[("基础力学准备","prep"),("基础实验课室","mechanics"),("小组讨论","meeting"),
              ("访客教学服务","office"),("东入口访客门厅","foyer")],
        "L2":[("样品柜与维护","storage"),("实验交流室","meeting"),("演示教学准备","prep"),
              ("科普服务与登记","office"),("公共卫生室","wash")],
        "L3":[("周转仪器库","storage"),("声与测量训练","acoustics"),("西南外廊联络","gallery"),
              ("教学助理准备","prep"),("公共卫生室","wash")],
        "L4":[("电子实验准备","prep"),("传感器训练","electrical"),("南外廊联络","gallery"),
              ("资料讨论","meeting"),("公共卫生室","wash")],
        "L5":[("物理设计讨论","meeting"),("实验器材冲理与备件","prep"),("观察和光路练习","optics"),
              ("开放实验辅助","open"),("样品、教材周转","storage")],
    }
    south_edges=(-xlim,-12.36,-6.11,2.91,11.74,xlim)
    if level in ("L3","L4"):
        south_edges=(-xlim,-11.37,-3.62,3.46,11.68,xlim)
    far=[(a,b,label,use) for (a,b),(label,use) in zip(zip(south_edges[:-1],south_edges[1:]),south_lists[level])]
    out=[]
    for sign,rows,key in ((1,left+centre+right,"n"),(-1,far,"s")):
        for k,(a,b,label,use) in enumerate(rows):
            side_limits=(1.11,vlim) if sign>0 else (-vlim,-1.11)
            x=(a+b)*.5
            if use=="demo":
                x=DEMO_DOOR_X
            if use=="library":
                x=b-1.12
            if use=="gallery":
                x=0.0
            if use=="foyer":
                x=16.81
            state="documented" if use in {"demo","library","experiment"} else "inferred"
            out.append({"id":f"{level.lower()}-{key}{k}","name":label,"kind":use,"side":sign,
                        "bounds":(a,side_limits[0],b,side_limits[1]),"door_x":x,"state":state})
    return out,(xlim,vlim)


def decorate_foyer(g,room,z):
    key="l1-foyer-reception"
    add=component(g,key,"门厅值班咨询台、通廊单椅、门牌与公告柜","furniture","L1",
                  ("LY-03","LY-12","LY-14"),room=room["id"])
    table(add,15.53,-4.45,z,2.8,.81,.87,"wood_light")
    monitor(add,15.36,-4.45,z+.87)
    chair(add,15.15,-5.08,z,math.pi)
    for x in (12.69,13.29,18.43):
        chair(add,x,-2.95,z,math.pi/2)
    cabinet(add,16.98,-6.82,z,2.73,.59,1.75)
    border=Plane((0,-5.96),(1,0),(0,1))
    add("paper",border.block(12.13,z+1.02,13.54,z+2.07,.009,.052))
    for y in (1.16,1.35,1.54,1.73,1.91):
        add("metal",border.block(12.24,z+y,13.41,z+y+.027,.048,.054))
    return key


def floor_rooms(g):
    level_data={}
    for i,(level,z) in enumerate(Z.items()):
        rooms,(xlim,vlim)=level_rooms(level)
        level_data[level]=rooms
        head=(list(Z.values())[i+1]-.21) if i<4 else z+2.465
        shell=component(g,level.lower()+"-partitions","各层有门洞的隔墙与走廊面","wall",level)
        trim=component(g,level.lower()+"-lighting-fixtures","公共廊顶的实体线灯与边条","fixture",level)
        for x in np.arange(-xlim+.64,xlim-1.02,2.76):
            bump=head-.137
            trim("stone",eased(x-.71,-.15,x+.71,.15,bump,bump+.097,.012))
            trim("fixture_light",eased(x-.658,-.10,x+.658,.10,bump-.019,bump+.014,.007))
            if level=="L5":
                for a in (-.49,.49):
                    trim("metal",rod([(x+a,0,bump+.08),(x+a,0,bump+.464)],.010,10))
        for sign in (1,-1):
            vals=[(r["door_x"]+xlim,1.52 if r["kind"] in ("demo","gallery","foyer") else 1.094,2.10)
                  for r in rooms if r["side"]==sign]
            if sign==1:
                # One shared, unobstructed two-lane door to each stair landing.
                vals.extend((x+xlim,2.78,2.237) for x in STAIR_CENTRES)
            wall(g,shell,(-xlim,sign*CORR),(xlim,sign*CORR),z,head,vals)
            desired=sorted({r["bounds"][0] for r in rooms if r["side"]==sign}|
                           {r["bounds"][2] for r in rooms if r["side"]==sign})
            for x in desired:
                if abs(x)>=xlim-.03:
                    continue
                wall(g,shell,(x,sign*(CORR+.074)),(x,sign*vlim),z,head)
        if level=="L5":
            for sign in (-1,1):
                wall(g,shell,(-xlim,sign*vlim),(xlim,sign*vlim),z,z+2.14,thick=.17)
                wall(g,shell,(sign*xlim,-vlim),(sign*xlim,vlim),z,z+2.13)
        for room in rooms:
            rid=room["id"]
            use=room["kind"]
            if use=="demo":
                pairs=demo_room(g)
                g.room("l2-demonstration","L2",room["name"],"demonstration_lab","documented",[k for k,v in pairs])
            elif use=="library":
                g.room(rid,level,room["name"],"study","documented",[fifth_library(g,room)])
            elif use=="experiment":
                g.room(rid,level,room["name"],"open_laboratory","documented",[fifth_experiment(g,room)])
            elif use=="gallery":
                g.room(rid,level,room["name"],"circulation","inferred")
            elif use=="foyer":
                g.room(rid,level,room["name"],"reception","inferred",[decorate_foyer(g,room,z)])
            else:
                key=rid+"-fixtures"
                geo=component(g,key,room["name"]+"｜实体配套设备","equipment" if use in {"mechanics","optics","open","electrical","thermal","acoustics"}
                              else "furniture",level,room=rid)
                room_furniture(geo,room,z)
                g.room(rid,level,room["name"],use,room["state"],[key])
        g.room(level.lower()+"-circulation",level,level+" 公共通廊与楼梯平台","circulation","inferred")
    science_gallery(g)
    return level_data


def stair_profile(frame,width,centre,v0,v1,z0,z1,n,add):
    profile=[(v0,z0-.229)]
    path=[]
    run=(v1-v0)/n
    sign=1 if run>0 else -1
    for i in range(n):
        a=v0+i*run
        b=a+run
        z=z0+(z1-z0)*(i+1)/n
        profile.extend(((a,z-.031),(a-sign*.012,z-.015),(a+sign*.009,z),(b,z)))
        path.append((centre,(a+b)*.5,z))
    profile.extend(((v1,z1-.225),(v0,z0-.229)))
    add("stone",frame.extrude(Polygon(profile),centre-width*.5,centre+width*.5))
    return path


def stairs(g):
    frame=Plane((0,0),(0,1),(1,0))
    traces={}
    for stair_x in STAIR_CENTRES:
        stair_code="west" if stair_x<0 else "east"
        for n,(lower,upper) in enumerate(zip(Z,list(Z)[1:])):
            low,high=Z[lower],Z[upper]
            u0=stair_x-.733
            u1=stair_x+.733
            mid=low+(high-low)*.5
            count=10 if high-low>3.0 else 8
            step=component(g,f"{stair_code}-steps-{lower.lower()}","双跑楼梯、砂石踏步与实体平台","stair",lower,
                           ("LY-01","LY-03","LY-12"),walk="support",group="Stairs")
            head=STAIR_TURN
            a=stair_profile(frame,1.414,u0,STAIR_V0,head,low,mid,count,step)
            b=stair_profile(frame,1.414,u1,head,STAIR_V0,mid,high,count,step)
            step("stone",cube(stair_x-STAIR_HALF_WIDTH,head,stair_x+STAIR_HALF_WIDTH,STAIR_V1,mid-.223,mid))
            rail=component(g,f"{stair_code}-rails-{lower.lower()}","双跑扶手与平台端部护栏","railing",lower,
                           ("LY-03","LY-12"),group="Stairs")
            vfar=head+.96
            railing(rail,u0+.643,STAIR_V0+.037,head-.10,low,mid)
            railing(rail,u1-.640,head-.112,STAIR_V0+.068,mid,high)
            for x in (stair_x-1.37,stair_x+1.36):
                rail("metal",rod([(x,head+.10,mid+.93),(x,vfar,mid+.93)],.027,14),True)
                for y in (head+.13,.5*(head+vfar),vfar):
                    rail("metal",rod([(x,y,mid+.010),(x,y,mid+.923)],.015,12),True)
            rail("metal",rod([(stair_x-1.37,vfar,mid+.93),(stair_x+1.36,vfar,mid+.93)],.026,14),True)
            traces[(stair_code,upper)]=[(u0,1.39,low),*a,(u0,head+.41,mid),(u1,head+.41,mid),
                                         *b,(u1,1.36,high)]
    return traces


def railing(add,x,a,b,z0,z1):
    for t in np.linspace(.04,.96,7):
        v=a+(b-a)*t
        z=z0+(z1-z0)*t+.084
        add("metal",rod([(x,v,z),(x,v,z+.813)],.013,11),True)
    add("wood_light",rod([(x,a,z0+.905),(x,b,z1+.905)],.028,14),True)


def paths(g,entry,traces,rooms):
    out=[]
    east=STAIR_CENTRES[1]
    west=STAIR_CENTRES[0]

    def make(ident,level,pts,clear=.16):
        out.append({"id":ident,"level":level,"points":[g.out(*p) for p in pts],"clearance_m":clear})

    forward=entry+[(16.83,0,L1),(east-.733,0,L1),(east-.733,.82,L1),(east-.733,1.40,L1)]
    make("east-road-through-threshold-to-main-stair","L1",forward,.20)
    for (code,level),pts in traces.items():
        a,b=pts[0],pts[-1]
        make(f"{code}-double-flight-{level.lower()}",level,[(a[0],0,a[2]),*pts,(b[0],0,b[2])],.15)
    for level,rows in rooms.items():
        z=Z[level]
        common=17.02 if level=="L5" else 17.39
        make(level.lower()+"-main-walk",level,[(common,0,z),(8.2,0,z),(0,0,z),(-8.3,0,z),(-17.05,0,z)],.24)
        for row in rows:
            x=row["door_x"]
            side=row["side"]
            reach=1.69 if row["kind"]=="library" else 1.855
            make(row["id"]+"-door",level,[(x,0,z),(x,side*.84,z),(x,side*1.102,z),(x,side*reach,z)],.13)
    make("l2-demonstration-tour","L2",[(DEMO_DOOR_X,0,L2),(DEMO_DOOR_X,1.66,L2),(DEMO_DOOR_X,3.7,L2),
          (6.02,3.7,L2),(3.12,3.53,L2),(2.23,4.92,L2),(-.22,5.31,L2),(-2.22,5.31,L2),
          (-2.41,3.26,L2),(-6.36,3.13,L2),(-7.13,3.13,L2),(-9.95,3.13,L2),(-12.19,3.54,L2)],.19)
    for level in ("L3","L4"):
        make(level.lower()+"-into-open-east-gallery",level,[(16.91,0,Z[level]),(17.70,0,Z[level]),
             (18.38,0,Z[level]),(18.97,0,Z[level]),(18.97,-2.17,Z[level])],.14)
        make(level.lower()+"-into-open-south-gallery",level,[(0,0,Z[level]),(0,-4.91,Z[level]),
             (0,-6.10,Z[level]),(0,-6.77,Z[level]),(0,-7.47,Z[level]),(-1.04,-7.47,Z[level])],.14)
    return out
