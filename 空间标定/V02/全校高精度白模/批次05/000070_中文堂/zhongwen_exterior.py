"""Photograph-constrained south front and separate north, east and west elevations."""

import math

import numpy as np
from shapely.affinity import affine_transform, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from zhongwen_base import (
    ACADEMIC, ADD_N, ADD_X, EAVE, FACADE, FLOORS, FORM, HERE, INNER_END, RETURN, X0, X1, Y0, Y1,
    angled_panel, line_beam, load, prism, rectangle, tube,
)

BAYS = tuple(np.linspace(-11.86, 11.86, 7))
TOWERS = (-14.77, 14.77)


def framed_window(body, axis, wall, out, a, b, lo, hi, cols=3, rows=2):
    if b <= a or hi <= lo:
        return
    profile = box(a,lo,b,hi)
    reveal = profile.difference(box(a+.072,lo+.072,b-.072,hi-.071))
    body("limestone", prism(reveal,-.048,.075,axis,wall,out))
    body("curtain_soft", prism(box(a+.084,lo+.084,b-.084,hi-.084),-.112,-.087,axis,wall,out))
    for p in np.linspace(a+.08,b-.08,cols+1):
        body("mullion",prism(box(p-.023,lo+.048,p+.023,hi-.049),-.085,-.035,axis,wall,out))
    for q in np.linspace(lo+.075,hi-.075,rows+1):
        body("mullion",prism(box(a+.059,q-.024,b-.057,q+.024),-.085,-.032,axis,wall,out))
    body("stone",prism(box(a-.084,lo-.137,b+.084,lo-.047),-.22,.14,axis,wall,out))


def profile_wall(h, ident, axis, wall, out, a,b, lo,hi, windows, *, state, sources, entry=None, recess=.21,
                 openings=None, level=None):
    add=h.group(ident,"wall",sources,state=state,walk="obstacle",level=level)
    glazing=h.group(ident+".joinery","window",sources,state=state,walk="obstacle",level=level)
    cuts=[box(*bounds) for bounds in windows]
    if entry:
        left,right,head=entry
        cuts.append(box(left,lo-.08,right,head))
    if openings:
        cuts.extend(openings)
    profile=box(a,lo,b,hi).difference(unary_union(cuts))
    add("masonry",prism(profile,-recess,0.,axis,wall,out))
    for bounds in windows:
        framed_window(glazing,axis,wall,out,bounds[0],bounds[2],bounds[1],bounds[3],
                      cols=4 if bounds[2]-bounds[0]>2.14 else 2)
    if lo > FLOORS["L1"]+.1:
        clearance = unary_union(cuts)
        band=box(a,lo+.053,b,lo+.145).difference(clearance)
        if band.area > 1e-6:
            add("masonry_edge",prism(band,-.012,.038,axis,wall,out))
    return add


def cornice(add, a,b,y,z, depth=.42):
    for i,(height,shelf) in enumerate(((.105,.50),(.115,.76),(.13,1.),(.068,.91))):
        lo=z+sum(t[0] for t in ((.105,.50),(.115,.76),(.13,1.),(.068,.91))[:i])
        rectangle(add,"limestone",(a,y-depth*shelf,b,y+.085),lo,lo+height,.013)


def arcade(h,level,z,next_z):
    add=h.group(f"facade.S.arcade.{level}","facade",FACADE,state="photo_estimated",walk="obstacle",level=level)
    for x in BAYS:
        rectangle(add,"limestone",(x-.184,Y0-.30,x+.184,Y0+.119),z-.10,next_z-.055,.016)
    for a,b in zip(BAYS,BAYS[1:]):
        end=next_z-.287
        outer0,outer1=a+.184,b-.184
        # A stepped corbel in each jamb, plus the continuous physical beam above the opening.
        for x in (outer0,outer1):
            sense=1 if x==outer0 else -1
            points=[(x,end+.013),(x+sense*.37,end+.013),(x+sense*.37,end-.082),
                    (x+sense*.255,end-.082),(x+sense*.255,end-.18),(x+sense*.14,end-.18),
                    (x+sense*.14,end-.285),(x,end-.285)]
            add("limestone",prism(Polygon(points),-.137,.245,"xz",Y0,-1))
        rectangle(add,"limestone",(outer0,Y0-.30,outer1,Y0+.16),end-.012,next_z-.074,.012)
        # Glazed-tile screen with actual voids and alternating struts. Top and bottom retain a continuous rail.
        p0,p1=outer0+.032,outer1-.032
        for b_z,t_z in ((z+.13,z+.252),(z+.946,z+1.058)):
            rectangle(add,"stone",(p0,Y0-.166,p1,Y0+.066),b_z,t_z,.017)
        cut_pairs=np.linspace(p0+.052,p1-.052,4)
        for x in cut_pairs:
            rectangle(add,"masonry_edge",(x-.057,Y0-.157,x+.057,Y0+.048),z+.22,z+.959,.01)
        for u,v in zip(cut_pairs,cut_pairs[1:]):
            # Small lattice motifs are individually bored; the panel is open through its thickness.
            lo,hi=z+.30,z+.891
            cells=[]
            for col in np.linspace(u+.17,v-.17,4):
                for row in np.linspace(lo+.098,hi-.098,3):
                    cells.append(Polygon([(col-.068,row),(col,row-.067),(col+.068,row),(col,row+.067)]))
            detail=box(u+.073,lo,v-.073,hi).difference(unary_union(cells))
            add("roof_joint",prism(detail,-.025,.025,"xz",Y0-.034))
        if level=="L7":
            center=(a+b)*.5
            badge=h.group(f"facade.S.bay_medallions.{level}","trim",FACADE,state="photo_estimated",level=level)
            badge("limestone",prism(Point(center,z+1.005).buffer(.154,quad_segs=18),-.02,.05,"xz",Y0+.78,-1))


def jade_eave(add, a,b,front,back,base,high):
    slope=lambda x,y:base+(y-front)*(high-base)/(back-front)
    angled_panel(add,"roof_deck",[(a,front),(b,front),(b,back),(a,back)],slope,.186)
    for x in np.arange(a+.091,b-.06,.215):
        add("roof_joint",tube([(x,y,slope(x,y)+.059) for y in np.linspace(front-.028,back,5)],.077,12),True)
        add("roof_band",tube([(x,front-.106,base+.038),(x,front+.104,base+.086)],.092,12),True)
    rectangle(add,"limestone",(a-.063,front-.123,b+.063,front+.31),base-.236,base-.121,.018)


def south(h):
    for i,(level,z) in enumerate(FLOORS.items()):
        up=(list(FLOORS.values())+[EAVE])[i+1]
        last_level=i==8
        midwindows=[]
        tower_windows=[]
        for a,b in zip(BAYS,BAYS[1:]):
            center=(a+b)*.5
            if i==0:
                if abs(center)>3.8:
                    midwindows.append((center-1.53,z+.60,center+1.53,z+3.40))
            else:
                midwindows.append((center-1.33,z+.91,center+1.33,min(z+2.43,up-.31)))
        for x in TOWERS:
            if not last_level:
                tower_windows.append((x-1.34,z+1.03,x+1.34,min(z+2.45,up-.35)))
        profile_wall(h,f"facade.S.recess.{level}","xz",Y0+.804,-1,-11.85,11.85,z-.035,up+.019,
                     midwindows,state="photo_estimated",sources=FACADE,entry=(-1.82,1.82,z+2.88) if i==0 else None,
                     recess=.258,level=level)
        for tag,(a,b) in enumerate(((X0,-11.85),(11.85,X1))):
            end=up if not last_level else z+.04
            if last_level:
                continue
            profile_wall(h,f"facade.S.tower_wall.{level}.{tag}","xz",Y0-.003,-1,a,b,z-.029,end+.016,
                         [tower_windows[tag]],state="photo_estimated",sources=FACADE,level=level)
        if i>=6:
            arcade(h,level,z,up)
    pier=h.group("facade.S.giant_lower_frames","facade",FACADE,state="photo_estimated",walk="obstacle")
    bottom=FLOORS["L1"]; mid=FLOORS["L7"]-.39
    for i,x in enumerate((-11.85,-3.95,3.95,11.85)):
        rectangle(pier,"limestone",(x-.284,Y0-.30,x+.284,Y0+.294),bottom,mid+.56,.024)
        for s in (-1,1):
            if (i==0 and s<0) or (i==3 and s>0):
                continue
            for j in range(3):
                u=x+s*(.29+.147*j)
                rectangle(pier,"limestone",(min(x,u),Y0-.313,max(x,u),Y0+.27),mid-.417+j*.136,mid+.245,.012)
    for x in TOWERS:
        for offset in (-2.40,2.40):
            u=x+offset
            for lo,hi in ((bottom+.34,mid-.19),(mid+.85,FLOORS["L9"]-.27)):
                rectangle(pier,"limestone",(u-.248,Y0-.07,u+.248,Y0+.014),lo,hi,.012)
        for offset in (-1,1):
            xwall=x+offset*2.90
            rectangle(pier,"limestone",(xwall-.089,Y0-.084,xwall+.089,Y0+.019),bottom,mid-.09,.008)
    cornice(pier,X0-.06,X1+.058,Y0-.067,mid,.53)
    cornice(pier,-11.93,11.93,Y0-.028,EAVE-.137,.28)
    canopy=h.group("roof.south_balcony_tile_edge","roof",FACADE,state="photo_estimated")
    jade_eave(canopy,-11.99,11.99,Y0-.51,Y0+.91,EAVE+.268,EAVE+.454)
    for x in (-12.4,-4.2,4.2,12.4):
        q=FLOORS["L2"]+.18
        rectangle(pier,"masonry_edge",(x-.023,Y0+.622,x+.023,Y0+.806),q,mid-.411)


def portico(h):
    z=FLOORS["L1"]; P=-22.14
    shell=h.group("facade.S.entrance_gable","facade",FACADE,state="photo_estimated",walk="obstacle")
    front=Polygon([(-3.30,z), (3.30,z),(3.30,z+3.69),(0,z+5.16),(-3.30,z+3.69)])
    throat=box(-1.82,z-.03,1.82,z+2.88)
    shell("masonry",prism(front.difference(throat),-.14,.095,"xz",P))
    for side in (-1,1):
        xx=side*2.69
        rectangle(shell,"limestone",(xx-.583,P-.364,xx+.583,P+.71),z-.135,z+.18,.033)
        for j in range(7):
            lo=z+.181+j*.485;hi=lo+.456
            radius=(.535,.545,.551,.54,.519,.527,.525)[j]
            rectangle(shell,"rough_stone",(xx-radius,P-.323,xx+radius,P+.66),lo,hi,.053)
            tile=Polygon([(xx-radius+.076,lo+.085),(xx-radius+.071,hi-.065),(xx+.11,hi-.041),
                          (xx+radius-.12,hi-.089),(xx+radius-.089,lo+.106),(xx-.021,lo+.046)])
            shell("stone",prism(tile,-.025,.009,"xz",P-.332))
        cornice(shell,xx-.763,xx+.763,P-.079,z+3.51,.48)
        rectangle(shell,"limestone",(xx-.175,P+.09,xx+.175,Y0+.81),z+3.91,z+4.09,.048)
        rectangle(shell,"masonry",(xx-.482,P+.13,xx+.482,Y0+.816),z+.28,z+3.54,.019)
    roof=h.group("roof.S.entrance_drain_and_tiles","roof",FACADE,state="photo_estimated")
    for side in (-1,1):
        a,b=sorted((0,side*3.71))
        slope=lambda x,y:z+5.32-abs(x)*.438
        angled_panel(roof,"roof_deck",[(a,P-.44),(b,P-.44),(b,Y0+.68),(a,Y0+.68)],slope,.17)
        for dy in np.arange(P-.36,Y0+.61,.231):
            roof("roof_joint",tube([(side*x,dy,slope(x,dy)+.061) for x in np.linspace(.03,3.71,7)],.069,12),True)
        line_beam(roof,"limestone",(0,P-.506,z+5.214),(side*3.64,P-.506,z+3.62),.152,.211)
        line_beam(roof,"limestone",(0,P-.386,z+4.977),(side*3.40,P-.386,z+3.48),.132,.161)
        a,b=sorted((side*3.21, side*12.56))
        jade_eave(roof,a,b,-21.67,Y0+.71,z+2.72,z+3.41)
    roof("roof_joint",tube([(0,P-.52,z+5.364),(0,Y0+.75,z+5.364)],.121,19),True)
    frame=h.group("facade.S.entrance_glass_lobby","door",FACADE,state="photo_estimated",walk="obstacle")
    for sign in (-1,1):
        a,b=sorted((sign*.99,sign*1.82))
        framed_window(frame,"xz",Y0+.776,-1,a,b,z+.034,z+2.89,cols=1)
    for lo,hi in ((z+2.23,z+2.29),(z+2.82,z+2.90)):
        rectangle(frame,"mullion",(-1.82,Y0+.73,1.82,Y0+.822),lo,hi,.012)
    for xx in (-.988,.988):
        rectangle(frame,"mullion",(xx-.027,Y0+.71,xx+.027,Y0+.812),z,z+2.88,.009)
    sign=h.group("facade.S.department_plaque","sign",FACADE,state="photo_estimated")
    panel=box(-1.65,z+2.925,1.65,z+3.595)
    sign("limestone",prism(panel,-.046,.051,"xz",P-.161,-1))
    sign("stone",prism(panel.buffer(.026,join_style=2).difference(panel.buffer(-.045,join_style=2)),
                       -.051,.065,"xz",P-.166,-1))
    trace=HERE/"实拍匾额与系徽描迹.json"
    if trace.is_file():
        data=load(trace)
        from shapely.geometry import shape
        for record in data["regions"]:
            if record["layer"]=="letter":
                p=affine_transform(shape(record["plan"]),[3.05,0,0,.532,-1.52,z+2.995])
                sign("relief",prism(p,.043,.071,"xz",P-.164,-1))
    else:
        h.label("facade.S.department_title","堂文中",(0,P-.235,z+3.25),.467,"S",FACADE,state="photo_estimated")
    emblem=h.group("facade.S.department_roundel","trim",FACADE,state="photo_estimated")
    for a,b,front in ((.522,.0,.074),(.461,.413,.108),(.358,.329,.079),(.254,.224,.091)):
        outline=Point(0,z+4.24).buffer(a,quad_segs=40)
        if b:
            outline=outline.difference(Point(0,z+4.24).buffer(b,quad_segs=40))
        emblem("limestone" if b==0. else "relief",prism(outline,.013,front,"xz",P-.158,-1))
    if trace.is_file():
        for record in data["regions"]:
            if record["layer"]=="roundel":
                p=affine_transform(shape(record["plan"]),[.77,0,0,.77,-.385,z+3.855])
                emblem("relief",prism(p,.075,.094,"xz",P-.16,-1))


def tower_roof(h):
    z=FLOORS["L9"]
    y=Y0-.002; back=-14.32; ridge=49.66
    for side,c in enumerate(TOWERS):
        a,b=c-2.9,c+2.9
        g=Polygon([(a,z-.032),(b,z-.032),(b,48.166),(c,ridge-.221),(a,48.166)])
        hole=Point(c,z+2.714).buffer(1,quad_segs=40)
        hole=scale(hole,1.023,.881)
        face=h.group(f"facade.S.gable_tower.{side}","wall",FACADE,state="photo_estimated",walk="obstacle",level="L9")
        face("masonry",prism(g.difference(hole),-.27,.017,"xz",y,-1))
        face("curtain_soft",prism(hole,-.149,-.119,"xz",y,-1))
        face("limestone",prism(hole.buffer(.102).difference(hole),-.022,.036,"xz",y,-1))
        face("mullion",prism(Point(c,z+2.714).buffer(.258,quad_segs=26).difference(
            Point(c,z+2.714).buffer(.222,quad_segs=26)),.001,.031,"xz",y-.116,-1))
        for i in range(8):
            ang=math.tau*i/8
            d=(math.cos(ang),math.sin(ang))
            start=(c+.242*d[0],z+2.714+.242*d[1])
            end=(c+1.017*d[0],z+2.714+.878*d[1])
            face("mullion",prism(LineString((start,end)).buffer(.019,cap_style=2),.001,.027,"xz",y-.107,-1))
        for xx in (a+.62,b-.65):
            face("limestone",prism(box(xx-.236,z+2.383,xx+.24,z+3.189),.017,.042,"xz",y,-1))
        eaves=(a-.38,b+.38)
        cap=h.group(f"roof.gable.{side}","roof",FACADE,state="photo_estimated")
        top=lambda x,y:ridge-abs(x-c)*.434
        for u,v in ((eaves[0],c),(c,eaves[1])):
            angled_panel(cap,"roof_deck",[(u,Y0-.493),(v,Y0-.493),(v,back+.31),(u,back+.31)],top,.228)
            for at in np.arange(Y0-.431,back+.22,.229):
                cap("roof_band",tube([(x,at,top(x,at)+.034) for x in np.linspace(u,v,6)],.053,10),True)
        for yy in (Y0-.51,back+.35):
            for xx in eaves:
                line_beam(cap,"limestone",(c,yy,ridge-.143),(xx,yy,top(xx,yy)-.143),.132,.162)
        arch=h.group(f"facade.S.tower.gable_stucco.{side}","trim",FACADE,state="photo_estimated")
        for xx in (-1,1):
            points=[(c,y-.029,ridge-.615),(c+xx*1.78,y-.029,ridge-1.32),
                    (c+xx*1.78,y-.029,ridge-1.46),(c+xx*2.86,y-.029,ridge-1.46)]
            arch("limestone",tube(points,.046,10),True)
        cap("roof_joint",tube([(c,Y0-.62,ridge+.076),(c,back+.397,ridge+.076)],.108,16),True)
        backface=Polygon([(a,47.44),(b,47.44),(b,top(b,0)-.102),(c,ridge-.131),(a,top(a,0)-.102)])
        face("masonry",prism(backface,-.088,.118,"xz",back))
        for xx in (a,b):
            edge=Polygon([(Y0-.014,47.43),(back+.061,47.43),(back+.061,top(xx,0)-.139),(Y0-.014,top(xx,0)-.139)])
            face("masonry",prism(edge,-.102,.096,"yz",xx))


def flank(h):
    cases=(
        ("W","yz",X0,-1,Y0,Y1,"all"),
        ("E","yz",X1,1,ADD_N,Y1,"low"),
        ("N","xz",Y1,1,X0,INNER_END,"all"),
        ("N_lower","xz",Y1,1,INNER_END,X1,"low"),
        ("E_annex","yz",ADD_X,1,Y0,ADD_N,"low"),
        ("S_annex","xz",Y0,-1,X1,ADD_X,"low"),
        ("N_annex","xz",ADD_N,1,X1,ADD_X,"low"),
        ("N_return","xz",RETURN,1,INNER_END,X1,"high"),
        ("E_return","yz",INNER_END,1,RETURN,Y1,"high"),
        ("E_south","yz",X1,1,Y0,ADD_N,"high"),
    )
    for side,axis,wall,out,a,b,vertical in cases:
        count=max(2,int(round((b-a)/(3.48 if side!="W" else 3.35))))
        for i,(level,z) in enumerate(FLOORS.items()):
            if (vertical=="low" and i>=3) or (vertical=="high" and i<3):
                continue
            up=(list(FLOORS.values())+[EAVE])[i+1]
            windows=[]
            for j in range(count):
                c=a+(j+.5)*(b-a)/count
                hw=min(.33*(b-a)/count,.98)
                sill=z+(1.30 if (side.startswith("N") and i==0) else .87)
                head=min(z+2.68,up-.255)
                windows.append((c-hw,sill,c+hw,head))
            tag=f"facade.{side}.{level}"
            profile_wall(h,tag,axis,wall,out,a,b,z-.024,up+.015,windows,
                         state="inferred",sources=FORM+ACADEMIC[:1],level=level)
            if i in (0,2,5,8):
                trim=h.group(tag+".belt","trim",FORM,state="inferred",level=level)
                trim("limestone",prism(box(a,z+.040,b,z+.170),-.012,.133,axis,wall,out))
        bands=h.group("facade."+side+".pilasters","trim",FORM,state="inferred")
        for j in (0,count) if count<5 else (0,count//2,count):
            x=a+j*(b-a)/count
            lo=list(FLOORS.values())[3 if vertical=="high" else 0]+.20
            hi=(FLOORS["L4"]-.08 if vertical=="low" else EAVE-.065)
            bands("masonry_edge",prism(box(max(a-.014,x-.115),lo,min(b+.014,x+.115),hi),-.013,.11,axis,wall,out))


def roof_decks(h):
    from zhongwen_base import GROUND_PLAN, UPPER_PLAN
    roof=h.group("roof.upper_l_shaped_deck","roof",FORM,state="photo_estimated")
    upper=UPPER_PLAN.buffer(.18,join_style=2)
    tower_cuts=unary_union([box(c-2.91,Y0-.54,c+2.91,-14.30) for c in TOWERS])
    roof("roof_deck",prism(upper.difference(tower_cuts),EAVE-.125,EAVE+.117))
    sky_cuts=tower_cuts.buffer(.11,join_style=2)
    roof("limestone",prism(upper.buffer(.023,join_style=2).difference(upper.buffer(-.223,join_style=2)).difference(sky_cuts),
                          EAVE+.107,EAVE+.462))
    rim=upper.buffer(.084,join_style=2).difference(upper.buffer(-.267,join_style=2))
    roof("stone",prism(rim.difference(sky_cuts),EAVE+.438,EAVE+.502))
    lower=GROUND_PLAN.difference(UPPER_PLAN).buffer(.127,join_style=2).difference(UPPER_PLAN.buffer(-.033))
    low=h.group("roof.recessed_court_surround","roof",FORM,state="photo_estimated")
    # The lower return is a removable hypothesis. The surrounding high L footprint comes from the aerial outline.
    low("roof_deck",prism(lower,FLOORS["L4"]-.14,FLOORS["L4"]+.027))
    outer=lower.difference(lower.buffer(-.183,join_style=2)).difference(UPPER_PLAN.buffer(.25))
    low("stone",prism(outer,FLOORS["L4"]+.024,FLOORS["L4"]+.836))
    mechanical=h.group("roof.display_service_extractors","equipment",FORM,state="inferred")
    for x,y in ((-12.94,3.21),(-12.32,14.83),(2.25,-15.54)):
        rectangle(mechanical,"stone",(x-1.02,y-.66,x+1.02,y+.66),EAVE+.106,EAVE+.33,.036)
        rectangle(mechanical,"metal",(x-.789,y-.401,x+.789,y+.401),EAVE+.28,EAVE+.764,.052)
        for r in np.linspace(x-.625,x+.625,9):
            rectangle(mechanical,"roof_joint",(r-.021,y-.331,r+.021,y+.331),EAVE+.735,EAVE+.789,.009)
    use=h.group("roof.walkway_drain_channels","trim",FORM,state="inferred")
    for a,b,y in ((-16.8,16.76,-6.76),(-5.85,16.77,-18.91),(-16.42,-6.36,19.04)):
        for j,x in enumerate(np.arange(a,b,1.66)):
            end=min(x+1.627,b)
            if end-x>.034:
                rectangle(use,"stone",(x,y-.085,end,y+.085),EAVE+.115,EAVE+.169,.008)
    for x in (-14.96,-6.4):
        for y in np.arange(-5.87,19.1,2.22):
            rectangle(use,"stone",(x-.09,y,x+.09,y+2.16),EAVE+.115,EAVE+.166,.008)
    for x,y in ((-6.26,18.62),(14.34,-6.48),(14.98,-5.68)):
        z=EAVE+.12
        rectangle(use,"metal",(x-.165,y-.171,x+.165,y+.173),z-.018,z+.097,.017)
        for d in np.linspace(-.102,.102,6):
            rectangle(use,"mullion",(x-.137,y+d-.008,x+.138,y+d+.008),z+.087,z+.102,.003)
    h.roof_spec={"main_deck_display_z_m":EAVE+.117,"tower_ridge_without_tile_m":49.66,
                 "lower_roof_display_z_m":FLOORS["L4"]+.027,
                 "lower_return_role":"inferred_editable_lower_roof_not_measured"}


def build_exterior(h):
    south(h)
    flank(h)
    roof_decks(h)
    tower_roof(h)
    portico(h)
