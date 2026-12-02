"""Slabs, two real stair cores and continuous routes from the corridor to services."""

import math

import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union

from xian_base import (
    ACADEMIC, AXES, BACK, ENTRY, FLOORS, FORM, FRONT, N, PHOTOS, PLAN, ROOF, S, SW, TURN, W,
    across, prism, rectangle, tube,
)
from xian_rooms import MAIN_Y,WEST_BRANCH


def circulation(h):
    levels=list(FLOORS.items())
    holes=unary_union([box(a,BACK,b,FRONT) for a,b in AXES.values()])
    for i,(name,z) in enumerate(levels):
        up=levels[i+1][1] if i<len(levels)-1 else ROOF
        interior=PLAN.buffer(-.086,join_style=2)
        if i:interior=interior.difference(holes)
        deck=h.group(f"structural.slab.{name}","floor",FORM+ACADEMIC,level=name,walk="support")
        key=deck("floor_tile",prism(interior,z-.187,z))
        if i in (0,2):
            h.anchors(key,(0,len(h.rows[key]["vertices"])//2))
        imax=-3.07 if i==0 else 29.20 if i==1 else 2.63
        xs=[-29.45,-24.72,-20.52,-14.77,-8.24]
        xs.extend(np.linspace(-4.58,imax,max(2,int(abs(imax+4.58)/5.0)+2)))
        h.path(f"common_hall_{name}",name,[(x,MAIN_Y,z) for x in xs],.237)
        h.path(f"western_annex_connection_{name}",name,
               [(WEST_BRANCH,y,z) for y in (MAIN_Y,-1.93,-3.19,-4.58,-5.91,-6.60)],.232)
        group=h.group(f"circulation.{name}.hall","equipment",ACADEMIC,walk="obstacle",level=name,room=f"{name}-CIRC")
        for x in np.arange(-28.7,imax-.38,3.11):
            rectangle(group,"plaster",(x-.69,MAIN_Y-.116,x+.69,MAIN_Y+.12),up-.293,up-.215,.018)
            rectangle(group,"light",(x-.644,MAIN_Y-.093,x+.644,MAIN_Y+.093),up-.304,up-.291,.009)
        for x in (-28.62,-19.33,-13.23,-7.35):
            for y in (.737,-1.57):
                if x<-7.30:
                    rectangle(group,"warm_stone",(x-.317,y-.044,x+.317,y+.044),z+2.151,z+2.309,.004)
        if i==0:
            h.path("lobby_inside_to_hallway",name,[(ENTRY,y,z) for y in (-3.41,-2.67,-1.93,-1.22,MAIN_Y)],.247)
        for leg,(a,b) in AXES.items():
            stairs(h,i,name,z,up,leg,a,b,levels)
        h.room(f"{name}-CIRC",name,"公共走廊与双楼梯","circulation")


def stairs(h,i,level,z,up,leg,a,b,levels):
    median=(a+b)*.5
    west=(a+.068,median-.047)
    east=(median+.047,b-.068)
    x1,x2=np.mean(west),np.mean(east)
    bounds=h.group(f"stairs.{leg}.{level}.walls","wall",ACADEMIC,level=level,walk="obstacle")
    rail=h.group(f"stairs.{leg}.{level}.rails","railing",ACADEMIC,level=level,walk="obstacle")
    for x in (a-.029,b+.031):
        rectangle(bounds,"plaster",(x-.050,BACK-.013,x+.050,FRONT-.019),z,up-.195)
    if i:
        rectangle(bounds,"plaster",(a,BACK-.054,b,BACK+.022),z,up-.195)
    h.path(f"stair_mouth_{leg}_{level}",level,[(x1,MAIN_Y,z),(x1,FRONT+.085,z)],.244)
    if i+1>=len(levels):
        rectangle(bounds,"mullion",(a,FRONT-.053,median,FRONT-.009),z,z+1.01,.006)
        return
    count=math.ceil((up-z)/2/.166)
    step=(FRONT-TURN)/count
    mid=z+(up-z)*.5
    treads=h.group(f"stairs.{leg}.{level}.treads_and_turn","stair",ACADEMIC,level=level,walk="support")
    points=[(x1,MAIN_Y,z),(x1,FRONT+.088,z)]
    tracks=[[],[]]
    for k in range(count):
        y=FRONT-k*step
        top=z+(mid-z)*(k+1)/count
        rectangle(treads,"stone",(west[0],y-step,west[1],y),top-.224,top)
        tracks[0].append((y-step*.50,top))
        points.append((x1,y-step*.50,top))
    rectangle(treads,"stone",(a+.068,BACK+.012,b-.062,TURN),mid-.23,mid)
    points.extend(((x1,TURN-.31,mid),(x1,BACK+.394,mid),(x2,BACK+.394,mid),(x2,TURN-.31,mid)))
    for k in range(count):
        y=TURN+k*step
        top=mid+(up-mid)*(k+1)/count
        rectangle(treads,"stone",(east[0],y,east[1],y+step),top-.221,top)
        tracks[1].append((y+step*.5,top))
        points.append((x2,y+step*.5,top))
    points.extend(((x2,FRONT+.089,up),(x2,MAIN_Y,up)))
    h.path(f"physical_stairs_{leg}_{level}",level,points,.243)
    for n,x in enumerate((a+.138,median+.121,b-.138,median-.112)):
        track=tracks[0 if n%3==0 else 1]
        rail("metal",tube([(x,y,t+.941) for y,t in track],.027,13),True)
        for y,t in track[::3]:
            across(rail,"metal",(x,y,t),(x,y,t+.945),.018,11)
