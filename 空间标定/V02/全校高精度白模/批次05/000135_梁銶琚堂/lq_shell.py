"""Evidenced cardinal facades, glazed east portico, independent roof volumes."""

from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Point, Polygon, box, shape

from lq_common import (ENTRY_SOURCES, EXTERIOR_SOURCES, L1, Z, add_box, axis_rect, face_strip, pieces, read, slope_slab, tube)
from lq_site import GALLERY_Z, NORTH_STAIRS, SERVICE_POS, SERVICE_Z, SIDE_SZ


WALL = .37
EAST = 29.72
EAST_PORCH_END = 32.40
WEST_DIVIDE, EAST_DIVIDE = -14.50, 17.75
WING_EDGE = 15.55
WEST_HIGH = Z["west_high_roof"]
MAIN_ROOF = Z["auditorium_roof"]
LOW_ROOF = Z["west_side_low_roof"]
EAST_ROOF = Z["east_roof"]


def roof_surface(zone,u,v):
    if zone=="west":
        return WEST_HIGH-.163*abs(u+21.18)
    if zone=="main":
        return MAIN_ROOF-.061*abs(v)
    if zone=="low":
        return LOW_ROOF-.075*max(0.,abs(v)-WING_EDGE)
    return EAST_ROOF-.028*(EAST-u)


def roof_zone(u,v):
    if u> EAST_DIVIDE:
        return "east"
    if u>= WEST_DIVIDE:
        return "main"
    if abs(v)> WING_EDGE:
        return "low"
    return "west"


def window(put,axis,pos,start,end,lo,hi,kind,*,out):
    if kind=="vent":
        put("reveal",axis_rect(axis,pos-out*.19,start,end,lo,hi,.10))
        for s in np.linspace(start+.14,end-.14,7):
            put("trim",axis_rect(axis,pos+out*.13,s-.046,s+.046,lo-.154,hi+.035,.39))
        put("trim",axis_rect(axis,pos+out*.09,start-.07,end+.07,hi-.037,hi+.088,.51))
        return
    rail=.071 if kind=="tall" else .080
    for x in (start,end-.082):
        put("reveal",axis_rect(axis,pos+out*.087,x-.055,x+.121,lo-.07,hi+.07,.325))
    for z0 in (lo,hi-.082):
        put("stone",axis_rect(axis,pos+out*.102,start-.105,end+.102,z0-.055,z0+.108,.56 if z0==lo else .275))
    seams=np.linspace(start+.09,end-.09,6 if kind=="ribbon" else 3)
    for count,(a,b) in enumerate(zip(seams,seams[1:])):
        if count:
            put("metal",axis_rect(axis,pos+out*.017,a-rail*.5,a+rail*.5,lo+.02,hi-.018,.177))
        put("glass",axis_rect(axis,pos-out*.036,a+.027,b-.027,lo+.071,hi-.071,.021))
    if kind!="ribbon":
        z=lo+(hi-lo)*.54
        put("metal",axis_rect(axis,pos+out*.029,start+.05,end-.05,z-.041,z+.041,.134))
    else:
        put("metal",axis_rect(axis,pos+out*.042,start+.04,end-.04,lo+.36,lo+.411,.134))


def opening(s,width,lo,hi,kind):
    return (s-width*.5,s+width*.5,lo,hi,kind)


def facade_openings(axis,pos,out):
    if axis=="x" and abs(pos-EAST)<.02:
        result=[(-12.62,12.68,L1-.04,L1+3.25,"foyer")]
        for lo,hi in ((22.66,24.77),(26.49,28.60)):
            result.extend(opening(s,4.07,lo,hi,"ribbon") for s in (-8.57,-4.28,0.,4.28,8.57))
        return result
    if axis=="x" and abs(pos+27.91)<.02:
        return [opening(SERVICE_POS[1],1.84,SERVICE_Z-.05,SERVICE_Z+2.48,"service"),
                opening(-7.7,1.46,16.18,18.67,"utility"),opening(12.6,1.42,17.03,19.34,"utility"),
                *[opening(u,1.06,20.25,21.08,"vent") for u in (-15.9,-12.2,-3.2,1.9,7.85,16.6)],
                *[opening(u,1.17,24.0,26.14,"tall") for u in (-11.4,-7.1,10.2)]]
    if axis=="y" and abs(pos-15.6)<.08:
        return [opening(-4.05,1.50,GALLERY_Z-.04,GALLERY_Z+2.44,"gallery"),
                *[opening(s,1.40,21.12,27.36,"tall") for s in (-13.0,-9.68,-6.26,-2.84,.54,3.95,7.33,10.06)],
                *[opening(s,1.16,29.09,29.84,"vent") for s in (-11.3,-4.61,2.18,8.90)]]
    if axis=="y" and abs(pos+15.4)<.10:
        return [opening(4.58,1.55,SIDE_SZ-.05,SIDE_SZ+2.39,"gallery"),
                *[opening(s,1.56,20.22 if s<4 else 20.86,26.40,"tall") for s in (-12.0,-8.64,-5.30,-1.98,1.34,4.7,8.01,10.4)],
                *[opening(s,1.31,29.06,29.87,"vent") for s in (-11.1,-4.37,2.29,8.9)]]
    if axis=="y" and abs(pos)>18.2:
        if pos>0.:
            return [opening(s,1.34,17.74,20.99,"tall") for s in (-24.2,-20.1,-16.2,23.1,26.3)]
        return [opening(s,1.40,17.59,20.66,"tall") for s in (-24.3,-20.4,23.05,26.70)]
    if axis=="x":
        return [opening(s,1.21,19.2,22.07,"tall") for s in (-16.1,16.1)]
    return []


def split_segment(a,b):
    is_x=abs(a[0]-b[0])<.02
    along=1 if is_x else 0
    cuts=(-WING_EDGE,0.,WING_EDGE) if is_x else (-21.18,WEST_DIVIDE,EAST_DIVIDE)
    s0,s1=sorted((a[along],b[along]))
    markers=[s0,*[v for v in cuts if s0+1e-6<v<s1-1e-6],s1]
    return ("x" if is_x else "y"),a[1-along],list(zip(markers,markers[1:]))


def solid_frame(hall,key,axis,pos,s0,s1,lo,hi,refs,*,service=False):
    p=hall.component(key,"door",refs,state="photo_estimated",walk="obstacle",group="exterior_metalwork")
    for a in (s0,s1):
        p("stone",axis_rect(axis,pos,a-.07,a+.07,lo,hi,.53))
    p("stone",axis_rect(axis,pos,s0-.075,s1+.075,hi-.068,hi+.077,.49))
    if axis=="x":
        direction=1 if pos<0. else -1.
        add_box(p,"metal",min(pos,pos+direction*.867),s0+.054,max(pos,pos+direction*.867),s0+.106,lo+.03,hi-.078,.009)
        p("metal",tube([(pos+direction*.56,s0+.112,lo+1.065),(pos+direction*.72,s0+.112,lo+1.065)],.018,11))
    else:
        direction=-1 if pos>0. else 1.
        add_box(p,"metal",s0+.051,min(pos,pos+direction*.86),s0+.105,max(pos,pos+direction*.86),lo+.03,hi-.078,.009)
    if service:
        hall.doors.append(dict(component_id=key,local_axis=axis,wall=pos,center=(s0+s1)*.5,width=s1-s0,height=hi-lo,z=lo+.05))


def build_wall_sides(hall):
    verts=list(hall.footprint.exterior.coords)
    for j,(a,b) in enumerate(zip(verts,verts[1:]),1):
        axis,pos,segments=split_segment(a,b)
        center_s=sum(segments[0])*.5
        q=(pos+.13,center_s) if axis=="x" else (center_s,pos+.13)
        out=-1 if hall.footprint.contains(Point(q)) else 1
        label=("east" if out==1 else "west") if axis=="x" else ("north" if out==1 else "south")
        key=f"facade.{label}.{j:02}"
        facade=hall.component(key,"wall",EXTERIOR_SOURCES,state="photo_estimated",walk="obstacle",group=f"facade_{label}")
        dims=facade_openings(axis,pos,out)
        base=14.92
        lo0,hi0=segments[0][0],segments[-1][-1]
        found=set()
        for s0,s1 in segments:
            u,v=(pos,(s0+s1)*.5) if axis=="x" else ((s0+s1)*.5,pos)
            group=roof_zone(u,v)
            hr=[roof_surface(group,pos,t)-.11 if axis=="x" else roof_surface(group,t,pos)-.11 for t in (s0,s1)]
            face=Polygon([(s0,base),(s1,base),(s1,hr[1]),(s0,hr[0])])
            for k,(left,right,lo,hi,kind) in enumerate(dims):
                if left < lo0+.10 or right>hi0-.10 or min(hr)<hi+.07:
                    continue
                face=face.difference(box(left,lo,right,hi))
                if kind=="foyer" or k in found:
                    continue
                found.add(k)
                if kind in {"gallery","service","utility"}:
                    solid_frame(hall,f"{key}.opening.{k:02}",axis,pos,left,right,lo+.045,hi,EXTERIOR_SOURCES,service=(kind=="service"))
                else:
                    p=hall.component(f"{key}.opening.{k:02}","ventilation" if kind=="vent" else "window",
                                     EXTERIOR_SOURCES,state="photo_estimated",group=f"facade_{label}")
                    window(p,axis,pos,left,right,lo,hi,kind,out=out)
            face_strip(facade,"wall",axis,pos,face,WALL)
        if label in ("north","south") and (abs(pos-15.6)<.1 or abs(pos+15.4)<.1):
            art=hall.component(key+".articulation","pilaster",EXTERIOR_SOURCES,state="photo_estimated",group=f"facade_{label}")
            for s in np.arange(lo0+1.3,hi0-1.0,3.30):
                if any(a0-.12<s<b0+.12 and kind in {"gallery","service"} for a0,b0,z0,z1,kind in dims):
                    continue
                end=roof_surface(roof_zone(s,pos),s,pos)-.12
                art("trim",axis_rect(axis,pos+out*.20,s-.125,s+.125,17.98,end,.38))
                art("wall",axis_rect(axis,pos+out*.191,s-.162,s+.162,17.22,18.12,.42))
        plinth=hall.component(key+".plinth","wall_trim",EXTERIOR_SOURCES,state="photo_estimated",group=f"facade_{label}")
        for s0,s1 in zip(np.linspace(lo0,hi0,max(2,1+math.ceil((hi0-lo0)/1.41))),
                         np.linspace(lo0,hi0,max(2,1+math.ceil((hi0-lo0)/1.41)))[1:]):
            mid=(s0+s1)*.5
            if any(max(s0,left)<min(s1,right) and kind in {"foyer","service","gallery"} for left,right,*_,kind in dims):
                continue
            x,y=(pos,mid) if axis=="x" else (mid,pos)
            zz=hall.z_at(x,y)
            plinth("stone",axis_rect(axis,pos+out*.188,s0+.003,s1-.003,zz-.24,zz+.57,.125))
    for key in ("facade.west.22","facade.east.10"):
        if key in hall.meshes:
            hall.anchor(key)


def entry_glazing(hall):
    refs=ENTRY_SOURCES+("LQ-CONF1-21",)
    roof=hall.component("east.portico.soffit_canopy","canopy",refs,state="photo_estimated",walk="obstacle",group="facade_east")
    add_box(roof,"fine",28.83,-14.92,EAST_PORCH_END,14.95,21.855,22.124,.045)
    add_box(roof,"canopy",28.97,-15.02,EAST_PORCH_END+.12,15.05,22.12,22.385,.038)
    for n in range(51):
        y=-14.90+n*.5832
        add_box(roof,"trim",EAST_PORCH_END+.116,y,EAST_PORCH_END+.141,y+.011,22.134,22.367,.002)
    posts=(-12.57,-7.52,-2.53,2.55,7.56,12.61)
    support=hall.component("east.portico.square_columns","column",refs,state="photo_estimated",walk="obstacle",group="facade_east")
    for y in posts:
        add_box(support,"stone",30.00,y-.314,30.64,y+.314,L1-.015,L1+.084,.014)
        add_box(support,"reveal",30.056,y-.264,30.592,y+.264,L1+.084,21.86,.023)
        add_box(support,"stone",30.031,y-.29,30.62,y+.29,21.821,21.875,.010)
        for h in np.arange(L1+.55,21.80,.57):
            add_box(support,"trim",30.589,y-.263,30.596,y+.263,h,h+.009,.0)
    lamps=hall.component("east.portico.soffit_lamps","light",refs,state="photo_estimated",group="facade_east")
    glazing=hall.component("east.portico.transom_and_glass","glazing",refs,state="photo_estimated",walk="obstacle",group="glass")
    x=EAST+.014
    for a,b in ((-12.62,-12.416),(12.462,12.68)):
        glazing("metal",axis_rect("x",x,a,b,L1+.004,L1+3.248,.161))
    for bay,(a,b) in enumerate(zip(posts,posts[1:]),1):
        mid=(a+b)*.5
        left,right=a+.153,b-.148
        add_box(lamps,"metal",30.76,mid-.206,31.17,mid+.206,21.751,21.86,.016)
        add_box(lamps,"lamp",30.827,mid-.149,31.106,mid+.149,21.732,21.781,.012)
        glazing("metal",axis_rect("x",x,left,right,L1+2.216,L1+2.267,.113))
        glazing("metal",axis_rect("x",x,left,right,L1+2.973,L1+3.125,.139))
        glazing("glass",axis_rect("x",x-.042,left+.050,right-.050,L1+2.28,L1+2.966,.019))
        for y in (left,right):
            glazing("metal",axis_rect("x",x,y-.046,y+.046,L1+.013,L1+3.25,.14))
        if bay % 2==1 or bay==3:
            gap_l,gap_r=mid-1.10,mid+1.10
            for p,q in ((left+.039,gap_l),(gap_r,right-.037)):
                glazing("glass",axis_rect("x",x-.027,p,q,L1+.059,L1+2.198,.018))
                glazing("metal",axis_rect("x",x,q-.039,q+.039,L1+.016,L1+2.25,.102))
            for t,y in ((-1,gap_l+.06),(1,gap_r-.06)):
                p=hall.component(f"east.portico.door_leaf.{bay}.{t}","door",refs,state="photo_estimated",walk="obstacle",group="glass_door")
                add_box(p,"glass",x-.941,y-.024,x-.065,y+.024,L1+.048,L1+2.181,.003)
                for dd in (.95,.07):
                    add_box(p,"metal",x-dd-.034,y-.045,x-dd+.034,y+.045,L1+.019,L1+2.213,.006)
                for zz in (L1+.029,L1+2.185):
                    add_box(p,"metal",x-.958,y-.044,x-.036,y+.044,zz,zz+.035,.005)
                p("metal",tube([(x-.78,y+t*.068,L1+.73),(x-.78,y+t*.068,L1+1.56)],.019,12))
            hall.doors.append(dict(component_id=f"east.portico.door_leaf.{bay}.-1",local_axis="x",wall=x,center=mid,width=2.2,height=2.21,z=L1))
        else:
            for aa,bb in zip(np.linspace(left,right,5),np.linspace(left,right,5)[1:]):
                glazing("glass",axis_rect("x",x-.022,aa+.039,bb-.035,L1+.037,L1+2.195,.019))
                glazing("metal",axis_rect("x",x,bb-.037,bb+.040,L1+.0,L1+2.235,.11))
    name=hall.component("east.plaque.stone","fixture_architectural",("LQ-NEWS24","LQ-CONF1-21","LQ-PLAQUE14"),state="photo_estimated",group="facade_east")
    add_box(name,"stone",EAST+.18,-3.12,EAST+.276,3.12,25.01,26.18,.024)
    add_box(name,"trim",EAST+.267,-3.04,EAST+.292,3.04,25.077,26.119,.014)
    glyphs=hall.component("east.plaque.calligraphy","sign",("LQ-CONF1-21","LQ-PLAQUE14"),state="photo_estimated",
                          group="facade_east",extra={"text_visual_left_to_right":"堂琚銶梁","photo_tracing":True})
    for char in read("牌匾描边.json")["glyphs"]:
        face_strip(glyphs,"fine","x",EAST+.30,shape(char["shape_local_vz"]),.0182)
    blue=hall.component("east.487.enamel_board","fixture_architectural",("LQ-CONF1-21","LQ-LOC"),state="documented",group="facade_east")
    add_box(blue,"metal",30.594,-2.72,30.639,-2.342,20.42,20.66,.008)
    hall.sign("east.487.small_relief","487",(30.643,-2.53,20.528),math.pi*.5,.124,("LQ-CONF1-21","LQ-LOC"))
    hall.anchor("east.portico.square_columns",8)


def north_colonnade(hall):
    refs=("LQ-HZ69","LQ-DETAIL26")
    soffit=hall.component("north.gallery.continuous_canopy","canopy",refs,state="photo_estimated",group="facade_north",walk="obstacle")
    add_box(soffit,"fine",-11.28,15.46,10.61,18.04,20.07,20.305,.035)
    add_box(soffit,"stone",-11.37,17.91,10.70,18.13,20.13,20.628,.021)
    add_box(soffit,"trim",-11.41,18.061,10.73,18.177,20.560,20.639,.012)
    for i,x in enumerate(np.linspace(-11.2,10.52,44)):
        if i%4:
            add_box(soffit,"lining_cut",float(x)-.011,18.121,float(x)+.011,18.132,20.272,20.526,.002)
    support=hall.component("north.gallery.square_piers","column",refs,state="photo_estimated",group="facade_north",walk="obstacle")
    low=hall.site["north_gallery_toe_z_m"]
    a,b,_,_=NORTH_STAIRS
    for x in (-10.52,-7.12,-3.51,.06,3.57,7.07,10.16):
        h=low+math.floor(max(0.,min(.9999,(x-a)/(b-a)))*6)*(GALLERY_Z-low)/6 if x<b else GALLERY_Z
        add_box(support,"stone",x-.251,17.206,x+.251,17.711,h-.019,h+.105,.019)
        add_box(support,"wall",x-.202,17.257,x+.202,17.661,h+.105,20.094,.017)
        add_box(support,"trim",x-.238,17.225,x+.237,17.682,20.022,20.092,.012)
    lights=hall.component("north.gallery.soffit_light_fixtures","light",refs,state="photo_estimated",group="facade_north")
    for x in (-8.51,-5.13,-1.69,1.99,5.26,8.9):
        add_box(lights,"metal",x-.151,16.101,x+.154,16.449,19.994,20.08,.012)
        add_box(lights,"lamp",x-.118,16.139,x+.122,16.406,19.976,20.008,.008)
    hall.anchor("north.gallery.square_piers",9)


def roof_piece(hall,key,geometry,zone,low,hi):
    cap=hall.component(key,"roof",EXTERIOR_SOURCES,state="photo_estimated",group="roof")
    eaves=geometry.buffer(.345,join_style=2)
    for m in pieces(eaves.intersection(box(*low))):
        cap("roof",slope_slab(m,lambda u,v:roof_surface(zone,u,v),.282))
    for m in pieces(eaves.intersection(box(*hi))):
        cap("roof",slope_slab(m,lambda u,v:roof_surface(zone,u,v),.282))
    edge=hall.component(key+".fascia_and_drain", "roof_edge",EXTERIOR_SOURCES,state="photo_estimated",group="roof")
    trim=geometry.buffer(.408,join_style=2).difference(geometry.buffer(.325,join_style=2))
    for bounds in (low,hi):
        for m in pieces(trim.intersection(box(*bounds))):
            edge("trim",slope_slab(m,lambda u,v:roof_surface(zone,u,v)+.028,.189))
    for item in pieces(eaves):
        nodes=list(item.exterior.coords)
        for a,b in zip(nodes,nodes[1:]):
            if math.dist(a,b)<.35:
                continue
            aa=(*a,roof_surface(zone,*a)-.26);bb=(*b,roof_surface(zone,*b)-.26)
            edge("metal",tube([aa,bb],.054,9))


def roof(hall):
    plan=hall.footprint
    wa=plan.intersection(box(-30.,-WING_EDGE,WEST_DIVIDE,WING_EDGE))
    wc=plan.intersection(box(-30.,-23.,WEST_DIVIDE,22.)).difference(wa)
    ma=plan.intersection(box(WEST_DIVIDE,-27,EAST_DIVIDE,27))
    ea=plan.intersection(box(EAST_DIVIDE,-27,31,27))
    roof_piece(hall,"roof.west.technical_high",wa,"west",(-33,-35,-21.18,35),(-21.18,-35,35,35))
    roof_piece(hall,"roof.hall.main_shallow",ma,"main",(-35,-35,35,0),(-35,0,35,35))
    roof_piece(hall,"roof.east.low_parapet",ea,"east",(-35,-35,35,0),(-35,0,35,35))
    roof_piece(hall,"roof.west.low_wings",wc,"low",(-35,-35,35,0),(-35,0,35,35))
    roofwalls=hall.component("roof.step_closures","wall",EXTERIOR_SOURCES,state="photo_estimated",walk="obstacle",group="roof")
    for sign in (-1,1):
        p=sign*WING_EDGE
        for u0,u1 in ((-27.91,-21.18),(-21.18,WEST_DIVIDE)):
            poly=Polygon([(u0,LOW_ROOF-.16),(u1,LOW_ROOF-.16),
                          (u1,roof_surface("west",u1,p)-.12),(u0,roof_surface("west",u0,p)-.12)])
            face_strip(roofwalls,"wall","y",p,poly,.285)
    for axis,x0,h0,z0 in (("west_main",WEST_DIVIDE,15.45,31.0),("east_main",EAST_DIVIDE,16.0,30.35)):
        for start,end in ((-h0,0.),(0.,h0)):
            upper=[max(roof_surface("main",x0,t),roof_surface("west" if axis=="west_main" else "east",x0,t))-.18 for t in (start,end)]
            poly=Polygon([(start,z0),(end,z0),(end,upper[1]),(start,upper[0])])
            if poly.is_valid and poly.area>.001:
                face_strip(roofwalls,"wall","x",x0,poly,.251)
    trim=hall.component("east.front.double_cornice_and_parapet","roof_edge",EXTERIOR_SOURCES,state="photo_estimated",group="roof")
    add_box(trim,"canopy",29.66,-18.89,30.28,20.02,29.23,29.457,.035)
    add_box(trim,"fine",29.59,-18.78,30.03,19.93,29.42,30.09,.036)
    add_box(trim,"canopy",29.61,-18.97,30.25,20.11,30.069,30.386,.029)
    add_box(trim,"wall",29.51,-18.67,29.90,19.80,30.34,30.91,.024)
    add_box(trim,"trim",29.40,-18.71,29.945,19.82,30.877,31.023,.023)
    hall.anchor("roof.hall.main_shallow",3)


def build_shell(hall):
    build_wall_sides(hall)
    entry_glazing(hall)
    north_colonnade(hall)
    roof(hall)
