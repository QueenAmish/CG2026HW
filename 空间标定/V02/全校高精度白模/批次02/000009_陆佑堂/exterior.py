"""Masonry elevations, open galleries and a continuous gable-and-hip roof."""

import math

import numpy as np
from shapely.geometry import Point, Polygon, box

from design import (A, B, CREST, FACADE_SOURCES, INNER_X, INNER_Y, L1, L2, L3, L4, L5,
                    MAX_EAVE, PITCH_X, PITCH_Y, ROOF_X, ROOF_Y, WALL_THICK)
from kit import Plane, brick_pattern, cube, cut_panel, eased, ell_arch, loft, oval, revolve, rod


def member(g, key, description, role, state="photo_estimated", refs=FACADE_SOURCES,
           group="Exterior", walk=None):
    return g.component(key, description, role, "", group, state, refs, walk=walk)


def outline_window(u, width, bottom, top):
    return box(u - .5*width, bottom, u + .5*width, top)


def frame_window(add, frame, aperture, thick, rows=3, cols=3, round_head=False):
    u0, z0, u1, z1 = aperture.bounds
    inside = aperture.buffer(-.077, join_style=2)
    rebate = aperture.intersection(aperture.buffer(-.167, join_style=2).buffer(.129, join_style=2))
    add("reveal", frame.extrude(aperture.difference(rebate), .041, .206))
    add("joinery", frame.extrude(aperture.difference(inside), .087, .31))
    add("glazing", frame.extrude(inside, .203, .223))
    for u in np.linspace(u0, u1, cols+1)[1:-1]:
        add("joinery", frame.extrude(inside.intersection(box(u-.025, z0, u+.025, z1)), .180, .249))
    levels = list(np.linspace(z0, z1 - (.21 if round_head else 0.), rows+1))[1:-1]
    for z in levels:
        add("joinery", frame.extrude(inside.intersection(box(u0, z-.023, u1, z+.023)), .181, .249))
    add("stone", frame.block(u0-.119, z0-.075, u1+.119, z0-.013, -.084, thick-.09))


def arch_detail(frame, add, u, half, low, spring, rise):
    outer_half = half+.151
    outer_rise = rise+.148
    for k in range(33):
        a = math.pi*(k/33+.002)
        b = math.pi*((k+1)/33-.002)
        upper = [(u+outer_half*math.cos(t),spring+outer_rise*math.sin(t)) for t in np.linspace(a,b,7)]
        lower = [(u+half*math.cos(t),spring+rise*math.sin(t)) for t in np.linspace(b,a,7)]
        add("brick", frame.extrude(Polygon(upper+lower), -.029, .009))
    for side in (-1,1):
        u0,u1=sorted((u+side*half,u+side*outer_half))
        count=math.ceil((spring-low)/.102)
        for i in range(count):
            z0=low+(spring-low)*i/count
            z1=low+(spring-low)*(i+1)/count
            add("brick",frame.block(u0,z0+.004,u1,z1-.004,-.023,.003))


def lower(g):
    faces = (("east", Plane(( A, 0),(0,1),(-1,0)), B-WALL_THICK, 5),
             ("west", Plane((-A, 0),(0,-1),(1,0)), B-WALL_THICK, 5),
             ("north",Plane((0, B),(1,0),(0,-1)),A,11),
             ("south",Plane((0,-B),(-1,0),(0,1)),A,11))
    for ident,frame,edge,count in faces:
        state = "photo_estimated" if ident in {"east","north"} else "inferred"
        refs = ("LY-03","LY-12","LY-14") if ident=="east" else FACADE_SOURCES
        wall = member(g,"lower-wall-"+ident,ident+"｜下层砖墙、券洞和回边","wall",state,refs,walk="obstacle")
        panel = box(-edge,L1-.024,edge,L3-.073)
        plinth = member(g,"plinth-"+ident,ident+"｜分段接地石墙脚","foundation","inferred",("LY-01","LY-03"),walk="obstacle")
        cut_panel(frame,box(-edge,13.58,edge,L1-.025),[],WALL_THICK,plinth,"mortar",
                  (L1-.025,.29,.66,.009,.017,"stone"))
        details = member(g,"openings-"+ident,ident+"｜砖券和窗框分格","window",state,refs,walk="obstacle")
        apertures=[]
        treatments=[]
        us=np.arange(count)-(count-1)/2
        for j,u in enumerate(us*(3.085 if count==5 else 3.43)):
            if count==5:
                is_door=ident=="east" and j==2
                half=1.248 if is_door else (.96 if j in (1,3) else .98)
                z0=L1-.028 if is_door else L1+.76
                spring=L1+(1.83 if is_door else 1.76)
                rise=1.217 if is_door else .80
                ap=ell_arch(u,half,z0,spring,rise,54)
                apertures.append(ap)
                treatments.append((ap,True,4,is_door))
                arch_detail(frame,details,u,half,max(z0,L1+.023),spring,rise)
            else:
                ap=outline_window(u,1.53 if j not in (0,count-1) else 1.30,L1+.83,L2-.54)
                apertures.append(ap)
                treatments.append((ap,False,3,False))
            z2=outline_window(u,2.29 if count==5 else 1.99,L2+.294,L3-.40)
            apertures.append(z2)
            treatments.append((z2,False,4,False))
        cut_panel(frame,panel,apertures,WALL_THICK,wall,"mortar",(L1,.086,.234,.006,.010,"brick"))
        for ap,arched,n_col,door in treatments:
            if not door:
                frame_window(details,frame,ap,WALL_THICK,3,n_col,arched)
        for height,h,front in ((L1-.08,.078,-.084),(L2-.049,.126,-.048),(L3-.218,.16,-.13)):
            details("stone",frame.block(-edge-.047,height,edge+.047,height+h,front,.019))
        if ident=="east":
            entry_shutters(g,frame)
        if ident in ("east","west"):
            # Dress the exposed end faces of the adjoining long side plinth,
            # using the same courses where the structural wall sides touch.
            for s in (-1,1):
                u0,u1=sorted((s*(edge-.015),s*B))
                return_shape=box(u0,13.585,u1,L1-.025)
                brick_pattern(plinth,frame,return_shape,L1-.025,.29,.66,.009,.017,"stone")
                details("stone",frame.block(u0,L1-.08,u1,L1-.002,-.083,.014))


def entry_shutters(g,frame):
    add=member(g,"east-open-portal","东门砖券内压框与开启的成对门扇","door",
               "photo_estimated",("LY-03","LY-12","LY-14"),walk="obstacle")
    for sign in (-1,1):
        u0,u1=sorted((sign*1.191,sign*1.242))
        add("metal",frame.block(u0,L1+.015,u1,L1+1.86,.121,.205))
        y=sign*1.18
        x=A-1.08
        add("joinery",eased(x,y-.04,A-.18,y+.04,L1+.04,L1+2.29,.015))
        for a in (x+.066,A-.242):
            add("stone",eased(a-.049,y-.058,a+.048,y+.058,L1+.06,L1+2.265,.011))
        for k in range(3):
            a=x+.142+k*.244
            add("glass_matte",eased(a,y-.054,a+.18,y+.054,L1+.76,L1+2.165,.011))
        add("metal",rod([(x+.067,y+.051,L1+1.02),(x+.067,y-.071,L1+1.02)],.018,12))
    # The visible head plaque has its own real raised perimeter and rendered lettering.
    add("bronze",frame.block(-.743,L1+3.10,.743,L1+3.48,-.058,-.013))
    for u in (-.704,.704):
        for z in (L1+3.123,L1+3.45):
            x,y,_=frame.xyz(u,z,-.065)
            add("bronze",oval(x,y,z,.019,.018,.019,12,7),True)
    for side in (-1,1):
        center=side*(1.733 if side>0 else 1.756)
        add("pale_bronze",frame.block(center-.23,L1+1.378,center+.23,L1+2.011,-.061,-.022))
        for q in range(6):
            a=L1+1.49+q*.063
            add("bronze",frame.block(center-.179,a,center+.179-(q%3)*.028,a+.012,-.064,-.061))
    add("stone",frame.block(-4.70,L1+2.14,-4.353,L1+2.35,-.054,.008))


def gallery_bands(g):
    sides = [("east",Plane((A-.064,0),(0,1),(-1,0)), B, 5),
             ("west",Plane((-A+.064,0),(0,-1),(1,0)), B, 5),
             ("south",Plane((0,-B+.064),(-1,0),(0,1)), A, 11),
             ("north",Plane((0,B-.064),(1,0),(0,-1)), A, 11)]
    inside = [Plane((INNER_X,0),(0,1),(-1,0)),Plane((-INNER_X,0),(0,-1),(1,0)),
              Plane((0,-INNER_Y),(-1,0),(0,1)),Plane((0,INNER_Y),(1,0),(0,-1))]
    for (ident,outer,side,count),inner in zip(sides,inside):
        state="photo_estimated" if ident in {"east","north"} else "inferred"
        use_width = INNER_Y-.22 if count==5 else INNER_X
        m=member(g,"upper-room-wall-"+ident,ident+"｜退进外廊后墙及跨层洞口","wall",state,walk="obstacle")
        details=member(g,"gallery-detail-"+ident,ident+"｜石栏、跨层木柱、额枋和檐椽","railing",state,walk="obstacle")
        boxes=member(g,"gallery-windows-"+ident,ident+"｜外廊内分格窗扇","window",state,walk="obstacle")
        marks=np.linspace(-side+.205,side-.205,count+1)
        centers=(marks[:-1]+marks[1:])*.5
        frame_half=.207 if count==5 else .187
        for i,u in enumerate(marks):
            if ident in ("east","west") and i in (0,count):
                continue
            for lo,hi,over,mat in ((L3,L3+.225,.092,"stone"),(L3+.225,L3+.345,.042,"stone"),
                                   (L3+.345,L5+.092,0.,"painted"),(L5-.102,L5+.101,.094,"wood")):
                details(mat,outer.block(u-frame_half-over,lo,u+frame_half+over,hi,-.175-over,.194+over))
            for gz in (L4,L5):
                knee=Polygon([(u-.558,gz-.145),(u-.223,gz-.729),
                              (u+.223,gz-.729),(u+.558,gz-.145)])
                details("wood",outer.extrude(knee,-.238,-.151))
        for z in (L3,L4):
            color="stone" if z==L3 else "stone_light"
            for x0,x1 in zip(marks[:-1],marks[1:]):
                begin,end=x0+frame_half-.013,x1-frame_half+.013
                details(color,outer.block(begin,z+.028,end,z+.136,-.096,.09))
                details(color,outer.block(begin,z+.302,end,z+.395,-.085,.084))
                details(color,outer.block(begin,z+.571,end,z+.652,-.098,.098))
                details("stone_light",outer.block(begin,z+.892,end,z+.996,-.123,.114))
                for i,u in enumerate(np.linspace(begin+.067,end-.067,6)):
                    post=.074 if i in (0,5) else .041
                    details(color,outer.block(u-post,z+.12,u+post,z+.908,-.082,.083))
                    if i in (0,5):
                        details("stone_light",outer.block(u-post-.024,z+.977,u+post+.024,z+1.075,-.14,.129))
                # The L3 rail sits on the visible projecting deck band.
                details("stone",outer.block(begin-.009,z-.295,end+.012,z-.040,-.26,.20))
            if z==L3:
                for u in marks:
                    base=Polygon([(-.46,z-.864),(.28,z-.864),(.28,z-.167),(-.015,z-.167)])
                    run=Plane(outer.xyz(u,0)[:2],outer.d,outer.u)
                    details("stone",run.extrude(base,-.19,.19))
        for v,(low,high) in enumerate(((L3,L4),(L4,L5)),3):
            openings=[]
            for j,u in enumerate(centers):
                width=min(1.93,2*(use_width-abs(u)-.14))
                if width<.83:
                    continue
                can_exit = j==len(centers)//2 and ident in ("east","south")
                ap=outline_window(u,width,low-.019 if can_exit else low+.612,high-.598)
                openings.append(ap)
                if not can_exit:
                    frame_window(boxes,inner,ap,.36,3,4,False)
                else:
                    for sign in (-1,1):
                        mid=u+sign*width*.5
                        boxes("joinery",inner.block(mid-.04,low+.008,mid+.04,high-.596,.013,.256))
                    boxes("joinery",inner.block(u-width*.5,high-.688,u+width*.5,high-.597,.024,.247))
                    top=high-.597
                    leaf_floor=low+.018
                    transom=min(top-.084,low+2.201)
                    if top-transom>.151:
                        boxes("glazing",inner.block(u-width*.5+.049,transom+.044,u+width*.5-.049,top-.053,.102,.126))
                        boxes("wood",inner.block(u-width*.5,transom-.002,u+width*.5,transom+.047,.063,.174))
                    for side_sign in (-1,1):
                        u_mid=u+side_sign*(width*.5-.077)
                        p0,p1=sorted((u_mid-.029,u_mid+.029))
                        boxes("wood",inner.block(p0,leaf_floor,p1,transom,.246,.876))
                        boxes("glass_matte",inner.block(p0-.008,leaf_floor+.444,p1+.008,transom-.142,.289,.816))
            cut_panel(inner,box(-use_width,low-.023,use_width,high-.083),openings,.365,m,"wall")
            for u in marks:
                if abs(u)>use_width-.2:
                    continue
                m("painted",inner.block(u-.119,low+.018,u+.119,high-.062,-.035,.012))
        for z0 in (L4-.228,L5-.128):
            details("painted",outer.block(-side,z0,side,z0+.177,-.203,.22))
            details("wood",outer.block(-side,z0+.176,side,z0+.237,-.197,.184))
        if ident=="north":
            plaque(g,outer)


def plaque(g,frame):
    add=member(g,"north-eaves-plaque","北檐木匾、边框及上下横额","trim",
               "photo_estimated",("LY-03","LY-04"))
    zm=28.295
    add("wood",frame.block(-1.67,zm-.365,1.67,zm+.365,-.266,-.031))
    outline=box(-1.68,zm-.387,1.68,zm+.387)
    add("stone_light",frame.extrude(outline.difference(outline.buffer(-.116,join_style=2)),-.281,-.245))
    for z in (zm-.452,zm+.445):
        add("painted",frame.block(-1.83,z-.045,1.83,z+.046,-.304,-.192))
    for e in (-1,1):
        for i in range(4):
            t = frame.xyz(e*(1.55+i*.062),zm+(.28 if i%2 else -.28),-.288)
            add("wood",oval(*t,.042,.025,.049,16,9),True)


def rise(v):
    """An eave with a softer toe and increasing slope uphill."""
    t = max(0.,min(1.,abs(v)/ROOF_Y))
    return MAX_EAVE+(CREST-.27-MAX_EAVE)*(.44*(1-t)+.56*(1-t)**1.75)


def roof_corner(x,v):
    h = max(0.,(abs(x)-PITCH_X)/(ROOF_X-PITCH_X))
    w = max(0.,(abs(v)-PITCH_Y)/(ROOF_Y-PITCH_Y))
    return .61*(min(h,1.0)*min(w,1.0))**1.76


def long_roof(v,x):
    return (x,v,rise(v)+roof_corner(x,v))


def end_roof(x,v):
    t = (abs(x)-PITCH_X)/(ROOF_X-PITCH_X)
    return (x,v,rise(PITCH_Y+(ROOF_Y-PITCH_Y)*t)+roof_corner(x,v))


def x_extent(v):
    q=max(0.,(abs(v)-PITCH_Y)/(ROOF_Y-PITCH_Y))
    return PITCH_X+(ROOF_X-PITCH_X)*q


def y_extent(x):
    q=(abs(x)-PITCH_X)/(ROOF_X-PITCH_X)
    return PITCH_Y+(ROOF_Y-PITCH_Y)*q


def roof_shell(rows):
    """Thick panel made from a structured series of shared edges."""
    n=len(rows[0])
    m=len(rows)
    top=[p for row in rows for p in row]
    k=len(top)
    vertices=top+[(x,y,z-.165) for x,y,z in top]
    faces=[]
    for i in range(m-1):
        for j in range(n-1):
            f=(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j)
            a,b,c=(vertices[s] for s in f[:3])
            upright=((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))>0
            f=f if upright else f[::-1]
            faces.extend((f,tuple(v+k for v in f[::-1])))
    edges=list(range(n))+[i*n+n-1 for i in range(1,m)]+[(m-1)*n+j for j in range(n-2,-1,-1)]+[i*n for i in range(m-2,0,-1)]
    a,b,c=(vertices[i] for i in (edges[0],edges[1],edges[n]))
    upright=((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))>0
    if not upright:
        edges.reverse()
    faces.extend((i,j,j+k,i+k) for i,j in zip(edges,edges[1:]+edges[:1]))
    return vertices,faces


def roof_tile(add, surface, a,b,cross0,cross1,edge=False):
    if b-a<.009 or cross1-cross0<.055:
        return
    rows=[]
    for shift,boost in ((0,.026),(.43,.033),(1,.064 if edge else .042)):
        v=a+(b-a)*shift
        shape=[]
        for u in np.linspace(0.,1.,9):
            u0=cross0+(cross1-cross0)*u
            x,y,z=surface(v,u0)
            conv=.056*math.sin(u*math.pi)**1.55
            shape.append((x,y,z+boost+conv))
        rows.append(shape)
    add("tile",roof_shell(rows),True)


def tiles(add,surface,range_down,shape,increments):
    stations=sorted(set([*np.linspace(*range_down,increments),*shape]))
    for j,(a,b) in enumerate(zip(stations,stations[1:])):
        a+=.011
        if b-a<.035:
            continue
        end=min(surface.extent(a),surface.extent(b))-.075
        count=math.ceil(end/.31)
        for i in range(-count,count):
            u0=max(i*.310+.012,-end)
            u1=min((i+1)*.310-.012,end)
            roof_tile(add,surface,a,b,u0,u1,edge=j==len(stations)-2)


def roof(g):
    b0,b1=PITCH_Y,ROOF_Y
    caps=member(g,"roof-closed-surfaces","歇山主瓦坡与转入耳坡的实体板","roof",
                "photo_estimated",("LY-03","LY-04","LY-06","LY-07"),group="Roof",walk="obstacle")
    cover=member(g,"roof-tile-fields","四坡独立瓦垄、浅筒弧及坡段搭压","tile",group="Roof")
    fascia=member(g,"roof-eave-and-ridges","四边瓦口、檐椽、戗脊、正脊和端饰","trim",group="Roof")
    gable=member(g,"roof-gable-structure","东西山花墙、檐口支架与五层透光窗","wall",
                "photo_estimated",("LY-03","LY-06"),group="Roof",walk="obstacle")
    js=np.concatenate((np.linspace(0,b0,22)[:-1],np.linspace(b0,b1,19)))
    for side in (-1,1):
        def main(d,u):
            return long_roof(side*d,u)
        main.extent=x_extent
        caps("roof_shell",roof_shell([[main(v,x) for x in np.linspace(-x_extent(v),x_extent(v),72)] for v in js]))
        tiles(cover,main,(0,b1),(b0,),28)
        def flank(x,v):
            return end_roof(side*x,v)
        flank.extent=y_extent
        caps("roof_shell",roof_shell([[flank(x,v) for v in np.linspace(-y_extent(x),y_extent(x),37)]
                                    for x in np.linspace(PITCH_X,ROOF_X,19)]))
        tiles(cover,flank,(PITCH_X,ROOF_X),(),15)
        # Continuous timber/fascia runs and regularly spaced round rafter ends.
        for pts in ([main(b1,x) for x in np.linspace(-ROOF_X,ROOF_X,81)],
                    [flank(ROOF_X,v) for v in np.linspace(-ROOF_Y,ROOF_Y,63)]):
            for dz,r,mat in ((-.146,.108,"painted"),(-.053,.096,"wood"),
                             (.019,.084,"roof_trim"),(.091,.068,"roof_trim")):
                fascia(mat,rod([(x,v,z+dz) for x,v,z in pts],r,10),True)
        for x in np.arange(-ROOF_X+.18,ROOF_X,.312):
            a=main(b1,x)
            b=main(b1-.56,x)
            fascia("wood",rod([(a[0],a[1],a[2]-.205),(b[0],b[1],b[2]-.237)],.048,10),True)
        for v in np.arange(-ROOF_Y+.18,ROOF_Y,.315):
            a=flank(ROOF_X,v)
            b=flank(ROOF_X-.46,v)
            fascia("wood",rod([(a[0],a[1],a[2]-.198),(b[0],b[1],b[2]-.232)],.048,10),True)
        for away in (-1,1):
            hip=[main(v,away*x_extent(v)) for v in np.linspace(b0,b1,39)]
            fascia("roof_trim",rod([(x,v,z+.154) for x,v,z in hip],.121,12),True)
            for t in (.53,.69,.85,.96):
                k=round(t*(len(hip)-1))
                x,v,z=hip[k]
                ornament(fascia,x,v,z+.15,.70+.22*t)
        # A restrained pair documents the photograph-scale hanging detail.
        x,v,z=flank(ROOF_X-.13,side*(ROOF_Y-.45))
        fascia("metal",rod([(x,v,z-.04),(x,v,z-.24)],.022,12))
        fascia("roof_trim",revolve(x,v,[(z-.47,.115),(z-.42,.102),(z-.30,.069),(z-.239,.053)],22),True)
        eave_interior(gable,side)
    fascia("roof_trim",rod([(x,0,CREST-.138+.09*(abs(x)/PITCH_X)**10)
                            for x in np.linspace(-PITCH_X,PITCH_X,92)],.155,14),True)
    fascia("roof_trim",rod([(x,0,CREST-.338) for x in np.linspace(-PITCH_X,PITCH_X,92)],.103,12),True)
    for side in (-1,1):
        ornament(fascia,side*(PITCH_X-.15),0,CREST-.149,1.10)


def ornament(add,x,y,z,s):
    for dz,r,h in ((.065,.125,.067),(.144,.12,.13),(.252,.089,.115),(.344,.058,.064)):
        add("roof_trim",oval(x,y,z+dz*s,r*s,r*.70*s,h*s,18,11),True)
    add("roof_trim",rod([(x-.095*s,y,z+.287*s),(x-.13*s,y,z+.381*s),
                         (x-.039*s,y,z+.428*s)],.035*s,10),True)


def eave_interior(gable,side):
    at=Plane((side*(PITCH_X-.033),0),(0,side),(-side,0))
    ps=[(v,rise(v)-.115) for v in np.linspace(PITCH_Y,-PITCH_Y,53)]
    top=Polygon([(-PITCH_Y,rise(PITCH_Y)-.36),(PITCH_Y,rise(PITCH_Y)-.36),*ps])
    doors=[]
    for u,w in ((-1.52,1.16),(0,1.60),(1.52,1.16)):
        ap=box(u-w/2,rise(PITCH_Y)-.174,u+w/2,rise(PITCH_Y)+1.845)
        doors.append(ap)
        frame_window(gable,at,ap,.22,4,3)
    cut_panel(at,top,doors,.24,gable,"wall")
    z=rise(PITCH_Y)-.26
    gable("wood",at.block(-PITCH_Y-.07,z-.144,PITCH_Y+.07,z+.083,-.172,-.045))
    for edge in (-1,1):
        points=[at.xyz(edge*v,rise(v)-.14,-.23) for v in np.linspace(.02,PITCH_Y,28)]
        gable("painted",rod(points,.123,12),True)
        for v in np.arange(.28,PITCH_Y,.41):
            p=at.xyz(edge*v,rise(v)-.218,-.142)
            q=at.xyz(edge*v,rise(v)-.218,.27)
            gable("wood",rod([p,q],.047,10),True)
    gable("painted",at.block(-.165,rise(PITCH_Y)+1.96,.165,CREST-.48,-.114,.03))
