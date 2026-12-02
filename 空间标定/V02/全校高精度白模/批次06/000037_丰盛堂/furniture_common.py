"""Editable benches, chairs, book storage and identifiable teaching instruments."""

import math
from hashlib import sha256

import numpy as np
from kit import cube, eased, rod, shift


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
