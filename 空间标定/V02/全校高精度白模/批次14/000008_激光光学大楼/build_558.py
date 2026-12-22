"""Build the evidence-indexed editable model of South Campus Building 558."""
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from metric_geometry import Builder, Face, MeshBuffer, Port, materials

PITCH=3.8
WALL=.28
ANNEX_X=21.65
ANNEX_DEPTH=12.3
HALL_S=7.12
HALL_N=9.14
CORES=((14.68,18.54),(39.28,43.30))
PHOTO="OP558-PHOTO"
PLAN="OP558-PLAN"
USE="OP558-ROOMS"
LEVEL="OP558-OFFICIAL-LEVELS"
SITE="OP558-SITE"
SOURCE_PHOTO="diagram_and_image_derived_display"
DOC="documented_use_approximate_location"

SOUTH_U=((.32,15.28),(18.55,22.72),(22.86,32.77),(32.91,36.45),(36.59,43.38))
NORTH_U=((.32,7.17),(9.35,14.55),(18.67,34.28),(34.42,39.15))
HALL_FUNCTIONS=(
    (("表征实验室","激光加工间","双束分析工作间","曝光仪器间","门厅与报告接待"),
     ("试样与控制间","配电及仪器辅助","光学镀膜测试平台","实验服务")),
    (("低温光学实验室","稳态实验室","瞬态实验室","洁净准备间","研究生讨论室"),
     ("仪器预处理","稳定性测试","公共光学实验室","盥洗间")),
    (("飞秒激光与超快光电子实验室","皮秒实验室","教学实验室","技术员工作室","教学支持室"),
     ("实验准备","飞秒实验室","综合教学实验室","盥洗间")),
    (("光纤实验室","光谱实验室","激光应用实验室","教授工作室","研究生办公室"),
     ("科研工作室","测量准备","光学共同工作间","盥洗间")),
    (("薄膜光学实验室","材料光学实验室","光学测试实验室","样件工作间","科研办公室"),
     ("仪器库","材料准备室","镀膜和分析展示实验室","盥洗间")),
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf8")


def token(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def emit(b,name,mesh,role,src=USE,level="",walk=None,room=None,state="inferred",group=None):
    return b.emit(name,name,mesh,role,(src,),state,level,walk,room,group)


def block(key,b,area,color,role,src=USE,level="",walk=None,room=None,state="inferred"):
    q=MeshBuffer()
    q.box(*area,color)
    return emit(b,key,q,role,src,level,walk,room,state)


def on_face(b,name,f,ports,z,height,depth,level,main,effects=True):
    wall=f.wall(z,z+height,depth,ports)
    emit(b,name,wall,"wall",PHOTO if main else PLAN,level,"obstacle",state=SOURCE_PHOTO if main else "inferred")
    for j,a in enumerate(ports):
        x0,x1,bot,head=a.left,a.right,a.bottom,a.head
        if bot<=z+.04:
            continue
        frames=MeshBuffer()
        middle=bot+.74*(head-bot)
        for s in (x0+.015,x1-.067):
            f.band(frames,s,s+.052,bot,head,-.035,.13,"frame")
        f.band(frames,x0,x1,bot,bot+.052,-.035,.13,"frame")
        f.band(frames,x0,x1,head-.052,head,-.035,.13,"frame")
        f.band(frames,x0,x1,middle-.023,middle+.023,-.025,.10,"frame")
        for i in (1,2):
            s=x0+(x1-x0)*i/3
            f.band(frames,s-.024,s+.024,bot,head,-.025,.10,"frame")
        f.band(frames,x0-.075,x1+.075,bot-.17,bot-.04,-.16,.22,"stone_light")
        emit(b,f"{name}-frame-{j+1}",frames,"window_frame",PHOTO if main else PLAN,level,"obstacle")
        glass=MeshBuffer()
        f.band(glass,x0+.052,x1-.052,bot+.052,head-.052,.041,.071,"glass_light")
        emit(b,f"{name}-glass-{j+1}",glass,"window",PHOTO if main else PLAN,level,"obstacle")
    if effects:
        decor=MeshBuffer()
        for q in (z+.27,z+2.57):
            keep=.05
            for a in sorted(ports,key=lambda port:port.left):
                if a.bottom<q+.105 and a.head>q:
                    if a.left-.06>keep:
                        f.band(decor,keep,a.left-.06,q,q+.105,-.28,.005,"ivory")
                    keep=a.right+.06
            if f.length-.05>keep:
                f.band(decor,keep,f.length-.05,q,q+.105,-.28,.005,"ivory")
        for j in range(1,math.ceil(f.length/5)-1):
            k=min(f.length-.5,5.05*j)
            if not any(a.left-.08<k<a.right+.08 for a in ports):
                f.band(decor,k-.08,k+.08,z+.42,z+height-.20,-.08,.003,"stone_light")
        emit(b,name+"-shadow-lines",decor,"lintel",PHOTO if main else PLAN,level)


def wall_door(b,key,f,z,leaf_width,door,support_level,src=USE,hinge=True):
    center=door
    open0=center-leaf_width/2
    open1=center+leaf_width/2
    shell=f.wall(z,z+PITCH,.13,[Port(open0,open1,z,z+2.22)])
    emit(b,key+"-wall",shell,"wall",src,support_level,"obstacle")
    trim=MeshBuffer()
    for s,t in ((open0,open0+.053),(open1-.053,open1)):
        f.band(trim,s,t,z+.014,z+2.24,-.045,.17,"frame")
    f.band(trim,open0,open1,z+2.165,z+2.22,-.045,.17,"frame")
    emit(b,key+"-frame",trim,"door_frame",src,support_level,"obstacle")
    if hinge:
        door=MeshBuffer()
        # Open leaf parks at the hinge against the adjacent return. Its width is the leaf's depth in this view.
        f.band(door,open0+.047,open0+.102,z+.025,z+2.153,.13,.13+leaf_width-.12,"stone_dark")
        f.band(door,open0+.036,open0+.113,z+1.000,z+1.042,.76*leaf_width,.76*leaf_width+.12,"iron")
        emit(b,key+"-parked-leaf",door,"door",src,support_level,"obstacle")


def outer(b,L,W,z,lv,index):
    sides=[("south",(0,0),(L,0),9),("east",(L,0),(L,W),3),
           ("north",(L,W),(0,W),8),("west",(0,W),(0,0),3)]
    for key,a,c,count in sides:
        f=Face(a,c)
        if index==0 and key=="south":
            main=16.55
            ports=[Port(main-1.17,main+1.17,z,z+2.36)]
        elif index==0 and key=="north":
            main=f.length-8.20
            ports=[Port(main-.69,main+.69,z,z+2.24)]
        else:
            ports=[]
        span=f.length/count
        for k in range(count):
            lo=(k+.10)*span
            hi=(k+.90)*span
            if any(p.left-.25<hi and p.right+.25>lo for p in ports):
                continue
            if index==0 and key=="north" and f.length-lo<=ANNEX_X+.5:
                continue
            sill=.92 if key in ("north","south") else 1.02
            ports.append(Port(lo,hi,z+sill,z+2.55))
        on_face(b,lv+"-"+key, f,ports,z,PITCH,WALL,lv,key in {"south","north"})
        if index==0 and key=="south":
            p=MeshBuffer()
            x=16.55
            p.box(x-1.53,x+1.53,-1.47,.03,z+2.67,z+2.86,"ivory")
            p.box(x-1.57,x+1.57,-1.49,-1.32,z+2.61,z+2.84,"stone_light")
            for a0 in (x-.99,x+.99):
                p.box(a0-.07,a0+.07,-1.21,-.14,z+2.59,z+2.685,"stone_dark")
            emit(b,"south-recessed-entry-canopy",p,"canopy",PHOTO,lv,"obstacle",state=SOURCE_PHOTO)
            door=MeshBuffer()
            for sx,direction in ((x-1.11,1),(x+1.11,-1)):
                door.box(sx-.037,sx+.037,.02,.25,z+.018,z+2.33,"frame")
                door.box(sx-.038,sx+.038,.25,1.11,z+.047,z+2.16,"frame")
                door.box(sx-.043,sx+.043,.43,1.04,z+.42,z+2.02,"glass_mid")
                px=sx+.067*direction
                door.tube([(px,.90,z+.94),(px,.90,z+1.15)],.018,"iron",10)
            door.box(x-1.17,x+1.17,.02,.26,z+2.28,z+2.34,"frame")
            emit(b,"south-entry-open-leaves-and-jambs",door,"door",PLAN,lv,"obstacle",state=DOC)


def fitout(b,key,lv,name,x0,x1,y0,y1,z,south):
    width=x1-x0
    depth=y1-y0
    center=(x0+x1)/2
    physical=MeshBuffer()
    axis=y0+1.24 if south else y1-1.24
    sanitary="盥洗" in name
    office=any(n in name for n in ("办公","讨论","接待","门厅","工作室","教学支持","实验服务"))
    electric="配电" in name
    if sanitary:
        for k in range(2 if width<4.6 else 3):
            sx=x0+.60+k*.98
            physical.box(sx-.29,sx+.29,axis-.32,axis+.32,z+.68,z+.84,"ceramic")
            physical.box(sx-.27,sx+.27,axis-.29,axis+.28,z+.10,z+.68,"lining")
            physical.tube([(sx,axis+.22,z+.835),(sx,axis+.22,z+1.04),(sx,axis+.06,z+1.04)],.024,"frame",10)
        physical.box(x1-.20,x1-.09,y0+.38,y0+depth*.36,z+.02,z+2.13,"lining")
    else:
        count=max(1,min(4,int((width-.6)/2.65)))
        for k in range(count):
            cx=x0+(k+.5)*width/count
            q=min(1.06,(width/count-.25)*.5)
            physical.box(cx-q,cx+q,axis-.41,axis+.41,z+.76,z+.84,"ivory")
            physical.box(cx-q,cx+q,axis-.406,axis+.406,z+.67,z+.75,"stone_dark")
            for xx in (cx-q+.08,cx+q-.08):
                for yy in (axis-.32,axis+.32):
                    physical.box(xx-.033,xx+.033,yy-.038,yy+.038,z+.002,z+.76,"iron")
                    physical.box(xx-.075,xx+.075,yy-.075,yy+.075,z+.001,z+.045,"stone_dark")
            if office:
                physical.box(cx-.2,cx+.20,axis-.13,axis+.07,z+.842,z+.923,"frame")
                physical.box(cx-.29,cx+.29,axis+.02,axis+.09,z+.99,z+1.42,"equipment")
                physical.box(cx-.25,cx+.25,axis+.010,axis+.018,z+1.018,z+1.39,"glass_mid")
                yy=axis+(.78 if south else -.78)
                physical.lathe(cx,yy,[(z,.268),(z+.04,.27),(z+.49,.039),(z+.55,.08)],"iron",20)
                physical.cushion(cx,yy,z+.48,z+.56,.58,.52,.11,"fabric")
                hy=yy+(.24 if south else -.24)
                physical.box(cx-.235,cx+.235,hy-.035,hy+.035,z+.63,z+1.02,"fabric")
            else:
                physical.box(cx-q+.07,cx-q+.48,axis-.29,axis+.22,z+.84,z+1.43,"equipment")
                for grid in range(6):
                    physical.box(cx-q+.092,cx-q+.44,axis-.304,axis-.292,z+.93+.042*grid,z+.95+.042*grid,"frame")
                physical.box(cx-.12,cx+.21,axis-.22,axis+.16,z+.84,z+.92,"post")
                physical.lathe(cx+.04,axis-.026,[(z+.92,.098),(z+1.08,.098),(z+1.11,.076)],"iron",22)
                physical.box(cx+q-.32,cx+q-.08,axis-.28,axis+.25,z+.84,z+1.17,"lining")
                physical.box(cx+q-.29,cx+q-.11,axis-.285,axis-.276,z+1.07,z+1.14,"frame")
                front=axis+(.31 if south else -.31)
                physical.box(cx-q+.09,cx-q+.45,front-.018,front+.018,z+1.16,z+1.43,"frame")
                physical.box(cx-q+.116,cx-q+.42,front-.020,front+.020,z+1.185,z+1.406,"glass_mid")
                for xx in (cx-q+.19,cx-q+.34):
                    physical.lathe(xx,front,[(z+.844,.025),(z+.872,.025)],"frame",12)
                if k%2==0:
                    for m in (-.13,.12):
                        xp=cx+.04+m
                        physical.lathe(xp,axis+.035,[(z+.93,.092),(z+.98,.082),(z+1.16,.020),(z+1.24,.020)],"frame",16)
                    physical.tube([(cx-.17,axis+.035,z+1.17),(cx+.30,axis+.035,z+1.17)],.027,"post",12)
                else:
                    physical.box(cx+.18,cx+.53,front-.018,front+.020,z+.985,z+1.32,"frame")
                    physical.box(cx+.21,cx+.50,front-.021,front+.024,z+1.015,z+1.29,"glass_mid")
                    physical.tube([(cx+.33,axis,z+.88),(cx+.33,axis,z+1.02),
                                   (cx+.33,front,z+1.055)],.022,"iron",10)
            rail_y=axis-(.49 if south else -.49)
            physical.box(cx-q,cx+q,rail_y-.042,rail_y+.042,z+1.008,z+1.066,"post")
            for i in range(3):
                sx=cx-q+.25+i*(2*q-.49)/2
                physical.box(sx-.025,sx+.025,rail_y-.046,rail_y+.046,z+1.066,z+1.105,"frame")
        end_y=axis-.92 if south else axis+.92
        if depth>3.2:
            xx=max(x0+.48,x1-.65)
            physical.box(xx-.40,xx+.42,end_y-.26,end_y+.29,z+.018,z+1.54 if electric else z+1.21,"lining")
            for drawer in range(3):
                face_y=end_y+(.292 if south else -.263)
                physical.box(xx-.25,xx+.24,face_y-.011,face_y+.011,z+.31+drawer*.28,z+.35+drawer*.28,"frame")
    emit(b,key+"-fixed-interior",physical,"equipment" if not office else "furniture",USE,lv,"obstacle",room=key)
    lining=MeshBuffer()
    lining.box(x0+.02,x1-.012,y0+.12,y1-.13,z+3.41,z+3.465,"ivory")
    for n in range(1,max(1,int(width/1.16))):
        xx=x0+n*1.16
        lining.box(xx-.004,xx+.004,y0+.12,y1-.13,z+3.406,z+3.421,"post")
    for n in range(1,max(1,int(depth/1.20))):
        yy=y0+n*1.2
        lining.box(x0+.02,x1-.012,yy-.004,yy+.004,z+3.407,z+3.421,"post")
    emit(b,key+"-ceiling-and-grid",lining,"ceiling",USE,lv)
    lamp=MeshBuffer()
    lamp.box(center-.62,center+.62,(y0+y1)*.5-.13,(y0+y1)*.5+.13,z+3.32,z+3.37,"light")
    emit(b,key+"-light",lamp,"light_fixture",USE,lv)


def create_room(b,key,lv,label,a,c,south,z,L,W):
    yy0,yy1=(.30,HALL_S-.06) if south else (HALL_N+.13,W-.30)
    use="sanitary" if "盥洗" in label else ("office" if any(x in label for x in ("工作室","办公室","接待","门厅")) else "lab")
    b.room(key,lv,label,use,(a,c,yy0,yy1),state=DOC)
    yc=HALL_S if south else HALL_N
    f=Face((c,yc),(a,yc)) if south else Face((a,yc),(c,yc))
    center=(a+c)/2
    dw=min(1.25,c-a-.59)
    wall_door(b,key+"-entry",f,z,dw,f.length/2,lv,PLAN if lv=="L1" else USE)
    if c<L-.31:
        ys=(yy0,yy1)
        block(key+"-side",b,(c,c+.105,*ys,z,z+PITCH),"plaster","wall",USE,lv,"obstacle")
    fitout(b,key,lv,label,a,c,yy0,yy1,z,south)
    # Stop short of equipment and connect continuously at the protected hall line.
    b.path(key+"-hall-entry",lv,[(center,(HALL_S+HALL_N)/2,z),(center,yc,z),
           (center,yc-.65 if south else yc+.65,z)],.19)


def slab(b,lv,z,L,W,ground):
    q=MeshBuffer()
    if ground:
        q.box(0,L,0,W,z-.31,z,"floor")
    else:
        edge=0
        for a,c in CORES:
            q.box(edge,a,0,W,z-.28,z,"floor")
            q.box(a,c,0,10.02,z-.28,z,"floor")
            q.box(a,c,15.15,W,z-.28,z,"floor")
            edge=c
        q.box(edge,L,0,W,z-.28,z,"floor")
    emit(b,lv+"-main-slab",q,"floor",LEVEL,lv,"support",state="frozen_context")


def stairs(b,lv,z,k,bounds):
    a,c=bounds
    width=c-a
    center=(a+c)/2
    lanes=((a+.12,center-.12),(center+.12,c-.12))
    y0=10.12
    step=.292
    N=11
    end=y0+step*N
    h=PITCH/2/N
    flights=MeshBuffer()
    for i in range(N):
        y=y0+i*step
        q=z+h*(i+1)
        flights.box(*lanes[0],y,y+step,z-.23,q,"stone_light")
        q=z+PITCH/2+h*(N-i)
        flights.box(*lanes[1],y,y+step,z+PITCH/2-.23,q,"stone_light")
    flights.box(a+.07,c-.07,end,end+1.10,z+1.90-.23,z+1.90,"stone_light")
    emit(b,lv+f"-stair-{k}",flights,"stair",PLAN,lv,"support")
    rails=MeshBuffer()
    for (x0,x1),rev in zip(lanes,(False,True)):
        postx=x0-.01 if rev else x1+.02
        pts=[]
        for i in range(N):
            y=y0+(i+.5)*step
            q=z+h*(i+1) if not rev else z+PITCH/2+h*(N-i)
            pts.append((postx,y,q+.92))
            if i%2==0 or i==N-1:
                rails.lathe(postx,y,[(q,.039),(q+.06,.036),(q+.92,.024)],"iron",12)
        rails.tube(pts,.031,"iron",12)
    for xp in (a+.03,c-.03):
        rails.tube([(xp,end+.17,z+2.82),(xp,end+1.09,z+2.82)],.032,"iron",10)
        rails.lathe(xp,end+1.05,[(z+1.90,.038),(z+2.82,.028)],"iron",12)
    rails.tube([(a+.03,end+1.07,z+2.82),(c-.03,end+1.07,z+2.82)],.031,"iron",12)
    emit(b,lv+f"-stair-rails-{k}",rails,"railing",PLAN,lv,"obstacle")
    boundaries=MeshBuffer()
    boundaries.box(a-.112,a-.018,9.32,15.16,z,z+PITCH,"plaster")
    boundaries.box(c+.018,c+.112,9.32,15.16,z,z+PITCH,"plaster")
    emit(b,lv+f"-stair-enclosure-sides-{k}",boundaries,"wall",PLAN,lv,"obstacle")
    f1,f2=((x0+x1)/2 for x0,x1 in lanes)
    b.path(lv+f"-stair-traverse-{k}",lv,[(f1,8.32,z),(f1,9.86,z)]+
           [(f1,y0+(i+.5)*step,z+h*(i+1)) for i in range(N)]+
           [(f1,end+.49,z+1.90),(f2,end+.49,z+1.90)]+
           [(f2,y0+(i+.5)*step,z+PITCH/2+h*(N-i)) for i in range(N-1,-1,-1)]+
           [(f2,9.82,z+PITCH),(f2,8.32,z+PITCH)],.15)


def annex(b,L,W,z):
    v0=W+.02
    v1=W+ANNEX_DEPTH
    block("L1-north-lab-floor",b,(0,ANNEX_X,W-.01,v1,z-.27,z),"floor","floor",PLAN,"L1","support")
    block("north-low-roof",b,(-.11,ANNEX_X+.13,v0-.11,v1+.12,z+3.65,z+3.91),"roof","roof",PLAN,"L1")
    for i,(a,c,n) in enumerate([((0,v0),(0,v1),2),((0,v1),(ANNEX_X,v1),4),((ANNEX_X,v1),(ANNEX_X,v0),2)]):
        f=Face(a,c)
        span=f.length/n
        ports=[Port(span*(j+.15),span*(j+.85),z+.96,z+2.47) for j in range(n)]
        on_face(b,f"annex-side-{i}",f,ports,z,3.65,.22,"L1",False,effects=False)
    for k,(x0,x1,wallx,label) in enumerate(((.30,7.12,7.18,"实验辅助与储藏"),(9.31,ANNEX_X-.31,9.27,"精密光学实验用房"))):
        y0,y1=v0+.25,v1-.315
        wall=Face((wallx,y0),(wallx,y1))
        door=(y1-y0)*.5
        door_y=y0+door
        key=f"L1-annex-lab-{k+1}"
        b.room(key,"L1",label,"lab",(x0,x1,y0,y1),state=DOC)
        wall_door(b,key,wall,z,1.19,door,"L1",PLAN,hinge=False)
        fitout(b,key,"L1",label,x0,x1,y0,y1,z,False)
        b.path(key+"-hall-contact","L1",[(8.22,door_y,z),(wallx,door_y,z),
            (wallx+(-.55 if k==0 else .55),door_y,z)],.16)
    b.path("L1-north-branch-through","L1",[(8.22,8.15,z),(8.22,W+.41,z),(8.22,W+10.1,z)],.16)


def terrain(b,L,W,z):
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as f:
        source=json.load(f)
    native=BVHTree.FromPolygons([Vector(v) for v in source["vertices"]],source["faces"])
    def native_z(x,y):
        v=b.xyz((x,y,45))
        loc=native.ray_cast(Vector(v),Vector((0,0,-1)),60)[0]
        return loc.z if loc else z-.14
    def distance_box(x,y,a,c,d,e):
        return math.hypot(max(a-x,0,x-c),max(d-y,0,y-e))
    def grade(x,y):
        d=min(distance_box(x,y,0,L,0,W),distance_box(x,y,0,ANNEX_X,W,W+ANNEX_DEPTH))
        t=min(1,d/2.6)
        t=t*t*(3-2*t)
        ground=native_z(x,y)
        pad=z-.048 if x<17.91 and x>15.15 and y<0 and y> -2.3 else z-.12
        return pad*(1-t)+ground*t
    nx,ny=58,46
    xs=[-5.+(L+10)*i/nx for i in range(nx+1)]
    ys=[-11.5+(W+ANNEX_DEPTH+15.5)*i/ny for i in range(ny+1)]
    polys=[]
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i
            polys.extend(((k,k+1,k+nx+2),(k,k+nx+2,k+nx+1)))
    q=MeshBuffer()
    q.add([(x,y,grade(x,y)) for y in ys for x in xs],polys,"site",True)
    land=emit(b,"feathered-campus-site",q,"site",SITE,walk="support")
    tree=BVHTree.FromPolygons([v.co for v in land.data.vertices],[tuple(f.vertices) for f in land.data.polygons])
    def hit(x,y):
        pos=tree.ray_cast(Vector(b.xyz((x,y,45))),Vector((0,0,-1)),60)[0]
        if pos is None:
            raise ValueError((x,y,"terrain station"))
        return pos.z
    # A separately grounded, continuous approach top kept level at the building threshold.
    x=16.55
    point_y=-3.15
    approach=MeshBuffer()
    top=[(x-.99,point_y,hit(x-.99,point_y)+.023),(x+.99,point_y,hit(x+.99,point_y)+.023),
         (x+.99,0,z),(x-.99,0,z)]
    approach.add([*top,*[(px,py,pz-.14) for px,py,pz in top]],
                 [(0,1,2),(0,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)],"walk")
    emit(b,"outdoor-continuous-entry-landing",approach,"site",SITE,walk="support")
    # Read actual support for the approach limits, not the pre-triangulation target.
    tree2=BVHTree.FromPolygons([Vector(b.xyz(v)) for v in approach.vertices],approach.faces)
    road_x,road_y=16.459,-9.554
    points=[(road_x,road_y,hit(road_x,road_y))]
    for y in (-9.05,-8.30,-7.55,-6.80,-6.05,-5.30,-4.55):
        points.append((x,y,hit(x,y)))
    for y in (-3.9,-3.65,-3.4,-3.16,-3.13,-2.78,-2.37,-1.96,-1.54,-1.05,-.58,-.15):
        pp=tree2.ray_cast(Vector(b.xyz((x,y,32))),Vector((0,0,-1)),40)[0]
        points.append((x,y,pp.z if pp is not None else hit(x,y)))
    b.path("campus-path-to-main-hall","L1",points+[(x,.35,z),(x,3.70,z),(x,8.15,z)],.22)
    cs=[("south",27.0,-.18),("west",-.22,6.0),("east",L+.16,9.5),("north",L-4.,W+.23),
        ("north-wing",3.8,W+ANNEX_DEPTH+.17),("threshold",x,-.17)]
    data=[]
    for key,l,r in cs:
        value=tree2.ray_cast(Vector(b.xyz((l,r,32))),Vector((0,0,-1)),40)[0]
        data.append({"id":key,"xyz":b.xyz((l,r,value.z if value is not None else hit(l,r)))})
    return data


def create():
    campus=read(ROOT/"campus_input.json")
    ring=campus["frozen_plan"]["coordinates"][0]
    south=ring[1]
    L=math.dist(ring[1],ring[2])
    W=math.dist(ring[1],ring[0])
    u=[(ring[2][i]-south[i])/L for i in range(2)]
    v=[-u[1],u[0]]
    transform={"u":u,"v":v,"translation":south}
    z0=float(campus["display_ground_contact_range_m"][0])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name="558 激光光学大楼"
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    b=Builder(scene,campus,{"transformation":transform},materials())
    contacts=terrain(b,L,W,z0)
    for i,(south_roles,north_roles) in enumerate(HALL_FUNCTIONS):
        lv=f"L{i+1}"
        z=z0+i*PITCH
        b.records["levels"].append({"id":lv,"floor_z_m":z,"state":"documented",
            "height_scope":"标准层相对层高已记载，绝对采用项目显示基底"})
        slab(b,lv,z,L,W,i==0)
        outer(b,L,W,z,lv,i)
        for k,((a,c),label) in enumerate(zip(SOUTH_U,south_roles),1):
            create_room(b,f"{lv}-s-{k}",lv,label,a,c,True,z,L,W)
        for k,((a,c),label) in enumerate(zip(NORTH_U,north_roles),1):
            create_room(b,f"{lv}-n-{k}",lv,label,a,c,False,z,L,W)
        if i>0:
            for a0,c0,x0,x1,key in [(15.28,18.55,15.40,18.42,"south"),(7.17,9.35,7.29,9.22,"north")]:
                y=HALL_S if key=="south" else HALL_N
                sl=f"{lv}-link-{key}"
                f=Face((a0,y),(c0,y))
                wall_door(b,sl,f,z,(x1-x0)*.70,f.length/2,lv,hinge=False)
                block(sl+"-terminal-wall",b,(a0,c0,.30 if key=="south" else W-.43,
                      .44 if key=="south" else W-.30,z,z+PITCH),"plaster","wall",USE,lv,"obstacle")
                # The side recess has fixed seating and fire cabinet; it is not an empty dummy room.
                x=(a0+c0)/2
                by=3.10 if key=="south" else W-1.42
                block(sl+"-seat",b,(x-.51,x+.50,by-.20,by+.20,z+.03,z+.50),"lining","furniture",USE,lv,"obstacle")
                b.path(sl+"-access",lv,[(x,8.15,z),(x,y,z),(x,y+(-.70 if key=="south" else .70),z)],.16)
        b.path(lv+"-complete-main-hall",lv,[(.92,8.15,z),(L-.77,8.15,z)],.20)
        b.room(lv+"-hall",lv,"楼层主通廊","circulation",(.34,L-.34,HALL_S,HALL_N))
        if i<4:
            for k,core in enumerate(CORES,1):
                stairs(b,lv,z,k,core)
    annex(b,L,W,z0)
    roof=MeshBuffer()
    upper=z0+5*PITCH
    roof.box(-.14,L+.14,-.14,W+.14,upper-.23,upper,"roof")
    for box in [(-.14,L+.14,-.14,.04),(-.14,L+.14,W-.04,W+.14),
                (-.14,.04,.04,W-.04),(L-.04,L+.14,.04,W-.04)]:
        roof.box(*box,upper,upper+.59,"stone")
    emit(b,"main-flat-roof-and-parapet",roof,"roof",LEVEL,state="frozen_context")
    for k,((a,c),(u0,u1)) in enumerate(zip(CORES,((6.02,10.2),(7.05,10.9))),1):
        q=MeshBuffer()
        q.box(a-.34,c+.34,u0,u1,upper,upper+1.42,"lining")
        q.box(a-.40,c+.40,u0-.09,u1+.09,upper+1.42,upper+1.55,"roof")
        for f in range(7):
            q.box(a+.2,c-.2,u0-.015,u0+.022,upper+.22+f*.112,upper+.27+f*.112,"frame")
        emit(b,f"roof-service-volume-{k}",q,"roof_equipment",USE)
    for key,idx in [("L1-main-slab",0),("L5-main-slab",10),("main-flat-roof-and-parapet",2),
                    ("L1-north-lab-floor",7),("south-recessed-entry-canopy",5)]:
        b.control(key,min(idx,len(b.initial_vertices[key])-1))
    model={**{n:campus[n] for n in ("part_id","entity_id","geometry_revision","coordinates")},
           **b.records,"name":"558 栋激光光学大楼","scene":scene.name,"collection":"Campus_Model",
           "display_geometry_revision":"OP558-5F-LABPLAN-2026-01",
           "model_clearance_geometry_scope":"navigable white-model inferred display",
           "main_frozen_plan":campus["frozen_plan"],"display_annex_status":"首层图推定试显",
           "display_annex_polygon":{"type":"Polygon","coordinates":[[list(b.xyz(p)[:2]) for p in
              [(0,W,z0),(ANNEX_X,W,z0),(ANNEX_X,W+ANNEX_DEPTH,z0),(0,W+ANNEX_DEPTH,z0),(0,W,z0)]]]},
           "site_contacts":contacts,"model_transform":transform,"local_size_m":[L,W],
           "south_source_road":"way/301016503",
           "floor_first_display_m":z0,"sha256_inputs":{p:token(ROOT/p) for p in
                   ("campus_input.json","terrain_input.json.gz","evidence.json")}}
    write(ROOT/"model.json",model)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)


if __name__=="__main__":
    create()

