"""Independent room and circulation layout for the former 505 dormitory."""

import math

from metric_geometry import Face,MeshBuffer,Port,basic_rails
from plan_098 import CORE,E,EAVE,ENDROOMS,FLOORS,GALLERY,N,PORT,S,W,label
from shell_098 import emit,brick_arch,window

ROOMS={
    0:[("文献与档案柜","records"),("清洁及器材间","utility"),("旧房史料说明与阅览","exhibit"),("备用工作间","work"),
       ("通风与设备","utility"),("分组讨论","seminar"),("整理与库房","records"),("机具及供电","utility")],
    1:[("访客接待与等候","reception"),("法律资料及借阅","library"),("办事工作区","work"),("值班与日常用品","utility"),
       ("会议与法律检索","seminar"),("咨询工作室","office"),("档案管理","records"),("卫生及保洁","wash")],
    2:[("法学研讨","seminar"),("研究资料","library"),("教师工作区","office"),("独立研读","study"),
       ("教研会议","seminar"),("小组研究","work"),("档案","records"),("茶水及整理","utility")],
    3:[("研究讨论","seminar"),("阅览及校史参考","exhibit"),("个别研究工位","study"),("复印与整理","utility"),
       ("工作及会客","office"),("文献专题研究","library"),("学生学术交流","seminar"),("卫生设施","wash")]
}


def wall(x0,y0,x1,y1,z,top,ports=(),brick=False):
    f=Face((x0,y0),(x1,y1))
    return f,f.wall(z,top,.171,ports,brick)


def shelve(q,x,y,z,long=1.15):
    q.box(x-.17,x+.18,y-long*.5,y+long*.5,z+.037,z+.128,"panelling")
    for j in (0,1,2,3,4):
        h=z+.156+j*.394
        q.box(x-.171,x+.155,y-long*.5,y+long*.5,h,h+.057,"panelling")
        for i in range(9):
            v=y-long*.415+i*long*.097
            w=.102 if i%3 else .071
            q.box(x-.10,x+.081,v,v+w,h+.057,h+.27+(i%3)*.031,"linen" if (i+j)%4 else "lining")
            q.box(x+.082,x+.112,v+.003,v+w-.002,h+.065,h+.261+(i%3)*.031,"fabric_shadow")
    for y0 in (y-long*.5,y+long*.5-.05):
        q.box(x-.19,x+.184,y0,y0+.052,z+.051,z+1.95,"panelling")


def chair(q,x,y,z,turn=0,width=.45):
    a=MeshBuffer()
    a.cushion(0,0,.385,.457,width,.40,.058,"fabric")
    a.cushion(0,.170,.572,.924,width,.073,.036,"fabric_shadow")
    for ux in (-width*.34,width*.34):
        for uy in (-.157,.167):
            a.tube([(ux*1.12,uy*1.17,0),(ux,uy,.409)],.021,"metal",8)
        a.tube([(ux,.164,.414),(ux,.179,.907)],.017,"metal",8)
    c,s=math.cos(turn),math.sin(turn)
    q.merge(a,lambda vx,vy,zz:(x+c*vx-s*vy,y+s*vx+c*vy,z+zz))


def desk(q,x,y,z,width=1.3,depth=.62,office=True):
    q.cushion(x,y,z+.722,z+.776,width,depth,.035,"panelling")
    for u in (x-width*.43,x+width*.43):
        for v in (y-depth*.39,y+depth*.39):
            q.box(u-.029,u+.029,v-.026,v+.026,z+.004,z+.722,"frame")
    q.box(x-width*.435,x-width*.13,y-depth*.46,y+depth*.34,z+.573,z+.710,"lining")
    if office:
        q.box(x-.244,x+.244,y+.123,y+.185,z+.886,z+1.172,"equipment")
        q.box(x-.233,x+.234,y+.11,y+.122,z+.902,z+1.146,"glass_mid")
        q.box(x-.137,x+.137,y+.063,y+.208,z+.778,z+.803,"frame")
        q.tube([(x,y+.154,z+.79),(x,y+.154,z+.925)],.031,"metal",10)
        q.box(x-.19,x+.183,y-.206,y-.071,z+.778,z+.797,"metal")
    q.box(x+.286,x+.464,y-.116,y+.058,z+.78,z+.812,"ivory")


def meeting(q,x,y,z,w,d):
    q.cushion(x,y,z+.746,z+.805,w,d,.091,"panelling")
    for u in (x-w*.37,x+w*.37):
        for v in (y-d*.41,y+d*.41):
            q.box(u-.061,u+.061,v-.057,v+.057,z+.009,z+.743,"lining")
    for j in (-1,0,1):
        for side in (-1,1):
            x0=x+j*w*.272
            v=y+side*(d*.5+.357)
            chair(q,x0,v,z,0 if side==1 else math.pi)
            q.box(x0-.094,x0+.094,y+side*.16-.065,y+side*.16+.077,z+.807,z+.827,"linen")
            q.tube([(x0,y+side*.18,z+.821),(x0+.046,y+side*.17,z+.927),(x0+.073,y+side*.15,z+.928)],.008,"metal",7)
    for sign in (-1,1):
        chair(q,x+sign*(w*.5+.34),y,z,math.pi/2 if sign==-1 else -math.pi/2)


def framed(q,x,y,z,width=1.1,height=.65,flip=False):
    near=y-.037 if flip else y+.029
    q.box(x-width/2,x+width/2,near-.028,near+.027,z,z+height,"lining")
    far=near-.022 if flip else near+.022
    q.box(x-width/2+.041,x+width/2-.04,far-.011,far+.012,z+.047,z+height-.039,"ivory")
    for j in range(5):
        h=z+.14+j*.068
        q.box(x-width*.366,x+width*.31,far-.013,far+.015,h,h+.011,"stone_dark")


def facilities(b,key,rect,y_area,n,purpose):
    a,c=rect
    x=(a+c)*.5
    z=FLOORS[n]
    q=MeshBuffer()

    def side_panel(along, foot, width, height):
        frame=MeshBuffer()
        framed(frame,along,-.017,foot,width,height)
        face=min(c-.171,E-.481)-.031
        q.merge(frame,lambda u,v,h:(face-v,u,h))

    if purpose in {"records","library"}:
        for u in (a+.402,c-.405):
            for v in (2.01,3.40,4.82):
                shelve(q,u,v,z,1.17)
        if purpose=="library":
            desk(q,x,6.86,z,1.38,.65,False)
            chair(q,x,7.51,z,math.pi)
            chair(q,x,6.20,z)
        else:
            q.box(x-.375,x+.375,6.52,7.33,z+.035,z+.843,"lining")
            for v in (6.65,7.22):
                for u in (x-.26,x+.26):
                    q.circle(u,v,z,z+.09,.052,"metal",12)
    elif purpose in {"work","office","study"}:
        desk(q,x,2.74,z,min(c-a-.92,1.48),.68)
        chair(q,x,3.46,z)
        shelve(q,a+.378,4.95,z,1.26)
        if purpose=="work" and c-a>4:
            desk(q,x+.12,5.73,z,1.31,.60)
            chair(q,x+.12,6.33,z)
        if purpose=="office":
            chair(q,x+.79,2.01,z,math.pi/2,.55)
            q.lathe(x+.82,2.53,[(z,.18),(z+.019,.24),(z+.43,.071),(z+.45,.275),(z+.47,.275)],"lining",24)
        side_panel(6.06,z+1.35,1.25,.65)
    elif purpose=="seminar":
        meeting(q,x,4.93,z,min(2.31,c-a-1.28),1.039)
        side_panel(4.93,z+1.25,min(2.18,(c-a)*.68),.91)
        q.box(a+.189,a+.574,2.18,2.873,z+.043,z+.936,"panelling")
        q.box(a+.209,a+.556,2.23,2.84,z+.94,z+1.106,"equipment")
    elif purpose=="exhibit":
        for v in (2.25,3.81,5.29):
            q.box(x-.694,x+.692,v-.32,v+.32,z+.073,z+.778,"panelling")
            q.box(x-.712,x+.711,v-.331,v+.332,z+.778,z+.805,"stone_light")
            for y in (v-.315,v+.315):
                q.box(x-.689,x+.691,y-.011,y+.011,z+.805,z+1.133,"glass_light")
            for off in (-.44,0,.44):
                q.box(x+off-.168,x+off+.168,v-.106,v+.148,z+.811,z+.846,"linen")
        for along in (2.48,4.61,6.75):
            side_panel(along,z+1.19,.82,.91)
    elif purpose=="reception":
        q.cushion(x,3.28,z+.07,z+1.048,min(c-a-1,2.38),.77,.096,"panelling")
        q.cushion(x,3.29,z+1.046,z+1.126,min(c-a-.89,2.46),.84,.085,"stone_light")
        q.box(x-.218,x+.213,3.34,3.399,z+1.17,z+1.508,"equipment")
        for u in (a+.79,c-.76):
            chair(q,u,5.62,z,math.pi/2,.60)
        q.lathe(x,5.63,[(z,.21),(z+.04,.255),(z+.39,.079),(z+.434,.447),(z+.456,.451)],"lining",28)
        side_panel(5.18,z+1.17,1.42,.95)
    elif purpose=="wash":
        for u in (a+.69,c-.67):
            q.lathe(u,2.31,[(z,.16),(z+.09,.191),(z+.367,.238),(z+.427,.222),(z+.438,.18),(z+.364,.123)],"ceramic",24,False,False)
            q.box(u-.228,u+.229,1.821,2.021,z+.31,z+.757,"ceramic")
        q.box(x-.48,x+.48,3.11,3.59,z+.06,z+.785,"panelling")
        q.lathe(x,3.355,[(z+.79,.196),(z+.809,.223),(z+.853,.225),(z+.871,.199),(z+.826,.161)],"ceramic",26,False,False)
        q.tube([(x,3.468,z+.821),(x,3.478,z+1.051),(x,3.377,z+1.071)],.017,"metal")
    else:
        shelve(q,a+.438,2.66,z,1.39)
        shelve(q,c-.408,5.23,z,1.23)
        q.box(x-.385,x+.386,2.58,3.42,z+.063,z+.853,"equipment")
        for j in range(7):
            h=z+.23+j*.076
            q.box(x-.293,x+.292,3.411,3.457,h,h+.029,"frame")
        q.tube([(x+.191,2.66,z+.84),(x+.191,2.64,z+.93),(x+.399,2.69,z+.965)],.036,"metal")
    emit(b,key+" furnished physical contents",q,"furniture","LW-RM",label(n),"obstacle",key)


def leaf(face,mesh,aperture,z,depth):
    left,right=aperture.left,aperture.right
    for x in (left-.025,right+.024):
        face.band(mesh,x-.029,x+.029,z+.013,aperture.head+.042,-.061,depth+.081,"panelling")
    face.band(mesh,left-.052,right+.051,aperture.head+.01,aperture.head+.061,-.063,depth+.085,"panelling")
    p=face.p(left+.028,z,depth-.035)
    e=face.p(left+.137,z,depth+min(.93,right-left-.088))
    cross=Face(p[:2],e[:2])
    cross.band(mesh,0,cross.length,z+.013,aperture.head-.03,-.025,.024,"panelling")
    for h in (z+.236,z+.943,z+1.618):
        cross.band(mesh,.079,cross.length-.095,h,h+.268,-.038,-.027,"lining")
    cross.line(mesh,[(cross.length-.093,z+.985),(cross.length-.093,z+1.047)],.021,"metal",d=-.057)


def floor_layout(b,n):
    level=label(n)
    z=FLOORS[n]
    top=FLOORS.get(n+1,EAVE)-.237
    x0,x1=W+.36,E-.33
    face=Face((x1,GALLERY),(x0,GALLERY))
    wall_mesh=MeshBuffer()
    doors=MeshBuffer()
    ports=[]
    rooms=ROOMS[n][:]
    port_to_rooms=[]
    for j,(a,c) in enumerate(zip(ENDROOMS,ENDROOMS[1:])):
        if a==16.10:
            continue
        title,use=rooms.pop(0)
        key=f"505-{level}-F{j+1:02d}"
        x=(a+c)*.5
        sc=x1-x
        aperture=Port(sc-.49,sc+.49,z,z+2.195,.125 if n>0 else 0.0)
        ports.append(aperture)
        leaf(face,doors,aperture,z,.172)
        port_to_rooms.append((key,(a,c),title,use,x))
    for xpos in ENDROOMS[1:-1]:
        _,q=wall(xpos,S+.337,xpos,GALLERY+.009,z,top)
        wall_mesh.merge(q,lambda a,c,z:(a,c,z))
    portals=[]
    for x,w in ((17.81,.94),(21.14,1.18),(24.27,.80)):
        k=x1-x
        opening=Port(k-w*.5,k+w*.5,z,z+2.246)
        portals.append(opening)
        leaf(face,doors,opening,z,.171)
    all_openings=ports+portals
    wall_mesh.merge(face.wall(z,top,.171,all_openings,masonry=n>0),lambda a,c,z:(a,c,z))
    for p0 in ports:
        face.band(doors,p0.left+.022,p0.right-.018,p0.head+.078,p0.head+.123,.01,.18,"stone_light")
    for y in (S+.575,8.891):
        q=MeshBuffer()
        q.box(17.68,23.79,y-.075,y+.074,z+.013,z+.098,"stone_dark")
        wall_mesh.merge(q,lambda a,c,z:(a,c,z))
    emit(b,level+"-room-walls-corridor-faces-and-true-apertures",wall_mesh,"wall","LW-RM",level,"obstacle")
    emit(b,level+"-open-recessed-panel-doors",doors,"door","LW-RM",level,"obstacle")
    for key,rc,title,use,x in port_to_rooms:
        a,c=rc
        b.room(key,level,title,use,(a,S+.43,c,GALLERY-.17),"inferred")
        facilities(b,key,rc,(S,GALLERY),n,use)
        b.path(key+" entered from the gallery",level,[(x,10.66,z),(x,9.43,z),(x,8.92,z)],.14)
    passage=MeshBuffer()
    for x in (5.54,9.94,14.46,18.77,23.02,27.13,31.49,35.81):
        h=top-.09
        passage.tube([(x,10.34,h+.158),(x,10.34,h+.058)],.023,"metal",8)
        passage.lathe(x,10.34,[(h-.102,.056),(h-.082,.124),(h+.019,.125),(h+.069,.059)],"light",24)
    for x in (3.11,36.55):
        passage.box(x-.604,x+.604,9.91,10.28,z+.403,z+.492,"panelling")
        for a in (x-.405,x+.405):
            passage.box(a-.035,a+.035,9.93,10.29,z+.021,z+.441,"metal")
    emit(b,level+"-gallery-globes-and-benches",passage,"equipment","LW-FRONT",level)
    b.path(level+" axial gallery",level,[(1.23,10.67,z),(17.81,10.67,z),(PORT,10.67,z),(38.97,10.67,z)],.18)
    x=17.81
    b.path(level+" gallery to stair landing",level,[(x,10.67,z),(x,8.96,z),(17.43,8.89,z),(17.43,7.39,z),(17.43,4.72,z)],.125)


def levels(b):
    for n in FLOORS:
        floor_layout(b,n)

