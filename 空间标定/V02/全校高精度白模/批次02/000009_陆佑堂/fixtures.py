"""Editable benches, chairs, book storage and identifiable teaching instruments."""

import math
from hashlib import sha256

import numpy as np
from shapely.geometry import Point, Polygon, box

from kit import Plane, cube, eased, ellipse, loft, oval, prism, revolve, rod, shift


def table(add,x,y,z,l,w,h=.78,trim="wood_light",lab=False):
    inset=.10 if lab else .072
    add(trim,eased(x-l*.5,y-w*.5,x+l*.5,y+w*.5,z+h-.055,z+h,.025))
    for a in (-1,1):
        for b in (-1,1):
            e=x+a*(l*.5-inset)
            f=y+b*(w*.5-inset)
            add("metal",eased(e-.027,f-.027,e+.027,f+.027,z+.013,z+h-.05,.006))
            add("joinery",eased(e-.041,f-.041,e+.041,f+.041,z,z+.024,.004))
    for b in (-1,1):
        f=y+b*(w*.5-inset)
        add("metal",cube(x-l*.5+inset,f-.018,x+l*.5-inset,f+.018,z+.24,z+.281))
    if lab:
        cabinet(add,x-l*.5+.38,y,z,.48,w*.68,h-.065,scope="drawers")
        add("metal",eased(x-l*.29,y-.063,x+l*.29,y+.063,z+h,z+h+.047,.008))
        for u in np.linspace(x-l*.24,x+l*.24,3):
            add("joinery",cube(u-.052,y-.029,u+.052,y+.027,z+h+.046,z+h+.054))


def chair(add,x,y,z,angle=0,stool=False):
    if stool:
        add("wood_light",revolve(x,y,[(z+.525,.169),(z+.541,.18),(z+.575,.188),(z+.597,.17)],24),True)
        for th in np.arange(4)*math.pi/2+.785:
            add("metal",rod([(x+.19*math.cos(th),y+.19*math.sin(th),z+.015),
                             (x+.125*math.cos(th),y+.125*math.sin(th),z+.545)],.017,12),True)
        rim=ellipse(x,y,z+.255,.156,.156,24)
        add("metal",rod(rim+[rim[0]],.009,8),True)
        return
    meshes=[
        ("wood_light",eased(-.235,-.243,.235,.214,.432,.489,.025)),
        ("wood_light",eased(-.226,.184,.225,.256,.615,.886,.022)),
    ]
    for a in (-1,1):
        meshes.append(("metal",rod([(a*.171,.249,.019),(a*.173,.178,.461),(a*.176,.219,.858)],.018,12)))
        meshes.append(("metal",rod([(a*.191,-.222,.014),(a*.167,-.163,.442)],.018,12)))
        meshes.append(("metal",rod([(a*.173,-.176,.345),(a*.183,.183,.345)],.0135,12)))
        for q in (-.222,.244):
            meshes.append(("joinery",revolve(a*.184,q,[(.007,.024),(.023,.024)],12)))
    for mat,shape in meshes:
        add(mat,shift(shape,x,y,z,angle),mat=="metal")


def cabinet(add,x,y,z,l,w,h,scope="doors"):
    add("wall",eased(x-l*.5,y-w*.5,x+l*.5,y+w*.5,z+.032,z+h-.032,.012))
    add("metal",cube(x-l*.46,y-w*.42,x+l*.46,y+w*.42,z,z+.047))
    add("stone_light",eased(x-l*.51,y-w*.52,x+l*.51,y+w*.52,z+h-.029,z+h,.012))
    if scope=="drawers":
        for j in range(3):
            z0=z+.063+j*(h-.12)/3
            z1=z0+(h-.12)/3-.011
            add("wood_light",eased(x-l*.47,y-w*.5-.021,x+l*.47,y-w*.5+.008,z0,z1,.011))
            zbar=z0+.61*(z1-z0)
            add("metal",rod([(x-.075,y-w*.5-.054,zbar),(x+.079,y-w*.5-.054,zbar)],.012,10),True)
    else:
        for s in (-1,1):
            a,b=sorted((x+s*.011,x+s*l*.467))
            add("wood_light",eased(a,y-w*.50-.018,b,y-w*.50+.014,z+.073,z+h-.065,.011))
            q=x+s*.073
            add("metal",rod([(q,y-w*.5-.042,z+h*.53),(q,y-w*.5-.042,z+h*.74)],.012,12))


def bookcase(add,x,y,z,l,w=.39,h=2.,face=1,seed="books"):
    rng=np.random.default_rng(int.from_bytes(sha256(seed.encode()).digest()[:4],"big"))
    cap=.039
    add("wood",cube(x-l*.5,y-face*.5*w-.019,x+l*.5,y-face*.5*w+.019,z+.058,z+h))
    for s in (-1,1):
        t=x+s*(l*.5-cap*.46)
        add("wood_light",eased(t-cap*.55,y-w*.5,t+cap*.55,y+w*.5,z,z+h,.008))
    for j,k in enumerate(np.linspace(.084,h,6)):
        add("wood_light",cube(x-l*.5,y-w*.5,x+l*.5,y+w*.5,z+k-.025,z+k))
        if j==5:
            continue
        here=x-l*.5+.064
        while here<x+l*.5-.11:
            if rng.random()<.11:
                here+=.111
                continue
            bw=min(rng.uniform(.031,.083),x+l*.5-.054-here)
            bh=rng.uniform(.167,.307)
            depth=rng.uniform(.19,.306)
            y0,y1=sorted((y+face*(w*.5-.049),y+face*(w*.5-.049-depth)))
            material=("book_1","book_2","paper","wood_light")[rng.integers(0,4)]
            add(material,eased(here,y0,here+bw,y1,z+k,z+k+bh,.004))
            spine=y+face*(w*.5-.047)
            for b in (.062,.091):
                add("paper",cube(here+.003,spine-.002,here+bw-.003,spine+.002,z+k+b,z+k+b+.007))
            here+=bw+rng.uniform(.005,.021)


def shelf_wall(add,xmin,xmax,y,z,face,seed):
    stations=np.linspace(xmin,xmax,max(2,round((xmax-xmin)/1.23)+1))
    for j,(a,b) in enumerate(zip(stations[:-1],stations[1:])):
        bookcase(add,(a+b)*.5,y,z,b-a-.013,face=face,seed=seed+str(j))


def monitor(add,x,y,z,fac=1):
    add("metal",eased(x-.17,y-.123,x+.17,y+.133,z,z+.024,.017))
    add("metal",rod([(x,y+.063,z+.019),(x,y+.04,z+.292)],.027,14),True)
    add("joinery",eased(x-.269,y-.044,x+.269,y+.022,z+.154,z+.524,.018))
    q=y-fac*.048
    add("glass_matte",eased(x-.237,q-.006,x+.237,q+.006,z+.18,z+.497,.012))
    for j in range(3):
        add("screen",cube(x-.202,q-.008,x+.154-j*.043,q+.008,z+.221+j*.06,z+.232+j*.060))
    add("joinery",eased(x-.211,y-.31,x+.211,y-.177,z+.004,z+.020,.007))
    for i in range(8):
        add("paper",cube(x-.187+i*.033,y-.292,x-.162+i*.033,y-.212,z+.02,z+.023))


def scope(add,x,y,z,scale=1.):
    R=lambda d:d*scale
    bottom,top=z+R(.016),z+R(.232)
    add("equipment",eased(x-R(.237),y-R(.177),x+R(.237),y+R(.183),bottom,top,R(.024)))
    add("metal",eased(x-R(.224),y-R(.201),x+R(.224),y-R(.161),bottom+R(.012),top-R(.016),R(.008)))
    add("glass_matte",eased(x-R(.198),y-R(.210),x+R(.039),y-R(.197),bottom+R(.040),top-R(.048),R(.011)))
    wave=[(x+R(-.174+i*.009),y-R(.213),bottom+R(.110+.026*math.sin(i/22*math.tau*2.2)))
          for i in range(23)]
    add("screen",rod(wave,R(.003),8),True)
    for h in (.066,.139):
        for dx in (.1,.177):
            a=(x+R(dx),y-R(.217),bottom+R(h))
            b=(a[0],y-R(.195),a[2])
            add("equipment",rod([a,b],R(.019),16),True)
    for i in range(8):
        add("painted",cube(x-R(.21),y-R(.12)+i*R(.032),x-R(.18),y-R(.110)+i*R(.032),top,top+R(.002)))


def along_x_ring(x0,x1,y,z,ro,ri,sides=40):
    V=[]
    for x,r in ((x0,ro),(x1,ro),(x0,ri),(x1,ri)):
        V.extend((x,y+r*math.cos(t),z+r*math.sin(t)) for t in np.linspace(0,math.tau,sides,endpoint=False))
    n=sides
    F=[]
    for i in range(n):
        j=(i+1)%n
        F.extend(((i,j,n+j,n+i),(n+i,n+j,3*n+j,3*n+i),(3*n+i,3*n+j,2*n+j,2*n+i),
                  (2*n+i,2*n+j,j,i)))
    return V,F


def lens_bench(add,x,y,z,length=1.7):
    l=length*.5
    add("equipment",eased(x-l,y-.196,x+l,y+.196,z,z+.061,.012))
    for offset in (-.08,.08):
        add("metal",rod([(x-l+.045,y+offset,z+.085),(x+l-.046,y+offset,z+.085)],.018,14),True)
    for k,d in enumerate(np.linspace(-l+.14,l-.14,4)):
        p=x+d
        add("metal",eased(p-.079,y-.132,p+.079,y+.132,z+.06,z+.135,.012))
        add("metal",rod([(p,y,z+.081),(p,y,z+.32)],.024,16),True)
        add("equipment",along_x_ring(p-.038,p+.036,y,z+.342,.132,.101,38),True)
        if k in (1,2):
            add("glazing",along_x_ring(p-.006,p+.011,y,z+.342,.105,.001,36),True)
        else:
            add("paper",along_x_ring(p-.01,p+.013,y,z+.342,.102,.002,28),True)


def cradle(add,x,y,z,span=.67):
    q=span*.5
    add("wood",eased(x-q-.10,y-.241,x+q+.10,y+.241,z,z+.074,.022))
    for v in (-.169,.169):
        add("metal",rod([(x-q,y+v,z+.066),(x-q,y+v,z+.54),(x+q,y+v,z+.54),(x+q,y+v,z+.066)],.017,14),True)
    for k in range(5):
        xg=x+(k-2)*.127
        ball_z=z+.208
        add("metal",oval(xg,y,ball_z,.062,.062,.062,25,15),True)
        for v in (-.167,.167):
            add("metal",rod([(xg,y+v,z+.528),(xg,y,ball_z+.058)],.0045,8),True)


def tube(add,x,y,z,span=1.20):
    add("wood_light",eased(x-span*.57,y-.135,x+span*.57,y+.135,z,z+.048,.011))
    for d in (-.38,.38):
        a=x+d
        add("equipment",eased(a-.084,y-.11,a+.084,y+.11,z+.04,z+.197,.014))
        add("metal",along_x_ring(a-.036,a+.036,y,z+.231,.086,.069,34),True)
    add("glazing",along_x_ring(x-span*.5,x+span*.5,y,z+.231,.066,.061,42),True)
    add("metal",rod([(x-span*.61,y,z+.231),(x-span*.35,y,z+.231)],.018,12),True)
    for i in range(12):
        a=x-span*.42+.072*i
        add("stone",oval(a,y,z+.186,.021,.016,.012,13,7),True)


def coils(add,x,y,z):
    add("wood_light",eased(x-.354,y-.22,x+.355,y+.22,z,z+.054,.021))
    for p in (x-.166,x+.163):
        add("equipment",eased(p-.086,y-.155,p+.088,y+.155,z+.051,z+.223,.012))
        add("metal",along_x_ring(p-.041,p+.041,y,z+.26,.122,.084,38),True)
        for j in range(5):
            a=p-.04+.02*j
            add("bronze",along_x_ring(a,a+.009,y,z+.26,.130,.116,34),True)
    for s in (-1,1):
        add("metal",rod([(x+s*.17,y+.1,z+.08),(x+s*.258,y+.20,z+.122),(x+s*.34,y+.202,z+.058)],.012,10),True)


def teaching_set(add,x,y,z,kind):
    if kind=="optics":
        lens_bench(add,x,y,z,1.08)
    elif kind=="acoustics":
        tube(add,x,y,z,.93)
    elif kind=="electrical":
        scope(add,x-.33,y,z,.87)
        coils(add,x+.37,y,z)
    elif kind=="mechanics":
        cradle(add,x,y,z,.54)
    elif kind=="open":
        scope(add,x-.31,y,z,.86)
        lens_bench(add,x+.37,y,z,.66)
    else:
        scope(add,x,y,z,.87)


def room_furniture(add,room,z):
    kind=room["kind"]
    x0,v0,x1,v1=room["bounds"]
    x=(x0+x1)/2
    sign=1 if v1>0 else -1
    rear=v1 if sign>0 else v0
    width=x1-x0
    # All desks begin beyond the entry half-depth to leave an uncluttered threshold.
    if kind in {"mechanics","electrical","optics","acoustics","open","thermal"}:
        count=max(1,min(3,int(width//2.2)))
        for j,p in enumerate(np.linspace(x0+width/(2*count),x1-width/(2*count),count)):
            a=sign*3.43
            l=min(1.54,width/count-.29)
            table(add,p,a,z,l,.74,.863,trim="stone_light",lab=True)
            teaching_set(add,p,a,z+.864,kind if l>1.26 else "scope")
            chair(add,p,a-sign*.77,z,stool=True)
        cabinet(add,x,rear-sign*.33,z,min(max(width-.56,.72),3.41),.40,.98,"drawers")
        if width>4.9:
            table(add,x,sign*4.99,z,min(width-.89,3.34),.68,.855,trim="stone_light",lab=True)
            scope(add,x-.43,sign*4.99,z+.856,.84)
            cradle(add,x+.59,sign*4.99,z+.856)
    elif kind in {"storage","service","prep"}:
        cabinet(add,x,rear-sign*.32,z,min(width-.34,2.6),.43,1.83)
        if width>2.45:
            table(add,x,rear-sign*1.27,z,min(width-.49,1.48),.58)
            scope(add,x,rear-sign*1.27,z+.78,.8)
    elif kind=="office":
        table(add,x,sign*3.60,z,min(width-.48,1.90),.73)
        monitor(add,x,sign*3.59,z+.78)
        chair(add,x,sign*4.37,z,math.pi)
        bookcase(add,x,rear-sign*.27,z,min(width-.40,2.45),.36,1.90,face=-sign,seed=room["id"])
    elif kind=="wash":
        add("stone_light",eased(x-.35,sign*3.77-.28,x+.35,sign*3.77+.28,z+.53,z+.849,.028))
        plane=Plane((0,sign*4.11),(1,0),(0,-sign))
        sink=Point(x,z+.835).buffer(.19,quad_segs=22)
        add("stone",plane.extrude(sink.difference(sink.buffer(-.04)),-.10,.217),True)
        add("metal",rod([(x+.16,sign*3.87,z+.847),(x+.16,sign*3.87,z+1.04),(x+.16,sign*3.72,z+1.04)],.014,12),True)
        add("glass_matte",plane.block(x-.31,z+.97,x+.31,z+1.71,.001,.028))
        add("stone_light",revolve(x,rear-sign*1.25,[(z,.149),(z+.254,.171),(z+.374,.227),(z+.461,.262)],32),True)
        add("stone",eased(x-.184,rear-sign*.72-.149,x+.185,rear-sign*.72+.150,z+.35,z+.653,.028))
    else:
        l=min(width-.58,3.91)
        table(add,x,rear-sign*1.76,z,l,1.16)
        for a in np.linspace(x-l*.37,x+l*.37,max(2,int(l/.78))):
            for s in (-1,1):
                chair(add,a,rear-sign*1.76+s*.90,z,0 if s>0 else math.pi)
        b=Plane((0,rear-sign*.13),(1,0),(0,-sign))
        t=min(width*.39,1.40)
        add("metal",b.block(x-t,z+1.27,x+t,z+2.06,.002,.069))
        add("paper",b.block(x-t+.054,z+1.31,x+t-.054,z+2.012,.071,.084))
