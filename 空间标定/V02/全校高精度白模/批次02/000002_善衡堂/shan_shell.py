"""True façade openings, roof volumes and the photographed west colonnade."""

import math

import numpy as np
from shapely.geometry import Point, box
from shapely.ops import unary_union

from shan_common import (DOOR_Y, EAST_DOOR, ENTRY_X, ENTRY_Y, FLOORS, F_ROOF, NORTH, N_ROOF,
                         P_N, P_S, SERVICE, SLAB, SOUTH, S_ROOF, SW_ROOF, VESTIBULE,
                         cuboid, eased_box, poly, prism, relief_bricks, tube, turned)

EXTERIOR_FACE_THICK=.344
WEST_WINDOW_Y=(28.66,32.29,35.74,40.89)
NORTH_ENTRY=(-29.80,-27.30)
SOUTH_WEST_ENTRY=(4.62,7.17)


class Face:
    def __init__(self,model,name,axis,plane,sign,extent,roof,refs,state):
        self.model,self.name,self.axis,self.plane,self.sign=model,name,axis,plane,sign
        self.lo,self.hi=extent
        self.top=roof
        self.refs=refs
        self.state=state
        self.windows=[]
        self.doors=[]

    def solid(self,short,mat,shape,lo,hi,role="detail",walk=None,level="shell"):
        if not shape.is_empty and shape.area>1e-8:
            mesh=prism(poly(shape),lo,hi,self.axis,self.plane,self.sign)
            self.model.add(f"ext.{self.name}.{short}.{mat}",mat,mesh,role,self.refs,
                           state=self.state,level=level,walk=walk)

    def win(self,key,x,width,z0,head,panes=3):
        self.windows.append((key,box(x-width/2,z0,x+width/2,head),panes))

    def door(self,lo,hi,level):
        z=FLOORS[level]
        self.doors.append(box(lo,z-.006,hi,z+2.48))

    def window(self,key,cut,panes):
        t0,z0,t1,z1=cut.bounds
        frame=cut.buffer(.018,join_style=2).difference(cut.buffer(-.048,join_style=2))
        self.solid(key+".bezel","frame",frame,-.299,-.237,"window")
        opening=cut.buffer(-.046,join_style=2)
        self.solid(key+".glaze","glass",opening,-.238,-.223,"window")
        self.solid(key+".sill","stone",box(t0-.115,z0-.093,t1+.115,z0-.008),-.15,.118)
        self.solid(key+".head","lintel",box(t0-.045,z1+.006,t1+.045,z1+.088),-.09,.033)
        for x in np.linspace(t0,t1,panes+1)[1:-1]:
            self.solid(key+".mullion","frame",box(x-.015,z0+.046,x+.015,z1-.046),-.239,-.207,"window")
        if z1-z0>.9:
            z=z0+(z1-z0)*.72
            self.solid(key+".transom","frame",box(t0+.045,z-.014,t1-.045,z+.014),-.234,-.209,"window")

    def build(self, relief=False):
        z=FLOORS["L1"]
        field=box(self.lo,z-SLAB,self.hi,self.top-.052)
        holes=unary_union([shape for _,shape,_ in self.windows]+self.doors)
        body=field.difference(holes)
        self.solid("wall","brick",body,-EXTERIOR_FACE_THICK,0.,"wall","obstacle")
        if relief:
            brush=self.model.group(f"ext.{self.name}.brick_bond","detail",self.refs,state=self.state)
            zone=body.intersection(box(self.lo,z-.002,self.hi,min(self.top-.3,z+10.3)))
            relief_bricks(brush,zone,self.axis,self.plane,self.sign,course=.104,length=.245,rise=.007)
        for _,base in FLOORS.items():
            if base>self.top-.40:
                break
            area=box(self.lo,base-.181,self.hi,base+.092).difference(holes.buffer(.012))
            self.solid(f"spandrel_{base:.2f}","stone",area,.002,.038)
        for iname,outline,panes in self.windows:
            self.window(iname,outline,panes)
        for index,door in enumerate(self.doors):
            outer=door.buffer(.071,join_style=2).difference(door)
            a,y,b,t=door.bounds
            trim=outer.difference(box(a,y-.077,b,y+.018))
            self.solid(f"portal{index}.reveal","lintel",trim,-.154,-.025,"door")
        self.solid("eave_cornice","lintel",box(self.lo-.052,self.top-.13,self.hi+.052,self.top+.009),-.047,.095)


def window_course(face,key,level,centers,widths,*,sill=.81,head=2.76,reduce_at=None):
    base=FLOORS[level]
    for i,(center,width) in enumerate(zip(centers,widths,strict=True)):
        if reduce_at and reduce_at(center,level):
            continue
        face.win(f"{key}.{level}.{i+1:02d}",center,width,base+sill,base+head,4 if width>2.50 else 2)


def wing_faces(model):
    nx0,ny0,nx1,ny1=NORTH
    sx0,sy0,sx1,sy1=SOUTH
    wx0,wy0,wx1,wy1=SERVICE
    far=("SH-DRONE","SH-ORAL","SH-ROOF","SH-GIS")
    inward=("SH-DRONE","SH-COURT","SH-ORAL")
    north=Face(model,"N.north","xz",ny1,1,(nx0,nx1),N_ROOF,far,"inferred")
    inn=Face(model,"N.court","xz",ny0,-1,(nx0,nx1),N_ROOF,inward,"photo_estimated")
    nw=Face(model,"N.west","yz",nx0,-1,(ny0,ny1),N_ROOF,("SH-WEST","SH-ORAL","SH-DRONE"),"photo_estimated")
    ne=Face(model,"N.east","yz",nx1,1,(ny0,ny1),N_ROOF,far,"inferred")
    nn_bays=(-34.68,-30.17,-25.64,-21.03,-16.45,-11.69)
    in_bays=(-34.20,-29.95,-25.63,-21.385,-17.03,-12.61)
    for level in FLOORS:
        window_course(north,"office",level,nn_bays,(1.67,2.35,2.57,2.59,2.53,2.12),sill=.86,head=2.77)
        window_course(inn,"court",level,in_bays,(2.23,2.81,2.79,2.79,2.79,2.52),sill=.83,head=2.84,
                      reduce_at=lambda x,l:x<-26.6 and l in {"L1","L2"})
        window_course(nw,"return",level,WEST_WINDOW_Y[1:],(1.29,2.29,2.02),sill=.96,head=2.68,
                      reduce_at=lambda q,l:q<36 and l in {"L1","L2"})
        window_course(ne,"stair",level,(31.,37.55,41.28),(1.21,2.43,1.59),sill=.92,head=2.72)
    for level in ("L1","L2"):
        inn.door(*NORTH_ENTRY,level)
    for floor in ("L2","L3","L4","L5","L6"):
        nw.win(f"stair.void.{floor}",30.08,.86,FLOORS[floor]+.37,FLOORS[floor]+2.74,1)
    north.build()
    inn.build()
    nw.build(relief=True)
    ne.build()
    for x in (-36.97,-32.55,-27.77,-23.50,-19.20,-14.77,-10.31):
        for floor in FLOORS:
            z=FLOORS[floor]
            inn.solid(f"frame_rib_{x:.2f}.{floor}","lintel",box(x-.112,z+.1,x+.112,min(z+3.31,N_ROOF-.04)),.004,.099)
    for y in (29.3,43.24):
        nw.solid(f"pier.{y:.2f}","brick",box(y-.26,FLOORS["L1"]-.01,y+.26,N_ROOF-.095),.008,.139)

    out=Face(model,"S.south","xz",sy0,-1,(sx0,sx1),S_ROOF,far,"inferred")
    south_court=Face(model,"S.court","xz",sy1,1,(sx0,sx1),S_ROOF,inward,"photo_estimated")
    sw=Face(model,"S.west","yz",sx0,-1,(sy0,sy1),S_ROOF,("SH-WEST","SH-DRONE","SH-GIS"),"photo_estimated")
    se=Face(model,"S.east","yz",sx1,1,(sy0,sy1),S_ROOF,far,"inferred")
    bays=(-26.40,-22.08,-17.56,-13.02,-8.46,-3.28)
    side_bays=(-26.65,-21.90,-17.10,-12.95,-8.25,-3.34)
    for level in list(FLOORS)[:5]:
        window_course(out,"row",level,bays,(1.58,2.69,2.48,2.72,2.54,2.42),sill=.83,head=2.79)
        window_course(south_court,"court",level,side_bays,(1.98,2.43,2.62,2.53,2.70,2.69),sill=.91,head=2.77,
                      reduce_at=lambda x,l:x<-24.85 and l in {"L1","L2"})
        window_course(sw,"return",level,(-7.19,-3.92,1.13,5.69),(1.36,1.30,1.98,2.37),
                      sill=1.05,head=2.73,reduce_at=lambda y,l:y>-5.2 and l in {"L1","L2"})
        window_course(se,"window",level,(-6.42,-1.55,3.79,6.92),(1.60,2.34,2.27,1.02),sill=.93,head=2.71)
    for level in ("L1","L2"):
        sw.door(*SOUTH_WEST_ENTRY,level)
    for each in (out,south_court,sw,se):
        each.build()
    for x in (-24.75,-20.0,-15.08,-10.25,-5.31):
        for level in list(FLOORS)[:5]:
            z=FLOORS[level]
            south_court.solid(f"jamb_bus_{x:.2f}.{level}","stone",box(x-.107,z+.13,x+.107,min(z+3.31,S_ROOF-.05)),.003,.074)

    w=Face(model,"SW.west","yz",wx0,-1,(wy0,wy1),SW_ROOF,("SH-WEST","SH-ORAL","SH-DRONE"),"photo_estimated")
    ws=Face(model,"SW.south","xz",wy0,-1,(wx0,wx1),SW_ROOF,("SH-DRONE","SH-GIS","SH-WEST"),"inferred")
    wn=Face(model,"SW.north","xz",wy1,1,(wx0,-37.16),SW_ROOF,("SH-WEST","SH-ORAL"),"photo_estimated")
    for floor in ("L1","L2"):
        window_course(w,"wing",floor,(-1.83,3.90,7.75),(1.74,3.12,1.11),sill=.97,head=2.87)
        window_course(ws,"wing",floor,(-41.03,-36.49,-31.75),(2.11,2.70,2.08),sill=.89,head=2.86)
        window_course(wn,"side",floor,(-40.55,),(3.09,),sill=1.18,head=2.83)
    for each in (w,ws,wn):
        each.build(relief=each is not ws)
    model.anchor("ext.N.west.wall.brick",0)
    model.anchor("ext.S.east.wall.brick",9)


def roof(model,name,foot,z,parapet,refs):
    plan=box(*foot) if isinstance(foot,tuple) else foot
    x0,y0,x1,y1=plan.bounds
    stone=model.group(f"roof.{name}","roof",refs,state="photo_estimated")
    stone("roof",prism(plan.buffer(.068,join_style=2),z-.159,z+.014))
    ring=plan.buffer(.041,join_style=2).difference(plan.buffer(-.276,join_style=2))
    stone("stone",prism(ring,z+.014,parapet))
    ring=plan.buffer(.096,join_style=2).difference(plan.buffer(-.316,join_style=2))
    stone("lintel",prism(ring,parapet-.012,parapet+.055))
    drain=model.group(f"roof.{name}.gutter","detail",refs,state="inferred")
    for x,y in ((x0+.56,y0+.53),(x1-.59,y1-.52)):
        if not plan.covers(Point(x,y)):
            continue
        drain("metal",turned(x,y,[(z+.015,.105),(z+.033,.115),(z+.055,.098)],18),True)
        drain("stone",tube([(x-.46,y+.038,z+.025),(x-.13,y+.038,z+.025)],.021,8))
    inset=plan.buffer(-.45,join_style=2)
    for x in np.linspace(x0+.8,x1-.68,max(2,round((x1-x0)/1.1))):
        drain("stone",prism(poly(box(x-.008,y0,x+.008,y1).intersection(inset)),z+.012,z+.019))


def roof_elements(model):
    refs=("SH-DRONE","SH-ORAL","SH-ROOF")
    roof(model,"north",NORTH,N_ROOF,P_N,refs)
    roof(model,"south",SOUTH,S_ROOF,P_S,refs)
    roof(model,"southwest",SERVICE,SW_ROOF,20.10,refs)
    roof(model,"foyer",box(-37.74,9.95,-26.14,27.50).union(box(-28.74,8.54,-26.16,9.95)),F_ROOF,20.29,refs)
    gear=model.group("roof.north.small_housing","roof",("SH-ORAL","SH-DRONE","SH-LIFT"),state="inferred")
    gear("brick",cuboid(-34.98,35.64,-31.68,38.39,N_ROOF+.012,35.32))
    gear("stone",eased_box(-35.07,35.55,-31.59,38.479,35.25,35.435,.033))
    gear("metal",cuboid(-34.49,35.58,-33.19,35.653,34.02,35.05))
    gear("shadow",cuboid(-32.36,38.385,-31.96,38.404,34.72,35.057))
    gear=model.group("roof.south.louver_housing","roof",("SH-DRONE","SH-ROOF"),state="inferred")
    gear("brick",cuboid(-3.82,-6.94,-1.78,-4.91,S_ROOF,31.58))
    gear("stone",eased_box(-3.90,-7.02,-1.70,-4.83,31.53,31.67,.025))
    for z in np.linspace(30.68,31.37,8):
        gear("shadow",cuboid(-3.56,-6.962,-2.04,-6.928,z,z+.023))
    model.anchor("roof.north.lintel",12)


def glazed_foyer(model,plane,key,low,high,state):
    refs=("SH-WEST","SH-WCLOSE","SH-LOBBY") if key=="front" else ("SH-COURT","SH-DRONE","SH-SITE")
    add=model.group(f"foyer.{key}.wall","wall",refs,state=state,level="shell",walk="obstacle")
    floor=FLOORS["L1"]
    middle=FLOORS["L2"]
    add("column",cuboid(plane-.145,low,plane+.145,low+.38,floor-.016,F_ROOF-.112))
    add("column",cuboid(plane-.145,high-.38,plane+.145,high,floor-.016,F_ROOF-.112))
    add("stone",cuboid(plane-.14,low+.378,plane+.14,high-.379,middle-.772,middle+.179))
    add("stone",cuboid(plane-.14,low+.38,plane+.140,high-.38,F_ROOF-.436,F_ROOF-.106))
    lower,fixed=DOOR_Y[0],DOOR_Y[1]
    panes=model.group(f"foyer.{key}.panes","window",refs,state=state,level="shell")
    bind=model.group(f"foyer.{key}.frame","window",refs,state=state,walk="obstacle",level="shell")
    for a,b in ((low+.38,lower-.055),(fixed+.055,high-.38)):
        if b<=a:
            continue
        for z0,z1,label in ((floor+.064,middle-.777,"lower"),(middle+.185,F_ROOF-.443,"upper")):
            ap=round((b-a)/1.36)
            breakpoints=np.linspace(a,b,ap+1)
            for y0,y1 in zip(breakpoints[:-1],breakpoints[1:],strict=True):
                panes("glass",cuboid(plane-.018,y0+.027,plane+.003,y1-.027,z0+.025,z1-.022))
            for y in breakpoints:
                bind("frame",cuboid(plane-.057,y-.026,plane+.041,y+.026,z0+.043,z1-.045))
            for hh in (z0,z1-.045,(z0+z1)*.5):
                bind("frame",cuboid(plane-.051,a,plane+.043,b,hh,hh+.043))
    for y in (lower-.046,fixed+.046):
        bind("frame",cuboid(plane-.080,y-.045,plane+.058,y+.045,floor,F_ROOF-.425))
    for z0,z1 in ((floor+2.45,middle-.773),(middle+.182,F_ROOF-.445)):
        panes("glass",cuboid(plane-.013,lower+.028,plane+.004,fixed-.028,z0+.034,z1-.032))
        for y in np.linspace(lower,fixed,4)[1:-1]:
            bind("frame",cuboid(plane-.046,y-.023,plane+.038,y+.023,z0+.049,z1-.046))
        for h in (z0,z1-.046):
            bind("frame",cuboid(plane-.041,lower,plane+.053,fixed,h,h+.049))
    for i,y in enumerate((lower+.055,fixed-.055)):
        leaf=model.group(f"foyer.{key}.open_leaf_{i+1}","door",refs,state=state,level="L1",walk="obstacle")
        a,b=(plane+.038,plane+1.35) if key=="front" else (plane-1.34,plane-.036)
        leaf("glass",cuboid(a+.048,y-.015,b-.047,y+.015,floor+.19,floor+2.35))
        for x in (a,b-.061):
            leaf("frame",eased_box(x,y-.037,x+.059,y+.036,floor+.023,floor+2.41,.010))
        for z in (floor+.024,floor+.154,floor+1.09,floor+2.345):
            leaf("frame",eased_box(a,y-.040,b,y+.039,z,z+.064,.012))
        forward=b-.21 if key=="front" else a+.20
        leaf("metal",tube([(forward,y-.056,floor+.918),(forward+.074,y-.073,floor+.956),
                           (forward+.158,y-.067,floor+.952)],.014,10),True)


def foyer(model):
    refs=("SH-WEST","SH-WCLOSE","SH-LOBBY")
    z=FLOORS["L1"]
    glazed_foyer(model,ENTRY_X,"front",10.14,27.28,"photo_estimated")
    glazed_foyer(model,EAST_DOOR,"court",9.09,27.30,"inferred")
    beam=model.group("foyer.west.canopy_stone","roof",refs,state="photo_estimated")
    beam("stone",cuboid(-37.73,10.01,-34.90,27.45,18.997,19.59))
    beam("lintel",cuboid(-37.855,9.984,-37.70,27.47,19.265,19.383))
    beam("stone",cuboid(-37.937,9.973,-37.714,27.474,19.409,19.523))
    beam("lintel",cuboid(-37.966,9.970,-37.726,27.477,19.525,19.657))
    grid=model.group("foyer.west.soffit.panels","detail",refs,state="photo_estimated")
    for x in np.arange(-37.32,-34.95,.56):
        grid("metal",cuboid(x-.012,10.05,x+.012,27.41,18.987,19.007))
    for y in np.arange(10.56,27.42,.58):
        grid("metal",cuboid(-37.7,y-.011,-34.99,y+.011,18.986,19.006))
    for i,y in enumerate(np.linspace(10.79,26.57,6),1):
        column=model.group(f"foyer.west.round_column_{i:02d}","column",refs,state="photo_estimated",walk="obstacle")
        profile=[(z,.365),(z+.032,.438),(z+.076,.438),(z+.104,.399),(z+.152,.390),
                 (z+.194,.357),(z+.249,.342),(z+3.58,.337),(z+5.95,.312),
                 (18.790,.321),(18.835,.355),(18.910,.369),(19.007,.371)]
        column("column",turned(-37.23,y,profile,48),True)
        grid("stone",turned(-36.56,y,[(18.872,.091),(18.906,.114),(19.00,.115)],24),True)
    model.add("foyer.west.tablet_border","stone_dark",
              eased_box(-37.959,16.27,-37.856,20.93,19.352,19.835,.021),"sign",refs,state="photo_estimated")
    model.add("foyer.west.tablet_face","lintel",
              eased_box(-37.978,16.414,-37.952,20.79,19.407,19.783,.015),"sign",refs,state="photo_estimated")
    crest=model.group("foyer.brand.round_badge","sign",refs,state="photo_estimated")
    b=(z+19.42)
    for i,rr in enumerate((.372,.338,.275)):
        pts=[(-37.273-.012*i,29.08+rr*math.cos(t),b+rr*math.sin(t)) for t in np.linspace(0,math.tau,45)]
        crest("stone",tube(pts,.021 if i==0 else .012,11),True)


def build_shell(model):
    wing_faces(model)
    roof_elements(model)
    foyer(model)
