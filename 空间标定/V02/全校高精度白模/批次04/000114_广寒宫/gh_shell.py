"""Four walls, actual aperture geometry and separate front and side entry assemblies."""

import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from gh_common import (BASEMENT, BODY, LEVELS, MASONRY, NORTH_REFS, SIDES_REFS, TERRACE, TOP, XE, XW, YN, YS, Z,
                       cuboid, eased_box, elliptical_arch, loft, polygons, prism, relief_bricks, ring_segment,
                       sphere, tube, turned)

NORTH_COLUMNS=(-18.33,-13.72,-9.24,-3.53,3.53,9.24,13.72,18.33)
BAYS=tuple((a,b) for a,b in zip(NORTH_COLUMNS[:-1],NORTH_COLUMNS[1:],strict=True) if a*b>0)
DOOR_CLEAR_N=2.56
DOOR_CLEAR_SIDE=2.178


def cut_box(c,b,w,h):
    return box(c-w*.5,b,c+w*.5,b+h)


def axis_profile(axis,at,direction,shape,low,high):
    return prism(shape,low,high,axis,at,direction)


def cross_profile(axis,at,out):
    if axis=="xz":
        return lambda x,z,d: (x,at+d*out,z)
    return lambda x,z,d: (at+d*out,x,z)


def pane_and_frame(hall,record_id,opening,axis,at,out,refs,state,style):
    add=hall.group("opening."+record_id,"window",refs,state=state,walk="obstacle")
    x0,z0,x1,z1=opening.bounds
    wide=x1-x0
    inner=opening.buffer(-.051 if wide>1. else -.041,join_style=2)
    for mat,g,a,b in (
        ("stone",opening.buffer(.087,join_style=2).difference(opening),-.066,.051),
        ("frame",opening.difference(inner),-.213,-.065),
        ("glass",inner,-.211,-.190)):
        if g.area>1e-6:
            add(mat,axis_profile(axis,at,out,g,a,b))
    sill=box(x0-.115,z0-.060,x1+.115,z0+.009)
    add("stone_light",axis_profile(axis,at,out,sill,-.23,.136))
    center=(x0+x1)*.5
    sticks=np.linspace(x0+.062,x1-.061,max(3,round(wide/.43)+1))[1:-1]
    if style=="base":
        sticks=np.linspace(x0+.095,x1-.096,8)
    if style=="hall":
        sticks=np.linspace(x0+.054,x1-.055,9)
    for a in sticks:
        profile=box(a-.014,z0+.026,a+.015,z1).intersection(opening)
        if profile.area>1e-6:
            add("frame",axis_profile(axis,at,out,profile,-.232,-.069))
    zlines=(z0+(z1-z0)*.535,z0+(z1-z0)*.733) if style in {"hall","arch"} else (z0+(z1-z0)*.685,)
    for row in zlines:
        rail=box(x0+.02,row,x1-.02,row+.028).intersection(opening)
        add("frame",axis_profile(axis,at,out,rail,-.237,-.063))
    if wide>1.22:
        add("frame",axis_profile(axis,at,out,box(center-.022,z0+.02,center+.022,z1-.035).intersection(opening),-.238,-.052))


def facade(hall,key,axis,loc,out,extent,items,refs,state,base=False):
    """The mesh itself loses each listed aperture before masonry and joinery are fitted."""
    a,b,zmin,zmax=extent
    holes=unary_union([shape for _,shape,_ in items])
    board=box(a,zmin,b,zmax)
    wall=polygons(board.difference(holes))
    group=hall.group("wall."+key,"wall",refs,state=state,walk="obstacle")
    group("granite" if base else "mortar",axis_profile(axis,loc,out,wall,-MASONRY,0.))
    if base:
        relief_bricks(lambda m,g: group("stone_shadow",g),wall,axis,loc,out,course=.338,length=.822,rise=.018)
    else:
        relief_bricks(group,wall,axis,loc,out,course=.117,length=.264,rise=.013)
    for tag,shape,kind in items:
        if kind!="door":
            pane_and_frame(hall,key+"."+tag,shape,axis,loc,out,refs,state,kind)
        else:
            hall.level_openings.append({"id":key+"."+tag,"wall_component":"wall."+key+(".granite" if base else ".mortar"),
                   "normal_axis":axis,"wall_local":loc,"outward":out,"clear_bounds":list(shape.bounds)})
    return wall


def b1_shell(hall):
    points=list(BASEMENT.exterior.coords)
    index=0
    for a,b in zip(points[:-1],points[1:],strict=True):
        xa,ya=a
        xb,yb=b
        if max(abs(xa-xb),abs(ya-yb))<.006:
            continue
        axis="xz" if abs(ya-yb)<.002 else "yz"
        lo,hi=sorted((xa,xb) if axis=="xz" else (ya,yb))
        mid=(lo+hi)*.5
        loc=ya if axis=="xz" else xa
        outside=Point(mid,loc+.02) if axis=="xz" else Point(loc+.02,mid)
        facing=-1 if BASEMENT.covers(outside) else 1
        z0=15.25
        z1=LEVELS["L1"]-.192
        items=[]
        if hi-lo>8.0:
            marks=np.linspace(lo+1.35,hi-1.35,max(2,round((hi-lo)/4.47)))
            for i,s in enumerate(marks):
                items.append((f"basement_opening_{i+1}",cut_box(float(s),16.586,.887,.890),"base"))
        elif hi-lo>3.32:
            stations=[(lo*.5+hi*.5)] if hi-lo<6 else [lo+1.52,hi-1.52]
            for i,s in enumerate(stations):
                items.append((f"grille_{i+1}",cut_box(float(s),16.667,.742,.756),"base"))
        index+=1
        facade(hall,f"basement_face_{index:02d}",axis,loc,facing,(lo,hi,z0,z1),items,
                 ("GH-CIV","GH-N23","GH-1930S","GH-W-ARCH"),"photo_estimated",True)
        trim=hall.group(f"basement.face_cap_{index:02d}","trim",("GH-N23","GH-1930S"),state="photo_estimated")
        for drop,front in ((.269,.065),(.204,.103),(.114,.13)):
            panel=box(lo,z1-drop,hi,z1-drop+.051)
            trim("stone",axis_profile(axis,loc,facing,panel,-.021,front))


def doorway(hall,which,axis,loc,out,opening,refs,level="L1",grande=False):
    z=LEVELS[level]
    a,_,b,top=opening.bounds
    width=b-a
    architect=hall.group("portal."+which,"door",refs,level=level,walk="obstacle",
                         state="photo_estimated" if grande else "inferred",
                         extra={"represents":"separate leaves shown open for interior walkthrough"})
    case=opening.buffer(.199 if grande else .141,join_style=2).difference(opening).intersection(
        box(a-.35,z,b+.35,top+.35))
    architect("stone_light",axis_profile(axis,loc,out,case,-.138,.111))
    for i,(dx,hh,prj) in enumerate(((.36,.117,.186),(.47,.065,.246),(.58,.144,.286))):
        box_guide=box(a-dx,top+.07+i*.10,b+dx,top+.07+i*.10+hh)
        architect("stone_light",axis_profile(axis,loc,out,box_guide,-.087,prj))
    for e in (-1,1):
        s=(a+b)*.5+e*(width*.5-.075)
        lo,hi=sorted((loc-.096*out,loc-(.992 if grande else .873)*out))
        if axis=="xz":
            architect("timber",eased_box(s-.033,lo,s+.033,hi,z+.025,top-.047,.016))
            architect("panel",eased_box(s-.036,lo+.059,s+.035,hi-.046,z+.283,top-.29,.013))
            architect("metal",tube(((s,lo+.075,z+1.04),(s+.043,lo+.075,z+1.04),(s+.043,lo+.169,z+1.04)),.011,8))
        else:
            architect("timber",eased_box(lo,s-.034,hi,s+.034,z+.024,top-.043,.016))
            architect("panel",eased_box(lo+.049,s-.038,hi-.061,s+.038,z+.264,top-.263,.013))
            architect("metal",tube(((lo+.076,s,z+1.04),(lo+.076,s+.046,z+1.04),(lo+.168,s+.046,z+1.04)),.011,8))
    if grande:
        above=opening.intersection(box(a,z+2.19,b,top))
        architect("frame",axis_profile(axis,loc,out,above,-.272,-.126))
        for u in (-.91,-.54,-.18,.18,.54,.91):
            outline=box(u-.122,z+2.273,u+.108,top-.075)
            architect("glass",axis_profile(axis,loc,out,outline,-.281,-.268))


def decorative_lintel(hall):
    z=LEVELS["L1"]
    insert=hall.group("north.central_stone_door_surround","trim",NORTH_REFS,state="photo_estimated",walk="obstacle")
    edges=((-2.91,-2.735),(-1.76,-1.55),(1.55,1.76),(2.735,2.91))
    for a,b in edges:
        insert("stone",cuboid(a,YN-.06,b,YN+.111,z,z+3.587))
        insert("stone_light",eased_box(a-.062,YN-.022,b+.062,YN+.175,z+3.351,z+3.562,.014))
    for a,b,d in ((3.535,3.621,.154),(3.628,3.734,.207),(3.740,3.859,.269),(3.899,3.951,.198)):
        insert("stone",eased_box(-2.954,YN-.028,2.954,YN+d,z+a,z+b,.012))
    for side in (-1,1):
        x=side*3.112
        insert("stone_light",turned(x,YN+.04,[(z+.18,.129),(z+.233,.106),(z+.49,.089),(z+2.89,.079),
                        (z+3.148,.144),(z+3.345,.169)],23),True)
        lantern=hall.group("north.lamp_"+("east" if side>0 else "west"),"equipment",NORTH_REFS,
                           level="L1",state="photo_estimated")
        y=YN+.245
        hz=z+2.572
        lantern("metal",tube(((x,y-.092,hz+.423),(x,y+.129,hz+.422),(x,y+.151,hz+.277)),.013,11))
        lantern("frame",turned(x,y+.144,[(hz-.143,.084),(hz-.092,.128),(hz+.172,.116),
                            (hz+.243,.075),(hz+.292,.054)],8))
        lantern("glass",turned(x,y+.144,[(hz-.107,.132),(hz+.154,.131),(hz+.174,.122)],8))
        for t in np.linspace(0.,math.tau,8,endpoint=False):
            a,b=x+.133*math.cos(t),y+.144+.133*math.sin(t)
            lantern("metal",tube(((a,b,hz-.102),(a,b,hz+.167)),.0082,8))
    hall.sign("north.number_plaque","210",(1.938,YN+.164,z+2.199),math.pi,.107,("GH-ID","GH-N23"),"L1")


def north_colonnade(hall):
    refs=NORTH_REFS+("GH-CIV","GH-MEMOIR")
    base=LEVELS["L1"]
    raised=Z["lower_eave"]
    north=hall.group("north.main_eight_colonnade","column",refs,state="photo_estimated",walk="obstacle",
                    extra={"visible_column_count":8,"period_text_mentions_partially_set_end_supports":10})
    for x in NORTH_COLUMNS:
        y=YN+.047
        profile=((base,.352),(base+.066,.354),(base+.092,.326),(base+.163,.299),(base+.205,.306),
                  (base+.263,.294),(base+.323,.276),(base+2.85,.273),(base+5.84,.256),
                  (raised-.348,.244),(raised-.242,.265),(raised-.174,.292),(raised-.074,.303))
        north("stone",turned(x,y,profile,40),True)
        north("stone_light",eased_box(x-.324,y-.295,x+.326,y+.298,raised-.161,raised-.037,.019))
        north("trim",turned(x,y,[(base+.025,.363),(base+.080,.364),(base+.107,.331)],32),True)
    end=hall.group("north.attached_end_pilaster_candidates","column",refs,state="inferred",walk="obstacle")
    for x in (XW+.205,XE-.205):
        end("stone",cuboid(x-.138,YN-.063,x+.136,YN+.175,base,raised-.038))
        end("trim",eased_box(x-.168,YN-.075,x+.168,YN+.192,raised-.241,raised-.033,.016))
    upper_y=TOP.bounds[3]
    short=hall.group("north.upper_recessed_columns","column",refs,state="photo_estimated",walk="obstacle")
    for x in NORTH_COLUMNS:
        short("stone",turned(x*.95,upper_y+.048,[(Z["L3"],.215),(Z["L3"]+.137,.210),
                         (Z["L3"]+.22,.198),(Z["upper_eave"]-.175,.173),(Z["upper_eave"]-.065,.217)],29),True)

    y=YN+.011
    band=hall.group("north.carved_spandrels","trim",NORTH_REFS,state="photo_estimated")
    for a,b in (*BAYS,(-3.53,3.53)):
        low=LEVELS["L2"]-.644
        c=(a+b)*.5
        width=b-a
        band("stone_shadow",cuboid(a+.263,y-.041,b-.263,y+.053,low-.072,low+.502))
        band("stone",eased_box(a+.267,y+.005,b-.267,y+.084,low+.051,low+.493,.016))
        for offset in (-.213,0.,.212):
            x=c+width*offset
            path=[(x+.148*math.cos(k),y+.093,low+.364+.081*math.sin(k)) for k in np.linspace(0.,math.tau,28)]
            band("stone_light",tube(path,.013,8),True)
            cloud=[(x+.209*t,y+.097,low+.268+.118*t**2) for t in np.linspace(-1.,1.,17)]
            band("stone_shadow",tube(cloud,.014,7),True)
    for z,height in ((LEVELS["L2"]-.914,.124),(LEVELS["L2"]-.742,.085)):
        band("stone_light",eased_box(XW,YN-.013,XE,YN+.105,z,z+height,.012))


def side_pillars(hall,which,side):
    edge=XE if side>0 else XW
    z=LEVELS["L1"]
    a=hall.group("portal."+which+"_portico_columns","column",SIDES_REFS,level="L1",walk="obstacle",state="inferred")
    for y in (-1.621,1.621):
        for x in (edge+side*1.873,edge+side*.387):
            a("stone",turned(x,y,[(z,.184),(z+.05,.188),(z+.093,.144),(z+.21,.120),
                   (z+2.52,.108),(z+2.62,.142),(z+2.77,.173)],26),True)
            a("stone_light",eased_box(x-.18,y-.19,x+.18,y+.192,z+2.634,z+2.779,.018))
    for y in (-1.694,1.697):
        x0,x1=sorted((edge,edge+side*2.222))
        a("beam",eased_box(x0,y-.161,x1,y+.167,z+2.547,z+2.743,.018))


def borders(hall):
    bands=hall.group("facade.masonry_belts_and_quoin","trim",("GH-1930S","GH-N23","GH-W-ARCH"),state="photo_estimated")
    for axis,loc,out,a,b in (("xz",YS,-1,XW,XE),("yz",XE,1,YS,YN),("yz",XW,-1,YS,YN)):
        for f in (LEVELS["L2"]-.088,LEVELS["L3"]-.215):
            for offset,end,face in ((-.09,.014,.078),(.022,.093,.112)):
                bands("stone",axis_profile(axis,loc,out,box(a+.055,f+offset,b-.060,f+end),-.020,face))
        for end in (a+.081,b-.081):
            for i,z in enumerate(np.arange(19.00,25.9,.477)):
                g=box(end-.075,z,end+.075,z+.241)
                bands("brick_edge",axis_profile(axis,loc,out,g,0.,.028+.007*(i%2)))


def east_gallery(hall):
    z=LEVELS["L2"]
    span=box(XE,-5.743,XE+1.46,5.33)
    refs=("GH-CIV","GH-1930S","GH-HOSPITAL")
    hall.add("east_gallery.deck","stone",prism(span,z-.183,z),"floor",refs,level="L2",walk="support",
             extra={"placement":"east gallery historical function; configuration inferred"})
    assembly=hall.group("east_gallery.ironwork","railing",refs,level="L2",walk="obstacle")
    for y in (-5.16,-2.64,.47,3.61,4.98):
        assembly("metal",tube(((XE+.035,y,z-.887),(XE+1.329,y+.007,z-.186)),.028,11))
        assembly("stone",cuboid(XE+.018,y-.11,XE+.073,y+.11,z-1.006,z-.737))
    x=XE+1.388
    for h in (z+.164,z+.917,z+.973):
        assembly("metal",tube(((XE+.022,-5.667,h),(x,-5.667,h),(x,5.24,h),(XE+.018,5.24,h)),.020,10))
    for y in np.linspace(-5.655,5.21,66):
        assembly("metal",tube(((x,float(y),z+.042),(x,float(y),z+.922)),.0092,7))
    for y in (-5.663,5.24):
        for xx in (XE+.168,XE+.36,XE+.57,XE+.78,XE+1.0,XE+1.20):
            assembly("metal",tube(((xx,y,z+.040),(xx,y,z+.929)),.0101,8))
    hall.path("L2_east_historical_gallery","L2",[(16.2,0.,z),(19.91,0.,z),(21.09,0.,z),(21.09,2.10,z),
              (21.09,4.53,z)],.185,path_kind="east_gallery_candidate")


def build_shell(hall):
    b1_shell(hall)
    z1,z2,z3=LEVELS["L1"],LEVELS["L2"],LEVELS["L3"]
    b0=box(-DOOR_CLEAR_N*.5,z1,DOOR_CLEAR_N*.5,z1+2.849)
    sidelo=box(-DOOR_CLEAR_SIDE*.5,z1,DOOR_CLEAR_SIDE*.5,z1+2.554)
    g=box(-.551,z2,.551,z2+2.281)
    n_items=[("main",b0,"door"),("west_sidelight",cut_box(-1.858,z1+.871,.488,1.619),"window"),
             ("east_sidelight",cut_box(1.858,z1+.871,.488,1.619),"window"),
             ("central_high",cut_box(0.,z2+.675,4.96,1.638),"hall")]
    s_items=[]
    for i,(a,b) in enumerate(BAYS):
        width=b-a
        c=(a+b)*.5
        for tag,z,offset,height in (("L1",z1,.723,2.333),("L2",z2,.675,1.638)):
            for f,adjust in enumerate((-.234,.235)):
                n_items.append((f"{tag}_{i}_{f}",cut_box(c+width*adjust,z+offset,width*.408,height),"hall"))
    for tag,z in (("L1",z1),("L2",z2)):
        for i,s in enumerate((-18.12,-15.53,-12.93,-10.82,-7.63,-4.48,.22,4.92,7.76,10.84,13.45,16.13,18.93)):
            s_items.append((tag+"_"+str(i),cut_box(s,z+.745,1.057,2.032 if tag=="L1" else 1.710),"window"))
    facade(hall,"north","xz",YN,1,(XW,XE,z1-.008,z3+.035),n_items,NORTH_REFS,"photo_estimated")
    facade(hall,"south","xz",YS,-1,(XW,XE,z1-.009,z3+.035),s_items,
             ("GH-1930S","GH-MEMOIR","GH-GIS"),"inferred")
    for side in (-1,1):
        loc=XE if side>0 else XW
        tag="east" if side>0 else "west"
        items=[(tag+"_side_door",sidelo,"door")]
        for i,t in enumerate((-5.75,-3.73,3.32,5.04)):
            items.append((f"L1{i}",elliptical_arch(t,.576,z1+.84,z1+2.348,.493),"arch"))
        for i,t in enumerate((-5.75,-3.73,0,3.32,5.04)):
            if i==2 and side>0:
                items.append(("L2_gallery_door",g,"door"))
            else:
                items.append((f"L2{i}",cut_box(t,z2+.785,1.055,1.548),"window"))
        facade(hall,tag,"yz",loc,side,(YS+MASONRY,YN-MASONRY,z1-.014,z3+.034),items,SIDES_REFS,"photo_estimated")
        doorway(hall,tag,"yz",loc,side,sidelo,SIDES_REFS)
        if side>0:
            doorway(hall,"east_L2","yz",loc,side,g,("GH-CIV","GH-1930S"),level="L2")
        side_pillars(hall,tag,side)
    doorway(hall,"north","xz",YN,1,b0,NORTH_REFS,grande=True)
    decorative_lintel(hall)
    west,south,east,north_edge=TOP.bounds
    top_n=[]
    top_s=[]
    for i,(a,b) in enumerate(BAYS):
        width=(b-a)*.95
        midpoint=(a+b)*.475
        for j,part in enumerate((-.226,.236)):
            top_n.append((f"L3{i}_{j}",cut_box(midpoint+part*width,z3+.801,width*.398,1.621),"hall"))
    top_n.append(("L3center",cut_box(0.,z3+.801,4.65,1.621),"hall"))
    for i,p in enumerate((-17.03,-14.31,-10.4,-7.3,-4.7,0,4.7,7.3,10.4,14.31,17.03)):
        top_s.append((f"L3{i}",cut_box(p,z3+.768,1.13,1.639),"window"))
    for k,axis,at,dir,a,b,items,refs,state in (
        ("north","xz",north_edge,1,west,east,top_n,NORTH_REFS,"photo_estimated"),
        ("south","xz",south,-1,west,east,top_s,("GH-CIV","GH-1930S"),"inferred"),
        ("east","yz",east,1,south+MASONRY,north_edge-MASONRY,
            [(str(i),cut_box(v,z3+.765,1.148,1.503),"window") for i,v in enumerate((-4.64,-1.79,.95,4.13))],SIDES_REFS,"photo_estimated"),
        ("west","yz",west,-1,south+MASONRY,north_edge-MASONRY,
            [(str(i),cut_box(v,z3+.765,1.115,1.502),"window") for i,v in enumerate((-4.74,-2.04,.69,3.92))],SIDES_REFS,"photo_estimated"),
    ):
        facade(hall,"upper_"+k,axis,at,dir,(a,b,z3-.025,Z["upper_eave"]+.010),items,refs,state)
    north_colonnade(hall)
    borders(hall)
    east_gallery(hall)
    hall.control("wall.north.mortar",3)
