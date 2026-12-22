"""Rooms and occupied circulation arranged around the 665 light court."""
import math
from geometry665 import Mesh, Opening, Wall
from fixtures665 import room_furniture,chair
from model665 import (
    HEIGHTS,FLOORS,CORE,COURT,HALL_W,HALL_E,HALL_N,HALL_S,EAST,P_ROOMS,P_210,P_HALL,P_SUPPORT,
)


def door(builder,key,face,item,level,depth,source=P_SUPPORT,state="inferred",reverse=False,grille=False,sliding=False):
    a,b,z,high=item.start,item.end,item.bottom,item.top
    f=Mesh()
    for x in (a,b-.044):
        face.box(f,x,x+.044,z+.004,high,-.021,depth+.031,"frame")
    face.box(f,a+.044,b-.044,high-.043,high,-.021,depth+.031,"frame")
    builder.add(key+"-jamb",f,"door_frame",level,source,state,"obstacle")
    if sliding:
        parked=Mesh()
        face.box(parked,a+.048,a+.352,z+.033,high-.061,.124,.163,"frame")
        face.box(parked,a+.083,a+.315,z+.106,high-.139,.100,.118,"glass")
        builder.add(key+"-sliding-leaf-at-jamb",parked,"door",level,source,state,"obstacle")
        return
    d=b-a-.116
    d0,d1=(-d,0) if reverse else (depth,depth+d)
    leaf=Mesh()
    inset=a+.047
    lo,up=z+.031,high-.055
    for s,t in ((d0,d0+.047),(d1-.047,d1)):
        face.box(leaf,inset,inset+.043,lo,up,s,t,"wood" if not grille else "frame")
    for zb,zt in ((lo,lo+.071),(up-.053,up)):
        face.box(leaf,inset,inset+.043,zb,zt,d0+.047,d1-.047,"wood" if not grille else "frame")
    if grille:
        face.box(leaf,inset+.019,inset+.034,lo+.073,up-.053,d0+.049,d1-.049,"glass")
    else:
        face.box(leaf,inset+.008,inset+.038,lo+.071,up-.053,d0+.046,d1-.046,"wood")
    handle=d0+.122 if reverse else d1-.122
    face.box(leaf,inset-.026,inset+.065,z+.969,z+1.008,handle-.022,handle+.027,"steel")
    builder.add(key+"-open-leaf",leaf,"door",level,source,state,"obstacle")


def partition(builder,key,a,b,level,z,th,opening=None,reverse=False,full=False,glass=False):
    face=Wall(a,b)
    depth=.134
    ports=[] if opening is None else [Opening(opening[0]-opening[1]/2,opening[0]+opening[1]/2,z,z+2.182,True)]
    top=z+th-(.009 if full else .209)
    builder.add(key,face.body(z,top,depth,ports),"wall",level,P_SUPPORT,"inferred","obstacle")
    if ports:
        door(builder,key+"-door",face,ports[0],level,depth,reverse=reverse,grille=glass)


NORTH=(
    ((2.18,19.30,"108","108 乒乓球与可转换活动厅","pingpong",P_ROOMS),),
    ((2.18,10.76,"208","208 阅览室","reading",P_ROOMS),
     (10.76,19.30,"209","老年棋牌与交流","games",P_SUPPORT)),
    ((2.18,11.16,"304","304 健身室","fitness",P_ROOMS),
     (11.16,19.30,"310","棋牌与文体资料","games",P_SUPPORT)),
    ((2.18,10.72,"art","书画活动室","art",P_SUPPORT),
     (10.72,19.30,"computer","电脑和语音学习室","computer",P_SUPPORT)),
)

WING=(
    ((-13.24,-20.72,"public-hall","一楼多功能活动厅","hall",P_HALL),
     (-20.72,-27.15,"107","107 桌球室","billiards",P_ROOMS)),
    ((-13.24,-20.55,"210","210 会议室","meeting",P_210),
     (-20.55,-23.85,"west-rest-a","西翼休憩室一","rest",P_SUPPORT),
     (-23.85,-27.15,"west-rest-b","西翼休憩室二","rest",P_SUPPORT)),
    ((-13.24,-20.55,"312","312 桌球室","billiards",P_ROOMS),
     (-20.55,-23.85,"west-rest-a","西翼休憩室一","rest",P_SUPPORT),
     (-23.85,-27.15,"west-rest-b","西翼休憩室二","rest",P_SUPPORT)),
    ((-13.24,-20.55,"wellness","文娱与康养活动室","art",P_SUPPORT),
     (-20.55,-23.85,"west-rest-a","西翼休憩室一","rest",P_SUPPORT),
     (-23.85,-27.15,"west-rest-b","西翼休憩室二","rest",P_SUPPORT)),
)

EAST_ROOMS=(
    (("106","106 离退休教职工服务中心","office","F665-ID"),
     ("consult","会务接待室","office",P_SUPPORT)),
    (("east-rest-a","东侧休憩室一","rest",P_SUPPORT),("east-rest-b","东侧休憩室二","rest",P_SUPPORT)),
    (("east-rest-a","东侧休憩室一","rest",P_SUPPORT),("east-rest-b","东侧休憩室二","rest",P_SUPPORT)),
    (("east-rest-a","东侧休憩室一","rest",P_SUPPORT),("east-rest-b","东侧休憩室二","rest",P_SUPPORT)),
)


def add_rooms(builder,i):
    level=f"L{i+1}"
    z=FLOORS[i]
    th=HEIGHTS[i]
    builder.room(level+"-main-walk",level,"内院连廊","circulation",(2.13,-12.22,15.37,-4.94),"")
    builder.room(level+"-west-stair",level,"主要折返楼梯","stairwell",CORE,"")
    builder.room(level+"-west-corridor",level,"西南翼通道","circulation",(-.47,-27.15,1.03,-11.36),"")
    turn=[(2.00,HALL_N,z),(HALL_W,HALL_N,z),(HALL_E,HALL_N,z),(HALL_E,HALL_S,z),
          (HALL_W,HALL_S,z),(HALL_W,HALL_N,z)]
    builder.path(level+"-courtyard-circuit",level,turn,.24)
    builder.path(level+"-wing-corridor",level,[(HALL_W,HALL_S,z),(.40,HALL_S,z),(.40,-26.71,z)],.23)

    for j,(a,b,tag,label,style,source) in enumerate(NORTH[i]):
        key=level+"-"+tag
        room=builder.room(key,level,label,style,(a+.141,-4.79,b-.09,-.28),"south",
                          source,"inferred" if source==P_SUPPORT else "documented")
        center=min((a+b)*.50,14.94)
        partition(builder,key+"-hall-wall",(a,-4.94),(b,-4.94),level,z,th,(center-a,1.113))
        partition(builder,key+"-end-wall",(a,-4.94),(a,-.28),level,z,th)
        room_furniture(builder,room,z)
        builder.path(key+"-entry",level,[(center,HALL_N,z),(center,-4.11,z)],.17)

    for j,((tag,label,style,source),(a,b)) in enumerate(
            zip(EAST_ROOMS[i],((-10.65,-8.07),(-8.07,-4.94)))):
        key=level+"-"+tag
        room=builder.room(key,level,label,style,(15.50,a+.135,19.31,b-.048),"west",
                          source,"documented" if source=="F665-ID" else "inferred")
        cy=(a+b)*.50
        partition(builder,key+"-hall-wall",(15.36,b),(15.36,a),level,z,th,(b-cy,1.001))
        partition(builder,key+"-end-wall",(15.36,a),(19.31,a),level,z,th)
        room_furniture(builder,room,z)
        builder.path(key+"-entry",level,[(HALL_E,cy,z),(16.11,cy,z)],.185)

    for north,south,tag,label,style,source in WING[i]:
        cy=(north+south)*.5+(.35 if style=="meeting" else 0)
        key=level+"-"+tag
        room=builder.room(key,level,label,style,(-6.82,south+.14,-.61,north-.141),"east",
                          source,"documented" if source!=P_SUPPORT else "inferred")
        partition(builder,key+"-hall-and-door",(-.61,south),(-.61,north),level,z,th,(cy-south,1.075))
        partition(builder,key+"-north-end",(-6.82,north-.137),(-.61,north-.137),level,z,th)
        room_furniture(builder,room,z)
        builder.path(key+"-entry",level,[(.40,cy,z),(-1.36,cy,z)],.177)

    key=level+"-accessible-support"
    room=builder.room(key,level,"卫生与饮水设施","washroom",(1.19,-9.792,3.83,-7.12),"east")
    partition(builder,key+"-hall-side",(3.84,-9.93),(3.84,-6.97),level,z,th,(1.42,1.041))
    partition(builder,key+"-west-side",(1.03,-6.97),(1.03,-9.93),level,z,th)
    partition(builder,key+"-side-s",(1.034,-9.93),(3.84,-9.93),level,z,th)
    partition(builder,key+"-side-n",(1.034,-7.104),(3.84,-7.104),level,z,th)
    room_furniture(builder,room,z)
    builder.path(key+"-entry",level,[(HALL_W,-8.51,z),(3.17,-8.51,z)],.167)

    lo,hi,y0,y1=CORE
    for k,x in enumerate((lo,hi)):
        partition(builder,level+f"-stair-wall-{k}",(x,y0),(x,y1),level,z,th,full=True)
    partition(builder,level+"-stair-south-wall",(lo-.12,y0-.12),(hi,y0-.12),level,z,th,full=True)
    room=builder.room(level+"-court-rest",level,"连廊休息处","sitting",(1.51,-13.10,2.97,-12.40),"east")
    rest=Mesh()
    for xx in (1.68,2.19,2.70):
        chair(rest,xx,-12.79,z,0,True)
    builder.add(level+"-east-gallery-armchairs",rest,"furniture",level,P_SUPPORT,walk="obstacle",room=room["id"])
    builder.path(level+"-court-rest-access",level,[(2.43,HALL_S,z),(2.43,-12.11,z)],.16)


def rails(mesh,a,b,z,height=1.04):
    ax,ay=a
    bx,by=b
    span=math.dist(a,b)
    mesh.tube([(ax,ay,z+height),(bx,by,z+height)],.034,"frame",12)
    mesh.tube([(ax,ay,z+.109),(bx,by,z+.109)],.018,"steel",8)
    n=math.ceil(span/.117)
    for i in range(n+1):
        x=ax+(bx-ax)*i/n
        y=ay+(by-ay)*i/n
        mesh.tube([(x,y,z),(x,y,z+height-.021)],.014 if i%8 else .024,"steel",8)


def court_guard(builder,level,z):
    a,b,c,d=COURT
    guard=Mesh()
    ring=[(a-.071,c-.071),(b+.071,c-.071),(b+.071,d+.071),(a-.071,d+.071)]
    for p,q in zip(ring,ring[1:]+ring[:1]):
        rails(guard,p,q,z)
    builder.add(level+"-open-court-metal-guard",guard,"guard",level,P_SUPPORT,"inferred","obstacle")


def stairs(builder,i,z):
    level=f"L{i+1}"
    following=f"L{i+2}"
    lo,hi,south,north=CORE
    step=.3080
    turn=north-10*step
    space=.171
    width=(hi-lo-space)/2
    riser=HEIGHTS[i]/20
    support=Mesh()
    support.box(lo,hi,south,turn,z+10*riser-.202,z+10*riser,"floor")
    builder.add(level+"-fold-stair-landing",support,"stair",level,P_SUPPORT,walk="both")
    treads,rail=Mesh(),Mesh()
    start_x=lo+width/2
    finish_x=hi-width/2
    return_y=turn-.55
    stations=[(HALL_W,HALL_N,z),(1.65,HALL_N,z),(1.65,-4.46,z),(start_x,-4.46,z),
              (start_x,north+.117,z)]
    for flight in (0,1):
        x0=lo if flight==0 else hi-width
        x1=x0+width
        rail_x=x1-.032 if flight==0 else x0+.032
        line=[]
        for k in range(10):
            y=north-(k+1)*step if flight==0 else turn+k*step
            h=z+(k+1+flight*10)*riser
            treads.box(x0,x1,y,y+step,h-.225,h,"floor")
            edge=y+step-.037 if flight==0 else y+.015
            treads.box(x0+.052,x1-.052,edge,edge+.024,h-.022,h-.007,"tile")
            line.append((rail_x,y+step/2,h+.963))
            rail.tube([(rail_x,y+step/2,h),(rail_x,y+step/2,h+.953)],.024,"steel",8)
            stations.append(((x0+x1)/2,y+step/2,h))
        rail.tube(line,.035,"frame",12)
        rail.tube([(x,y,h-.43) for x,y,h in line],.016,"steel",8)
        if flight==0:
            stations.extend(((start_x,return_y,z+10*riser),(finish_x,return_y,z+10*riser)))
    waist=[(turn,z+10*riser-.41),(north,z-.224),(north,z-.048),(turn,z+10*riser-.211)]
    treads.prism(waist,lo+.038,lo+width-.038,"stone_light",lambda y,h,x:(x,y,h))
    waist=[(turn,z+10*riser-.225),(north,z+20*riser-.422),(north,z+20*riser-.215),(turn,z+10*riser-.039)]
    treads.prism(waist,hi-width+.038,hi-.038,"stone_light",lambda y,h,x:(x,y,h))
    builder.add(level+"-fold-stair-waist-and-treads",treads,"stair",level,P_SUPPORT,walk="both")
    builder.add(level+"-fold-stair-railings",rail,"guard",level,P_SUPPORT,walk="obstacle")
    endz=z+HEIGHTS[i]
    stations.extend(((finish_x,north+.117,endz),(finish_x,-4.46,endz),(1.65,-4.46,endz),(1.65,HALL_N,endz)))
    builder.path(level+"-to-"+following,following,stations,.19)
