"""Editable interior, implemented stairs and clearance paths."""

import math

from blackstone_exterior import B1,E1,E3,F1,F2,F3,NORTH_X,NORTH_Z,OCT_CENTER,octagon
from blackstone_geometry import Face,MeshBuffer,Port,basic_rails
from blackstone_roof_site import carve


SOURCE=("BS-FUND","BS-ROOM18")
LEVELS={"B1":B1,"F1":F1,"F2":F2,"F3":F3}


def tiled(m, rects, holes, z, thickness, wood=False, cut=None):
    for x0,x1,y0,y1 in rects:
        xedges={x0,x1}
        yedges={y0,y1}
        for a,b,c,d in holes:
            xedges.update(v for v in (a,b) if x0<v<x1)
            yedges.update(v for v in (c,d) if y0<v<y1)
        if wood:
            pitch=.21
            yedges.update(y0+pitch*j for j in range(1,math.ceil((y1-y0)/pitch)) if y0+pitch*j<y1)
            xedges.update(x0+1.18*j for j in range(1,math.ceil((x1-x0)/1.18)) if x0+1.18*j<x1)
        sx=sorted(xedges)
        sy=sorted(yedges)
        for i,(a,b) in enumerate(zip(sx,sx[1:])):
            for j,(c,d) in enumerate(zip(sy,sy[1:])):
                q=(a+b)*.5
                r=(c+d)*.5
                if any(k<q<l and o<r<p for k,l,o,p in holes):
                    continue
                material=("floor" if (i+j)%4 else "floor_alt") if wood else "lining"
                for poly in carve([(a,c),(b,c),(b,d),(a,d)],cut):
                    m.prism(poly,z-thickness,z,material)


def slabs(builder):
    plan=[(-8.59,-.41,-9.999,2.6),(-8.59,8.59,2.6,9.997)]
    tower=[(-8.575,-1.573,2.83,9.992)]
    hole_for_storage=[(-3.36,-1.985,-7.72,-3.3)]
    hole_for_stair=[(-4.956,-2.141,4.318,8.646)]
    layer={
        "B1": ([(-8.28,-.733,-9.66,-2.84)],[],None,.149),
        "F1": (plan,[*hole_for_storage,(-6.859,-4.955,8.33,10.035)],None,.204),
        "F2": (plan,[*hole_for_stair,(-8.69,-5.61,-2.53,.62)],octagon(1.673),.211),
        "F3": (tower,hole_for_stair,None,.207),
    }
    for floor,(rect,holes,cut,depth) in layer.items():
        box=MeshBuffer()
        tiled(box,rect,holes,LEVELS[floor],depth,wood=floor!="B1",cut=cut)
        if floor=="F1":
            box.prism(octagon(1.674),F1-.205,F1,"lining")
        builder.emit("BS-F-"+floor,"楼板与踏步开孔 "+floor,box,"floor",SOURCE,"inferred",floor,"support")


def divider(builder,key,level,points,max_z,door_centers=(),sill=None,z0=None):
    start,end=points
    face=Face(start,end)
    z=LEVELS[level] if z0 is None else z0
    depth=.13 if level!="B1" else .18
    apertures=[Port(a-w*.5,a+w*.5,z if sill is None else sill,z+2.120,0) for a,w in door_centers]
    wall=face.wall(z,max_z,depth,apertures)
    wall.colors=["plaster"]*len(wall.colors)
    skirting=MeshBuffer()
    a=0.
    for aperture in [*sorted(apertures,key=lambda item:item.left),Port(face.length,face.length,z,z)]:
        limit=min(aperture.left,face.length)
        if limit>a+1e-4:
            for d,end in ((-.019,.002),(depth-.002,depth+.019)):
                face.band(skirting,a,limit,z+.010,z+.102,d,end,"panelling")
                face.band(skirting,a,limit,z+.098,z+.122,d-.002,end+.002,"lining")
        a=max(a,aperture.right)
    for p in apertures:
        for v in (p.left,p.right):
            face.band(skirting,v-.048,v+.048,p.bottom,p.head+.049,-.033,depth+.031,"panelling")
            face.band(skirting,v-.064,v+.064,p.bottom,p.head+.058,-.043,-.024,"lining")
        face.band(skirting,p.left,p.right,p.head-.006,p.head+.071,-.042,depth+.026,"panelling")
        # The raised hinge face faces the functional room, leaves held wide open.
        hinge=p.left+.048
        length=min(.79,p.right-p.left-.105)
        edge_bottom=z+.012
        leaf=MeshBuffer()
        leaf.box(.003,length,.013,.081,edge_bottom,p.head-.042,"panelling")
        for s in (.17,1.09):
            leaf.box(.075,length-.069,.066,.086,z+s,z+s+.596,"lining")
        center=length-.105
        leaf.tube([(center,.13,z+1.032),(center+.072,.15,z+1.036)],.021,"stone_light",10)
        skirting.merge(leaf,lambda x,y,h:face.p(hinge-y,h,.086+x))
    builder.emit(key,"室内厚墙 "+key,wall,"wall",SOURCE,"inferred",level,"obstacle")
    if skirting.faces:
        builder.emit(key+"-finish","独立门套与踢脚 "+key,skirting,"door",SOURCE,"inferred",level)


def partitions(builder):
    # Plan offsets align the wall inner face with the floor-opening coordinates.
    z1,z2,z3=F2-.206,27.61,30.02
    divider(builder,"BS-I-W-F1a","F1",((-3.47,-9.61),(-3.47,-2.74)),z1,[(4.16,1.14)])
    divider(builder,"BS-I-W-F1b","F1",((-8.22,-2.744),(-3.33,-2.744)),z1,[(2.638,1.425)])
    divider(builder,"BS-I-W-F1c","F1",((-8.22,1.32),(-3.33,1.32)),z1,[(2.26,1.20)])
    divider(builder,"BS-I-W-F1d","F1",((-8.218,4.23),(-4.94,4.23)),z1,[(1.38,.98)])
    divider(builder,"BS-I-N-F1a","F1",((-1.99,4.79),(8.24,4.79)),z1,[(2.16,1.10),(5.74,1.023),(8.94,1.051)])
    divider(builder,"BS-I-N-F1b","F1",((2.31,4.91),(2.31,9.66)),z1)
    divider(builder,"BS-I-N-F1c","F1",((5.43,4.91),(5.43,9.66)),z1)
    divider(builder,"BS-I-N-vest-w","F1",((-6.86,8.42),(-6.86,9.66)),z1,z0=NORTH_Z)
    divider(builder,"BS-I-N-vest-e","F1",((-4.947,9.66),(-4.947,8.61)),z1,z0=NORTH_Z)

    divider(builder,"BS-I-W-F2a","F2",((-3.47,-9.66),(-3.47,-2.70)),z2,[(1.84,1.10),(5.73,1.09)])
    divider(builder,"BS-I-W-F2b","F2",((-8.23,-6.93),(-3.35,-6.93)),z2)
    divider(builder,"BS-I-W-F2c","F2",((-8.23,-2.72),(-3.50,-2.72)),z2)
    divider(builder,"BS-I-W-F2d","F2",((-8.23,1.19),(-3.33,1.19)),z2,[(2.22,1.25)])
    divider(builder,"BS-I-W-F2e","F2",((-8.22,4.23),(-4.95,4.23)),z2,[(1.48,1.03)])
    divider(builder,"BS-I-N-F2a","F2",((-1.99,4.79),(8.20,4.79)),z2,[(1.33,1.08),(4.82,1.035),(8.04,1.14)])
    divider(builder,"BS-I-N-F2b","F2",((1.36,4.91),(1.36,9.66)),z2)
    divider(builder,"BS-I-N-F2c","F2",((4.46,4.91),(4.46,9.66)),z2)

    divider(builder,"BS-I-Q-F3a","F3",((-5.11,2.86),(-5.11,9.67)),z3,[(.998,1.00)])
    divider(builder,"BS-I-Q-F3b","F3",((-8.22,7.49),(-5.23,7.49)),z3,[(1.46,.91)])
    divider(builder,"BS-I-Q-F3c","F3",((-5.11,8.652),(-1.93,8.652)),z3)

    # Raised site grade isolates the independent basement room boundary.
    for key,a,b in (
        ("west",(-8.30,-2.831),(-8.30,-9.70)),
        ("south",(-8.30,-9.71),(-.71,-9.71)),
        ("east",(-.722,-9.69),(-.722,-2.83)),
        ("north",(-.712,-2.82),(-8.30,-2.82)),
    ):
        divider(builder,"BS-I-B-wall-"+key,"B1",(a,b),F1-.20)
    divider(builder,"BS-I-B-center","B1",((-5.24,-9.49),(-5.24,-2.961)),F1-.20,[(4.29,1.08)])


def step_boxes(mesh,x0,x1,y0,y1,z0,z1,n,reverse=False):
    stride=(y1-y0)/n
    delta=(z1-z0)/n
    points=[]
    for j in range(n):
        y=(y1-(j+1)*stride) if reverse else (y0+j*stride)
        z=z0+(j+1)*delta
        mesh.box(x0,x1,y,y+stride,max(z0-.091,z-.191),z-.058,"lining")
        mesh.box(x0-.012,x1+.012,y-.011,y+stride+.011,z-.062,z,"floor")
        front=(y+stride+.010 if reverse else y-.010)
        mesh.tube([(x0+.006,front,z-.013),(x1-.006,front,z-.013)],.017,"panelling",9)
        points.append(((x0+x1)*.5,y+stride*.5,z))
    for x in (x0+.111,x1-.111):
        start,end=(y1,y0) if reverse else (y0,y1)
        mesh.tube([(x,start,z0-.043),(x,end,z1-.153)],.048,"panelling",11)
    return points


def diagonal_rail(m,x,y1,y2,z0,z1,n=13):
    knots=[]
    for i in range(n):
        t=i/(n-1)
        yy=y1+(y2-y1)*t
        z=z0+(z1-z0)*t
        m.lathe(x,yy,[(z-.016,.017),(z+.052,.027),(z+.116,.014),(z+.9,.013)],"iron",9)
        knots.append((x,yy,z+.903))
    m.tube(knots,.032,"frame",11)


def stairs(builder):
    routes={}
    # Two flights share one generous landing and repeat through the corner tower.
    for level,lower,upper,top in (("F1",F1,F2,"F2"),("F2",F2,F3,"F3")):
        slab,rails=MeshBuffer(),MeshBuffer()
        mid=(lower+upper)*.5
        slab.box(-4.929,-2.184,7.395,8.605,mid-.185,mid,"floor")
        a=step_boxes(slab,-4.84,-3.69,4.32,7.41,lower,mid,9)
        b=step_boxes(slab,-3.46,-2.259,4.32,7.41,mid,upper,9,True)
        diagonal_rail(rails,-4.807,4.45,7.45,lower+.055,mid,16)
        diagonal_rail(rails,-3.71,4.48,7.44,lower+.07,mid,14)
        diagonal_rail(rails,-3.442,7.36,4.39,mid+.085,upper,15)
        diagonal_rail(rails,-2.293,7.37,4.39,mid+.07,upper,14)
        basic_rails(rails,(-4.82,8.57),(-2.22,8.57),mid)
        prefix="BS-ST-"+level
        builder.emit(prefix,"西北民居折梯 "+level+" 至 "+top,slab,"stair",SOURCE,"inferred",level,"support")
        builder.emit(prefix+"-rail","实木扶手和独立铸铁细栏 "+level,rails,"rail",SOURCE,"inferred",level,"obstacle")
        routes[top]=[(-4.27,4.02,lower),*a,(-4.27,7.89,mid),(-2.86,7.89,mid),*b,(-2.86,4.111,upper)]

    # Additional basement and northern-split entry stairs.
    slab,rail=MeshBuffer(),MeshBuffer()
    b1=step_boxes(slab,-3.271,-2.064,-7.695,-3.315,B1,F1,16)
    diagonal_rail(rail,-3.229,-7.55,-3.40,B1+.10,F1,17)
    diagonal_rail(rail,-2.105,-7.55,-3.40,B1+.10,F1,17)
    builder.emit("BS-ST-B1","地下室备品梯",slab,"stair",SOURCE,"inferred","B1","support")
    builder.emit("BS-ST-B1-rail","地下室备品梯扶栏",rail,"rail",SOURCE,"inferred","B1","obstacle")
    routes["B1"]=[(-2.67,-3.10,F1),*reversed(b1),(-2.67,-8.38,B1),(-4.02,-8.38,B1)]

    entry=MeshBuffer()
    entry.box(-6.842,-4.956,9.518,10.012,NORTH_Z-.17,NORTH_Z,"stone_light")
    n=step_boxes(entry,-6.836,-4.975,8.321,9.527,NORTH_Z,F1,4,reverse=True)
    builder.emit("BS-ST-N-release","北侧门独立短前室与内过渡踏板",entry,"stair",("BS-WGB-N","BS-ROADS21"),
                 "inferred","F1","support")
    routes["north"]=[(NORTH_X,9.724,NORTH_Z),*n,(NORTH_X,8.179,F1),(NORTH_X,7.84,F1)]
    # Gallery-edge guard stops at the opening's plane but does not trap the corridor.
    guard=MeshBuffer()
    basic_rails(guard,(-5.597,-2.515),(-5.597,.606),F2,.943,.136)
    basic_rails(guard,(-8.268,-2.519),(-5.594,-2.519),F2,.943,.136)
    basic_rails(guard,(-8.268,.612),(-5.594,.612),F2,.943,.136)
    builder.emit("BS-F2-gallery-rail","西门挑空回廊的实扶手",guard,"rail",SOURCE,"inferred","F2","obstacle")
    routes["spiral"]=spiral(builder)
    return routes


def spiral(builder):
    cx,cy=OCT_CENTER
    a=math.radians(-12)
    n=18
    rise=(F2-F1)/n
    stair,metal=MeshBuffer(),MeshBuffer()
    route=[]
    for i in range(n):
        start=a+i*math.tau/n
        finish=start+math.tau/n
        z=F1+(i+1)*rise
        radii=[1.487 if i!=n-1 else 1.55,.09]
        a0=[(cx+radii[0]*math.cos(start+(finish-start)*j/8),
             cy+radii[0]*math.sin(start+(finish-start)*j/8)) for j in range(9)]
        inner=[(cx+radii[1]*math.cos(start+(finish-start)*j/8),
                cy+radii[1]*math.sin(start+(finish-start)*j/8)) for j in range(8,-1,-1)]
        stair.prism(a0+inner,z-.066,z,"iron")
        for j in range(1,14):
            d=.13+j*.087
            span=.0135
            u=start+.056
            v=finish-.045
            arc=[(cx+d*math.cos(u),cy+d*math.sin(u),z+.009),
                 (cx+d*math.cos(v),cy+d*math.sin(v),z+.009)]
            metal.tube(arc,span,"frame",8)
        r=1.08
        beta=(start+finish)*.5
        route.append((cx+r*math.cos(beta),cy+r*math.sin(beta),z))
        if i not in {0,17}:
            for theta in (start+.048,(start+finish)*.5):
                xy=(cx+1.425*math.cos(theta),cy+1.425*math.sin(theta))
                rail_z=F1+(theta-a)/math.tau*(F2-F1)+.944
                metal.lathe(*xy,[(z-.07,.026),(z+.025,.032),(z+.127,.016),(rail_z,.014)],"iron",9)
        # An actual band of cast triangular webs follows the underside.
        if i%2==0:
            theta=(start+finish)*.5
            x=cx+1.36*math.cos(theta)
            y=cy+1.36*math.sin(theta)
            metal.tube([(cx+.106*math.cos(theta),cy+.106*math.sin(theta),z-.196),(x,y,z-.045)],.020,"iron",9)
    top_rail=[]
    lower=[]
    for i in range(79):
        t=.087+.833*i/78
        theta=a+math.tau*t
        z=F1+t*n*rise+.948
        top_rail.append((cx+1.437*math.cos(theta),cy+1.437*math.sin(theta),z))
        lower.append((cx+1.442*math.cos(theta),cy+1.442*math.sin(theta),z-.681))
    metal.tube(top_rail,.036,"frame",14)
    metal.tube(lower,.020,"iron",11)
    metal.lathe(cx,cy,[(F1-.054,.099),(F1+.024,.142),(F1+.15,.101),
                       (F2+.80,.101),(F2+.935,.125),(F2+.992,.052)],"iron",22)
    landing=MeshBuffer()
    end_y=OCT_CENTER[1]-.218
    landing.box(cx+1.01,cx+1.721,end_y-.285,end_y+.30,F2-.087,F2,"floor")
    landing.box(cx+1.64,cx+1.927,cy-.602,cy+.602,F2-.147,F2,"stone")
    builder.emit("BS-ST-spiral","真实扇面铸铁旋梯踏板",stair,"stair",("BS-ROOM18",),
                 "photo_estimated","F1","support")
    builder.emit("BS-ST-spiral-detail","铁芯、连续握杆、踏步铸件与三角支撑",metal,"rail",("BS-ROOM18",),
                 "photo_estimated","F1")
    builder.emit("BS-ST-spiral-landing","多边塔二层门槛和踏步实接",landing,"floor",("BS-ROOM18","BS-WGB-ROOF"),
                 "inferred","F2","support")
    return [(cx+2.011,cy-.133,F1),(cx+1.299,cy-.145,F1),*route,
            (cx+1.48,end_y,F2),(cx+2.06,end_y,F2)]


ROOMS=[
    ("B1-stock","B1","地下室备件库","storage",(-8.05,-5.37,-9.51,-3.11)),
    ("B1-utility","B1","设备与洗消支持间","service",(-5.1,-.87,-9.48,-3.14)),
    ("F1-foyer","F1","西门高拱门厅","reception",(-8.24,-3.36,-2.66,1.27)),
    ("F1-salon","F1","西翼接待会见厅","reception",(-8.24,-3.55,-9.54,-2.85)),
    ("F1-side","F1","会谈小室和茶歇陈设","meeting",(-8.24,-3.37,1.47,4.10)),
    ("F1-office","F1","北面候客与值事间","office",(-8.20,-5.00,4.39,8.25)),
    ("F1-conference","F1","北翼小型会议室","meeting",(-1.98,2.19,4.93,9.61)),
    ("F1-pantry","F1","茶水备餐间","service",(2.45,5.28,4.93,9.61)),
    ("F1-restroom","F1","接待层卫生间","washroom",(5.57,8.18,4.93,9.61)),
    ("F1-hall","F1","西门至北翼走廊","corridor",(-3.36,-.79,-2.79,4.68)),
    ("F2-room1","F2","二层西南客房一","lodging",(-8.2,-3.57,-9.58,-7.07)),
    ("F2-room2","F2","二层西翼客房二","lodging",(-6.241,-3.57,-6.75,-2.87)),
    ("F2-room3","F2","二层北翼客房三","lodging",(-1.87,1.24,4.94,9.66)),
    ("F2-room4","F2","二层北翼客房四","lodging",(1.51,4.35,4.94,9.66)),
    ("F2-vault","F2","北翼拱顶休憩室","exhibition",(4.64,8.20,4.95,9.67)),
    ("F2-gallery","F2","西侧挑空回廊","circulation",(-5.57,-3.55,-2.48,1.15)),
    ("F2-reading","F2","西翼读书和等候小室","reception",(-8.22,-3.42,1.39,4.05)),
    ("F2-wait","F2","方塔二层翼侧等候座","reception",(-8.21,-5.02,4.37,9.59)),
    ("F3-room5","F3","三层方塔候选套房","lodging",(-8.19,-5.26,3.06,7.33)),
    ("F3-lobby","F3","方塔局部储物前室","service",(-8.19,-5.25,7.63,9.54)),
    ("F3-circulation","F3","方塔梯口走廊","corridor",(-4.95,-1.91,3.13,4.17)),
]


def mark_rooms(builder):
    for rid,lev,name,use,rect in ROOMS:
        builder.room(rid,lev,name,use,rect,"inferred")


def room_vault_and_ceilings(builder):
    barrel=MeshBuffer()
    a,b=4.62,7.33
    center=6.93
    radius=2.0
    spring=26.714
    # Real nested rings of wedge-faced masonry. The radius and rise follow
    # approximately four metres by two metres in the interview.
    for i in range(31):
        a0=.001+i*math.pi/31
        a1=(i+1)*math.pi/31-.001
        contour=[(center+radius*math.cos(a0),spring+radius*math.sin(a0)),
                 (center+(radius+.138)*math.cos(a0),spring+(radius+.138)*math.sin(a0)),
                 (center+(radius+.138)*math.cos(a1),spring+(radius+.138)*math.sin(a1)),
                 (center+radius*math.cos(a1),spring+radius*math.sin(a1))]
        for j in range(9):
            x0=a+(b-a)*j/9
            x1=a+(b-a)*(j+1)/9-.003
            barrel.prism(contour,x0,x1,["brick","brick","alt"][i%3],matrix=lambda y,z,x:(x,y,z))
    for y in (center-radius,center+radius):
        barrel.box(a-.03,b+.013,y-.09,y+.091,spring-.108,spring+.033,"stone_light")
    builder.emit("BS-F2-vault","有厚度的砖券屋内顶",barrel,"ceiling",("BS-ROOM18",),
                 "photo_estimated","F2",room="F2-vault")
    bearing=MeshBuffer()
    for y,positions in ((center-radius,(4.72,6.84,7.254)),(center+radius,(4.72,6.353,7.254))):
        for xy in positions:
            bearing.box(xy-.085,xy+.085,y-.072,y+.073,F2+.096,spring-.059,"brick")
            for z,left,right in ((F2,.104,.101),(F2+.064,.108,.105),(spring-.098,.103,.102)):
                bearing.box(xy-left,xy+right,y-.105,y+.104,z,z+.068,"stone_light")
            for i in range(21):
                h=F2+.152+i*.069
                if h+.008<spring-.1:
                    bearing.box(xy-.084,xy+.084,y-.073,y+.073,h,h+.003,"stone_light")
        bearing.box(a-.03,b+.018,y-.091,y+.092,spring-.095,spring-.036,"lining")
    builder.emit("BS-F2-vault-bearings","拱顶两侧托座与实际落地砖垛",bearing,"wall",("BS-ROOM18","BS-FUND"),
                 "inferred","F2","obstacle",room="F2-vault")

    # Plaster ceiling portions on each wing with raised cove strips.
    for lev,z,areas in [
        ("F2",27.478,[(-8.20,-6.37,-9.65,-7.05),(-5.49,-.69,-2.47,3.8),(-8.21,-5.23,1.36,9.62),
                       (-1.91,4.38,4.91,9.64),(7.39,8.18,5.06,9.61)]),
        ("F3",30.025,[(-8.21,-5.28,3.06,9.64),(-4.9,-2.17,3.07,4.19)]),
    ]:
        m=MeshBuffer()
        for x0,x1,y0,y1 in areas:
            m.box(x0,x1,y0,y1,z-.101,z+.027,"plaster")
            for y in (y0+.07,y1-.07):
                m.box(x0+.015,x1-.011,y-.046,y+.046,z-.143,z-.097,"ivory")
            for x in (x0+.068,x1-.067):
                m.box(x-.046,x+.046,y0+.066,y1-.066,z-.143,z-.097,"ivory")
        builder.emit("BS-CF-"+lev,"实厚抹灰顶棚与檐口线 "+lev,m,"ceiling",SOURCE,"inferred",lev,group="Ceilings")


def path_records(builder,w_site,n_site,routes):
    # The stored feet follow actual tread stations before each platform.
    west=w_site+[(-8.42,-1.,F1),(-7.79,-1.,F1),(-6.62,-1.,F1),(-5.18,-1.,F1),(-4.65,-1.48,F1)]
    west_sal=west+[(-5.55,-1.86,F1),(-5.55,-3.01,F1),(-5.56,-3.83,F1)]
    north=n_site+routes["north"]
    a=routes["F2"]
    b=routes["F3"]
    start=[(-3.03,3.20,F1),(-4.26,3.75,F1)]
    builder.path("west_entry_reception","F1",west_sal,.15)
    builder.path("north_entry","F1",north,.12)
    builder.path("west_to_basement","B1",[(-3.02,-1.25,F1),(-2.78,-2.18,F1),*routes["B1"]],.12)
    builder.path("main_stairs_F2","F2",start+a+[(-2.863,3.84,F2),(-1.67,3.78,F2),(-.664,3.94,F2),(1.08,3.94,F2)],.12)
    builder.path("main_stairs_F3","F3",[(-1.93,3.81,F2),(-4.25,3.85,F2),*b,
                                        (-2.84,3.68,F3),(-3.67,3.733,F3),(-4.745,3.81,F3),
                                        (-5.65,3.855,F3),(-5.73,4.571,F3)],.12)
    builder.path("small_octagon_spiral","F2",routes["spiral"],.10)
    builder.path("room_1_door_and_bedside","F2",[(-2.70,-7.939,F2),(-4.24,-7.939,F2),(-5.707,-7.929,F2),
                                                (-5.707,-7.51,F2),(-7.03,-7.51,F2)],.155)
    builder.path("room_2_door_and_bedside","F2",[(-2.70,-3.93,F2),(-3.867,-3.93,F2),(-3.867,-4.87,F2)],.16)
    builder.path("room_3_door_and_bedside","F2",[(-.66,4.13,F2),(-.66,5.32,F2),(-.386,5.94,F2),(-.386,7.204,F2),
                                                (.858,7.204,F2),(.858,8.724,F2)],.16)
    builder.path("room_4_door_and_bedside","F2",[(2.828,4.11,F2),(2.828,5.38,F2),(2.895,5.96,F2),(2.895,7.207,F2),
                                                (4.004,7.207,F2),(4.004,8.728,F2)],.151)
    builder.path("room_5_door_bedside_and_rear_door","F3",[(-4.715,3.858,F3),(-5.537,3.858,F3),
                            (-5.537,5.854,F3),(-5.537,6.922,F3),(-6.757,6.922,F3),(-6.757,7.767,F3)],.156)
