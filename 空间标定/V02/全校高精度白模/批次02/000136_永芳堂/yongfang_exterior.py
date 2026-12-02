"""Four planned elevations checked against post-renovation photos, and site approaches."""

import math
from collections import Counter

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from model_mesh import cuboid, elliptical_arch, loft, prism, relief_bricks, ring_segment, tube
from terrain_surface import mesh_on_ground


EVIDENCE = ("YF-PLAN18", "YF-FIELD21", "YF-TOUR0")


def openings(h, direction):
    z = h.z["L1"]
    principal = []
    if direction in ("E", "W"):
        for i, y in enumerate((-8.55, -5.03, -1.24, 2.56, 6.08)):
            large = i in (1, 2, 3)
            w = 1.48 if large else 1.05
            if direction == "W":
                w *= .83
            opening = elliptical_arch(y, w, z-.003 if direction == "E" else z+.54, z+5.12, 1.27 if large else .96, 38)
            principal.append((opening, large and direction == "E", "arched"))
        for i,base in enumerate((7.16,10.52)):
            principal.extend((box(y-1.12, z+base+.48, y+1.12, z+base+2.68), False, "window")
                             for y in (-8.54,-5.0,-1.24,2.55,6.05) if direction!="E" or i==0 or y!=-1.24)
        if direction == "W":
            principal.extend((box(y-1.08,z+15.43,y+1.08,z+16.96), False, "window")
                             for y in (-8.54,-5,-1.24,2.55,6.05))
        return principal
    for x in np.linspace(-21.2, 27.4, 13):
        if direction == "S" and -10.3 < x < 10.2:
            tall = abs(x) < 6.2
            center = x
            p = elliptical_arch(center, 1.33, z-.003, z+3.95, 1.1, 38) if tall else box(x-1.1, z+.24, x+1.1, z+5.12)
            principal.append((p, tall, "arched" if tall else "window"))
        else:
            isdoor = direction == "N" and 2.5 < x < 4.5
            p = elliptical_arch(x, 1.13, z-.003 if isdoor else z+.50, z+2.48, .67, 30)
            principal.append((p, isdoor, "arched"))
        for i, base in enumerate((4.,7.8,11.7)):
            if direction=="S" and -10.3 < x < 10.2 and i == 0:
                continue
            principal.append((box(x-1.01,z+base+.54,x+1.01,z+base+2.47), False, "window"))
    return principal


def frame(add, p, plane, offset, facing, opened, kind):
    sub = p.buffer(-.068, quad_segs=6)
    x0, z0, x1, z1 = p.bounds
    center = (x0+x1) *.5
    add("metal", prism(p.difference(sub), -.12, .025, plane, offset, facing))
    clear_x = min((x1-x0)*.39, .98)
    inner = sub.difference(box(center-clear_x,z0-.1,center+clear_x,z0+2.74)) if opened else sub
    if inner.is_empty:
        return
    if not opened or (z1-z0 > 2.82):
        add("glass", prism(inner, -.112, -.099, plane, offset, facing))
    if not opened:
        add("window_reveal", prism(box(x0-.084,z0-.105,x1+.084,z0-.005),
                                   -.24,.14,plane,offset,facing))
    vert = [box(x-.025,z0,x+.025,z1) for x in np.linspace(x0,x1,5)[1:-1]]
    h = [z0+(z1-z0)*p for p in (.32,.59,.78)]
    if opened:
        h = list(h) + [z0+2.74]
    strips = unary_union([*vert, *[box(x0,i-.025,x1,i+.025) for i in h]]).intersection(inner)
    if strips.area > 1e-5:
        add("metal", prism(strips, -.078, .016, plane, offset, facing))
    if kind=="arched":
        angle_z = z1 - min((x1-x0)*.48,1.23)
        radius_z = z1-angle_z
        arc = Polygon([(center+(x1-x0)*.51*math.cos(t), angle_z+(radius_z+.11)*math.sin(t))
                       for t in np.linspace(0, math.pi, 53)])
        patch = arc.difference(p.buffer(.013))
        if patch.area>1e-5:
            add("arch",prism(patch,-.009,.036,plane,offset,facing))
        for t in np.radians((27,55,95,132,157)):
            xx, zz = center+(x1-x0)*.47*math.cos(t), angle_z+.95*radius_z*math.sin(t)
            spoke=LineString([(center,angle_z),(xx,zz)]).buffer(.019,cap_style="flat").intersection(inner)
            if spoke.area>1e-5:
                add("metal",prism(spoke,-.071,.035,plane,offset,facing))
    if opened:
        # Park both framed leafs open against the stone reveal.
        axis_u = np.array([0.,1.,0.]) if plane=="yz" else np.array([1.,0.,0.])
        outward = np.array([facing,0.,0.]) if plane=="yz" else np.array([0.,facing,0.])
        point = np.array([offset,center,z0]) if plane=="yz" else np.array([center,offset,z0])
        leaf = clear_x-.045
        for sign in (-1,1):
            hinge=point+axis_u*clear_x*sign + outward*.04
            vv=-axis_u*sign*.39+outward*.92
            pp=-axis_u*sign*.92-outward*.39
            for edge, a, b, c, d, zz0, zz1 in (
                ("metal",0,.02,leaf,.06,.016,.09), ("metal",0,.02,leaf,.06,2.50,2.57),
                ("metal",0,.02,.047,.061,.09,2.50), ("metal",leaf-.052,.02,leaf,.061,.09,2.50),
                ("glass",.047,.031,leaf-.052,.043,.09,2.50)):
                raw=cuboid(a,b,c,d,zz0,zz1)
                raw["vertices"]=[tuple(hinge+vv*i+pp*j+(0,0,k)) for i,j,k in raw["vertices"]]
                raw["faces"] = raw["faces"] if np.linalg.det(np.column_stack((vv,pp,[0,0,1]))) > 0 else [f[::-1] for f in raw["faces"]]
                add(edge,raw)
            for dx in (-.015,.015):
                q=hinge+vv*(leaf-.13)+pp*(.105+dx)
                r=q-(0,0,.24)+np.array([0.,0.,1.16])
                add("metal",tube([tuple(r),tuple(r+(0.,0,.29))],.012,12),True)


def facade(h, key, direction, span, offset, low, high, items, *, brick=True):
    facing = 1 if direction in ("E","N") else -1
    axis = "yz" if direction in ("E","W") else "xz"
    boundary = box(span[0], low, span[1], high)
    cuts = [p.intersection(boundary) for p, _, _ in items if p.intersection(boundary).area > .04]
    solid = boundary.difference(unary_union(cuts))
    ext = h.group("shell."+key, "wall", EVIDENCE, state="photo_estimated", walk="obstacle")
    main_id = ext("mortar", prism(solid,-.33,0,axis,offset,facing))
    if len(h.control)<4:
        h.anchor(main_id, min(3*len(h.control),len(h.rows[main_id]["vertices"])-1))
    for i,(p, opened, kind) in enumerate(items):
        clean=p.intersection(boundary)
        if clean.area>.05 and clean.geom_type=="Polygon" and clean.area>p.area*.85:
            source = h.group("frame."+key+"."+str(i), "door" if opened else "window", EVIDENCE,
                             state="photo_estimated", walk="obstacle")
            frame(source, clean, axis, offset, facing, opened, kind)
    trims = h.group("courses."+key, "trim", EVIDENCE, state="photo_estimated")
    z = h.z["L1"]
    cap_bands = [-.39, 6.66, 10.48, 14.87, high-z-.26] if direction in ("E","W") else [-.39, 7.64, 11.56, 15.48, high-z-.26]
    if key.startswith("tower"):
        cap_bands.insert(1,3.05)
    for i, a in enumerate(sorted(set(cap_bands))):
        contraction = .008 if i in (0,4) else .055
        for sh in (-.105,.06):
            band = boundary.intersection(box(span[0],z+a+sh-.043,span[1],z+a+sh+.033)).difference(unary_union(cuts))
            if band.area>.01:
                trims("limestone",prism(band,-.002,.12+contraction,axis,offset,facing))
    surface = solid.difference(unary_union([box(span[0],z+a-.153,span[1],z+a+.103) for a in cap_bands]))
    if brick:
        relief_bricks(ext,surface,axis,offset,facing,course=.135,length=.288,rise=.012)
    else:
        ext("brick",prism(surface,-.002,.009,axis,offset,facing))
    plinth=solid.intersection(box(span[0],low,span[1],z+.26))
    if plinth.area>.02:
        trims("granite",prism(plinth,-.012,.053,axis,offset,facing))


def tiled_roof(h, key, rect, eave, ridge, *, tower=False):
    x0,y0,x1,y1=rect
    apron=.48 if tower else .46
    x0-=apron; y0-=apron; x1+=apron; y1+=apron
    sx=(x1-x0)*(.34 if tower else .14)
    sy=(y1-y0)*(.44 if tower else .44)
    perimeter=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    top=[(x0+sx,y0+sy),(x1-sx,y0+sy),(x1-sx,y1-sy),(x0+sx,y1-sy)]
    add=h.group("roof."+key,"roof", EVIDENCE,state="photo_estimated")
    trim=h.group("roof.edges."+key,"trim",EVIDENCE,state="photo_estimated")
    rings=[[(x,y,eave-.195) for x,y in perimeter],[(x,y,eave) for x,y in perimeter]]
    for f in np.linspace(.04,1.,18):
        z=eave+(ridge-eave)*(.79*f+.21*f*f)
        rings.append([(a*(1-f)+c*f,b*(1-f)+d*f,z)
                      for (a,b),(c,d) in zip(perimeter,top)])
    add("tiles_dark",loft(rings),True)
    for i in range(4):
        a,b=np.array(perimeter[i]),np.array(perimeter[(i+1)%4])
        c,d=np.array(top[i]),np.array(top[(i+1)%4])
        trim("tiles_edge",tube([(*a,eave+.017),(*b,eave+.017)],.075,12),True)
        count=math.ceil(np.linalg.norm(b-a)/.260)
        for j in range(1,count):
            k=j/count
            p=a*(1-k)+b*k; q=c*(1-k)+d*k
            verts=[(*(p*(1-f)+q*f),eave+.015+(ridge-eave)*(.79*f+.21*f*f))
                   for f in np.linspace(0,1.,14)]
            add("tiles",tube(verts,.047,8),True)
        trim("tiles_edge",tube([(*a,eave+.04),(*c,ridge+.043)],.086,12),True)
    add("tiles_edge",loft([[(x,y,ridge-.015) for x,y in top],[(x,y,ridge+.089) for x,y in top]]),True)


def canopy(h, name, direction, u0, u1, a0, a1, lo, hi):
    add=h.group("porch_roof."+name,"roof",EVIDENCE,state="photo_estimated")
    local=lambda u,a,z: (u,a,z) if direction=="S" else (a,u,z)
    profile = [(a0*(1-f)+a1*f,lo+(hi-lo)*(.77*f+.23*f*f)) for f in np.linspace(0.,1.,17)]
    bands=[[local(u,a,z-.166) for a,z in profile]+[local(u,a,z) for a,z in profile[::-1]]
           for u in (u0,u1)]
    add("tiles_dark",loft(bands))
    for u in np.linspace(u0+.1,u1-.1,math.ceil((u1-u0)/.225)):
        add("tiles",tube([local(u,a,z+.033) for a,z in profile],.048,8),True)
    add("limestone",tube([local(u0,a0,lo-.12),local(u1,a0,lo-.12)],.092,12),True)


def make_exterior(h):
    z=h.z["L1"]
    for direct, span, offset in (
        ("E",(-10.90,8.60),36.25),("W",(-10.90,8.60),-27.40),
        ("S",(-22.95,29.25),-15.05),("N",(-22.95,29.25),12.55)):
        facade(h,"main."+direct,direct,span,offset,z-.68,z+(17.93 if direct in ("S","N","W") else 13.92),
               openings(h,direct))
    for name, rect in h.towers.items():
        x0,y0,x1,y1=rect
        ring=h.plan.boundary
        for direct, coords in (("N",((x0,y1),(x1,y1))),("S",((x0,y0),(x1,y0))),
                               ("W",((x0,y0),(x0,y1))),("E",((x1,y0),(x1,y1)))):
            line = LineString(coords).intersection(ring)
            if line.is_empty:
                continue
            for i, segment in enumerate(getattr(line,"geoms",(line,))):
                if segment.geom_type!="LineString" or segment.length<.25:
                    continue
                u=0 if direct in ("N","S") else 1
                span=tuple(sorted((segment.coords[0][u],segment.coords[-1][u])))
                center=sum(span)*.5
                w=min(1.10,.30*segment.length)
                tall=(direct=="E" and name in ("SE","NE"))
                apertures=[(elliptical_arch(center,w,z+.77,z+(4.8 if tall else 2.85),.78,28),False,"arched")] if segment.length>3 else []
                if segment.length>4:
                    for h0 in ((7.49,11.12) if tall else (4.34,8.09,11.91)):
                        for u0 in (center-.52,center+.52):
                            if tall and h0>10:
                                apertures.append((elliptical_arch(u0,.37,z+h0+.45,z+h0+1.85,.51,24),False,"arched"))
                            else:
                                apertures.append((box(u0-.365,z+h0+.45,u0+.365,z+h0+2.40),False,"window"))
                facade(h,"tower."+name+"."+direct+"."+str(i),direct,span,coords[0][1-u],
                       z-.68,z+18.62,apertures)
        tiled_roof(h,"tower."+name,rect,z+18.63,z+20.4,tower=True)
    tiled_roof(h,"main",(-27.37,-15.05,31.35,12.55),z+17.88,z+19.4)
    canopy(h,"east","E",-11.34,9.13,36.97,30.79,z+14.05,z+18.26)
    closure=h.group("porch_roof.east_side_closures","roof",EVIDENCE,state="photo_estimated")
    line=Polygon([(30.79,z+18.26),(36.27,z+14.68),(36.27,z+13.89),(32.0,z+13.89),(30.79,z+17.83)])
    for y in (-10.87,8.58):
        closure("brick",prism(line,-.145,.145,"xz",y))
    closure("brick",cuboid(31.03,-10.87,31.31,8.58,z+13.79,z+18.21))
    canopy(h,"south","S",-11.3,11.5,-15.70,-14.32,z+6.56,z+7.83)
    add=h.group("roof.infrastructure","equipment",("YF-PLAN18",),state="photo_estimated")
    for x,y in ((-5.9,-2.0),(-3.6,2.1)):
        add("wall_white",cuboid(x,y,x+3.86,y+2.10,z+18.43,z+20.04))
        add("limestone",cuboid(x-.10,y-.10,x+3.97,y+2.22,z+20.035,z+20.165))
    from yongfang_interior import mark
    label=h.group("plaque.east", "trim", ("YF-FIELD21",),state="photo_estimated")
    label("plinth_dark",cuboid(36.25,-2.67,36.307,.185,z+11.52,z+12.27))
    mark(h, "name_east", "永 芳 堂", (36.330,-1.25,z+11.89), .59, "E", ("YF-FIELD21",))
    mark(h, "name_south", "永 芳 堂", (1.15,-15.188,z+6.01), .67, "S", ("YF-FIELD21",))


def soften(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)


def review_apron(h, terrain):
    vertices, faces=terrain["vertices"],terrain["faces"]
    counts=Counter(tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in faces for i in range(len(f)))
    cart=h.terrain["bounds_xy_m"]
    polygon=box(*cart)
    exterior=[]
    for i,j in counts:
        if counts[(i,j)]!=1:
            continue
        a=h.xyz(*vertices[i]);b=h.xyz(*vertices[j])
        if max(polygon.boundary.distance(Point(q[:2])) for q in (a,b))<.0009:
            exterior.extend(((i,a),(j,b)))
    ring={i:q for i,q in exterior}
    if len(ring)<8:
        raise ValueError("无法识别显示地形的外边界")
    origin=((cart[0]+cart[2])/2,(cart[1]+cart[3])/2)
    base=sorted(ring,key=lambda i: math.atan2(ring[i][1]-origin[1],ring[i][0]-origin[0]))
    original=[tuple(vertices[i]) for i in base]
    offsets=[]
    for x,y,z in original:
        xx,yy,_=h.xyz(x,y,z)
        a,b=xx-origin[0],yy-origin[1]
        factor=min((abs((cart[2]-cart[0])/2+15)/max(abs(a),1e-6)),
                   (abs((cart[3]-cart[1])/2+15)/max(abs(b),1e-6)))
        px,py=h.local((origin[0]+a*factor,origin[1]+b*factor))
        offsets.append((float(px),float(py),z-.022*math.hypot(px-x,py-y)))
    n=len(original)
    return {"vertices": original+offsets,
            "faces":[face for i in range(n) for face in ((i,i+n,(i+1)%n+n),(i,(i+1)%n+n,(i+1)%n))]}


def make_site(h):
    z=h.z["L1"]
    grade_est = h.field.z_mapping
    east = (36.25, -10.9, 39.05, 8.60)
    south = (-9.8, -17.37, 11.56, -15.05)

    def level_at(x,y):
        f=grade_est((x,y))[0]
        ex=max(0,x-39.05)
        sy=max(0,-17.37-y)
        de=math.hypot(ex/13.5, max(-10.9-y,0,y-8.60)/4.1)
        ds=math.hypot(sy/10.2, max(-9.8-x,0,x-11.56)/3.6)
        a=(1-soften(de)) if x>=36.20 else 0
        b=(1-soften(ds)) if y < -15.0 else 0
        east_grade=z-.60-.041*ex
        south_grade=z-.48+.053*sy
        return (1-b)*((1-a)*f+a*east_grade) + b*south_grade

    site_hole=unary_union([h.plan,box(*east),box(*south)])
    bounds_local=Polygon(h.local(list(box(*h.terrain["bounds_xy_m"]).exterior.coords)))
    control_box=box(-40.,-29.1,55.0,18.).intersection(bounds_local.buffer(-.15))
    sample_x, sample_y = np.linspace(-40,55,96), np.linspace(-29.1,18,49)
    subdivisions = [box(x,y,nx,ny).intersection(control_box) for x,nx in zip(sample_x,sample_x[1:])
                    for y,ny in zip(sample_y,sample_y[1:])]
    whole=[item.difference(site_hole) for item in subdivisions]
    diagnostic=mesh_on_ground(h.field,whole)
    heights = [(p[2],level_at(*p[:2])) for p in diagnostic["vertices"]]
    diagnostic["vertices"] = [(*p[:2], q[1]) for p,q in zip(diagnostic["vertices"],heights)]
    volume=[0.,0.]
    for f in diagnostic["faces"]:
        pts=np.array([diagnostic["vertices"][i] for i in f])
        a,b=pts[1,:2]-pts[0,:2],pts[2,:2]-pts[0,:2]
        area=abs(a[0]*b[1]-a[1]*b[0])*.5
        if area<1e-10:
            continue
        differences=[heights[i][1]-heights[i][0] for i in f]
        for direction in (0,1):
            volume[direction]+=area*sum(max(0,(-1)**direction*dd) for dd in differences)/3
    a0,b0,a1,b1=h.plan.bounds
    add=h.group("site.merged_surface","site",("V01/校园显示地形","YF-TOUR0","YF-FIELD21"),walk="support")
    add("site",diagnostic,True)
    native=mesh_on_ground(h.field,[bounds_local.difference(control_box).difference(site_hole)])
    view=h.group("context.unmodified","reference",("V01/校园显示地形",))
    view("site",native,True)
    apron=h.group("context.apron","reference",("V01/校园显示地形",))
    apron("site",review_apron(h,native),True)
    base=h.group("base.closed_at_display_terrain","foundation",("V01/校园显示地形","YF-PLAN18"))
    for x0,y0,x1,y1 in (h.main.bounds,*h.towers.values()):
        base("granite",cuboid(x0+.055,y0+.055,x1-.055,y1-.055,14.08,z-.08))
    approach=h.group("site.stone_steps","stair",("YF-TOUR0","YF-FIELD21"),state="photo_estimated",walk="support")
    for j in range(4):
        a=39.05-(j+1)*.33
        zz=z-.60+(j+1)*.15
        approach("limestone",cuboid(a,east[1],a+.33,east[3],z-.67,zz))
    approach("limestone",cuboid(east[0],east[1],37.73,east[3],z-.67,z))
    for j in range(3):
        b=-17.37+j*.33
        zz=z-.48+(j+1)*.16
        approach("limestone",cuboid(south[0],b,south[2],b+.33,z-.65,zz))
    approach("limestone",cuboid(south[0],-16.38,south[2],south[3],z-.65,z))
    for name, x, y in (("southwest",-20,-16.34),("northwest",-21,14),("northeast",28,14.34),
                       ("southeast",24.03,-16.24),("east_approach",40.45,-1.24),("south_approach",3.10,-18.6)):
        h.contact(name,x,y,level_at(x,y))
    east_points = [(x,-1.24,level_at(x,-1.24)) for x in (48.0,45.0,42.0,39.18)]
    east_points.extend((39.05-(j+.53)*.33,-1.24,z-.60+(j+1)*.15) for j in range(4))
    east_points.extend((x,-1.24,z) for x in (37.0,36.63,36.26,35.95,35.63,34.1,32.25))
    h.path("plaza_to_east_lobby","L1",east_points)
    sx=3.1
    south_points=[(sx,y,level_at(sx,y)) for y in (-24,-21,-18.0,-17.48)]
    south_points.extend((sx,-17.37+(j+.5)*.33,z-.48+(j+1)*.16) for j in range(3))
    south_points.extend((sx,y,z) for y in (-16.11,-15.43,-15.06,-14.91,-14.56,-13.92,-12.82))
    h.path("south_lane_to_entrance","L1",south_points)
    return {"clip_world_xy":list(h.world_polygon(control_box).exterior.coords),
            "rough_display_fill_m3":volume[0],"rough_display_cut_m3":volume[1],
            "max_raise_m":max(y-x for x,y in heights),"max_lower_m":max(x-y for x,y in heights),
            "quantity_method":"positive/negative nodal-linear approximate integration; excludes stonework and service level",
            "reference_road_conserved":"way/300949474 north of local y 18.2",
            "east_steps":4,"south_steps":3}
