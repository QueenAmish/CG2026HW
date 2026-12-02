"""Measured-coordinate curtain-wall components and two controlled approaches."""

import math
from collections import Counter

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from lingnan_core import (
    COURT, CROWN_Z, FLOORS, GROUND, NORTH, PORTAL_HALF, SIDE, UPPER_FLAT,
    cuboid, disk, eased_box, frontage, loft, mesh_on_ground, prism, rectangle, sphere, tube, turned,
)


def point(side,u,n,z):
    if side=="N":
        return (u,frontage(u)+n,z)
    if side=="S":
        return (u,-frontage(u)-n,z)
    if side=="W":
        return (-SIDE-n,u,z)
    return (SIDE+n,u,z)


def facade_strip(side,a,b,z0,z1,front,depth=.035):
    points=[(a,front-depth,z0),(b,front-depth,z0),(b,front,z0),(a,front,z0)]
    surface=loft([[point(side,u,n,zz) for u,n,_ in points] for zz in (z0,z1)])
    if side in ("S","W"):
        surface["faces"]=[list(reversed(f)) for f in surface["faces"]]
    return surface


def roof_height(side,x):
    if side in ("E","W") or abs(x)>=9.30:
        return UPPER_FLAT
    return UPPER_FLAT+1.28*max(0.,1-(x/9.30)**2)**.88


def roof_panel(side,a,b,z0,n0,n1):
    x=[(a,n0),(b,n0),(b,n1),(a,n1)]
    levels=[[point(side,u,v,z0) for u,v in x],[point(side,u,v,roof_height(side,u)) for u,v in x]]
    f=loft(levels)
    if side in ("S","W"):
        f["faces"]=[list(reversed(q)) for q in f["faces"]]
    return f


def mullion_face(h,side):
    f1=FLOORS["L1"]; top=UPPER_FLAT
    source=NORTH if side=="N" else ("LN-ROOF","LN-DESIGN")
    state="photo_estimated" if side=="N" else "inferred"
    facade=h.group("facade."+side+".mullions","wall",source,state=state,walk="obstacle")
    glass=h.group("facade."+side+".panes","window",source,state=state,walk="obstacle")
    lower=h.group("facade."+side+".plinth","foundation",source,state=state,walk="obstacle")
    mullions=np.unique(np.round(np.concatenate((np.linspace(-SIDE,SIDE,25),
                [-PORTAL_HALF,PORTAL_HALF,-4.65,4.65,-8.0,8.0])),6)).tolist()
    levels=[f1+.065, f1+1.10,f1+2.34,f1+3.66,f1+4.94,f1+6.18,f1+7.47,f1+8.77,f1+10.06,top]
    for x in mullions:
        if not (side in ("N","S") and abs(x)<PORTAL_HALF):
            temp_height=f1+.005
        else:
            temp_height=f1+2.75
        facade("mullion",facade_strip(side,x-.026,x+.026,temp_height,roof_height(side,x),.043,.195))
    for i,(a,b) in enumerate(zip(mullions,mullions[1:])):
        middle=(a+b)/2
        in_portal=side in ("N","S") and abs(middle)<PORTAL_HALF
        for z in levels:
            if z< f1+2.74 and in_portal:
                continue
            facade("mullion",facade_strip(side,a,z0=z-.027,b=b,z1=z+.023,front=.046,depth=.113))
        for j,(z0,z1) in enumerate(zip(levels,levels[1:])):
            if in_portal:
                if z1<=f1+2.77:
                    continue
                z0=max(z0,f1+2.77)
            glaze="curtain_soft" if (i+2*j)%11==5 else "curtain_glass"
            glass(glaze,facade_strip(side,a+.030,b-.030,z0+.030,z1-.031,-.015,.027))
        high=min(roof_height(side,a),roof_height(side,b))
        if side in ("N","S") and high>top+.014:
            glass("curtain_soft",roof_panel(side,a+.026,b-.026,top+.010,-.044,-.015))
        if not in_portal:
            lower("plinth",facade_strip(side,a,b,10.15,f1+.064,.029,.35))
    ftop=facade("mullion",facade_strip(side,-SIDE,SIDE,top-.145,top+.018,.04,.20))
    h.anchors(ftop,(0,len(h.rows[ftop]["vertices"])-1))


def curtain_portal(h,direction):
    f1=FLOORS["L1"]; k=1 if direction=="N" else -1
    photo=NORTH if direction=="N" else ("LN-ROOF","LN-DESIGN")
    post=h.group("portal."+direction+".lintel","trim",photo,state="photo_estimated" if k==1 else "inferred",walk="obstacle")
    y=k*15.10
    for x in (-2.41,2.41):
        rectangle(post,"limestone",(x-.19,min(y,k*14.58),x+.19,max(y,k*14.58)),f1,f1+3.08,.029)
        rectangle(post,"plinth",(x-.235,min(y+.02*k,k*14.48),x+.235,max(y+.02*k,k*14.48)),f1,f1+.13,.009)
    coords=[(x,k*(15.22+.39*(1-(x/2.5)**2))) for x in np.linspace(-2.50,2.50,75)]
    roof=Polygon(coords+[(x,y-k*.72) for x,y in coords[::-1]])
    post("limestone",prism(roof,f1+2.69,f1+3.24))
    post("mullion",prism(roof.buffer(.06,quad_segs=2),f1+3.22,f1+3.34))
    for x in np.linspace(-2.13,2.13,7):
        yy=k*(14.95+.39*(1-(x/2.5)**2))
        post("light",turned(x,yy,[(f1+2.672,.062),(f1+2.693,.068),(f1+2.735,.075)],20))
    door=h.group("portal."+direction+".true_glass_entries","door",photo,walk="obstacle")
    for x in (-2.21,2.21,-1.25,1.25):
        rectangle(door,"mullion",(x-.047,y-.14,x+.047,y+.14),f1+.012,f1+2.69)
    for x in (-1.725,1.725):
        rectangle(door,"curtain_clear",(x-.431,y-.036,x+.431,y+.017),f1+.05,f1+2.66)
    rectangle(door,"mullion",(-2.21,y-.095,2.21,y+.095),f1+2.648,f1+2.69)
    for s in (-1,1):
        xp=s*1.215;yp=y-k*.013
        for thick in (.0,.041):
            for high in (.086,2.57):
                rectangle(door,"mullion",(xp-thick-.021,min(yp,yp-k*.94),xp-thick+.022,max(yp,yp-k*.94)),
                          f1+high-.025,f1+high+.025)
        for off in (.0,.915*k):
            rectangle(door,"mullion",(xp-.041,yp-off-.027,xp+.041,yp-off+.027),f1+.064,f1+2.59)
        rectangle(door,"curtain_clear",(xp-.014,min(yp-k*.87,yp-k*.055),xp+.014,max(yp-k*.87,yp-k*.055)),
                  f1+.100,f1+2.54)
        for dy in (.66,.72):
            door("metal",tube([(xp+.072*s,yp-k*dy,f1+.922),(xp+.072*s,yp-k*dy,f1+1.25)],.017,13),True)
    if direction=="N":
        h.label("lettering.north_cn","堂 南 嶺",(0,15.619,f1+3.019),.40,"N",NORTH)
        h.label("lettering.north_en","LINGNAN HALL",(0,15.617,f1+2.807),.125,"N",NORTH)


def upper_envelope(h):
    rim=h.group("roof.square_and_annular","roof",("LN-ROOF","LN-DESIGN","LN-FUND"),state="photo_estimated")
    deck=h.plan
    lid=disk(8.43)
    rim("roof_deck",prism(deck.difference(lid),UPPER_FLAT-.22,UPPER_FLAT-.045))
    outer=disk(14.23); collar=outer.difference(lid)
    rim("roof_band",prism(collar,UPPER_FLAT-.045,UPPER_FLAT+.078))
    railing=deck.difference(deck.buffer(-.117))
    rim("mullion",prism(railing,UPPER_FLAT-.035,UPPER_FLAT+.195))
    rim("plinth",prism(disk(8.48).difference(disk(8.23)),UPPER_FLAT-.005,CROWN_Z-.327))
    top=h.group("roof.crown.circular_glazing","roof",COURT,state="photo_estimated")
    openings=disk(5.04)
    top("roof_deck",prism(disk(8.25).difference(openings),CROWN_Z-.43,CROWN_Z-.28))
    # A shallow enclosed skydome. The visible circular ring is maintained independently.
    rings=[[(8.40*math.cos(t),8.40*math.sin(t),CROWN_Z-.335)
            for t in np.linspace(0,math.tau,210,endpoint=False)]]
    rings.extend([[(r*math.cos(t),r*math.sin(t),CROWN_Z-.335+.335*(1-(r/8.40)**2))
                   for t in np.linspace(0,math.tau,210,endpoint=False)] for r in np.linspace(8.40,.05,30)[1:]])
    top("skylight",loft(rings),True)
    for angle in np.linspace(0,math.tau,24,endpoint=False):
        path=[(r*math.cos(angle),r*math.sin(angle),CROWN_Z-.314+.335*(1-(r/8.40)**2))
              for r in np.linspace(.08,8.45,20)]
        top("roof_joint",tube(path,.027,9),True)
    for r in (1.48,3.52,5.04,6.96,8.41):
        z=CROWN_Z-.312+.335*(1-(r/8.40)**2)
        top("roof_joint",tube([(r*math.cos(a),r*math.sin(a),z) for a in np.linspace(0,math.tau,205)],.035,10),True)
    for s in (-1,1):
        add=h.group("roof."+("north" if s>0 else "south")+".bow_coping","roof",NORTH if s>0 else ("LN-ROOF",))
        coords=[(x,s*(frontage(x)-.10),roof_height("N",x)+.029) for x in np.linspace(-9.31,9.31,84)]
        add("mullion",tube(coords,.084,14),True)
    h.roof_spec={"plateau_z_m":UPPER_FLAT,"crown_peak_display_z_m":CROWN_Z,"crown_diameter_m":16.80}


def hermite(t):
    t=float(np.clip(t,0.,1.))
    return t*t*(3-2*t)


def steps(h, side, tread, width, count, grade):
    z=FLOORS["L1"]; facing=1 if side=="N" else -1
    front=(20.19 if side=="N" else 17.68)*facing
    rise=(z-grade)/count
    base=h.group("site.stair."+side,"stair",GROUND,state="photo_estimated" if side=="N" else "inferred",walk="support")
    walking=[]
    for idx in range(count):
        tip=front-idx*tread*facing
        tail=tip-tread*facing
        low,high=sorted((tip,tail))
        up=grade+(idx+1)*rise
        bounds=(-width*.50,low,width*.50,high)
        rectangle(base,"limestone",bounds,grade-.22,up)
        walking.append((0.,(low+high)*.5,up))
    end=front-count*tread*facing
    start=facing*frontage(0)
    # Close the inner landing flush up to the curved facade profile.
    door_y=facing*15.22
    inner=[(-width*.5,facing*14.59),(width*.5,facing*14.59)]
    span=Polygon(inner+[(width*.5,end),(-width*.5,end)])
    base("limestone",prism(span,grade-.22,z))
    hand=h.group("site.hand."+side,"handrail",GROUND,state="photo_estimated" if side=="N" else "inferred",walk="obstacle")
    for x in (-width*.50-.12,width*.50+.12):
        outline=Polygon([(front,grade-.22),(end,grade-.22),(end,z+.68),(front,grade+.45)])
        hand("plinth",prism(outline,-.131,.131,"yz",x))
        hand("limestone",tube([(x,front,grade+.48),(x,end,z+.69),(x,start,z+.69)],.081,14),True)
    # Top boundary is the exact same profile as the floor bottom, with no overlapping top plate.
    walking.extend((0.,yy,z) for yy in (end-facing*.24,door_y+facing*.03,door_y-facing*.003,facing*14.985,facing*14.61,
                                        facing*14.22,facing*13.63))
    return span.union(box(-width*.5,min(front,end),width*.5,max(front,end))),walking


def site(h):
    base=h.field.z_mapping
    north0=base((0,20.19))[0]
    north=FLOORS["L1"]-11*.145
    # The rear approach is documented only in plan. Allocate the rise to short stairs and a small ramp.
    south=FLOORS["L1"]-9*.170
    north_shape,north_walk=steps(h,"N",.32,5.60,11,north)
    south_shape,south_walk=steps(h,"S",.23,4.80,9,south)
    h.entry_intersection=h.plan.intersection(unary_union((north_shape,south_shape)))
    holes=unary_union((h.plan,north_shape,south_shape))
    area=box(-20.6,-23.5,20.6,23.5)
    context=Polygon(h.local(list(box(*h.terrain_bounds).exterior.coords)))
    def within(x,y):
        src=base((x,y))[0]
        north_band=math.hypot(max(abs(x)-4.48,0)/4.0,max(20.19-y,y-20.19,0)/3.10)
        south_band=math.hypot(max(abs(x)-3.1,0)/4.0,max(-17.68-y,y+17.68,0)/5.25)
        a=0. if y<16.2 else 1-hermite(north_band)
        b=0. if y>-14.8 else 1-hermite(south_band)
        n=src+a*(north-src)
        s=n+b*(south-n)
        return s
    cells=np.arange(-24.,24.1,.58)
    rectangles=[box(x,y,nx,ny).intersection(area).difference(holes)
                for x,nx in zip(cells,cells[1:]) for y,ny in zip(cells,cells[1:])]
    surface=mesh_on_ground(h.field,rectangles)
    v=np.array(surface["vertices"]); d=np.array([within(x,y) for x,y in v[:,:2]])-v[:,2]
    v[:,2]+=d
    surface["vertices"]=v.tolist()
    visible=h.group("site.blended_approaches","site",GROUND,walk="support")
    visible("terrain",surface,True)
    context_item=h.group("context.native","context",GROUND)
    context_item("terrain",mesh_on_ground(h.field,[context.difference(area)]),True)
    indices=np.asarray(surface["faces"])
    p=v[indices,:2]
    a,b=p[:,1]-p[:,0],p[:,2]-p[:,0]
    tri=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
    fill,cut=[float(tri@np.mean(np.maximum(0,d[indices]*k),axis=1)) for k in (1,-1)]
    for loc,x,y in (("north_left",-5,20.2),("north_right",5,20.2),("east",15.85,1.20),("west",-15.8,-.15),
                    ("south_left",-5.35,-18.4),("south_right",5.35,-18.4),("north_road",0,23.45)):
        h.contact(loc,x,y,within(x,y))
    for id,coords,y in (("north_ground_to_lobby", north_walk,[23.42,22.5,21.75,20.77,20.40,20.20]),
                        ("south_ground_to_lobby",south_walk,[-22.0,-21.1,-20.0,-19.10,-18.03,-17.70])):
        h.path(id,"L1",[(0.,v,within(0,v)) for v in y]+coords,.27)
    h.site={"patch_xy_world":list(h.xy_polygon(area).exterior.coords),"display_fill_m3":fill,"display_cut_m3":cut,
            "max_fill_m":float(max(d)),"max_cut_m":float(-min(d)),"north_frozen_ground_at_stair_m":north0,
            "north_tread_count":11,"south_tread_count":9,
            "north_step_foot_z_m":north,"south_step_foot_z_m":south}
    return within


def envelope(h):
    for side in ("N","S","E","W"):
        mullion_face(h,side)
    for side in ("N","S"):
        curtain_portal(h,side)
    upper_envelope(h)
