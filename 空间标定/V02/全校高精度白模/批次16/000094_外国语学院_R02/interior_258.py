"""Six actual slabs, an open light court, independently walkable stair cores and occupied rooms."""
from dataclasses import dataclass
import math

from data_258 import (ALUMNI, AUDITORIA, CORES, CORRIDOR_NORTH, CORRIDOR_SOUTH, DESIGN, DOC,
    ENTRY, HEIGHTS, HISTORY, HALL_X0, HALL_X1, HALL_Y0, HALL_Y1, LIFT, LOBBY,
    MAIN_Y, PASS_X_EAST, PASS_X_WEST, PASS_Y_NORTH, PASS_Y_SOUTH)
from fixtures_258 import furnish, box, table, chair, lateral_storage
from mesh_258 import Face, MeshBuffer
from profiles_258 import Opening, cut_wall, facebox, wall_profile


SOUTH_ROOMS=(
    [(9.62,"Alumni","校友之家","alumni",(ALUMNI,AUDITORIA)),
     (15.62,"info","师生咨询及活动准备","office",()),
     (20.91,"facilities","资料和设备置备","stores",()),
     (25.53,"WC-S","一层卫生间","wash",())],
    [(9.15,"class201","语言文化研讨课室","class35",()),
     (17.63,"interpreting","同传语音实训室","language",("FLS-INTERPRET",)),
     (21.97,"prep","语音设备维护与准备","services",()),
     (25.53,"WC-S","二层卫生间","wash",())],
    [(7.80,"301","301 学院系列讲座研讨室","meeting",("FLS-301",)),
     (13.63,"311","311 多媒体课室","class35",(AUDITORIA,)),
     (19.50,"312","312 多媒体课室","class35",(AUDITORIA,)),
     (25.53,"313","313 多媒体课室","class35",(AUDITORIA,))],
    [(8.81,"406","406 多媒体课室","class60",(AUDITORIA,)),
     (17.17,"408","408 多媒体课室","class60",(AUDITORIA,)),
     (25.53,"409","409 多媒体课室","class60",(AUDITORIA,))],
    [(7.95,"faculty1","语言学与翻译教师工作区","office",()),
     (15.61,"faculty2","文学与文化研读","reading",()),
     (21.32,"projects","科研团队交流","meeting",()),
     (25.53,"WC-S","五层卫生间","wash",())],
    [(7.81,"study","语言交流与自主学习","reading",()),
     (15.65,"collections","档案与学术资料","stores",()),
     (20.87,"office","研究工作间","office",()),
     (25.53,"WC-S","六层卫生间","wash",())],
)
NORTH_ROOMS=(
    [(31.91,"101","101 讲学厅","hall101",(AUDITORIA,))],
    [(17.54,"210","210 讲学厅","class50",(AUDITORIA,)),
     (24.35,"211","211 招生办公室","office",("FLS-211",)),
     (31.91,"222","222 韩礼德捐赠图书室","library",(DOC,))],
    [(31.91,"315","315 讲学厅","hall315",(AUDITORIA,))],
    [(13.52,"411","411 多媒体课室","class35",(AUDITORIA,)),
     (19.64,"412","412 多媒体课室","class35",(AUDITORIA,)),
     (25.87,"413","413 多媒体课室","class35",(AUDITORIA,)),
     (31.91,"seminar","高年级研讨准备","office",())],
    [(31.91,"history","院史馆（平面推定）","history",(HISTORY,))],
    [(23.20,"top-hall","六楼多功能厅","multi",("FLS-6HALL",)),
     (31.91,"606","606 外语专业小图书室","library",(DOC,))],
)


@dataclass(frozen=True)
class Room:
    key: str
    label: str
    kind: str
    rect: tuple
    from_side: str
    sources: tuple


def slab(builder,index,z,level):
    x0,x1=.14,32.35
    y0,y1=.074,51.84
    holes=[LIFT]
    if index:
        holes.extend([LOBBY,*(core.void for core in CORES)])
    xx=sorted({x0,x1,*(x for item in holes for x in item[:2])})
    yy=sorted({y0,y1,*(y for item in holes for y in item[2:])})
    m=MeshBuffer()
    for a,b in zip(xx,xx[1:]):
        for c,d in zip(yy,yy[1:]):
            if not any(j<(a+b)/2<k and l<(c+d)/2<n for j,k,l,n in holes):
                m.box(a,b,c,d,z-.246,z,"floor_alt" if index%2 else "floor")
    builder.emit(level+"-slab","Concrete slab and vertical circulation openings",m,
                 "floor",(DESIGN,DOC),"inferred",level,"both",group="258 | "+level)


def room_parts(row):
    a,b,c,d=row.rect
    if row.from_side=="N":
        front=Face((a,c),(b,c))
        partition=Face((b,c),(b,d))
        axis=(a+b)/2.
    elif row.from_side=="S":
        front=Face((b,d),(a,d))
        partition=Face((b,c),(b,d))
        axis=(a+b)/2.
    elif row.from_side=="W":
        front=Face((b,c),(b,d))
        partition=Face((a,d),(b,d))
        axis=(c+d)/2.
    else:
        front=Face((a,d),(a,c))
        partition=Face((a,d),(b,d))
        axis=(c+d)/2.
    return front,partition,axis


def activate_room(builder,row,z,level,partition=True):
    a,b,c,d=row.rect
    front,flank,axis=room_parts(row)
    event=row.kind in {"hall101","hall315"}
    entry_side=row.from_side
    if event:
        axis=b-4.24
    if row.key=="L1-East2":
        axis=30.22
    if row.kind=="history":
        axis=(a+b)/2.
    if row.kind=="alumni":
        axis=(a+b)/2.
    s=axis-front.center[0] if entry_side=="N" else (
        front.center[0]-axis if entry_side=="S" else axis-front.center[1] if entry_side=="W"
        else front.center[1]-axis)
    wide=3.19 if row.kind=="alumni" else 1.84 if row.kind in {"hall101","hall315","history"} else 1.16
    op=Opening(s-wide*.5,s+wide*.5,z,z+2.27+.16*event,0.,"room-entry")
    wall=cut_wall(front,z,z+3.241,.167,[op],"lining")
    if partition:
        other=cut_wall(flank,z,z+3.241,.137,[],"lining")
        wall.merge(other,lambda x,y,z:(x,y,z))
    builder.emit(row.key+"-partitions",row.label+" full thickness walls and door opening",
                 wall,"wall",(DESIGN,),"inferred",level,"obstacle",group="258 | "+level)
    jamb,leaf=MeshBuffer(),MeshBuffer()
    for q in (op.a+.036,op.b-.036):
        facebox(jamb,front,q-.029,q+.029,z,op.spring+.032,-.032,.180,"frame")
    facebox(jamb,front,op.a,op.b,op.spring-.055,op.spring+.037,-.031,.179,"frame")
    for side in (1,-1) if wide>1.5 else (1,):
        s0=op.b-.078 if side==1 else op.a+.029
        if row.kind in {"alumni","history"}:
            facebox(leaf,front,s0,s0+.050,z+.018,op.spring-.082,.169,.977,
                    "glass_light")
            for h in (z+.080,z+1.079,op.spring-.171):
                facebox(leaf,front,s0-.014,s0+.063,h-.023,h+.023,.149,1.014,"frame")
        else:
            facebox(leaf,front,s0,s0+.043,z+.022,op.spring-.061,.169,min(1.11,wide-.187),"panelling")
        leaf.tube([front.p(s0-.038,z+1.015,.793),front.p(s0+.083,z+1.015,.793)],.012,"frame",n=8)
    builder.emit(row.key+"-jamb",row.label+" header and jamb",jamb,
                 "door_frame",(DESIGN,),"inferred",level,"obstacle",group="258 | "+level)
    builder.emit(row.key+"-open-leaf",row.label+" door leaves standing open",leaf,
                 "door",(DESIGN,),"inferred",level,"obstacle",group="258 | "+level)
    if row.kind=="alumni":
        g=MeshBuffer()
        for k in (-1,1):
            pos=s+k*1.95
            x,y,_=front.p(pos,z,-.131)
            g.lathe(x,y,[(z,.153),(z+.086,.162),(z+.131,.136),(z+.19,.128),
                (z+2.35,.103),(z+2.432,.128),(z+2.515,.179)],"ivory",32)
        facebox(g,front,s-2.27,s+2.27,z+2.51,z+2.719,-.356,.154,"ivory")
        for h,depth in ((2.69,-.381),(2.752,-.412),(2.813,-.369)):
            facebox(g,front,s-2.34,s+2.34,z+h,z+h+.064,depth,.167,"stone_light")
        wall_profile(g,front,[(s-2.335,z+2.849),(s+2.335,z+2.849),(s,z+3.661)],
                     -.39,.156,"ivory")
        for side in (-1,1):
            for j in range(15):
                x=s+side*(.05+j*.153)
                h=z+3.64-abs(x-s)*.347
                facebox(g,front,x-.029,x+.029,h-.094,h-.032,-.427,-.362,"stone_light")
        builder.emit(row.key+"-entry-pediment","Calibrated alumni room pediment and glass doorway",
                     g,"facade_trim",(ALUMNI,ENTRY),"photo_estimated",level,"obstacle")
    use="assembly" if event or row.kind=="multi" else row.kind
    builder.room(row.key,level,row.label,use,row.rect,"documented" if row.sources else "inferred")
    data=builder.room_index[row.key]
    data["function_sources"]=list(row.sources or (DESIGN,))
    data["location_state"]="inferred"
    xi,yi,_=front.p(s,z,0.)
    if entry_side=="N":
        start=(xi,PASS_Y_NORTH,z)
    elif entry_side=="S":
        start=(xi,PASS_Y_SOUTH,z)
    elif entry_side=="W":
        start=(PASS_X_WEST,yi,z)
    else:
        start=(PASS_X_EAST,yi,z)
    builder.path(row.key+"-door-route",level,[start,front.p(s,z,-.27),
                    front.p(s,z,.053),front.p(s,z,.665)],.16)
    data["door_path_id"]=row.key+"-door-route"
    furnish(builder,row.key,row.kind,row.rect,z,level,entry_side)


def room_plan(builder,index,z,level):
    a=.53
    for j,(b,tag,label,kind,src) in enumerate(SOUTH_ROOMS[index]):
        row=Room(level+"-"+tag,label,kind,(a,b,.55,14.48),"S",src)
        activate_room(builder,row,z,level)
        a=b
    a=HALL_X0
    for j,(b,tag,label,kind,src) in enumerate(NORTH_ROOMS[index]):
        row=Room(level+"-"+tag,label,kind,(a,b,HALL_Y0,HALL_Y1),"N",src)
        activate_room(builder,row,z,level,b<31.90)
        a=b
    if index>0:
        for k,(lo,hi) in enumerate(((18.24,23.89),(23.89,29.13),(29.13,34.66))):
            name=["语言资料与办公","小组研讨","教师工作间"][k]
            row=Room(f"{level}-west-{k+1}",name,("office","meeting","office")[k],
                     (.57,6.67,lo,hi),"W",())
            activate_room(builder,row,z,level)
    else:
        builder.room(level+"-west-foyer",level,"古典门厅与接待","circulation",
                     (.58,9.45,18.24,34.66),"documented")
    items=[("East1","学院筹备与设备","services",()),("East2","科研工作与交流","office",())] 
    if index==3:
        items=[("403","403 多媒体课室","class35",(AUDITORIA,))]
    if index==3:
        lows=(18.24,30.94)
    else:
        lows=(18.24,24.73,30.94)
    for k,item in enumerate(items):
        tag,label,kind,source=item
        a,b=lows[k:k+2]
        row=Room(f"{level}-{tag}",label,kind,(25.52,31.91,a,b),"E",source)
        activate_room(builder,row,z,level,True)
    builder.room(level+"-gallery",level,"中庭接驳与层间环廊","circulation",
                 (6.68,25.51,14.48,37.78),"inferred")
    for tag,coords in (
        ("west",(PASS_X_WEST,PASS_Y_SOUTH,PASS_Y_NORTH)),
        ("east",(PASS_X_EAST,PASS_Y_SOUTH,PASS_Y_NORTH))):
        x,v0,v1=coords
        builder.path(f"{level}-gallery-{tag}",level,[(x,v0,z),(x,v1,z)],.21)
    builder.path(level+"-gallery-north",level,[(3.52,PASS_Y_NORTH,z),
                 (PASS_X_WEST,PASS_Y_NORTH,z),(PASS_X_EAST,PASS_Y_NORTH,z),(28.64,PASS_Y_NORTH,z)],.22)
    builder.path(level+"-gallery-south",level,[(2.16,PASS_Y_SOUTH,z),
                 (PASS_X_WEST,PASS_Y_SOUTH,z),(PASS_X_EAST,PASS_Y_SOUTH,z),(28.29,PASS_Y_SOUTH,z)],.22)
    if index==0:
        builder.room(level+"-atrium",level,"戴镏龄像和开放大厅","circulation",
                     (9.45,22.88,18.24,34.66),"documented")


def balcony(builder,index,z,level):
    if index==0:
        return
    a,b,c,d=LOBBY
    railing,plaster,lamps=MeshBuffer(),MeshBuffer(),MeshBuffer()
    for k,(p,q) in enumerate(zip(((a,c),(b,c),(b,d),(a,d)),((b,c),(b,d),(a,d),(a,c)))):
        f=Face(p,q)
        n=math.ceil(f.length/.29)
        for j in range(n+1):
            s=.018+(f.length-.034)*j/n
            railing.tube([f.p(s,z+.137,-.035),f.p(s,z+1.053,-.035)],.019,"iron",n=8)
        for h in (.37,.707,1.055):
            railing.tube([f.p(.012,z+h,-.034),f.p(f.length-.013,z+h,-.034)],
                         .032 if h>1. else .021,"frame",n=10)
        low,high=(z-.51,z+.286) if index==1 and k==1 else (z-.238,z+.132)
        facebox(plaster,f,.007,f.length-.007,low,high,-.081,.019,
                "lining" if index==1 and k==1 else "stone_light")
        for j in range(max(2,round(f.length/3.85))):
            s=(j+.5)*f.length/max(2,round(f.length/3.85))
            x,y,_=f.p(s,z,-.848)
            box(lamps,x,y,z-.343,.44,.84,.082,"light")
    for key,obj,role in (("rails",railing,"railing"),("fascia",plaster,"balcony"),("lights",lamps,"light_fixture")):
        builder.emit(level+"-atrium-"+key,level+" documented open gallery "+key,obj,role,(ENTRY,DESIGN),
                     "photo_estimated",level,"obstacle" if key!="lights" else None,
                     group="258 | 中庭")


def elevator(builder,index,z,level):
    x0,x1,y0,y1=LIFT
    m,cab=MeshBuffer(),MeshBuffer()
    for y in (y0,(y0+y1)/2.,y1):
        m.box(x0-.048,x1+.10,y-.08,y+.08,z-.07,z+3.24,"lining")
    m.box(x1-.09,x1+.139,y0,y1,z-.061,z+3.28,"lining")
    ymid=(y0+y1)/2.
    for s in (y0+.823,ymid+.817):
        m.box(x0-.185,x0+.12,s-.747,s+.747,z+2.25,z+3.226,"lining")
        for l,h in ((s-.741,s-.589),(s+.579,s+.735)):
            m.box(x0-.181,x0+.115,l,h,z,z+2.325,"stone_light")
        for l,h in ((s-.58,s-.009),(s+.01,s+.572)):
            m.box(x0-.107,x0+.031,l,h,z+.018,z+2.291,"equipment")
        m.box(x0-.212,x0-.172,s+.659,s+.707,z+.952,z+1.171,"frame")
        if index==0:
            cab.box(x0+.089,x1-.330,s-.59,s+.59,z-.093,z+.011,"stone")
            cab.box(x1-.353,x1-.231,s-.589,s+.59,z,z+2.21,"equipment")
    builder.emit(level+"-double-elevator","Two lift sets with genuine separate shaft surfaces",
                 m,"wall",(ENTRY,DESIGN),"inferred",level,"obstacle",group="258 | 楼梯与电梯")
    if index==0:
        builder.emit(level+"-parked-lift-cars","Two parked lift bases and panels",cab,"equipment",
                     (ENTRY,DESIGN),"inferred",level,None,group="258 | 楼梯与电梯")


def stair_room(builder,index,z,level,core):
    width=core.x1-core.x0
    b=core.entrance_y
    axes=(core.x0-.22,core.x1+.22)
    f=Face((axes[0],b),(axes[1],b)) if core.sign>0 else Face((axes[1],b),(axes[0],b))
    x=(core.x0+core.x1)/2.
    valve=(x-f.center[0])*f.u[0]
    op=Opening(valve-width*.44,valve+width*.44,z,z+2.58,0.,"stairs")
    m=cut_wall(f,z,z+3.281,.156,[op],"lining")
    far=core.start_y+core.sign*5.62
    mr=cut_wall(Face((core.x1+.16,b),(core.x1+.16,far)),z,z+3.281,.16,[],"lining")
    m.merge(mr,lambda x,y,z:(x,y,z))
    builder.emit(level+"-"+core.code+"-stairwell",core.code+" stair head and partition",
                 m,"wall",(DESIGN,),"inferred",level,"obstacle",group="258 | 楼梯与电梯")
    builder.room(level+"-"+core.code+"-stairwell",level,core.code+" 楼梯间","stair",
                 (axes[0],axes[1],*sorted((b,far))),"inferred")


def step_body(buf,a,b,c,d,z,rising):
    f0=z-.225+(0 if rising else .105)
    f1=z-.225+(.105 if rising else 0)
    points=((a,c,f0),(b,c,f0),(b,d,f1),(a,d,f1),
            (a,c,z),(b,c,z),(b,d,z),(a,d,z))
    buf.add(points,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],"stone")
    x=c if rising else d
    buf.box(a+.006,b-.006,x-.011,x+.021,z-.030,z-.002,"stone_light")


def flights(builder,i,level,core):
    z,top=HEIGHTS[i:i+2]
    count=13 if i==0 else 10
    rise=(top-z)/(2*count)
    length=3.56
    pace=length/count
    y0=core.start_y
    yfar=y0+core.sign*length
    x0,x1=core.centers
    m,g=MeshBuffer(),MeshBuffer()
    approach=PASS_Y_NORTH if core.sign>0 else PASS_Y_SOUTH
    pts=[(x0,approach,z),(x0,core.entrance_y+.37*core.sign,z),
         (x0,y0-.17*core.sign,z)]
    mid=z+count*rise
    second=[]
    for j in range(count):
        a,b=y0+core.sign*j*pace,y0+core.sign*(j+1)*pace
        lo,hi=sorted((a,b))
        high=z+(j+1)*rise
        step_body(m,x0-.80,x0+.80,lo,hi,high,core.sign>0)
        pts.append((x0,(lo+hi)/2.,high))
        cy,dy=yfar-core.sign*(j+1)*pace,yfar-core.sign*j*pace
        lo,hi=sorted((cy,dy))
        high=mid+(j+1)*rise
        step_body(m,x1-.80,x1+.80,lo,hi,high,core.sign<0)
        second.append((x1,(lo+hi)/2.,high))
    lower,upper=sorted((yfar,yfar+1.65*core.sign))
    m.box(core.x0,core.x1,lower,upper,mid-.237,mid,"stone_light")
    half=yfar+.70*core.sign
    y_early,y_late=sorted((y0-.21*core.sign,y0+.04*core.sign))
    m.box(core.x0,core.x1,y_early,y_late,top-.23,top,"stone_light")
    pts.extend([(x0,half,mid),(x1,half,mid),*second,
                (x1,y0-.176*core.sign,top),(x1,core.entrance_y+.37*core.sign,top),
                (x1,approach,top)])
    for x,treadlist in ((x0,pts[3:3+count]),(x1,second)):
        for side in (-1,1):
            col=x+side*.755
            ridge=[]
            for _,y,h in treadlist:
                g.tube([(col,y,h+.004),(col,y,h+.919)],.017,"iron",n=8)
                ridge.append((col,y,h+.919))
            g.tube(ridge,.035,"frame",n=10)
    bottom,upper=sorted((yfar+.19*core.sign,yfar+1.57*core.sign))
    back=yfar+1.57*core.sign
    for x in (core.x0+.14,core.x1-.14):
        for n in range(5):
            s=bottom+(upper-bottom)*n/4.
            g.tube([(x,s,mid),(x,s,mid+.92)],.017,"iron",n=8)
        g.tube([(x,bottom,mid+.92),(x,upper,mid+.92)],.033,"frame",n=10)
    for j in range(12):
        x=core.x0+.11+j*(core.x1-core.x0-.22)/11
        g.tube([(x,back,mid),(x,back,mid+.92)],.017,"iron",n=8)
    g.tube([(core.x0+.11,back,mid+.92),(core.x1-.11,back,mid+.92)],.033,"frame",n=10)
    key=level+"-"+core.code
    stair=builder.emit(key+"-treads",key+" dog-leg stairs and landings",m,"stair",
                 (DESIGN,),"inferred",level,"support",group="258 | 楼梯与电梯")
    stair["rise_count"]=2*count
    builder.emit(key+"-handrails",key+" handrails and landing guards",g,"railing",
                 (DESIGN,),"inferred",level,"obstacle",group="258 | 楼梯与电梯")
    builder.path(f"{key}-to-L{i+2}",f"L{i+2}",pts,.18)


def rooms(builder):
    for i,z in enumerate(HEIGHTS):
        level=f"L{i+1}"
        builder.records["levels"].append({"id":level,"floor_z_m":z,"state":"photo_estimated",
                    "storey_count_state":"documented","interior_location_state":"inferred"})
        slab(builder,i,z,level)
        room_plan(builder,i,z,level)
        balcony(builder,i,z,level)
        elevator(builder,i,z,level)
        for core in CORES:
            stair_room(builder,i,z,level,core)
            if i<len(HEIGHTS)-1:
                flights(builder,i,level,core)
