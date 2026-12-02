"""Existing-form elevations of Swasey Hall, roof valleys, three cupolas and entrance."""

import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from kit import (Plane, brick_pattern, cube, cut_panel, eased, ell_arch, ellipse, loft, merge,
                 oval, polygons, prism, revolve, rod)

SITE = 17.482337263814195
B1 = 16.35
L1 = 19.145
L2 = 23.295
L3 = 26.675
SIDE_WALL_TOP = 24.93
TOWER_EAVE = 31.917
TOWER_EDGE_EAVE = 31.74
TOWER_RIDGE = 34.34
FOOT = 16.01
HALF = 14.002567126267172
PORTICO = 4.18
TOWERS = 10.12
BAR_BACK = -14.35
TOWER_BACK = -9.40
BACK_DOOR = 9.55
NORTH_STAIR_TOE_Y = 3.666
NORTH_TREAD_COUNT = 10
NORTH_TREAD_RUN_M = .345
NORTH_PORCH_FRONT_Y = NORTH_STAIR_TOE_Y-NORTH_TREAD_COUNT*NORTH_TREAD_RUN_M
FROZEN = "SRC/osm_v01/way/301319540"


def reg(g, code, title, role, state="photo_estimated", src=("HS-02", "HS-05", "HS-06"), walk=None):
    return g.component(code,title,role,"", "Exterior" if role not in {"roof","tile","cupola"} else "Roof",
                       state,src,walk=walk)


def plane_between(a,b):
    d=np.array(b)-a; length=float(np.linalg.norm(d)); v=d/length
    return Plane(a,tuple(v),(float(-v[1]),float(v[0]))),length


def rectangular(cx,w,b,t):
    return box(cx-w*.5,b,cx+w*.5,t)


def shape_window(cx,w,b,t,arched=False):
    return ell_arch(cx,w/2,b,t-w*.39,w*.39,46) if arched else rectangular(cx,w,b,t)


def ring(add,frame,geom,near,far,width,mat):
    contour=geom.difference(geom.buffer(-width,join_style=2))
    add(mat,frame.extrude(contour,near,far))


def window(add,frame,aperture,depth,arched=False,glass=True,grille=False):
    u,z,U,Z=aperture.bounds
    width=U-u; height=Z-z
    sill=(u-.11,z-.105,U+.11,z-.005)
    add("stone",frame.block(*sill,-.14,depth+.016))
    ring(add,frame,aperture,.087,.142,.062,"wood")
    inner=aperture.buffer(-.065,join_style=2)
    if inner.is_empty:
        return
    if glass:
        add("glass",frame.extrude(inner,.123,.139))
    for f in (1/3,2/3):
        mid=u+f*width
        add("wood",frame.extrude(inner.intersection(box(mid-.026,z,mid+.026,Z)),.074,.152))
    for f in ((.37,.72) if height>1.7 else (.5,)):
        v=z+height*f
        add("wood",frame.extrude(inner.intersection(box(u,v-.025,U,v+.025)),.074,.152))
    if arched:
        cx=(u+U)/2; rx=width/2; rise=width*.39
        spring=Z-rise
        for i in range(15):
            a=i*math.pi/15 + .010
            b=(i+1)*math.pi/15 - .010
            face=Polygon([(cx+(rx+.127)*math.cos(t),spring+(rise+.127)*math.sin(t))
                           for t in np.linspace(a,b,7)]
                          +[(cx+(rx+.008)*math.cos(t),spring+(rise+.012)*math.sin(t))
                            for t in np.linspace(b,a,7)])
            add("brick",frame.extrude(face,-.024,.020))
        for f in (.36,.64):
            U2=u+width*f
            add("wood",frame.extrude(inner.intersection(box(U2-.020,spring+.05,U2+.02,Z)),.073,.15))
    if grille:
        for column in np.linspace(u+.10,U-.10,6):
            slot=inner.intersection(box(column-.013,z,column+.013,Z))
            add("metal",frame.extrude(slot,.020,.042))


def board(add,frame,u,z,w,h,depth=.04,mat="stone"):
    add(mat,frame.block(u-w/2,z-h/2,u+w/2,z+h/2,-depth,.015))


def diamond(add,frame,u,z,w,h,near=-.037,far=-.017,mat="stone"):
    panel=Polygon([(u-w/2,z),(u,z-h/2),(u+w/2,z),(u,z+h/2)])
    add(mat,frame.extrude(panel,near,far))
    return panel


def rosette(add,frame,u,z,r,near=-.095,far=-.032):
    p=Point(u,z)
    add("stone",frame.extrude(p.buffer(r,quad_segs=28),near+.017,far))
    for i in range(2):
        ri=r*(.98-i*.18)
        add("white",frame.extrude(p.buffer(ri,quad_segs=24).difference(p.buffer(ri-.025,quad_segs=24)),
                                  near-.008*i,near+.021-i*.008))
    for j in range(8):
        t=j*math.tau/8
        t0=np.asarray([u+r*.67*math.cos(t),z+r*.67*math.sin(t)])
        radial=Point(*t0).buffer(r*.092,quad_segs=8)
        add("white",frame.extrude(radial,near-.018,near+.001))


def glazed_strips(add,frame,u,z0,z1,width):
    h=z1-z0
    n=max(1,round(h/.158))
    length=h/n
    for i in range(n):
        a=z0+i*length+.006
        b=z0+(i+1)*length-.006
        tile=rectangular(u,width,a,b)
        motif=Point(u,(a+b)*.5).buffer(min(width,.80*length)*.40,quad_segs=7)
        add("ceramic",frame.extrude(tile.difference(motif),-.045,-.006))
        diamond(add,frame,u,(a+b)*.5,.058,.061,-.031,-.004,"ceramic")


def cap_column(add,x,y,base,top,wide=.52):
    for a,b,dim,mat in ((base,base+.13,1.42,"stone"),(base+.13,base+.24,1.20,"stone"),
                        (base+.24,top-.47,1.0,"mortar"),(top-.47,top-.33,1.10,"stone"),
                        (top-.33,top-.20,1.28,"stone"),(top-.20,top-.06,1.41,"stone")):
        half=wide*dim*.5
        add(mat,eased(x-half,y-half,x+half,y+half,a,b,.024))


def gable_face(a,b,mid,z,top):
    return Polygon([(a,FOOT),(b,FOOT),(b,z),(mid,top),(a,z)])


def closed_side(g,uid,title,frame,w,bottom,top,wins,base_brick=True,src=("HS-05","HS-06","HS-11"),
                state="photo_estimated",door=None):
    add=reg(g,uid,title,"wall",state,src,"obstacle")
    holes=[p for p,is_arch,iron in wins]
    holes.extend([door] if door is not None else [])
    body=box(0,bottom,w,top).difference(unary_union(holes))
    add("mortar",frame.extrude(body,0,.43))
    if base_brick:
        brick_pattern(add,frame,body.intersection(box(0,L1-.10,w,top)),L1,.097,.257)
    socle=body.intersection(box(0,bottom,w,L1-.11))
    if socle.area:
        stone_region=frame.extrude(socle,-.061,-.005)
        add("stone",stone_region)
        brick_pattern(add,frame,socle,SITE,.338,.676,.013,.068,"stone_medium")
    at=reg(g,uid+"-sashes",title+"窗扇、门框与窗台","window",state,src,"obstacle")
    for aperture,arched,iron in wins:
        window(at,frame,aperture,.43,arched,True,iron)
    if door is not None:
        ring(at,frame,door,-.025,.116,.069,"wood")
    belt=reg(g,uid+"-sillcourse",title+"窗台背勒和檐线","trim",state,src)
    if bottom<L1-.3<top:
        belt("stone",frame.block(-.028,L1-.16,w+.028,L1-.09,-.13,.024))
    belt("stone",frame.block(-.018,top-.14,w+.018,top-.028,-.09,.029))


def front(g,outline):
    north=Plane((0,0),(1,0),(0,-1))
    for side in (-1,1):
        s="w" if side<0 else "e"
        mid=side*(PORTICO+TOWERS)*.5
        a,b=sorted((side*PORTICO,side*TOWERS))
        height=gable_face(a,b,mid,TOWER_EAVE,TOWER_RIDGE-.132)
        windows=[(shape_window(mid,1.50,B1+.72,L1-.20,False),False,True),
                 (shape_window(mid,1.99,L1+.41,L1+3.12,True),True,False),
                 (shape_window(mid,1.56,L2+.46,L2+2.10,False),False,False),
                 (shape_window(mid,1.54,L3+.55,L3+2.31,False),False,False)]
        body=height.difference(unary_union([p for p,_,_ in windows]))
        add=reg(g,f"north-tower-{s}",f"北面{'西' if side<0 else '东'}塔三层连续砖墙","wall",
                src=("HS-02","HS-03","HS-05"),walk="obstacle")
        add("mortar",north.extrude(body,0,.51))
        brick_pattern(add,north,body.intersection(box(a,L1-.105,b,TOWER_RIDGE)),L1,.093,.251)
        stone=body.intersection(box(a,FOOT,b,L1-.105))
        add("stone",north.extrude(stone,-.056,.026))
        brick_pattern(add,north,stone,SITE,.315,.636,.014,.066,"stone_medium")
        details=reg(g,f"north-tower-{s}-openings",f"{s.upper()}塔基窗、券窗、窗格与石窗台","window",
                    src=("HS-02","HS-03","HS-06"),walk="obstacle")
        for w,arc,grille in windows:
            window(details,north,w,.51,arc,True,grille)
        relief=reg(g,f"north-tower-{s}-relief",f"{s.upper()}塔砖壁柱、通花陶条及石雕","trim",
                   src=("HS-02","HS-03","HS-05","HS-06"))
        for u in (a+.62,b-.62):
            relief("brick",north.block(u-.19,L1-.11,u+.19,31.55,-.073,.006))
            glazed_strips(relief,north,u,L1+.17,30.59,.23)
        for Z in (L1-.092,L2+.103,L3+.27,31.16):
            for a0,b0 in ((a+.11,a+1.08),(b-1.09,b-.11)):
                relief("stone",north.block(a0,Z,b0,Z+.104,-.091,.010))
        for Z,W,H in ((L2-.22,.69,.54),(L3+.04,1.12,.68),(31.90,1.28,.79)):
            diamond(relief,north,mid,Z,W,H)
        rosette(relief,north,mid,30.55,.367,-.084,-.035)
        relief("stone",north.extrude(Polygon([(a+.23,32.15),(mid,33.89),(b-.22,32.15),
                                                (b-.38,32.15),(mid,33.67),(a+.39,32.15)]),-.072,-.033))
        relief("tile",north.block(a+.16,31.92,b-.16,32.01,-.11,-.012))

        wx,x2=sorted((side*TOWERS,side*HALF))
        width=(x2-wx)
        lower=Plane((wx,0),(1,0),(0,-1))
        c=width/2
        wins=[(shape_window(c,1.46,L1+.21,L1+3.25,True),True,False),
              (shape_window(c,1.16,B1+.75,L1-.35,False),False,True)]
        closed_side(g,f"north-low-{s}","北面一层侧翼",lower,width,FOOT,L2-.014,wins,
                    src=("HS-02","HS-03","HS-05","HS-06"))

    # The three bays start behind the open porch, while the paired brick columns stand on its stone deck.
    # The outer stone frontage below the outdoor portico closes the lower level.
    base_frame=Plane((-PORTICO,0),(1,0),(0,-1))
    base_windows=[(shape_window(c,1.28,B1+.75,L1-.29),False,True)
                  for c in (1.26,2*PORTICO-1.26)]
    closed_side(g,"north-portico-plinth","门廊石基、阶后低层墙与两侧窗洞",base_frame,2*PORTICO,
                FOOT,L1-.135,base_windows,False,("HS-02","HS-03","HS-06","HS-16"))
    inset=Plane((0,-2.11),(1,0),(0,-1))
    door=ell_arch(0,1.19,L1-.007,L1+2.70,.89,52)
    side_holes=[shape_window(x,1.57,L1+.18,L1+2.50) for x in (-2.98,2.98)]
    upper=[shape_window(x,w,L2+.41,L2+2.55,True) for x,w in ((-2.93,1.51),(0,2.52),(2.93,1.51))]
    A=reg(g,"north-portico-infill","双高门廊后墙与真实开口","wall",walk="obstacle")
    cut_panel(inset,box(-PORTICO,L1-.012,PORTICO,28.32),[door,*side_holes,*upper],.47,A,"mortar",(L1,.093,.25))
    detail=reg(g,"entry-door","北门砖券、额枋、校徽和开启木扇","door",src=("HS-02","HS-03","HS-06","HS-16"),walk="obstacle")
    # A separate tympanum panel leaves the actual access opening below it.
    opening_top=L1+2.67
    fan=door.intersection(box(-2,opening_top,2,L1+4))
    detail("stone",inset.extrude(fan,.045,.221))
    rosette(detail,inset,0,L1+3.155,.344,.019,.053)
    detail("stone",inset.block(-1.37,opening_top-.048,1.37,opening_top+.055,-.072,.041))
    for i in range(21):
        t0=i*math.pi/21+.008; t1=(i+1)*math.pi/21-.008
        inner=[(1.19*math.cos(t),L1+2.70+.89*math.sin(t)) for t in np.linspace(t1,t0,6)]
        outer=[(1.355*math.cos(t),L1+2.70+1.055*math.sin(t)) for t in np.linspace(t0,t1,6)]
        detail("brick",inset.extrude(Polygon(outer+inner),-.041,.016))
    # Door leaves are posed open against the two dark interior jambs.
    for sgn in (-1,1):
        u=sgn*1.13
        detail("wood",eased(u-.046,-3.29,u+.046,-2.13,L1+.035,L1+2.62,.015))
        for j in range(2):
            for z in (L1+.65,L1+1.43,L1+2.21):
                detail("wood_dark",eased(u-.055,-3.17+j*.52,u+.055,-2.77+j*.52,z-.14,z+.14,.012))
        detail("metal",rod([(u,-3.17,L1+.98),(u+sgn*.082,-3.17,L1+.98)],.025,14))
    for ap in side_holes+upper:
        window(detail,inset,ap,.47,ap in upper)
    for u in (-2.98,2.98):
        board(detail,inset,u,L1+3.20,1.08,.91,.054,"stone_medium")
    front_columns=reg(g,"portico-columns","门廊通高砖柱、列柱石脚及柱头叠涩","column",
                      src=("HS-02","HS-03","HS-06"),walk="obstacle")
    for u in (-1.90,1.90):
        cap_column(front_columns,u,-.29,L1,26.29,.64)
        for sg in (-1,1):
            frame=Plane((u+sg*.326,-.29),(0,1),(-sg,0))
            brick_pattern(front_columns,frame,box(-.318,L1+.242,.318,25.81),L1,.092,.238)
        frame=Plane((u,.041),(1,0),(0,-1))
        brick_pattern(front_columns,frame,box(-.32,L1+.241,.32,25.81),L1,.092,.241)
        glazed_strips(front_columns,frame,0,L1+.22,25.75,.206)
    # Pairs of separate framed through-patterns. The two middle piers continue through the upper storey.
    bal=reg(g,"portico-balustrades","门廊两翼通花栏板、上层栏杆及压顶","railing",
            src=("HS-02","HS-03","HS-06"),walk="obstacle")
    for z,l,r in [(L1,-4.13,-2.30),(L1,2.30,4.13),(L2,-4.13,-2.23),(L2,2.22,4.13),(L2,-1.57,1.57)]:
        length=r-l
        n=max(2,round(length/.36))
        bal("stone",north.block(l,z,r,z+.09,-.095,.214))
        bal("stone",north.block(l,z+.613,r,z+.708,-.116,.218))
        for j in range(n):
            X=l+j*length/n+.023
            p=box(X,z+.104,X+length/n-.044,z+.612)
            for z0 in (z+.209,z+.433):
                cut=Point(X+(length/n-.044)/2,z0).buffer(.096,quad_segs=8)
                p=p.difference(cut)
                diamond(bal,north,X+(length/n-.044)/2,z0,.13,.14,-.022,.079,"ceramic")
            bal("ceramic",north.extrude(p,-.041,.132))


def sidewalls(g,outline):
    # Use the frozen corners for the lower footprint and each separate return.
    points=list(outline.exterior.coords)[:-1]
    p=lambda i:points[i]
    for i,j,side in ((11,0,"west"),(8,9,"east")):
        frame,w=plane_between(p(i),p(j))
        opens=[]
        for u in (2.65,7.00,11.20):
            opens.extend([(shape_window(u,1.62,L1+.43,L1+3.09,True),True,False),
                          (shape_window(u,1.24,B1+.84,L1-.27),False,True)])
        closed_side(g,f"{side}-front-wing",f"{side} 北翼外墙",frame,w,FOOT,L2-.014,opens,
                    src=("HS-02","HS-05","HS-07","HS-11"),state="inferred")
    for i,j,side in ((0,1,"west"),(7,8,"east")):
        frame,w=plane_between(p(i),p(j))
        opens=[]
        for u in (w*.24,w*.70):
            opens.append((shape_window(u,1.45,L1+.42,L1+2.98,True),True,False))
        door=None
        if side=="east":
            u=(BACK_DOOR-frame.origin[0])/frame.u[0]
            door=rectangular(u,1.49,B1-.04,B1+2.15)
        for u in ((w*.79,) if door else (w*.27,w*.73)):
            candidate=shape_window(u,1.04,B1+.84,L1-.29)
            if door is None or not door.intersects(candidate):
                opens.append((candidate,False,True))
        closed_side(g,f"{side}-south-return",f"{side} 北翼南返墙及较低层",frame,w,FOOT,L2-.014,opens,
                    src=("HS-05","HS-07","HS-15"),state="inferred",door=door)
        if door is not None:
            a=reg(g,"alumni-service-door","南侧较低层开门与固定框","door","inferred",("HS-15",FROZEN),"obstacle")
            x0=BACK_DOOR-.685
            a("wood",eased(x0-.048,BAR_BACK+.105,x0+.048,BAR_BACK+1.42,B1+.03,B1+2.091,.014))
            a("metal",rod([(x0,-13.26,B1+1.03),(x0+.106,-13.26,B1+1.03)],.019,12))
    for i,j,side in ((1,2,"west"),(6,7,"east"),(2,3,"southwest-return"),(3,4,"southwest-facet"),
                     (4,5,"southeast-facet"),(5,6,"southeast-return")):
        frame,w=plane_between(p(i),p(j))
        opens=[]
        count=5 if w>10 else 1
        for u in np.linspace(w/(count*2),w-w/(count*2),count):
            opens.extend([(shape_window(u,min(1.08,w*.31),L1+.44,L1+3.60,True),True,False),
                          (shape_window(u,min(.94,w*.27),B1+.77,B1+1.94,False),False,True)])
        closed_side(g,f"hall-{side}",f"{side} 礼堂多边形石基和砖墙",frame,w,FOOT,SIDE_WALL_TOP,opens,
                    src=("HS-05","HS-06","HS-07","HS-11"),state="photo_estimated" if side.startswith("south") else "inferred")

    for s in (-1,1):
        tag="w" if s<0 else "e"
        a,b=sorted((s*PORTICO,s*TOWERS)); c=(a+b)*.5
        for loc,x in (("outer",s*TOWERS),("inner",s*PORTICO)):
            inward=(-s,0) if loc=="outer" else (s,0)
            plane=Plane((x,TOWER_BACK),(0,1),inward)
            add=reg(g,f"tower-{tag}-{loc}",f"塔楼{tag.upper()}的{loc}返墙","wall","inferred",
                    ("HS-02","HS-03","HS-05","HS-07"),"obstacle")
            windows=[shape_window(u,1.27,z+.64,z+2.33) for z in (L2,L3) for u in (2.5,6.8)]
            terrace_open=None
            if loc=="outer":
                windows=[w for w in windows if not (w.bounds[1]<L3 and w.centroid.x>5.)]
                terrace_open=rectangular(5.47,1.25,L2-.028,L2+2.227)
                windows.append(terrace_open)
            if loc=="inner":
                # Openings for the upper transverse landing and gallery.
                windows=[] if loc=="inner" else windows
                for z in (L2,L3):
                    windows.append(rectangular(6.18,1.31,z-.012,z+2.17))
            cut_panel(plane,box(0,L2-.043,-TOWER_BACK,TOWER_EAVE),windows,.39,add,"mortar",(L2,.094,.252))
            if loc=="outer":
                at=reg(g,f"tower-{tag}-{loc}-windows",f"塔楼{tag.upper()}外转角窗扇","window","inferred",
                       ("HS-05","HS-07"),"obstacle")
                for W in windows:
                    if W is terrace_open:
                        ring(at,plane,W,-.015,.148,.067,"wood")
                        wall_depth=s
                        u=W.bounds[0]+.052
                        side_y=plane.xyz(u,L2)[1]
                        X0,X1=sorted((x+wall_depth*.17,x+wall_depth*1.21))
                        leaf=Plane((0,side_y),(1,0),(0,1))
                        pane=box(X0+.072,L2+.877,X1-.078,L2+2.077)
                        at("wood",leaf.extrude(box(X0,L2+.028,X1,L2+2.187).difference(pane),-.035,.035))
                        at("glass",leaf.extrude(pane,-.012,.013))
                    else:
                        window(at,plane,W,.39)
        rear=Plane((a,TOWER_BACK),(1,0),(0,1))
        W=b-a
        top=Polygon([(0,L2-.04),(W,L2-.04),(W,TOWER_EAVE),(W/2,TOWER_RIDGE-.132),(0,TOWER_EAVE)])
        win=[shape_window(u,1.37,z+.47,z+2.68,z==L2) for z in (L2,L3) for u in (W*.28,W*.71)]
        add=reg(g,f"tower-rear-{tag}",f"{tag.upper()}塔后墙与砖拱开孔","wall","inferred",
                ("HS-05","HS-07"),"obstacle")
        cut_panel(rear,top,win,.39,add,"mortar",(L2,.094,.25))
        at=reg(g,f"tower-rear-{tag}-windows",f"{tag.upper()}塔后窗框、玻璃和窗台","window","inferred",
               ("HS-05","HS-07"),"obstacle")
        for win0 in win:
            window(at,rear,win0,.39,win0.bounds[1]<L3)


def exterior_stairs(g,grade):
    """Physically stepped entrance over the frozen paving, with a paired lower side areaway."""
    begin_y=NORTH_STAIR_TOE_Y
    H=grade(0,begin_y+.13)
    risers=NORTH_TREAD_COUNT
    run=NORTH_TREAD_RUN_M
    step_outer=2.10
    rise=(L1-H)/risers
    # The last tread meets the continuous L1 porch slab defined with the interior floors.
    # Model the tread, beveled nose and riser as one solid section.
    add=reg(g,"north-stone-steps","主入口实体石阶","stair",src=("HS-03","HS-06","HS-16"),walk="support")
    path=[(0,begin_y+.28,grade(0,begin_y+.28))]
    profile=[(begin_y,FOOT)]
    for i in range(risers):
        ymax=begin_y-i*run
        ymin=ymax-run
        h=H+(i+1)*rise
        profile.extend(((ymax,h-.044),(ymax+.012,h-.032),(ymax+.012,h-.013),
                        (ymax-.007,h),(ymin,h)))
        path.append((0,(ymax+ymin)/2,h))
    profile.append((NORTH_PORCH_FRONT_Y,FOOT))
    stair_frame=Plane((0,0),(0,1),(1,0))
    add("stone",stair_frame.extrude(Polygon(profile),-step_outer,step_outer))
    path.extend([(0,.04,L1),(0,-.95,L1),(0,-2.01,L1)])
    rail=reg(g,"north-stone-brackets","北石阶斜护边、截面砌石、端墩和斜压顶","railing",
              src=("HS-03","HS-06","HS-16"),walk="obstacle")
    for side in (-1,1):
        u=side*(step_outer+.262)
        a,b=sorted((u-.257,u+.257))
        rail("stone",eased(a-.116,begin_y-.168,b+.116,begin_y+.36,FOOT,H+.69,.021))
        rail("stone_cap",eased(a-.136,begin_y-.252,b+.136,begin_y+.395,H+.688,H+.83,.031))
        face=Polygon([(0.28,FOOT),(begin_y+.03,FOOT),(begin_y+.04,H+.84),(.28,L1+.69)])
        frame=Plane((0.,0.),(0,1),(1,0))
        rail("stone",frame.extrude(face,a,b))
        top=Polygon([(-.028,L1+.68),(begin_y+.05,H+.84),(begin_y+.062,H+1.001),(-.028,L1+.845)])
        rail("stone_cap",frame.extrude(top,a-.045,b+.045))
        for k in (1,2,3):
            # Raised stone bed joints appear on the end pier only.
            z=H+.19*k
            rail("stone_medium",cube(a-.091,begin_y+.349,b+.092,begin_y+.365,z,z+.020))
    mask=unary_union((box(-step_outer,.173,step_outer,begin_y),
                      box(-step_outer-.61,.173,-step_outer,begin_y+.36),
                      box(step_outer,.173,step_outer+.61,begin_y+.36)))
    foot_ys=begin_y+.086
    return mask,path,(0.,foot_ys,grade(0,foot_ys)),rise


def rear_areaway(g,grade):
    frame_y=-14.37
    east=BACK_DOOR+1.02
    west=BACK_DOOR-1.02
    length=3.25
    far_y=frame_y-length
    platform_y=frame_y-1.22
    face=box(west,far_y,east,frame_y+.01)
    add=reg(g,"lower-entry-landing","南侧较低层台阶和室外承重平台","stair","inferred",("HS-15",FROZEN),"support")
    add("paving",cube(west,platform_y,east,frame_y+.14,FOOT,B1))
    H=grade(BACK_DOOR,far_y-.08)
    count=7
    step=(platform_y-far_y)/count
    dz=(H-B1)/count
    path=[(BACK_DOOR,far_y-.14,grade(BACK_DOOR,far_y-.14))]
    for i in range(count):
        y=far_y+i*step
        z=H-i*dz
        add("stone",cube(west,y,east,y+step,FOOT,z))
        path.append((BACK_DOOR,y+step/2,z))
    path.extend([(BACK_DOOR,platform_y+.10,B1),(BACK_DOOR,frame_y-.05,B1),(BACK_DOOR,frame_y+.51,B1)])
    retain=reg(g,"lower-entry-retainer","南侧半地下台阶的干挂石护壁","wall","inferred",("HS-15",FROZEN),"obstacle")
    for a,b in ((west-.245,west),(east,east+.245)):
        top=max(grade((a+b)/2,far_y+.25),grade((a+b)/2,frame_y-.13))+.29
        retain("stone",cube(a,far_y,b,frame_y,FOOT,top))
        retain("stone_cap",eased(a-.019,far_y-.005,b+.019,frame_y+.011,top-.013,top+.054,.018))
    return face,path


def roof_patches(outline):
    def gable(center,width,y0,y1,eave,ridge):
        return [
            ([(center-width,y0,eave),(center,y0,ridge),(center,y1,ridge),(center-width,y1,eave)],"x"),
            ([(center,y0,ridge),(center+width,y0,eave),(center+width,y1,eave),(center,y1,ridge)],"x")]
    patches=[]
    for s in (-1,1):
        cx=s*(PORTICO+TOWERS)/2
        patches.extend((("tower-west" if s<0 else "tower-east"),poly,d)
                       for poly,d in gable(cx,3.38,TOWER_BACK-.65,.62,TOWER_EDGE_EAVE,TOWER_RIDGE))
    # Center ridge fits between the tower eaves and covers the two-storey porch.
    u,v=-PORTICO-.052,PORTICO+.052
    h0,h1,h2=26.16,29.122,27.02
    ridge_y=-3.03
    for subset in (
        [(u,-.08,h2),(v,-.08,h2),(v,.69,26.57),(u,.69,26.57)],
        [(u,ridge_y,h1),(v,ridge_y,h1),(v,-.08,h2),(u,-.08,h2)],
        [(u,-9.87,h0),(v,-9.87,h0),(v,ridge_y,h1),(u,ridge_y,h1)]):
        patches.append(("portico",subset,"y"))
    # Long lateral slopes meet the tapered bays in one eave and ridge system.
    cx=.335; ystart=-9.87; yt=-26.72; eave=25.071; ridge=27.99
    xw,xe=-5.91,6.53
    left=[(xw,ystart,eave),(cx,ystart,ridge),(cx,yt,ridge),(xw,yt,eave)]
    right=[(cx,ystart,ridge),(xe,ystart,eave),(xe,yt,eave),(cx,yt,ridge)]
    patches.append(("hall",left,"x"));patches.append(("hall",right,"x"))
    # Apex climbs on a short ridge, then the four southern facets share exactly the
    # polygonal eave corners. Existing map asymmetry is retained instead of mirroring it.
    J=(.21,-28.34,28.03)
    boundary=[(xw,yt,eave),(-5.87,-27.21,eave),(-4.36,-32.96,eave),(.070,-35.386,eave),
              (4.77,-33.69,eave),(6.38,-28.80,eave),(xe,yt,eave)]
    patches.extend([("hall-south",[left[2],boundary[0],J],"x"),
                    ("hall-south",[(cx,yt,ridge),J,boundary[-1]],"x")])
    for a,b in zip(boundary,boundary[1:]):
        patches.append(("hall-south",[J,a,b],"fan"))
    return patches


def coefficients(poly):
    m=np.array([(p[0],p[1],1.) for p in poly])
    v=np.array([p[2] for p in poly])
    sol=np.linalg.lstsq(m,v,rcond=None)[0]
    return lambda x,y: float(sol[0]*x+sol[1]*y+sol[2])


def surface_geometry(plan,z,below=None):
    if below is None:
        verts,faces=[],[]
        from shapely import constrained_delaunay_triangles
        from shapely.geometry.polygon import orient
        for p in polygons(plan):
            for tri in constrained_delaunay_triangles(p).geoms:
                if tri.area<1e-9:
                    continue
                index=len(verts)
                verts.extend((x,y,z(x,y)) for x,y in list(orient(tri,sign=1).exterior.coords)[:-1])
                faces.append((index,index+1,index+2))
        return verts, faces
    shell=prism(plan,below,0)
    return [(x,y,z(x,y)+h) for x,y,h in shell[0]], shell[1]


def tile_ribs(add,plan,z,trend):
    """Round-topped clay pieces made out of geometry, clipped at trims and any roof opening."""
    gx=z(1,0)-z(0,0);gy=z(0,1)-z(0,0)
    grad=np.array([gx,gy]); grad=grad/np.linalg.norm(grad)
    cross=np.array([-grad[1],grad[0]])
    vec=np.array(list(plan.convex_hull.exterior.coords))
    u,v=vec@cross,vec@grad
    spacing=.295
    period=.392
    u_start=math.floor(min(u)/spacing)*spacing
    v_start=math.floor(min(v)/period)*period
    for i in range(math.ceil((max(u)-u_start)/spacing)):
        u0=u_start+spacing*i
        # Ten chamfered profile strips retain both rounded tile crown and shadowed dent.
        for k in range(math.ceil((max(v)-v_start)/period)):
            v0=v_start+k*period+.012
            v1=v0+period-.025
            h0=.10 if (i%9==8) else .075
            us=np.linspace(u0+.024,u0+spacing-.026,6)
            def world(a,b):
                x,y=cross*a+grad*b
                return float(x),float(y)
            perimeter=Polygon([world(us[0],v0),world(us[-1],v0),world(us[-1],v1),world(us[0],v1)])
            if not plan.intersects(perimeter):
                continue
            if plan.covers(perimeter):
                verts=[]
                for q in (v0,v1):
                    for j,a in enumerate(us):
                        x,y=world(a,q)
                        height=z(x,y)+.021+h0*math.sin(math.pi*j/(len(us)-1))**.69
                        verts.append((x,y,height+.014 if q==v0 else height))
                F=[(j+1,j,j+6,j+7) for j in range(5)]
                # Seal tile ends and both side faces so close-ups show actual, overlapping ends.
                b0,b1,b2,b3=(0,5,11,6)
                corners=([(*world(us[0],v0),z(*world(us[0],v0))-.015),
                          (*world(us[-1],v0),z(*world(us[-1],v0))-.015),
                          (*world(us[-1],v1),z(*world(us[-1],v1))-.015),
                          (*world(us[0],v1),z(*world(us[0],v1))-.015)] )
                verts.extend(corners)
                F.extend([(5,4,3,2,1,0,12,13),(6,7,8,9,10,11,14,15),(0,6,15,12),(11,5,13,14),(13,12,15,14)])
                add("tile-light" if i%5==0 else "tile",(verts,F))
            else:
                for j in range(5):
                    shape=Polygon([world(us[j],v0),world(us[j+1],v0),world(us[j+1],v1),world(us[j],v1)])
                    clip=plan.intersection(shape)
                    if clip.area<1e-6:
                        continue
                    height = lambda x,y: z(x,y) + .025 + h0*(math.sin(math.pi*min(1.,max(0.,
                         ((x*cross[0]+y*cross[1])-us[0])/(us[-1]-us[0]))))**.69)
                    add("tile",surface_geometry(clip,height,-.029))


def roof_edges(add,polys,hole):
    seen=set()
    for p in polys:
        for a,b in zip(p,p[1:]+p[:1]):
            key=tuple(sorted((tuple(round(v,4) for v in a),tuple(round(v,4) for v in b))))
            if key in seen or math.dist(a,b)<.15:
                continue
            seen.add(key)
            # Ridges stop at the octagonal curb, all the way through their own
            # thickness. A joint may cross a hole on a facet boundary.
            dz=.018 if abs(a[2]-b[2])>.06 else -.003
            xy=LineString([a[:2],b[:2]])
            length=xy.length
            if length<.018:
                continue
            cut=xy.difference(hole.buffer(.073))
            pieces=list(cut.geoms) if hasattr(cut,"geoms") else [cut]
            for piece in pieces:
                if piece.geom_type!="LineString" or piece.length<.115:
                    continue
                points=[]
                for x,y in (piece.coords[0],piece.coords[-1]):
                    t=xy.project(Point(x,y))/length
                    points.append((x,y,a[2]+t*(b[2]-a[2])+dz))
                add("stone_medium",rod(points,.064,12))


def cupola(g,i,x,y,r,patches):
    poly=Polygon([(a,b) for a,b,_ in ellipse(x,y,0,r,r,8,math.pi/8)])
    h=[]
    for a,b in poly.exterior.coords[:-1]:
        heights=[z(a,b) for q,z,_,_ in patches if q.buffer(.0002).covers(Point(a,b))]
        h.append(max(heights) if heights else SIDE_WALL_TOP+2.2)
    skirt_top=max(h)+.38
    ring0=[(a,b,z-.022) for (a,b),z in zip(poly.exterior.coords[:-1],h,strict=True)]
    ring1=[(a,b,skirt_top) for a,b in poly.exterior.coords[:-1]]
    add=reg(g,f"vent-{i}-curb",f"通风亭{i}与斜屋面相切的石座","cupola",
            src=("HS-02","HS-05","HS-06","HS-07"))
    inner0=[(x+(a-x)*.80,y+(b-y)*.80,z-.034) for a,b,z in ring0]
    inner1=[(x+(a-x)*.80,y+(b-y)*.80,z) for a,b,z in ring1]
    add("stone",loft([ring0,ring1,inner1,inner0,ring0],False))
    add("stone_cap",prism(poly.buffer(.058,join_style=2).difference(poly.buffer(-.14)),skirt_top-.024,skirt_top+.085))
    midtop=skirt_top+1.239
    for a,b in zip(poly.exterior.coords,list(poly.exterior.coords)[1:]):
        plane,L=plane_between(a,b)
        for u in (.046,L-.046):
            add("wood_dark",plane.block(u-.042,skirt_top+.03,u+.042,midtop,-.021,.077))
        for j in range(9):
            z=skirt_top+.132+j*.111
            blade=plane.block(.108,z,L-.107,z+.036,-.013,.142)
            add("wood_dark",blade)
    start=midtop-.06
    peak=start+1.26
    hat=reg(g,f"vent-{i}-hat",f"通风亭{i}八角攒尖和瓦当","cupola",src=("HS-02","HS-05","HS-06","HS-07"))
    outline0=ellipse(x,y,start,r*1.55,r*1.55,8,math.pi/8)
    outline1=ellipse(x,y,start+.115,r*1.42,r*1.42,8,math.pi/8)
    mid=ellipse(x,y,start+.58,r*.72,r*.72,8,math.pi/8)
    top=ellipse(x,y,peak,r*.095,r*.095,8,math.pi/8)
    hat("tile",loft([outline0,outline1,mid,top]))
    for i0 in range(8):
        ia,ib=i0,(i0+1)%8
        for f in np.linspace(.03,.97,10):
            pts=[tuple((1-f)*u+f*v for u,v in zip(r0[ia],r0[ib])) for r0 in (outline0,outline1,mid,top)]
            hat("tile-light",rod([(a,b,z+.021) for a,b,z in pts],.028,9))
        a,b=outline0[ia],outline0[ib]
        hat("stone_medium",rod([a,b],.053,11))
    hat("white",revolve(x,y,[(peak-.006,.094),(peak+.059,.094),(peak+.19,.147),(peak+.32,.105),
                            (peak+.40,.091),(peak+.49,.035),(peak+.514,.019)],28))


def roof(g,outline):
    opened=[(.27,-28.1,.70),(-3.72,-27.72,.56),(3.84,-27.72,.56)]
    holes=[Polygon([(a,b) for a,b,_ in ellipse(x,y,0,r-.028,r-.028,8,math.pi/8)]) for x,y,r in opened]
    patch_records=[]
    for group,verts,d in roof_patches(outline):
        p=Polygon([v[:2] for v in verts]).buffer(0);z=coefficients(verts)
        patch_records.append((p,z,group,verts))
    hole=unary_union(holes)
    for group in ("tower-west","tower-east","portico","hall","hall-south"):
        arr=[(p,z,v) for p,z,gp,v in patch_records if gp==group]
        top=reg(g,"roof-"+group,f"{group} 负载屋坡、檐板与封闭底面","roof",
                src=("HS-02","HS-05","HS-06","HS-07"))
        parts=reg(g,"tiles-"+group,f"{group}独立坡瓦与短脊","tile",src=("HS-02","HS-05","HS-06","HS-07"))
        for p,z,verts in arr:
            trimmed=p.difference(hole)
            top("roof",surface_geometry(trimmed,z,-.145))
            tile_ribs(parts,trimmed,z,None)
        roof_edges(top,[v for p,z,v in arr],hole)
    seal=reg(g,"roof-hall-wall-interface","礼堂屋坡和承重墙之间的砌筑封檐及局部接头","roof",
             src=("HS-02","HS-05","HS-06","HS-07"))
    corners=list(outline.exterior.coords)
    for left,right in zip(corners[1:7],corners[2:8]):
        plane,l=plane_between(left,right)
        roofline=[(u,max(SIDE_WALL_TOP+.022,
                         max((s(*plane.xyz(u,0,.10)[:2])-.093 for p,s,gp,xyz in patch_records
                              if gp.startswith("hall") and p.buffer(.003).covers(Point(*plane.xyz(u,0,.10)[:2]))),
                             default=SIDE_WALL_TOP+.019)))
                  for u in np.linspace(0,l,18)]
        closing=Polygon([(0,SIDE_WALL_TOP-.12),(l,SIDE_WALL_TOP-.12)]+roofline[::-1])
        seal("mortar",plane.extrude(closing,0,.42))
        brick_pattern(seal,plane,closing,SIDE_WALL_TOP,.094,.251)
    hall_face=Plane((-5.91,-9.87),(1,0),(0,-1))
    end=Polygon([(0,25.015),(12.44,25.015),(12.44,25.080),(6.245,27.871),(0,25.080)])
    seal("mortar",hall_face.extrude(end,.010,.114))
    for i,(x,y,r) in enumerate(opened,1):
        cupola(g,i,x,y,r,patch_records)
    # Lower side wings carry the distinctive stone-capped open terraces seen in the aerial view.
    terraces=reg(g,"terrace-parapets","东西翼低顶露台砖栏和石压盖","railing",
                 src=("HS-02","HS-05","HS-07"),walk="obstacle")
    for sign in (-1,1):
        a,b=sorted((sign*HALF,sign*TOWERS)); base=L2
        R=sorted((sign*TOWERS,(-5.53 if sign<0 else 6.13)))
        for p in (box(a,-.16,b,.04),box(a,-14.35,b,-14.15),
                  box(a,-14.15,a+.17,-.16) if sign<0 else box(b-.17,-14.15,b,-.16),
                  box(R[0],-14.35,R[1],-14.15),
                  box(R[1]-.18,-14.16,R[1],-9.40) if sign<0 else box(R[0],-14.16,R[0]+.18,-9.40)):
            terraces("brick",prism(p,base,base+.86))
            terraces("stone_cap",prism(p.buffer(.029,join_style=2),base+.86,base+.949))
        for y in (-.18,-4.25,-8.08,-14.22):
            x=(a+.079) if sign<0 else (b-.079)
            terraces("brick",eased(x-.184,y-.19,x+.184,y+.19,base+.01,base+.94,.018))
            terraces("stone",eased(x-.226,y-.224,x+.226,y+.224,base+.94,base+1.026,.019))

    dr=reg(g,"historic-downpipes","塔肩竹节式落水构件和管套","trim","photo_estimated",
           ("HS-02","HS-05","HS-06","HS-12"))
    for x,y,z0 in ((-10.31,.012,SITE+.3),(10.31,.012,SITE+.3),(-14.14,-13.91,SITE+.1),(14.08,-13.91,SITE+.1)):
        stop=L2-.045 if abs(x)>13 else 29.87
        dr("ceramic",rod([(x,y,z0),(x,y,stop-.221),(x,y-.10,stop)],.074,16))
        for h in np.arange(z0+.41,stop-.24,.52):
            dr("ceramic",revolve(x,y,[(h-.024,.074),(h,.086),(h+.027,.096),(h+.050,.074)],16))
