"""Editable furniture and equipment. Each fixture has a room identity."""
from math import cos, sin, tau

from geometry import Solid

DORM = ("F01",)
FOOD = ("F02", "F03", "F05")
OFFICE = ("F04", "F06", "F10")

def fit(building, room, key, name, shape, role="furniture", state="inferred", sources=DORM, walk="obstacle"):
    cid=building.add(room+"."+key,name,shape,role,room.split("-",1)[0],room=room,
                     state=state,sources=sources,walk=walk)
    building.parts[cid]["placement_state"]="inferred"
    return cid

def legs(shape,u,v,x,y,z,h,mat="rail",stem=.033):
    for px in (u+.061,u+x-.061):
        for py in (v+.061,v+y-.061):
            shape.box(px-stem/2,px+stem/2,py-stem/2,py+stem/2,z,z+h,mat)

def bed(building,room,key,u,v,z,head_at_east=False,w=1.02):
    shape=Solid()
    length=2.04
    legs(shape,u,v,length,w,z,.25,"case",.061)
    shape.box(u,u+length,v,v+w,z+.22,z+.32,"case")
    shape.box(u+.035,u+length-.033,v+.021,v+w-.021,z+.32,z+.488,"mattress")
    h0,h1=(u+length-.061,u+length) if head_at_east else (u,u+.063)
    shape.box(h0,h1,v-.006,v+w+.006,z+.26,z+.89,"desk")
    a,b=(u+length-.47,u+length-.14) if head_at_east else (u+.13,u+.46)
    shape.box(a,b,v+.10,v+w-.10,z+.486,z+.58,"linen")
    a,b=(u+.16,u+length-.54) if head_at_east else (u+.53,u+length-.15)
    shape.box(a,b,v+.072,v+w-.07,z+.486,z+.515,"soffit")
    return fit(building,room,key,"足尺床架、床垫和枕件",shape,state="documented")

def desk(building,room,key,u,v,z,w=1.15,depth=.58,sources=DORM,casework=False):
    shape=Solid()
    legs(shape,u,v,w,depth,z,.721,"case",.038)
    shape.box(u,u+w,v,v+depth,z+.716,z+.751,"desk")
    shape.box(u+.07,u+w-.07,v+depth-.086,v+depth-.046,z+.365,z+.700,"secondary")
    if casework:
        shape.box(u+w-.33,u+w-.066,v+.067,v+depth-.046,z+.094,z+.672,"desk")
        for h in (z+.36,z+.555):
            shape.box(u+w-.282,u+w-.123,v+.049,v+.073,h,h+.019,"rail")
    return fit(building,room,key,"书桌与抽屉",shape,state="documented" if sources==DORM else "inferred",sources=sources)

def chair(building,room,key,u,v,z,faces="north",sources=DORM):
    shape=Solid()
    w=.44
    legs(shape,u,v,w,w,z,.43,"rail",.027)
    shape.box(u-.013,u+w+.011,v-.01,v+w+.01,z+.418,z+.475,"seat")
    y=v if faces=="north" else v+w-.028
    shape.box(u,u+w,y-.01,y+.035,z+.48,z+.83,"seat")
    shape.box(u+.025,u+w-.025,y-.02,y+.02,z+.800,z+.85,"desk" if sources==FOOD else "seat")
    return fit(building,room,key,"靠背椅",shape,state="documented" if sources==DORM else "inferred",sources=sources)

def wardrobe(building,room,key,u,v,z,x=.94,depth=.56,sources=DORM):
    shape=Solid()
    shape.box(u,u+x,v,v+depth,z+.07,z+1.93,"desk")
    for i in range(2):
        a=u+i*x/2
        shape.box(a+.013,a+x/2-.013,v-.022,v+.009,z+.14,z+1.858,"soffit")
        sh=a+x/2-.090
        shape.beam((sh,v-.039,z+1.13),(sh,v-.039,z+1.32),.013,"rail")
    return fit(building,room,key,"双门衣柜与拉手",shape,state="documented" if sources==DORM else "inferred",sources=sources)

def ac(building,room,key,u,v,z,faces="south"):
    shape=Solid()
    shape.box(u-.44,u+.44,v-.135,v+.135,z-.129,z+.129,"chalk")
    outside=v-.140 if faces=="south" else v+.132
    for i in range(4):
        rz=z-.075+i*.022
        shape.box(u-.382,u+.382,outside,outside+.009,rz,rz+.007,"rail")
    return fit(building,room,key,"分体空调室内机及出风格",shape,"equipment","documented",walk=None)

def data_socket(building,room,key,u,v,z):
    shape=Solid()
    shape.box(u-.038,u+.039,v-.009,v+.012,z-.038,z+.039,"chalk")
    shape.box(u-.009,u+.010,v-.014,v-.008,z-.009,z+.008,"screen")
    return fit(building,room,key,"墙面网络端口",shape,"equipment","documented",walk=None)

def basin(building,room,key,u,v,z,sources=DORM):
    shape=Solid()
    shape.box(u-.30,u+.30,v-.171,v+.19,z+.075,z+.76,"desk")
    shape.box(u-.331,u+.331,v-.20,v+.21,z+.75,z+.799,"porcelain")
    for a,b,c,d in ((-.309,-.23,-.18,.19),(.23,.309,-.18,.19),(-.23,.23,-.18,-.125),(-.23,.23,.13,.19)):
        shape.box(u+a,u+b,v+c,v+d,z+.792,z+.861,"porcelain")
    shape.box(u-.185,u+.18,v-.123,v+.13,z+.799,z+.816,"soffit")
    shape.beam((u,v+.14,z+.852),(u,v+.14,z+.99),.015,"steel")
    shape.beam((u,v+.14,z+.99),(u,v+.027,z+.99),.014,"steel")
    return fit(building,room,key,"盆柜、深盆与龙头",shape,"equipment","documented" if sources==DORM else "inferred",sources=sources)

def close_ring(shape,u,v,z,bands,color,count=32):
    verts=[]
    for rx,ry,dz in bands:
        verts.extend((u+rx*cos(tau*i/count),v+ry*sin(tau*i/count),z+dz) for i in range(count))
    outer=list(range(len(bands)-1))
    faces=[(a*count+i,a*count+(i+1)%count,(a+1)*count+(i+1)%count,(a+1)*count+i)
           for a in outer for i in range(count)]
    faces.append(tuple(reversed(range(count))))
    faces.append(tuple(range((len(bands)-1)*count,len(bands)*count)))
    shape.polyhedron(verts,faces,color)

def toilet(building,room,key,u,v,z,sources=DORM):
    shape=Solid()
    close_ring(shape,u,v,z,[(.124,.157,.025),(.153,.197,.22),(.184,.237,.37),(.19,.244,.435),
                             (.147,.195,.461),(.105,.155,.431),(.048,.081,.32)],"porcelain")
    shape.box(u-.199,u+.199,v+.206,v+.362,z+.22,z+.765,"porcelain")
    shape.box(u-.188,u+.188,v+.344,v+.373,z+.638,z+.691,"steel")
    return fit(building,room,key,"陶瓷坐便器、座缘及水箱",shape,"equipment","documented" if sources==DORM else "inferred",sources=sources)

def shower(building,room,key,u,v,z):
    shape=Solid()
    shape.box(u-.445,u+.445,v-.435,v+.435,z+.008,z+.054,"soffit")
    shape.box(u-.445,u-.400,v-.435,v+.435,z+.054,z+.105,"porcelain")
    shape.box(u+.402,u+.445,v-.435,v+.435,z+.054,z+.106,"porcelain")
    shape.box(u-.402,u+.402,v+.392,v+.436,z+.054,z+.103,"porcelain")
    shape.box(u+.402,u+.432,v-.36,v+.365,z+.105,z+1.91,"glass")
    shape.beam((u,v+.389,z+.81),(u,v+.389,z+1.99),.013,"steel")
    shape.beam((u,v+.389,z+1.99),(u,v+.222,z+1.99),.014,"steel")
    shape.beam((u,v+.222,z+1.965),(u,v+.222,z+1.989),.064,"steel")
    shape.box(u-.059,u+.059,v-.095,v+.022,z+.056,z+.065,"rail")
    return fit(building,room,key,"独立淋浴盘、屏板与冷热混水器",shape,"equipment","documented")

def large_table(building,room,key,u,v,z,length,depth,sources):
    shape=Solid()
    legs(shape,u,v,length,depth,z,.714,"rail",.051)
    shape.box(u,u+length,v,v+depth,z+.708,z+.754,"desk")
    return fit(building,room,key,"桌板、四足和用餐台面",shape,sources=sources)

def counter(building,room,key,u,v,z,length,depth=.67,kind="cabinet",sources=FOOD):
    shape=Solid()
    shape.box(u+.045,u+length-.033,v+.044,v+depth-.028,z+.061,z+.860,"case")
    shape.box(u,u+length,v,v+depth,z+.842,z+.906,"steel" if kind!="cabinet" else "desk")
    for i in range(max(1,int(length/.67))):
        cx=u+.17+i*.62
        if cx+.20>=u+length:
            continue
        shape.box(cx-.025,cx+.194,v+.026,v+.046,z+.23,z+.74,"secondary")
        shape.box(cx,cx+.156,v+.013,v+.030,z+.66,z+.682,"rail")
    if kind=="sink":
        for i in range(2):
            x=u+.40+i*.68
            shape.box(x-.23,x+.23,v+.12,v+depth-.11,z+.905,z+.94,"porcelain")
            shape.box(x-.147,x+.144,v+.20,v+depth-.19,z+.941,z+.947,"rail")
        shape.beam((u+.71,v+depth-.11,z+.906),(u+.71,v+depth-.11,z+1.109),.016,"steel")
        shape.beam((u+.71,v+depth-.11,z+1.108),(u+.71,v+.32,z+1.108),.014,"steel")
    if kind=="cook":
        for x in (u+.31,u+.83,u+1.35):
            shape.beam((x,v+.32,z+.903),(x,v+.32,z+.931),.171,"screen")
        shape.box(u+.08,u+length-.066,v+.035,v+depth-.022,z+1.71,z+1.984,"steel")
        shape.box(u+length*.43,u+length*.62,v+.20,v+depth-.15,z+1.984,z+2.54,"case")
    if kind=="display":
        shape.box(u+.26,u+length-.16,v+.128,v+depth-.116,z+.912,z+1.23,"glass")
        shape.box(u+.23,u+length-.139,v+.11,v+depth-.095,z+1.229,z+1.263,"frame")
    return fit(building,room,key,"操作台和设备",shape,"equipment" if kind!="cabinet" else "furniture",sources=sources)

def shelves(building,room,key,u,v,z,w=1.28,dep=.39,sources=FOOD):
    shape=Solid()
    for x in (u,u+w-.037):
        shape.box(x,x+.038,v,v+dep,z+.04,z+1.78,"case")
    for i in range(5):
        h=z+.19+i*.367
        shape.box(u+.038,u+w-.037,v+.033,v+dep,h,h+.033,"steel")
        if i%2==0:
            for n in range(3):
                a=u+.115+n*.315
                shape.box(a,a+.24,v+.090,v+dep-.04,h+.034,h+.152,"soffit")
    return fit(building,room,key,"可编辑储物货架和收纳箱",shape,"equipment",sources=sources)

def cleaner(building,room,u,v,z):
    shape=Solid()
    shape.box(u-.35,u+.35,v-.27,v+.27,z+.025,z+.39,"case")
    shape.box(u-.13,u+.26,v-.23,v+.23,z+.39,z+.53,"porcelain")
    shape.beam((u-.33,v-.22,z+.35),(u-.43,v-.22,z+.98),.022,"rail")
    shape.beam((u-.33,v+.22,z+.35),(u-.43,v+.22,z+.98),.022,"rail")
    shape.beam((u-.43,v-.22,z+.98),(u-.43,v+.22,z+.98),.02,"rail")
    for x in (u-.25,u+.25):
        for y in (v-.23,v+.23):
            shape.beam((x,y-.023,z+.077),(x,y+.023,z+.077),.076,"screen")
    return fit(building,room,"clean-cart","保洁推车与收纳桶",shape,"equipment",sources=("F01","F06"))

def monitor(building,room,key,u,v,z,sources=OFFICE):
    shape=Solid()
    shape.box(u-.138,u+.138,v-.088,v+.125,z,z+.035,"rail")
    shape.box(u-.042,u+.042,v-.031,v+.062,z+.025,z+.215,"steel")
    shape.box(u-.26,u+.26,v+.020,v+.069,z+.181,z+.482,"case")
    shape.box(u-.247,u+.247,v+.009,v+.022,z+.195,z+.468,"screen")
    return fit(building,room,key,"台面显示器和底座",shape,"equipment",sources=sources,walk=None)
