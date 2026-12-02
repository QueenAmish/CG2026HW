"""Walkable auditorium, alumni rooms, upper tower rooms, furniture and fixtures."""

import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from exterior import B1, FROZEN, L1, L2, L3, HALF, TOWERS, PORTICO, BACK_DOOR, NORTH_PORCH_FRONT_Y
from kit import (Plane, brick_pattern, cube, eased, ell_arch, ellipse, loft, merge,
                 oval, prism, revolve, rod, shift)

SHAFT = box(-9.825,-8.77,-6.415,-4.295)
STAIR_L = -8.95
STAIR_R = -7.23
LAND_N = -4.292
LAND_S = -7.53
ROOM_SOURCES = ("HS-05", "HS-08", "HS-10", "HS-13")
PORCH_FINISH_JOIN_Y = -2.62


def member(g,id,name,role,level,state="inferred",refs=ROOM_SOURCES,room=None,
           walk=None,group=None):
    return g.component(id,name,role,level,group or level,state,refs,walk=walk,room=room)


def floor_shapes(outline):
    north_towers=unary_union([box(-10.119,-9.399,-4.169,-.045),
                             box(4.169,-9.399,10.119,-.045)])
    l2=unary_union((north_towers,box(-4.20,-6.61,4.2,.012),
                    box(-HALF,-14.35,-10.104,-.005),box(10.103,-14.35,HALF,-.005),
                    box(-HALF,-14.349,-5.18,-9.397),
                    box(6.12,-14.349,HALF,-9.397))).intersection(outline.buffer(.036))
    l3=unary_union((north_towers,box(-4.20,-3.895,4.20,-2.527)))
    porch=box(-PORTICO,-2.44,PORTICO,NORTH_PORCH_FRONT_Y)
    return {
        "B1":outline,
        "L1":outline.union(porch).difference(SHAFT),
        "L2":l2.difference(SHAFT),
        "L3":l3.difference(SHAFT),
    }


def porch_floor(plan,z):
    """One slab with a stone-to-plaster joint behind the door reveal."""
    x0,y0,x1,y1=plan.bounds
    inside=plan.intersection(box(x0-1,y0-1,x1+1,PORCH_FINISH_JOIN_Y))
    outside=plan.intersection(box(x0-1,PORCH_FINISH_JOIN_Y,x1+1,y1+1))
    vertices,index,shell=[],{},{}
    for mat,shape in (("stone",outside),("plaster",inside)):
        points,faces=prism(shape,z-.223,z)
        for point in points:
            if point not in index:
                index[point]=len(vertices)
                vertices.append(point)
        for face in faces:
            places=tuple(index[points[i]] for i in face)
            key=tuple(sorted(places))
            if key in shell:
                del shell[key]
            else:
                shell[key]=(places,mat)
    faces,materials=zip(*shell.values())
    return materials,(vertices,faces)


def floors(g,outline):
    plans=floor_shapes(outline)
    for level,z in (("B1",B1),("L1",L1),("L2",L2),("L3",L3)):
        if level=="L1":
            add=member(g,"floor-L1","门廊、齐平石门槛及礼堂连续楼板","floor",level,
                       "inferred",("HS-03","HS-06","HS-08","HS-13",FROZEN),walk="support")
            materials,shape=porch_floor(plans[level],z)
            add(materials,shape)
        else:
            add=member(g,"floor-"+level,level+"连续实体楼面及层间洞口","floor",level,
                       "inferred",("HS-05","HS-08","HS-13",FROZEN),walk="support")
            add("paving" if level=="B1" else "plaster",prism(plans[level],z-.223,z))
    return plans


def partition(g,cid,level,x0,y0,x1,y1,z,top,doors=(),state="inferred",refs=ROOM_SOURCES,
              width=.145,swing=1):
    dx,dy=x1-x0,y1-y0
    le=math.hypot(dx,dy)
    u=(dx/le,dy/le)
    n=(-u[1],u[0])
    plane=Plane((x0,y0),u,n)
    add=member(g,cid,cid+"有厚度的内隔墙","wall",level,state,refs,walk="obstacle")
    face=box(0,z-.012,le,top)
    for c,w,h in doors:
        ap=box(c-w*.5,z-.035,c+w*.5,z+h)
        face=face.difference(ap)
    add("wall",plane.extrude(face,-width*.5,width*.5))
    trim=member(g,cid+"-trim",cid+"门套和墙脚收边","trim",level,state,refs)
    skirting=face.intersection(box(0,z+.009,le,z+.092))
    trim("wood",plane.extrude(skirting,-width*.5-.02,-width*.5+.003))
    trim("wood",plane.extrude(skirting,width*.5-.003,width*.5+.022))
    for c,w,h in doors:
        outer=box(c-w/2-.056,z+.004,c+w/2+.056,z+h+.053)
        inner=box(c-w/2,z-.012,c+w/2,z+h)
        trim("wood",plane.extrude(outer.difference(inner),-width*.5-.035,width*.5+.034))
        # Include an actual hinge-side leaf, set open for the visit pose.
        a=plane.xyz(c-w/2+.054,z+.054,width*.57*swing)
        s=math.atan2(u[1],u[0])+(math.pi if swing<0 else 0)
        door=member(g,cid+f"-leaf-{round(c*100)}","开启的内部门扇、嵌板和把手","door",
                    level,state,refs,walk="obstacle")
        shape=eased(-.031,0,.031,w-.115,.0,h-.111,.015)
        door("wood",shift(shape,*a,angle=s))
        for i in range(2):
            door("wood_inset",shift(eased(-.037,.122,.037,w-.24,.31+i*h*.422,.72+i*h*.422,.014),*a,angle=s))
        door("metal",shift(rod([(-.06,w-.29,.953),(.071,w-.29,.953)],.017,14),*a,angle=s))
    return plane


def stairs(g):
    path={}
    for low,high,zb,zt in (("B1","L1",B1,L1),("L1","L2",L1,L2),("L2","L3",L2,L3)):
        identifier=low+"-"+high
        # Use equal half-flights and the double-length finished end landings.
        n=math.ceil((zt-zb)/.348)
        rise=(zt-zb)/(2*n)
        going=(LAND_N-LAND_S)/n
        mid=zb+n*rise
        a=member(g,"stair-"+identifier,identifier+"两跑实体梯阶、平台和梯梁","stair",low,
                 refs=("HS-05","HS-13"),walk="support",group="Stair")
        rail=member(g,"rail-"+identifier,identifier+"连续栏杆、扶手和端柱","railing",low,
                    refs=("HS-05","HS-13"),walk="obstacle",group="Stair")
        ps=[(STAIR_L,LAND_N+.34,zb)]
        for flight in (0,1):
            x=STAIR_L if flight==0 else STAIR_R
            line=[[],[]]
            for j in range(n):
                a0=LAND_N-going*(j+1) if flight==0 else LAND_S+j*going
                b0=a0+going
                z=zb+(j+1+n*flight)*rise
                a("stone",cube(x-.752,a0,x+.752,b0,z-.223,z))
                a("stone_cap",eased(x-.753,a0-.007 if not flight else b0-.057,x+.753,
                                      a0+.057 if not flight else b0+.007,z-.039,z,.009))
                ps.append((x,(a0+b0)/2,z))
                for k,dx in enumerate((-.664,.664)):
                    edge=x+dx
                    py=(a0+b0)/2
                    line[k].append((edge,py,z+.908))
                    if j%2==0 or j==n-1:
                        rail("metal",rod([(edge,py,z+.035),(edge,py,z+.902)],.018,12))
                        rail("metal",revolve(edge,py,[(z+.017,.034),(z+.032,.038),(z+.057,.024)],12))
                # Exposed side web bears onto the actual landing.
                yd=(a0+b0)/2
                a("plaster",cube(x-.748,a0,x-.613,b0,z-.327,z-.221))
                a("plaster",cube(x+.613,a0,x+.748,b0,z-.327,z-.221))
            for track in line:
                rail("stone_medium",rod(track,.035,11))
            if not flight:
                a("stone",cube(-9.775,LAND_S-1.19,-6.43,LAND_S+.015,mid-.235,mid))
                ps.extend([(STAIR_L,LAND_S-.58,mid),(STAIR_R,LAND_S-.58,mid)])
                rail("metal",rod([(-9.70,LAND_S-1.099,mid+.89),(-6.49,LAND_S-1.099,mid+.89)],.031,12))
                for x0 in np.linspace(-9.66,-6.48,12):
                    rail("metal",rod([(x0,LAND_S-1.099,mid+.035),(x0,LAND_S-1.099,mid+.891)],.017,12))
        ps.append((STAIR_R,LAND_N+.43,zt))
        path[(low,high)]=ps
    # Wrap the side and landing openings. Leave the plan's two finished landing passages free.
    for level,z in (("L1",L1),("L2",L2),("L3",L3)):
        for s,(a,b) in enumerate((((-9.822,-8.76),(-9.822,-4.32)),((-6.422,-4.32),(-6.422,-8.76)))):
            trim=member(g,f"{level}-shaft-edge-{s}",f"{level}梯井侧边压条","trim",level)
            trim("stone_medium",rod([(a[0],a[1],z-.012),(b[0],b[1],z-.012)],.036,9))
    return path


def lounge_chair():
    stand=[]
    for x in (-.206,.206):
        for y in (-.209,.208):
            x2=x*1.035; y2=y*1.047
            stand.append(rod([(x2,y2,.018),(x,y,.425)],.022,10))
        stand.append(eased(x-.020,-.208,x+.020,.220,.402,.447,.010))
        stand.append(rod([(x,.226,.400),(x,.295,.883)],.025,10))
        stand.append(rod([(x,-.192,.438),(x,-.178,.658)],.016,10))
        stand.append(eased(x-.031,-.214,x+.031,.253,.651,.711,.021))
    stand.append(eased(-.236,.228,.236,.304,.507,.919,.028))
    pads=[eased(-.203,-.242,.205,.227,.432,.514,.036),
          eased(-.191,.195,.194,.263,.568,.875,.034)]
    return merge(stand),merge(pads)


def chair(add,x,y,z,angle=0,seat_parts=None):
    wood,cloth=seat_parts or lounge_chair()
    add("wood",shift(wood,x,y,z,angle))
    add("fabric",shift(cloth,x,y,z,angle))


def table(add,x,y,z,w,d,h=.749,conference=False):
    add("white" if conference else "wood",
        eased(x-w/2,y-d/2,x+w/2,y+d/2,z+h-.066,z+h,.027))
    for a in (-1,1):
        for b in (-1,1):
            u=x+a*(w/2-.125);v=y+b*(d/2-.111)
            add("wood",eased(u-.028,v-.026,u+.029,v+.028,z+.010,z+h-.059,.015))
    for b in (-1,1):
        add("wood",eased(x-w/2+.10,y+b*(d/2-.10)-.020,x+w/2-.10,y+b*(d/2-.10)+.020,z+h-.155,z+h-.057,.014))


def bookcase(add,x,y,z,w=.96,depth=.34,height=1.75,book=True):
    for a in (-w/2,w/2-.038):
        add("wood",eased(x+a,y,x+a+.037,y+depth,z+.011,z+height,.011))
    add("wood",eased(x-w/2,y+depth-.024,x+w/2,y+depth,z+.025,z+height,.009))
    for k,h in enumerate((.105,height*.31,height*.57,height*.81,height-.037)):
        add("wood",eased(x-w/2,y,x+w/2,y+depth,z+h,z+h+.039,.008))
        if book and k<4:
            for j in range(9):
                t=x-w/2+.073+j*w*.091
                dh=.142+(j%4)*.023
                add("paper" if j%3 else "fabric",eased(t,y+.049,t+w*.070,y+.18+(j%3)*.033,z+h+.043,z+h+.043+dh,.006))


def sofa(add,x,y,z,w=1.65):
    for dx in (-w/2+.16,w/2-.16):
        for dy in (-.32,.32):
            add("wood_dark",eased(x+dx-.044,y+dy-.044,x+dx+.044,y+dy+.044,z+.013,z+.155,.011))
    add("fabric",eased(x-w/2,y-.44,x+w/2,y+.44,z+.14,z+.377,.066))
    add("fabric",eased(x-w/2,y+.25,x+w/2,y+.43,z+.251,z+.848,.069))
    for s in (-1,1):
        a=x+s*(w/2-.082)
        add("fabric",eased(a-.079,y-.404,a+.079,y+.379,z+.354,z+.620,.056))
    for k in range(3):
        dx=x-w*.30+k*w*.30
        add("white",eased(dx-w*.143,y-.344,dx+w*.143,y+.237,z+.373,z+.473,.042))
        add("fabric",eased(dx-w*.126,y+.095,dx+w*.126,y+.265,z+.474,z+.757,.043))


def storage_fixtures(g,key,level,z,name,use,xy,style,refs=ROOM_SOURCES):
    x,y=xy
    cid=key+"-group"
    add=member(g,cid,name+"内实体陈设","furniture",level,refs=refs,room=key,walk="obstacle")
    if style=="prep":
        for i in range(2):
            bookcase(add,x-.77+1.49*i,y+.86,z,1.20,.33,1.77,False)
            for a in range(2):
                for b in range(2):
                    u=x-.78+i*1.49+(a-.5)*.32
                    add("fabric",eased(u-.122,y+.925,u+.123,y+1.142,z+.18+b*.52,z+.35+b*.52,.017))
        table(add,x,y-.18,z,1.50,.71,.84)
        for j in range(2):
            a=x+(j-.5)*.41
            add("paper",eased(a-.161,y-.38,a+.161,y+.090,z+.84,z+.88,.013))
    elif style=="tea":
        table(add,x,y,z,1.55,.79,.69)
        sofa(add,x,y+.91,z,1.59)
        chair(add,x-.69,y-.73,z,.5)
        chair(add,x+.69,y-.73,z,-.5)
        for j in range(3):
            add("white",revolve(x+(j-1)*.35,y+.063,z_profile(z+.69,.048,.115),16))
    elif style=="meeting":
        table(add,x,y,z,1.85,.97,.77,True)
        piece=lounge_chair()
        for j in range(3):
            chair(add,x+(j-1)*.575,y-.73,z,math.pi,piece)
            chair(add,x+(j-1)*.575,y+.73,z,0.,piece)
        for j in (-1,0,1):
            u=x+j*.509
            add("paper",eased(u-.142,y-.12,u+.139,y+.092,z+.77,z+.792,.006))
        bookcase(add,x-1.28,min(y+1.33,-.89),z,1.01,.31,1.45)
    else:
        table(add,x,y,z,1.42,.70,.75)
        chair(add,x,y+.65,z,0)
        bookcase(add,x+.94,min(y+1.04,-.94),z,.91,.35,1.72)
        add("metal",eased(x+.143,y+.104,x+.495,y+.305,z+.751,z+.783,.007))
        add("metal",eased(x+.303,y+.181,x+.34,y+.228,z+.775,z+.998,.008))
        add("equipment",eased(x+.078,y+.203,x+.568,y+.251,z+.953,z+1.25,.012))
        add("white",eased(x-.58,y-.215,x-.30,y+.051,z+.751,z+.789,.007))
    g.room(key,level,name,use,"inferred",[cid])


def z_profile(z,r,h):
    return [(z+.002,r*.70),(z+.021,r*.83),(z+h*.81,r),(z+h,r*.96),
            (z+h+.003,r*.81),(z+.042,r*.62)]


def alumni(g):
    refs=("HS-14","HS-15")
    partition(g,"b1-north-east-core","B1",4.18,-.51,4.18,-10.84,B1,18.91,
              [(3.31,1.48,2.18),(7.31,1.34,2.18)],refs=refs)
    partition(g,"b1-north-west-core","B1",-4.18,-.51,-4.18,-12.73,B1,18.91,
              [(3.46,1.32,2.16),(9.40,1.22,2.16)],refs=refs)
    partition(g,"b1-stair-w","B1",-10.06,-3.44,-10.06,-8.96,B1,18.91,[(1.83,1.15,2.17)],swing=-1)
    partition(g,"b1-stair-e","B1",-6.393,-3.44,-6.393,-8.96,B1,18.91,[(.61,1.04,2.18)])
    partition(g,"b1-store-divider","B1",-13.66,-6.62,-10.15,-6.62,B1,18.91,[(2.42,1.01,2.13)])
    partition(g,"b1-tea-back","B1",-4.12,-12.30,6.11,-12.30,B1,18.91,
              [(4.70,2.36,2.22),(8.31,1.19,2.12)],refs=refs)
    partition(g,"b1-east-lounge-split","B1",6.39,-7.93,13.54,-7.93,B1,18.91,[(2.67,1.20,2.13)])
    partition(g,"b1-southern-office","B1",-4.61,-27.77,5.19,-28.23,B1,18.92,[(4.8,1.28,2.21)],refs=refs)
    g.room("b1-stair","B1","半地下内梯","stairwell","inferred")
    storage_fixtures(g,"b1-prep","B1",B1,"茶叙备品与后勤","service",(-12.18,-10.22),"prep",refs)
    storage_fixtures(g,"b1-stock","B1",B1,"北西物件保管","storage",(-12.06,-3.08),"prep",refs)
    storage_fixtures(g,"b1-meeting","B1",B1,"校友交流小室","meeting",(9.57,-2.62),"meeting",refs)
    storage_fixtures(g,"b1-staff","B1",B1,"登记与会务","office",(11.85,-10.12),"office",refs)
    storage_fixtures(g,"b1-depot","B1",B1,"展厅南端整理","office",(1.14,-31.75),"office",refs)
    cafe=member(g,"alumni-lounge-group","怀士校友之家沙发、木椅、临窗茶桌与图书","furniture","B1",
                 "photo_estimated",refs,room="b1-alumni",walk="obstacle")
    for i,x in enumerate((-2.73,2.78)):
        stations=(-2.15,-5.64,-9.87) if i==0 else (-2.15,-5.64)
        for y in stations:
            table(cafe,x,y,B1,.91,.64,.69)
            chair(cafe,x,y-.59,B1,math.pi)
            chair(cafe,x,y+.54,B1,0)
            cafe("white",revolve(x-.073,y-.06,z_profile(B1+.691,.034,.092),16))
        sofa(cafe,x,-11.11 if i==0 else -8.36,B1,1.47)
    for x in (-2.77,-1.48,1.75,2.94):
        bookcase(cafe,x,-.81,B1,1.13,.31,1.69)
    for y in (-4.11,-4.78,-5.45):
        cafe("wall",eased(-4.039,y-.266,-3.983,y+.266,B1+1.51,B1+1.96,.012))
        cafe("wood_dark",prism(box(-3.973,y-.21,-3.961,y+.21),B1+1.559,B1+1.907))
    g.room("b1-alumni","B1","怀士 · 校友之家会客","lounge","documented",["alumni-lounge-group"])
    bar=member(g,"alumni-counter","校友茶点吧台、玻璃推柜、小电器与器皿","equipment","B1",
                "photo_estimated",refs,room="b1-bar",walk="obstacle")
    bar("wood",eased(1.63,-10.01,3.83,-9.46,B1+.08,B1+.955,.031))
    bar("stone_cap",eased(1.59,-10.07,3.876,-9.421,B1+.955,B1+1.017,.022))
    for x in (1.654,2.41,3.12):
        bar("glass",eased(x,-9.524,x+.642,-9.499,B1+1.015,B1+1.426,.011))
        bar("metal",eased(x,-10.025,x+.020,-9.504,B1+1.017,B1+1.443,.005))
        bar("paper",eased(x+.07,-9.89,x+.4,-9.632,B1+1.055,B1+1.09,.008))
    bar("glass",eased(1.68,-10.012,3.799,-9.562,B1+1.418,B1+1.44,.008))
    bar("equipment",eased(3.18,-11.69,3.61,-11.35,B1+.78,B1+1.265,.021))
    bar("wood",eased(2.20,-11.83,3.69,-11.211,B1+.027,B1+.796,.025))
    for u in (2.30,2.42,2.56,2.68):
        bar("white",revolve(u,-11.42,z_profile(B1+.80,.045,.126),16))
    g.room("b1-bar","B1","茶点陈列及服务","reception","documented",["alumni-counter"])
    exhibit=member(g,"b1-exhibit-stands","南一层展览通用立屏、展龛、书册柜与壁挂屏","equipment","B1",
                   "photo_estimated",refs,room="b1-exhibition",walk="obstacle")
    for side in (-1,1):
        for j in range(3):
            x=.28+side*1.65
            y=-16.40-j*2.62
            exhibit("white",eased(x-.16,y-.58,x+.16,y+.58,B1+.013,B1+.079,.019))
            exhibit("white",eased(x-.043,y-.482,x+.039,y+.482,B1+.079,B1+1.92,.014))
            for z in (B1+.55,B1+.69,B1+1.46,B1+1.64):
                exhibit("stone_medium",cube(x-.063,y-.352,x-.040,y+.271,z,z+.032))
        for j in range(2):
            x=side*4.21
            y=-21.9-2.70*j
            table(exhibit,x,y,B1,.74,1.25,.80)
            exhibit("glass",eased(x-.343,y-.56,x+.341,y+.556,B1+1.08,B1+1.102,.009))
            exhibit("paper",eased(x-.24,y-.315,x+.224,y+.295,B1+.824,B1+.873,.013))
        y=-25.43
        x=side*4.21
        exhibit("equipment",eased(x-.082,y-.55,x+.079,y+.53,B1+1.174,B1+1.854,.022))
    g.room("b1-exhibition","B1","南一层校史展览","exhibition","documented",["b1-exhibit-stands"])
    ceiling=member(g,"b1-light-coffers","南一层展廊灯槽、筒灯和白柱","ceiling","B1",
                   "photo_estimated",refs)
    for side in (-1,1):
        for y in (-16.04,-21.03,-26.04):
            x=.35+side*3.62
            ceiling("white",eased(x-.20,y-.20,x+.20,y+.20,B1,L1-.215,.022))
            ceiling("white",eased(x-.242,y-.242,x+.242,y+.242,B1+.006,B1+.122,.017))
        for y in (-17.88,-22.85):
            x=.29+side*2.57
            near=box(x-1.15,y-1.74,x+1.15,y+1.74)
            ceiling("wall",prism(near.difference(near.buffer(-.148,join_style=2)),L1-.347,L1-.231))
            for y0 in (y-1.32,y,y+1.32):
                ceiling("fixture_light",revolve(x,y0,[(L1-.343,.092),(L1-.33,.092),(L1-.286,.083)],20))


def brick_barrel(g):
    add=member(g,"l1-brick-barrel","实心砖拱、放射券石及门廊双层收边","ceiling","L1",
               "photo_estimated",("HS-08","HS-12"),walk="obstacle")
    spring=L1+2.33
    rise=2.
    hw=2.50
    frame=Plane((0,-8.82),(1.,0.),(0.,1.))
    ylen=2.31

    def profile(t0,t1,r):
        return [( (hw+r)*math.cos(t),spring+(rise+r)*math.sin(t)) for t in np.linspace(t0,t1,8)]

    ring=Polygon(profile(0,math.pi,.257)+profile(math.pi,0,0.))
    add("mortar",frame.extrude(ring,0,ylen))
    for row in range(11):
        a=row*ylen/11+.005
        b=(row+1)*ylen/11-.006
        for k in range(32):
            t0=(k+.014)*math.pi/32
            t1=(k+1-.013)*math.pi/32
            add("brick",frame.extrude(Polygon(profile(t0,t1,.082)+profile(t1,t0,-.021)),a,b))
    trim=member(g,"l1-brick-barrel-horn","拱缘厚带、柱头和收分台阶","trim","L1",
                "photo_estimated",("HS-08","HS-12"),walk="obstacle")
    trim("stone_cap",frame.extrude(Polygon(profile(0,math.pi,.184)+profile(math.pi,0,-.038)),-.075,.033))
    trim("stone",frame.extrude(Polygon(profile(0,math.pi,.22)+profile(math.pi,0,.19)),ylen-.023,ylen+.072))
    for x in (-2.73,2.73):
        pier=member(g,f"arch-pier-{x}","砖拱支柱、柱脚、柱头叠层","column","L1",
                    "photo_estimated",("HS-08","HS-12"),walk="obstacle")
        for a,b,d,m in ((0,.16,.345,"stone"),(.16,2.06,.26,"mortar"),(2.06,2.16,.302,"stone"),
                        (2.16,2.23,.329,"stone"),(2.23,2.33,.382,"stone_cap")):
            pier(m,eased(x-d,-8.62-d,x+d,-7.04+d,L1+a,L1+b,.017))
    glass=member(g,"l1-arched-glass-screen","砖拱下三联玻璃隔扇、开启双门及钟","door","L1",
                 "photo_estimated",("HS-08","HS-12"),walk="obstacle")
    root=-6.58
    frame=Plane((0,root),(1,0),(0,-1))
    for x in (-2.49,-1.15,1.15,2.49):
        top=spring+.84 if abs(x)<2 else spring
        glass("wood",frame.block(x-.036,L1+.012,x+.036,top,.009,.125))
    for side in (-1,1):
        a,b=sorted((side*1.16,side*2.49))
        pane=ell_arch((a+b)/2,(b-a)/2,L1+.10,L1+2.35,.42,30)
        glass("wood",frame.extrude(pane.difference(pane.buffer(-.049)),.011,.133))
        glass("glass",frame.extrude(pane.buffer(-.049),.061,.08))
        for h in (L1+.93,L1+1.91):
            glass("wood",frame.block(a,h,b,h+.041,.054,.129))
        p=side*1.097
        glass("wood",eased(p-.034,root-1.048,p+.034,root-.058,L1+.035,L1+2.36,.014))
        glass("glass",eased(p-.036,root-.956,p+.036,root-.133,L1+.84,L1+2.267,.005))
        for y in (root-.99,root-.081):
            glass("wood",eased(p-.043,y-.046,p+.043,y+.048,L1+.843,L1+2.318,.007))
    center=ell_arch(0,1.15,L1+2.421,L1+2.75,.86,42)
    glass("wood",frame.extrude(center.difference(center.buffer(-.047)),.017,.122))
    glass("glass",frame.extrude(center.buffer(-.047),.058,.084))
    glass("wood",frame.block(-.022,L1+2.42,.022,L1+3.567,.040,.121))
    c=(0,L1+3.908)
    disc=Point(*c).buffer(.151,quad_segs=24)
    glass("plaster",frame.extrude(disc,.018,.047))
    glass("wood",frame.extrude(disc.difference(disc.buffer(-.013)),.010,.053))
    for a,b in (((0,L1+3.908),(0,L1+4.005)),((0,L1+3.908),(.071,L1+3.875))):
        glass("wood_dark",rod([frame.xyz(*a,.014),frame.xyz(*b,.014)],.006,8))


def chandelier(add,center,z,span):
    x,y=center
    add("stone_cap",revolve(x,y,[(z-.21,.112),(z-.13,.112),(z-.06,.235),(z+.003,.235)],24))
    add("metal",rod([(x,y,z-.692),(x,y,z-.158)],.027,14))
    for h,r in ((z-.72,span*.22),(z-.946,span*.52),(z-1.11,span*.44),
                (z-1.279,span*.27),(z-1.444,span*.074)):
        add("metal",revolve(x,y,[(h-.013,r),(h+.015,r)],32))
        count=max(10,round(r*38))
        for p in np.linspace(0,math.tau,count,endpoint=False):
            a=x+r*.932*math.cos(p);b=y+r*.932*math.sin(p)
            add("fixture_light",oval(a,b,h-.065,.026,.025,.057,11,7))
    for i in range(18):
        a=i*math.tau/18
        add("metal",rod([(x+r*math.cos(a),y+r*math.sin(a),z+dz)
                         for r,dz in ((.054,-.56),(span*.22,-.72),(span*.52,-.946),
                                    (span*.42,-1.106),(span*.269,-1.26),(.027,-1.43))],.013,9))


def stage(g,outline):
    src=("HS-09","HS-10","HS-11")
    cx=.31
    front=-28.18
    z=L1+.62
    p=box(-4.65,-32.10,5.07,front).intersection(outline.buffer(-.255))
    add=member(g,"l1-stage-deck","木舞台、内支承、前板和独立台阶","stage","L1",
               "photo_estimated",src,room="l1-hall",walk="support")
    add("wood",prism(p,L1-.019,z-.049))
    add("wood_inset",prism(p,z-.049,z))
    for j in range(37):
        u=-4.58+j*.25
        clips=p.intersection(box(u,front-.072,u+.241,front+.012))
        add("wood",prism(clips,z-.032,z+.003))
    trip=[]
    for s in (-1,1):
        x=cx+s*3.73
        for j in range(4):
            a=-27.03-j*.286
            b=a-.286
            h=L1+(j+1)*.155
            add("wood",cube(x-.586,b,x+.586,a,L1-.024,h))
            add("wood_inset",eased(x-.59,a-.063,x+.591,a+.014,h-.032,h,.012))
            if s==1:
                trip.append((x,(a+b)/2,h))
    equipment=member(g,"l1-led-screen","6.4 × 3.3 米场馆配置屏体","equipment","L1",
                     "documented",src,room="l1-hall",walk="obstacle")
    wall_y=-31.50
    wall=Plane((cx,wall_y),(1,0),(0,-1))
    surround=member(g,"l1-screen-backing","影像定尺的约8.35米舞台背板","equipment","L1",
                    "photo_estimated",src,room="l1-hall",walk="obstacle")
    surround("equipment",wall.block(-4.175,z+.02,4.175,z+3.70,0,.081))
    surround("wood_dark",wall.block(-3.236,z+.193,3.236,z+3.545,-.054,.011))
    # Its own frame is placed against the backing. The screen surface has the
    # actual declared size and maintains the depth of the trim and service gap.
    equipment("screen",wall.block(-3.20,z+.22,3.20,z+3.52,-.072,-.039))
    for s in (-1,1):
        equipment("metal",wall.block(s*3.184-.016,z+.226,s*3.184+.017,z+3.515,-.081,-.07))
    grille=member(g,"l1-stage-vent","台口风栅金属框与真实平行叶片","equipment","L1",
                  "photo_estimated",src,room="l1-hall")
    grille("wood_dark",eased(cx-.84,front+.008,cx+.84,front+.040,L1+.151,L1+.381,.019))
    for k in range(7):
        t=L1+.177+k*.027
        grille("wood",eased(cx-.793,front+.034,cx+.793,front+.052,t,t+.011,.006))
    podium=member(g,"l1-podium-and-mics","木讲台、讲台麦、无线麦及设备台","equipment","L1",
                  "photo_estimated",src,room="l1-hall",walk="obstacle")
    n=-3.40;y=-29.53
    podium("wood_dark",eased(n-.372,y-.287,n+.371,y+.301,z+.012,z+.125,.037))
    rings=[]
    for X,Y,H in ((.26,.23,.11),(.287,.249,.784),(.364,.263,.990)):
        rings.append([(n+a,y+b,z+H) for a,b in ((-X,-Y),(X,-Y),(X,Y),(-X,Y))])
    podium("wood",loft(rings))
    podium("wood",eased(n-.479,y-.319,n+.468,y+.341,z+.985,z+1.083,.035))
    podium("metal",rod([(n+.176,y-.101,z+1.078),(n+.176,y-.101,z+1.282),
                        (n+.114,y+.101,z+1.366)],.012,12))
    podium("equipment",rod([(n+.114,y+.100,z+1.366),(n+.087,y+.15,z+1.385)],.026,14))
    podium("stone_medium",rod([(n,y+.283,z+.873),(n,y+.369,z+.873)],.125,28))
    # An actual console with a computer and a set of radio microphones sits to the side.
    table(podium,4.82,-25.15,L1,.88,.54,.74,True)
    podium("equipment",eased(4.50,-25.27,4.710,-25.04,L1+.748,L1+1.029,.013))
    podium("metal",eased(4.747,-25.32,4.87,-25.166,L1+.75,L1+.79,.009))
    for i in range(4):
        x=4.825+i*.076
        podium("equipment",rod([(x,-25.17,L1+.792),(x,-25.024,L1+.792)],.016,12))
        podium("metal",rod([(x,-25.028,L1+.792),(x,-24.983,L1+.793)],.021,14))
    speakers=member(g,"l1-stage-av","左右线阵音箱、挂钩、灯轨、射灯和散热百叶","equipment","L1",
                     "photo_estimated",("HS-09","HS-10","HS-11"),room="l1-hall",walk="obstacle")
    for s in (-1,1):
        x=s*4.56+.31
        top=L1+4.55
        for j in range(4):
            z0=top-.24*(j+1)
            y=-26.58+.024*j
            speakers("equipment",eased(x-.267,y-.170,x+.266,y+.171,z0,z0+.222,.023))
            speakers("wood_dark",eased(x-.249,y+.165,x+.246,y+.195,z0+.024,z0+.194,.021))
            for n in range(9):
                v=x-.224+n*.050
                speakers("metal",cube(v-.005,y+.190,v+.006,y+.200,z0+.035,z0+.190))
        speakers("metal",rod([(x-.226,-26.61,top),(x-.226,-26.61,top+.42)],.017,11))
        speakers("metal",rod([(x+.226,-26.61,top),(x+.226,-26.61,top+.42)],.017,11))
        for j in range(6):
            y=-19.54-j*.523
            speakers("metal",rod([(x,y,top+.295),(x,y,top+.09)],.014,10))
            speakers("equipment",rod([(x,y,top+.102),(x-s*.162,y-.129,top-.111)],.089,16))
            speakers("fixture_light",rod([(x-s*.156,y-.123,top-.106),(x-s*.180,y-.145,top-.132)],.074,18))
        speakers("metal",rod([(x,-19.46,top+.29),(x,-22.33,top+.29)],.027,13))
    return [(cx, -26.58,L1),(cx+3.73,-26.58,L1),
            *trip,(cx+3.73,front-.39,z),(cx,front-.68,z)]


def auditorium(g,outline):
    sources=("HS-08","HS-09","HS-10","HS-11")
    seats=member(g,"l1-auditorium-250","250 把配置独椅的实体骨架、扶手、软垫与靠背","furniture","L1",
                 "photo_estimated",sources,room="l1-hall",walk="obstacle")
    parts = lounge_chair()
    count=0
    for row in range(18):
        y=-10.052-row*.85
        for s in (-1,1):
            for j in range(7):
                x=.26+s*(.918+.535*j)
                if row==17 and j==6:
                    continue
                chair(seats,x,y,L1,0.,parts)
                count+=1
    if count!=250:
        raise AssertionError(count)
    trim=member(g,"l1-hall-columns","两列方柱、分层柱头及下部护脚","column","L1",
                "photo_estimated",sources,walk="obstacle")
    for s in (-1,1):
        for y in (-14.639,-23.05):
            x=.31+s*4.99
            for z0,z1,r,mat in ((L1,L1+.20,.264,"stone"),(L1+.20,L1+4.63,.18,"stone_cap"),
                                 (L1+4.63,L1+4.73,.217,"stone"),(L1+4.73,L1+4.86,.244,"white"),
                                 (L1+4.86,L1+4.990,.268,"stone_cap")):
                trim(mat,eased(x-r,y-r,x+r,y+r,z0,z1,.018))
    curtains=member(g,"l1-hall-curtains","左右拱窗帘布多道真褶、帘盒和杆环","fixture","L1",
                    "photo_estimated",sources,room="l1-hall",walk="obstacle")
    for side in (-1,1):
        x=.31+side*5.055
        for y in (-12.24,-15.78,-18.14,-20.73,-23.51,-26.24):
            width=1.11
            r=[]
            for i in range(30):
                f=i/29
                v=y-width/2+width*f
                u=x-side*(.038+.057*(.5-.5*math.cos(f*math.tau*7.2)))
                r.append((u,v,L1+.051+.028*math.sin(f*math.pi)))
            high=[(a+side*.027,b,L1+4.122) for a,b,z in r]
            F=[(n,n+1,n+31,n+30) for n in range(29)]
            if side==-1:
                F=[row[::-1] for row in F]
            curtains("fabric", (r+high,F),True)
            curtains("wood",eased(x-.106,y-.73,x+.107,y+.72,L1+4.09,L1+4.23,.015))
            curtains("metal",rod([(x,y-.69,L1+4.105),(x,y+.685,L1+4.105)],.024,12))
            for v in np.linspace(y-.52,y+.52,7):
                curtains("metal",rod([(x,v,L1+4.070),(x-side*.036,v,L1+4.124)],.010,9))
    coffers=member(g,"l1-hall-coffer","礼堂盘格顶面、入槽线条、灯和吊灯","ceiling","L1",
                   "photo_estimated",sources,walk="obstacle")
    z=L1+5.292
    center=.31
    # The gallery-side roof is not the main acoustic ceiling. Build a separate tray
    # and put its lighting inside the actual cavity.
    central=box(center-3.63,-30.42,center+3.63,-8.87)
    cloth=box(-6.05,-32.35,6.30,-8.77).intersection(outline.buffer(-.43))
    coffers("white",prism(central,z-.021,z+.075))
    coffers("plaster",prism(cloth.difference(central),z-.439,z-.339))
    for rate0,rate1,md in ((.32,.12,"white"),(.12,.052,"stone"),(.051,.016,"stone_medium")):
        a=central.difference(central.buffer(-rate0,join_style=2)).difference(
                    central.difference(central.buffer(-rate1,join_style=2)))
        coffers(md,prism(a,z-rate0-.052,z-rate1-.036))
    for x in (-3.139,3.748):
        for y in np.linspace(-29.7,-9.67,23):
            qs=box(x-.263,y-.307,x+.268,y+.305)
            coffers("wood",prism(qs.difference(qs.buffer(-.024)),z-.107,z-.076))
            coffers("fixture_light",revolve(x,y,[(z-.164,.084),(z-.143,.09),(z-.088,.107)],18))
    for y in (-30.06,-9.244):
        for x in np.linspace(-2.70,3.33,8):
            coffers("wood",prism(box(x-.29,y-.288,x+.289,y+.284).difference(
                box(x-.264,y-.262,x+.263,y+.258)),z-.109,z-.075))
            coffers("fixture_light",revolve(x,y,[(z-.172,.075),(z-.145,.089),(z-.062,.101)],18))
    for x in (-4.44,5.07):
        for y in (-11.65,-16.90,-22.10,-27.40):
            qs=box(x-.408,y-.751,x+.403,y+.760)
            coffers("white",prism(qs.difference(qs.buffer(-.066,join_style=2)),z-.494,z-.442))
            coffers("fixture_light",revolve(x,y,[(z-.56,.116),(z-.52,.145),(z-.457,.157)],21))
    for y in (-15.21,-22.31):
        chandelier(coffers,(center,y),z-.037,.85)
    path=stage(g,outline)
    g.room("l1-hall","L1","怀士堂小礼堂、主通道和会务台","assembly","documented",
           ["l1-auditorium-250","l1-stage-deck","l1-led-screen","l1-screen-backing","l1-stage-vent",
            "l1-podium-and-mics","l1-stage-av","l1-hall-curtains"])
    return path


def level_one(g,outline):
    z=L1
    Z=L2-.223
    brick_barrel(g)
    partition(g,"l1-main-east","L1",4.18,-.38,4.18,-8.37,z,Z,[(3.474,1.45,2.43)])
    partition(g,"l1-main-west","L1",-4.18,-.38,-4.18,-8.37,z,Z,[(3.474,1.48,2.43)])
    partition(g,"l1-stair-west","L1",-10.114,-3.08,-10.114,-8.96,z,Z,[(.823,1.11,2.29)])
    partition(g,"l1-stair-east","L1",-6.393,-3.08,-6.393,-8.96,z,Z,[(.837,1.20,2.32)])
    partition(g,"l1-west-waiting","L1",-13.64,-6.74,-10.18,-6.74,z,Z,[(2.27,1.32,2.32)])
    partition(g,"l1-east-wing","L1",10.117,-.45,10.117,-14.06,z,Z,
              [(3.45,1.37,2.30),(8.05,1.19,2.27)])
    partition(g,"l1-eastback","L1",6.43,-8.78,13.58,-8.78,z,Z,[(2.03,1.26,2.32)])
    partition(g,"l1-back-crosswest","L1",-13.59,-9.11,-6.33,-9.11,z,Z,[(4.74,1.17,2.26)])
    partition(g,"l1-back-eastern-hall","L1",6.17,-8.71,6.17,-14.54,z,Z,[(3.44,1.35,2.24)])
    partition(g,"l1-back-western-hall","L1",-5.134,-8.69,-5.134,-14.49,z,Z,[(3.65,1.39,2.31)])
    g.room("l1-stair","L1","首层楼梯与上下平台","stairwell","inferred")
    storage_fixtures(g,"l1-west","L1",z,"礼堂西侧接待等候","lounge",(-11.81,-3.0),"tea")
    storage_fixtures(g,"l1-west-prep","L1",z,"礼堂西翼备品间","service",(-11.23,-11.59),"prep")
    storage_fixtures(g,"l1-east-prep","L1",z,"东侧会议接待","meeting",(11.59,-11.46),"meeting")
    storage_fixtures(g,"l1-east","L1",z,"北东塔场务","office",(7.20,-6.17),"office")
    storage_fixtures(g,"l1-east-foyer-side","L1",z,"东翼来宾服务","lounge",(12.23,-3.26),"tea")
    add=member(g,"l1-foyer-furniture","北门厅排椅、告示陈列和访客准备台","furniture","L1",
               "inferred",("HS-06","HS-08","HS-10"),room="l1-foyer",walk="obstacle")
    for side in (-1,1):
        x=side*3.423
        for y in (-4.937,-5.513):
            chair(add,x,y,z,-math.pi*.5*side)
        add("wood",eased(x-.313,-2.999,x+.29,-2.417,z+.021,z+.87,.025))
        add("paper",eased(x-.255,-2.927,x+.236,-2.474,z+.87,z+.921,.013))
    g.room("l1-foyer","L1","主入口砖拱前访客门厅","reception","photo_estimated",["l1-foyer-furniture"])
    return auditorium(g,outline)


def upper(g):
    refs=("HS-02","HS-05","HS-07","HS-13")
    for level,z,label in (("L2",L2,"二层"),("L3",L3,"塔楼上层")):
        Z=z+(3.159 if level=="L2" else 4.77)
        partition(g,level+"-west-tower-front",level,-9.67,-2.895,-4.24,-2.895,z,Z,[(3.096,1.42,2.22)],refs=refs)
        partition(g,level+"-east-tower-front",level,4.29,-2.862,9.63,-2.862,z,Z,[(2.82,1.45,2.22)],refs=refs)
        # Side stair partitions begin behind the landing so the route can turn at grade.
        partition(g,level+"-shaft-e",level,-6.396,-4.71,-6.396,-9.01,z,Z,
                  [(.59,.99,2.15)] if level=="L2" else [],refs=refs)
        partition(g,level+"-east-room-south",level,4.68,-6.40,9.69,-6.40,z,Z,[(2.46,1.23,2.21)],refs=refs)
        if level=="L3":
            partition(g,"l3-bridge-north","L3",-4.18,-2.527,4.18,-2.527,z,28.654,[],refs=refs,width=.127)
            partition(g,"l3-bridge-south","L3",-4.18,-3.895,4.18,-3.895,z,28.689,[],refs=refs,width=.132)
            lid=member(g,"l3-bridge-ceiling","跨塔楼室内小连廊顶板","ceiling","L3",refs=refs,walk="obstacle")
            lid("plaster",cube(-4.20,-3.897,4.20,-2.50,28.649,28.718))
        else:
            # The rear edge of the middle volume opens to the lower roof perimeter; guard it.
            guard=member(g,"l2-rear-gallery-screen","二层中廊后墙、光窗与檐内封口","wall","L2",refs=refs,walk="obstacle")
            p=Plane((0,-6.58),(1,0),(0,1))
            plate=box(-4.18,z,4.18,27.45)
            for x in (-2.57,0,2.57):
                ap=box(x-.48,z+1.06,x+.48,z+2.27)
                plate=plate.difference(ap)
                guard("glass",p.extrude(ap,.036,.057))
                guard("wood",p.extrude(ap.difference(ap.buffer(-.051)),-.014,.083))
            guard("wall",p.extrude(plate,0,.18))
            for x in (-3.20,3.20):
                g.room("l2-terrace-"+("w" if x<0 else "e"),"L2",("西" if x<0 else "东")+"翼露台",
                       "circulation","documented")
        g.room(level.lower()+"-stair",level,label+"上层楼梯与落脚","stairwell","inferred")
        g.room(level.lower()+"-bridge",level,label+"塔间连廊","circulation","inferred")
        storage_fixtures(g,level.lower()+"-west-room",level,z,label+"西塔阅览与值班","office",(-7.58,-1.56),"office",refs)
        storage_fixtures(g,level.lower()+"-east-room",level,z,label+"东塔文献研习","meeting",(7.61,-1.65),"meeting",refs)
        storage_fixtures(g,level.lower()+"-east-depot",level,z,label+"东塔后段档案整理","storage",(7.54,-7.74),"prep",refs)
        if level=="L2":
            gallery=member(g,"l2-front-case","门廊上层历史小陈列、立屏和木质坐凳","furniture",
                           "L2","inferred",refs,room="l2-gallery",walk="obstacle")
            for x in (-2.46,2.46):
                table(gallery,x,-4.80,z,1.05,.66,.81)
                gallery("glass",eased(x-.474,-5.091,x+.472,-4.53,z+1.06,z+1.092,.012))
                for j in range(3):
                    gallery("paper",eased(x-.369+j*.21,-4.996,x-.188+j*.21,-4.65,z+.832,z+.869,.009))
            g.room("l2-gallery","L2","门廊上层校史小陈列","exhibition","inferred",["l2-front-case"])


def paths(g,north,rear,shaft,stage_pass):
    def route(name,level,positions,clearance=.18):
        return dict(id=name,level=level,points=[g.out(*p) for p in positions],clearance_m=clearance)
    foyer=[(0,-2.40,L1),(0,-3.855,L1),(0,-5.80,L1),(0,-6.59,L1),
           (0,-8.68,L1),(.26,-10.39,L1),(.26,-16.63,L1),(.26,-21.98,L1),
           (.26,-26.58,L1)]
    staff=[(0,-3.855,L1),(-3.83,-3.855,L1),(-4.45,-3.855,L1),
           (-6.28,-3.858,L1),(-6.71,-3.86,L1),(STAIR_L,LAND_N+.34,L1)]
    low=[(BACK_DOOR,-13.72,B1),(BACK_DOOR,-12.62,B1),(5.32,-12.62,B1),(.58,-12.62,B1),
         (.58,-12.42,B1),(.58,-11.68,B1),(.58,-7.53,B1),(.58,-3.968,B1),
         (-4.56,-3.968,B1),(-6.12,-3.968,B1),(-6.85,-3.965,B1),(STAIR_L,LAND_N+.34,B1)]
    # The same path runs through the main entrance, audience aisle and the side steps.
    l2out=[(STAIR_R,LAND_N+.43,L2),(-6.04,-3.60,L2),(-4.62,-3.55,L2),
           (-4.09,-3.56,L2),(0,-3.56,L2),(4.0,-3.50,L2),(4.56,-3.48,L2),(7.28,-3.51,L2)]
    l3out=[(STAIR_R,LAND_N+.43,L3),(-6.12,-3.67,L3),(-4.62,-3.53,L3),
           (-4.11,-3.54,L3),(0,-3.53,L3),(4.12,-3.53,L3),(4.54,-3.50,L3),(7.17,-3.52,L3)]
    l3start=[(STAIR_R,LAND_N+.43,L2),(-8.14,-3.907,L2),(STAIR_L,LAND_N+.34,L2)]
    return [
        route("north-porch-to-hall-and-stage","L1",north+foyer+stage_pass,.18),
        route("south-alumni-entry-and-basement-stair","B1",rear+low,.14),
        route("alumni-up-to-entrance-level","L1",shaft[("B1","L1")],.15),
        route("entrance-to-west-stair","L1",staff,.16),
        route("entrance-to-upper-gallery","L2",shaft[("L1","L2")]+l2out,.15),
        route("upper-west-tower-to-east-tower","L3",l3start+shaft[("L2","L3")]+l3out,.15),
        route("south-exhibition-centre","B1",[(.58,-13.80,B1),(.55,-17.57,B1),(.55,-25.74,B1)],.18),
    ]
