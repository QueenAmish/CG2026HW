"""The two arch portals, recessed plaque wall, glazed grille bricks and independent elevations."""

import math

import numpy as np
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from design import (A,B,CANOPY,EAVE,GATES,L1,L2,L3,L4,NORTH_KEYS,OTHER_WALL,PLINTH_BOTTOM,TOP_BODY)
from kit import Plane, brick_pattern, cube, cut_panel, ell_arch, oval, polygons, rod


PLAQUE_X=(-.28,.28)
PLAQUE_Z=(21.23,22.90)
PLAQUE_FACE_V=B+.073
COURSE_STRIPS=(L1+1.08,L2-.108,L3-.241)
VENTS=[box(x-.325,L1+.82,x+.325,L1+1.397) for x in (-.554,.554)]


def component(g,key,title,role,state="photo_estimated",refs=NORTH_KEYS,walk="obstacle",group="Exterior"):
    return g.component(key,title,role,"",group,state,refs,walk=walk)


def rect(center,width,low,high):
    return box(center-width*.5,low,center+width*.5,high)


def glazed(add,plane,ap,cols=3,rows=3,d=.27):
    u,z,U,Z=ap.bounds
    key=ap.buffer(-.052,join_style=2)
    add("reveal",plane.extrude(ap.difference(ap.buffer(-.072,join_style=2)),.029,.19))
    add("wood",plane.extrude(ap.difference(key),.062,.283))
    add("glazing",plane.extrude(key,d,d+.015))
    for i in np.linspace(u,U,cols+1)[1:-1]:
        add("metal",plane.extrude(key.intersection(box(i-.018,z,i+.018,Z)),d-.041,d+.017))
    for i in np.linspace(z,Z,rows+1)[1:-1]:
        add("metal",plane.extrude(key.intersection(box(u,i-.016,U,i+.016)),d-.041,d+.017))
    add("stone_soft",plane.block(u-.089,z-.092,U+.083,z-.014,-.096,.241))


def porcelain(u,z,side,angle=0):
    """Square openwork: ring plus four radial bridges, and a smaller centre knot."""
    w=side*.5
    outer=box(-w,-w,w,w)
    rim=outer.difference(outer.buffer(-side*.091,join_style=2))
    circle=Point(0,0).buffer(.35*side,quad_segs=15)
    outer_ring=circle.difference(circle.buffer(-side*.091))
    arms=unary_union([box(-.046*side,-w,.046*side,w),
                      box(-w,-.046*side,w,.046*side),
                      rotate(box(-.038*side,-.252*side,.038*side,.252*side),45,origin=(0,0)),
                      rotate(box(-.038*side,-.252*side,.038*side,.252*side),-45,origin=(0,0))])
    shape=unary_union([rim,outer_ring,arms,Point(0,0).buffer(.106*side,quad_segs=12)])
    return translate(rotate(shape,angle,origin=(0,0)),u,z)


def vent_panel(add,plane,ap):
    a,b,c,d=ap.bounds
    h=.174
    frame=ap.difference(ap.buffer(-.034,join_style=2))
    add("brick",plane.extrude(frame,.028,.241))
    for u in np.linspace(a+.115,c-.115,3):
        for z in np.linspace(b+.118,d-.118,3):
            tile=porcelain(u,z,h).intersection(ap)
            add("tile_deep",plane.extrude(tile,.093,.19))
    for u in (a+.202,c-.194):
        add("tile_deep",plane.block(u-.014,b+.027,u+.014,d-.028,.124,.179))
    for z in (b+.199,d-.191):
        add("tile_deep",plane.block(a+.028,z-.013,c-.028,z+.013,.124,.179))


def arch(u):
    return ell_arch(u,.716,L1-.049,L1+1.804,.766,54)


def arch_bricks(add,frame,u):
    for j in range(27):
        a=(j+.068)*math.pi/27
        b=(j+.958)*math.pi/27
        U=[(u+.853*math.cos(t),L1+1.804+.914*math.sin(t)) for t in np.linspace(a,b,6)]
        V=[(u+.716*math.cos(t),L1+1.804+.766*math.sin(t)) for t in np.linspace(b,a,6)]
        add("brick",frame.extrude(Polygon(U+V),-.034,-.002))
    for s in (-1,1):
        a,b=sorted((u+s*.852,u+s*.716))
        for k in range(21):
            low=L1+.012+k*.083
            add("brick",frame.block(a,low,b,low+.076,-.024,.004))


def doors(g,frame):
    for k in GATES:
        x=k["x"]
        add=component(g,"north-"+k["name"]+"-arched-door","北侧"+("西" if x<0 else "东")+"券口及可编辑开门","door")
        arch_bricks(add,frame,x)
        a=arch(x)
        trim=a.difference(a.buffer(-.046,join_style=2)).intersection(box(x-.73,L1+.013,x+.73,L1+2.77))
        add("joinery",frame.extrude(trim,.114,.241))
        for side in (-1,1):
            u=x+side*.641
            add("joinery",cube(u-.033,B-.975,u+.033,B-.132,L1+.022,L1+2.23))
            for y in (B-.923,B-.199):
                add("wood",cube(u-.048,y-.047,u+.047,y+.047,L1+.033,L1+2.21))
            for j in range(4):
                h=L1+.254+j*.465
                add("wood_light",cube(u-.041,B-.852,u+.041,B-.260,h,h+.034))
            add("metal",rod([(u-.067,B-.84,L1+1.013),(u+.067,B-.84,L1+1.013)],.019,13),True)
        if x>0:
            add("plaque_id",frame.block(x-.96,L1+1.95,x-.625,L1+2.135,-.056,-.014))


def north(g):
    face=Plane((0,B),(1,0),(0,-1))
    body=component(g,"north-bearing-wall","北面砖墙、双门与真实通花口","wall")
    frames=component(g,"north-sills-and-windows","北面窗窗分格、窗台与盖砖","window")
    apertures=[arch(k["x"]) for k in GATES]+VENTS[:]
    ordinary=[]
    for sign in (-1,1):
        for x,w,b,t in ((7.55,.85,L1+.55,L1+2.23),(9.05,.38,L1+.56,L1+1.88),
                        (11.94,.44,L1+.53,L1+1.83),(14.75,1.35,L1+.54,L1+2.185),(17.68,1.47,L1+.55,L1+2.19)):
            ordinary.append(rect(sign*x,w,b,t))
        for top,bottom in ((L2+.646,L3-.56),(L3+.541,L4-.59)):
            wide=1.67 if top<L3 else 1.59
            for x in (6.23,8.18,10.49,13.77,16.76,18.34):
                ordinary.append(rect(sign*x,wide if x not in (6.23,18.34) else .94,top,bottom))
    apertures.extend(ordinary)
    whole=box(-A,PLINTH_BOTTOM,A,L4+.098)
    cut=box(-3.61,L2-.466,3.61,L4+.034)
    inner=cut_panel(face,whole,apertures,.431,body,"mortar")
    brick_pattern(body,face,inner.difference(cut),L1,.086,.234,.007,.01,"brick")
    for ap in ordinary:
        width=ap.bounds[2]-ap.bounds[0]
        glazed(frames,face,ap,3 if width>1.0 else 2,3)
    lattice=component(g,"north-live-vents","真实过墙双通风口的四瓣陶格","window",refs=("JH-02","JH-04","JH-05","JH-07"))
    for v in VENTS:
        vent_panel(lattice,face,v)
    doors(g,face)
    plaque_and_tilework(g,face,cut)
    structural_bands(g,face,"north",A,True)
    louvers(g,face)


def herringbone(add,plane,mask):
    """Exact running chevrons, tiled by diagonal translations before the facade cut."""
    s=.079
    work=rotate(mask,-45,origin=(0,0))
    L,wood0,R,wood1=work.bounds
    # The unrotated pair covers six consecutive integer lattice diagonals.
    for p in range(math.floor((L+wood0)/(6*s))-2,math.ceil((R+wood1)/(6*s))+2):
        for q in range(math.floor((L-wood1)/(2*s))-3,math.ceil((R-wood0)/(2*s))+4):
            x,y=(3*p+q)*s,(3*p-q)*s
            for z in (box(x+.004,y+.003,x+3*s-.004,y+s-.004),
                      box(x+2*s+.004,y+s+.003,x+3*s-.004,y+4*s-.004)):
                if not work.intersects(z):
                    continue
                patch=rotate(z.intersection(work),45,origin=(0,0))
                add("brick",plane.extrude(patch,-.036,-.017))


def plaque_and_tilework(g,frame,field):
    geom=component(g,"north-herringbone-field","北面匾墙双向人字砖、菱镶和砖框","trim",
                   refs=("JH-02","JH-04","JH-05","JH-07","JH-21"),walk=None)
    frame_x=(-.426,.426)
    frame_z=(PLAQUE_Z[0]-.122,PLAQUE_Z[1]+.124)
    border=box(frame_x[0],frame_z[0],frame_x[1],frame_z[1])
    deco=[]
    for j,z in enumerate(np.arange(L2-.07,L4-.09,.641)):
        for x in np.arange(-3.23+(j%2)*.27,3.43,.58):
            limit=translate(rotate(box(-.105,-.105,.105,.105),45,origin=(0.,0.)),x,z)
            if not field.covers(limit) or border.buffer(.067).intersects(limit):
                continue
            deco.append(limit)
            tile=porcelain(x,z,.195,45)
            geom("tile_deep",frame.extrude(tile,-.053,-.016))
    herringbone(geom,frame,field.difference(unary_union([border,*deco])))
    rect_border=border.difference(border.buffer(-.079,join_style=2))
    brick_pattern(geom,frame,rect_border,L1,.078,.143,.007,.019,"brick_light")
    geom("brick_light",frame.extrude(rect_border,-.045,-.014))
    outer=field.difference(field.buffer(-.117,join_style=2))
    geom("brick_light",frame.extrude(outer,-.066,-.031))
    plaque=component(g,"java-plaque-stone","容庚款云石竖匾，实际阴刻","trim",walk=None)
    plaque("marble",frame.block(*[PLAQUE_X[0],PLAQUE_Z[0],PLAQUE_X[1],PLAQUE_Z[1]],-.073,-.002))
    # Fragmented green/purple strips in photos are detailed ceramic rings; wall behind
    # the decorative bands is separate from the open ground-level ventilation.
    for u in np.arange(-3.46,3.46,.209):
        for z in (L2-.724,L4+.009):
            geom("tile_deep",frame.extrude(porcelain(u,z,.196),-.052,-.026))


def structural_bands(g,plane,id,span,north=False):
    add=component(g,"structural-"+id,id+"｜墙墩、横向砖石收边与挑檐托","column",
                  "photo_estimated" if north else "inferred",NORTH_KEYS if north else OTHER_WALL)
    tips=[-span+.343,span-.342]
    stations=([*tips,-15.30,-12.05,-7.02,7.02,12.05,15.30] if north else
              [*tips,*np.linspace(-span+.56,span-.56,4)[1:-1]])
    for u in stations:
        w=.310 if north else .211
        add("mortar",plane.block(u-w,L1-.05,u+w,L4-.126,-.206,.036))
        # Bind the relief brick faces to the exposed pier, beyond its outer slab.
        apron=Plane(plane.xyz(u,0,-.219)[:2],plane.u,plane.d)
        brick_pattern(add,apron,box(-w+.010,L1+.028,w-.011,L4-.161),L1,.086,.214,.007,.012,"brick_light")
        for dz in (L2-.104,L3-.117,L4-.264):
            add("stone",plane.block(u-w-.035,dz,u+w+.035,dz+.134,-.234,.040))
        add("wood",plane.block(u-.23,CANOPY-.347,u+.23,CANOPY-.092,-.455,.016))
        p=plane.xyz(u,CANOPY-.363,-.914)
        q=plane.xyz(u,CANOPY-.541,-.19)
        add("wood",rod([p,q],.071,14),True)
    for low,thick,offset,mat in ((L1-.233,.096,-.082,"stone"),(L2-.188,.166,-.053,"brick_light"),
                                (L3-.210,.114,-.059,"brick_light"),(L4-.211,.114,-.111,"stone")):
        # The entrance crossings keep their common level and the whole L1 floor is closed.
        if north and low<L1:
            for left,right in ((-A,-11.78),(-9.21,9.21),(11.78,A)):
                add(mat,plane.block(left,low,right,low+thick,offset,.024))
        elif north:
            # The lower wings carry these bands. The plaque and its diagonal panel
            # keep their uninterrupted stone and brick face across every floor.
            for left,right in ((-A,-3.723),(3.723,A)):
                add(mat,plane.block(left,low,right,low+thick,offset,.024))
        else:
            add(mat,plane.block(-span,low,span,low+thick,offset,.024))


def louvers(g,plane):
    add=component(g,"north-vertical-slatted-enclosures","中央墙两侧退槽、木色格栅罩和侧封板","fixture",
                  refs=("JH-02","JH-04","JH-05"),walk="obstacle")
    for x in (-4.47,4.47):
        for u in (x-.277,x+.277):
            add("wood",plane.block(u-.048,L1+.093,u+.048,L4+.015,-.218,.050))
        for j,z in enumerate(np.arange(L1+.17,L4-.027,.141)):
            add("wood_light",plane.block(x-.269,z,x+.266,z+.044,-.231,-.121))
            if j%6==3:
                add("metal",plane.block(x-.232,z-.029,x+.226,z-.002,-.214,-.164))
        for z in (L1+1.98,L2+1.43,L3+.90):
            for j in range(14):
                a=z+j*.056
                if a>=L4:
                    continue
                add("wood",plane.block(x-.267,a,x+.272,a+.025,-.296,-.223))
        add("wood",plane.block(x-.331,L1+.037,x+.330,L1+.145,-.262,.013))


def other_faces(g):
    # Geometry rules per side follow the observed long wall/short end proportions.
    F=(
       ("east",Plane((A,0),(0,1),(-1,0)),B-.41,(4,4,5),.84),
       ("west",Plane((-A,0),(0,-1),(1,0)),B-.41,(3,4,4),.61),
       ("south",Plane((0,-B),(-1,0),(0,1)),A,(11,10,11),.83),
    )
    for side,frame,span,counts,stem in F:
        shell=component(g,"lower-wall-"+side,side+"｜现状比例下独立补线的砖墙","wall","inferred",OTHER_WALL)
        trim=component(g,"openings-"+side,side+"｜窗套、几何窗格和檐下通花条","window","inferred",OTHER_WALL)
        apertures=[]
        for k,n in enumerate(counts):
            L=(L1,L2,L3)[k]
            H=(L2,L3,L4)[k]
            for j,u in enumerate(np.linspace(-span+.94,span-.94,n)):
                if side=="south" and k==0 and j in (0,n-1):
                    continue
                # Photo-defined modern side openings remain independent from the mirrored north pattern.
                width=(1.26 if n>5 else 1.52)+(.12 if j==n//2 else 0.)
                z=L+(stem if k==0 else .515)
                if side=="south" and k==0 and u<0:
                    z=max(z,17.624)
                ap=rect(u,width,z,H-.45)
                apertures.append(ap)
                glazed(trim,frame,ap,3,3)
        cut_panel(frame,box(-span,PLINTH_BOTTOM,span,L4+.10),apertures,.411,shell,"mortar",
                  (L1,.088,.236,.007,.011,"brick"))
        for ax in np.arange(-span+.35,span-.215,.257):
            for z in (L2-.281,L3-.353):
                trim("tile_deep",frame.extrude(porcelain(ax,z,.127),-.036,-.023))
        structural_bands(g,frame,side,span)
    for face in ("east","west"):
        s=1 if face=="east" else -1
        frame=Plane((s*A,0),(0,s),(-s,0))
        add=component(g,"return-corners-"+face,"四角转砖、端带与基脚闭合","trim","inferred",OTHER_WALL,walk=None)
        for t in (-1,1):
            u0,u1=sorted((t*(B-.428),t*B))
            brick_pattern(add,frame,box(u0,PLINTH_BOTTOM,u1,L4-.015),L1,.087,.232,.007,.014,"brick")
            for lo in (L1-.143,L2-.127,L3-.156):
                add("stone",frame.block(u0,lo,u1,lo+.086,-.077,.004))


def fourth(g,elevation):
    a,b,c,d=TOP_BODY.bounds
    long=(
        ("north",Plane((0,d),(1,0),(0,-1)),c,9),("south",Plane((0,b),(-1,0),(0,1)),c,9),
        ("east",Plane((c,0),(0,1),(-1,0)),d-.259,4),("west",Plane((a,0),(0,-1),(1,0)),d-.259,3),
    )
    for label,p,limit,count in long:
        response=NORTH_KEYS if label=="north" else OTHER_WALL
        k=component(g,"l4-retreated-"+label,"第四层退进墙、屋架支承和实际窗洞","wall","inferred",response)
        trim=component(g,"l4-window-"+label,"第四层木窗、过梁及檐下出头砖","window","inferred",response)
        ranges=[]
        for j,u in enumerate(np.linspace(-limit+.84,limit-.84,count)):
            if label=="north" and j in (count//2-1,count//2+1):
                width=1.17
            else:
                width=1.62 if count>4 else 1.05
            ap=rect(u,width,L4+.565,EAVE-.622)
            ranges.append(ap)
            glazed(trim,p,ap,3,3,.135)
            cap=ap.bounds
            trim("brick_light",p.block(cap[0]-.119,EAVE-.619,cap[2]+.118,EAVE-.494,-.062,.012))
        top=[(u,elevation(*p.xyz(u,0)[:2])-.139) for u in np.linspace(limit,-limit,93)]
        field=Polygon([(-limit,L4-.019),(limit,L4-.019),*top])
        cut_panel(p,field,ranges,.268,k,"mortar",
                  (L4,.084,.226,.008,.009,"brick"))
        trim("wood",p.block(-limit,EAVE-.229,limit,EAVE-.071,-.093,.086))
