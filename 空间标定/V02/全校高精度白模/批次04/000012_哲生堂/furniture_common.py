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
    angle=0. if fac>0 else math.pi
    def place(mat,mesh,smooth=False):
        add(mat,shift(mesh,x,y,z,angle),smooth)
    place("metal",eased(-.17,-.123,.17,.133,0,.024,.017))
    place("metal",rod([(0,.063,.019),(0,.04,.292)],.027,14),True)
    place("joinery",eased(-.269,-.044,.269,.022,.154,.524,.018))
    q=-.048
    place("glass_matte",eased(-.237,q-.006,.237,q+.006,.18,.497,.012))
    for j in range(3):
        place("screen",cube(-.202,q-.008,.154-j*.043,q+.008,.221+j*.06,.232+j*.060))
    place("joinery",eased(-.211,-.31,.211,-.177,.004,.020,.007))
    for i in range(8):
        place("paper",cube(-.187+i*.033,-.292,-.162+i*.033,-.212,.02,.023))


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



