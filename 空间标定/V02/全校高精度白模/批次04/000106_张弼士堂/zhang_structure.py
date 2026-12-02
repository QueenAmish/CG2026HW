"""Archive-constrained elevations, real recessed openings, roofs and thresholds."""

import math

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from zhang_base import (
    FLOORS,WALL_X,WALL_Y,WALL,EAVE,RIDGE,LO_EAVE,ROOF_X,ROOF_Y,RIDGE_X,
    ENTRY_X,OUTER_ENTRY,FOOT_Y,HISTORY,PHOTO,GROUND,
    opening,plane_prism,beam,mesh_on_ground,rectangle,prism,cuboid,loft,tube,
)


WINDOWS_S = (-15.58,-13.33,-10.76,-8.26,-5.78,-3.28,-.72,1.75,4.23,6.70,9.14,11.65,14.17,16.03)
WINDOWS_N = (-15.67,-13.14,-10.67,-8.15,-5.65,-3.15,-.65,1.86,4.36,6.87,9.39,11.82,14.13,16.10)


def window_units(h, side, level, axis, face, placements):
    outside=-1 if side in {"S","W"} else 1
    spawn=h.group(f"facade.{side}.{level}.frames","window",PHOTO,level=level,state="photo_estimated",walk="obstacle")
    for at,width,sill,top,arch in placements:
        profile=opening(at,width,sill,top,arch)
        outer=profile.buffer(.030,join_style=2)
        inner=profile.buffer(-.081,join_style=2)
        frame=outer.difference(inner)
        aff=lambda surface,geom,lo,hi: spawn(surface,plane_prism(geom,axis,face,outside*lo,outside*hi))
        aff("mullion",frame,-.21,-.12)
        aff("glass",inner,-.171,-.146)
        aff("stone",box(at-width*.5-.091,sill-.077,at+width*.5+.091,sill+.013),-.16,.088)
        topbase=top-arch if arch else top-.08
        # Historic casements have a central meeting rail and narrower divisions within each leaf.
        bars=[]
        for u in (-.25,0,.25):
            q=at+width*u
            bars.append(box(q-.013,sill+.03,q+.013,topbase-.014))
        for rel in (.24,.47,.70):
            z=sill+(topbase-sill)*rel
            bars.append(box(at-width*.49,z-.014,at+width*.49,z+.014))
        if arch:
            from shapely.geometry import LineString
            bars.append(box(at-width*.54,topbase-.028,at+width*.54,topbase+.028))
            for a in np.linspace(.22,math.pi-.22,7):
                end=(at+math.cos(a)*width*.53,topbase+math.sin(a)*arch*1.06)
                bars.append(LineString([(at,topbase),end]).buffer(.011))
        aff("mullion",unary_union(bars).intersection(inner),-.145,-.108)
        if level!="B1":
            surround=opening(at,width+.204,sill+.14,top+.122,arch+.018).difference(profile.buffer(.018))
            aff("wall_band",surround.intersection(box(at-width,top-.30,at+width,top+.145)),0,.032)


def envelope(h):
    bands=list(FLOORS.items())
    for i,(level,z) in enumerate(bands):
        wall_top=bands[i+1][1] if i+1<len(bands) else EAVE+.122
        low=z-.253 if i==0 else z
        for side in "SNEW":
            long=side in "SN"
            span=WALL_X if long else WALL_Y-WALL+.02
            outside=-1 if side in "SW" else 1
            axis,face=("xz",outside*WALL_Y) if long else ("yz",outside*WALL_X)
            line=WINDOWS_S if side=="S" else WINDOWS_N if side=="N" else ((-5.70,-2.59,2.63,5.65) if side=="E" else (-5.85,-2.82,1.76,5.21))
            omit=[]
            if level=="B1":
                placements=[(at,.81,z+.88,z+1.83,0.) for n,at in enumerate(line) if n%2==0 or not long]
            else:
                placements=[(at,.98 if j%5 in (1,2) else 1.17,z+.83,z+2.69,.255 if level in {"L1","L2"} else 0.)
                            for j,at in enumerate(line)]
                if level=="L1" and side=="S":
                    placements=[values for values in placements if all(abs(values[0]-sgn*ENTRY_X)>1.44 for sgn in (-1,1))]
                    omit.extend(opening(sgn*ENTRY_X,1.60,z-.006,z+2.73,.59) for sgn in (-1,1))
                if level in {"L2","L3"} and side=="S":
                    placements=[values for values in placements if abs(values[0]+.38)>.89]
            holes=[*omit,*(opening(*row) for row in placements)]
            profile=box(-span,low,span,wall_top).difference(unary_union(holes))
            skin=h.group(f"facade.{side}.{level}.main","wall",PHOTO,level=level,state="photo_estimated",walk="obstacle")
            core=skin("masonry",plane_prism(profile,axis,face,0,-outside*WALL))
            if side=="S" and level in {"L1","L2","L3"}:
                h.anchors(core,(0,len(h.rows[core]["vertices"])-1))
            offsets=([-16.48,-11.92,-7.05,-2.26,2.92,8.08,12.93,16.60] if long else [-6.71,0,6.72])
            for edge in offsets:
                pier=profile.intersection(box(edge-.077,low,edge+.077,wall_top))
                skin("wall_band",plane_prism(pier,axis,face,0,outside*.057))
            for q,t in ((wall_top-.240,wall_top-.148),(z+.171,z+.228)):
                mark=profile.intersection(box(-span,q,span,t))
                skin("masonry_edge",plane_prism(mark,axis,face,outside*.018,outside*.069))
            window_units(h,side,level,axis,face,placements)
    footing=h.group("facade.base.footing","foundation",PHOTO,walk="obstacle")
    ring=h.plan.buffer(.052,join_style=2).difference(h.plan.buffer(-.34,join_style=2))
    footing("stone",prism(ring,FLOORS["B1"]-.48,FLOORS["B1"]+.20))


def portal(h, side):
    x=side*ENTRY_X
    floor=FLOORS["L1"]
    arch_top=floor+2.64
    pale=("ZB-HISTORY","ZB-PHOTO-CORNER","ZB-REPAIR")
    arcade=h.group(f"facade.S.portal.{side}","wall",pale,level="L1",state="photo_estimated",walk="obstacle")
    # A photograph shows three coaxial arches at the end porch and an open strip between them.
    for i,y in enumerate((OUTER_ENTRY,-8.97,-8.30)):
        clear=opening(x,1.66,floor-.012,arch_top,.59)
        body=box(x-1.24,floor-.42,x+1.24,arch_top+.27).difference(clear)
        arcade("masonry",prism(body,-.146,.146,"xz",y))
        voussoir=opening(x,1.91,floor+.03,arch_top+.145,.70).difference(clear)
        arcade("masonry_edge",prism(voussoir,-.156,.156,"xz",y))
        for a in np.linspace(0,math.pi,19,endpoint=False):
            p=(x+.858*math.cos(a),y-.158,arch_top-.60+.61*math.sin(a))
            q=(x+.972*math.cos(a),y-.158,arch_top-.60+.746*math.sin(a))
            beam(arcade,"masonry_joint",p,q,.014,.015)
        if i==0:
            facing=h.group(f"facade.S.portal_courses.{side}","trim",pale,level="L1",state="photo_estimated")
            for row,z in enumerate(np.arange(floor-.043,arch_top+.243,.088)):
                start=x-1.245-(row%2)*.117
                for u in np.arange(start,x+1.245,.234):
                    brick=body.intersection(box(u+.009,z+.007,u+.226,z+.080))
                    if brick.area>1e-4:
                        facing("masonry",prism(brick,-.162,-.147,"xz",y))
    for s in (-1,1):
        a=x+s*1.105
        rectangle(arcade,"masonry",(a-.142,OUTER_ENTRY+.075,a+.142,-WALL_Y+.027),floor-.48,arch_top+.139)
        rectangle(arcade,"masonry_edge",(a-.179,OUTER_ENTRY+.02,a+.179,-WALL_Y+.12),arch_top+.137,arch_top+.241,.016)
    cap=h.group(f"facade.S.portal_cover.{side}","roof",pale,level="L1",state="photo_estimated")
    rectangle(cap,"masonry_edge",(x-1.311,OUTER_ENTRY-.156,x+1.311,-WALL_Y+.074),arch_top+.225,arch_top+.401,.024)
    rectangle(cap,"stone",(x-1.35,OUTER_ENTRY-.186,x+1.35,-WALL_Y+.066),arch_top+.394,arch_top+.456,.014)
    rectangle(cap,"masonry",(x-1.24,OUTER_ENTRY-.092,x+1.24,OUTER_ENTRY+.027),arch_top+.45,arch_top+.589,.013)
    for s in (-1,1):
        xa,xb=sorted((x+s*1.244,x+s*1.128))
        rectangle(cap,"masonry",(xa,OUTER_ENTRY-.011,xb,-WALL_Y+.066),arch_top+.45,arch_top+.563,.012)
    leaf=h.group(f"facade.S.open_leaf.{side}","door",pale,level="L1",state="photo_estimated",walk="obstacle")
    y=-WALL_Y+.18
    for s in (-1,1):
        u=x+s*.685
        rectangle(leaf,"oak",(u-.035,y,u+.035,y+.685),floor+.019,floor+2.013,.007)
        for lo,hi in ((floor+.17,floor+.78),(floor+1.02,floor+1.81)):
            rectangle(leaf,"wall_band",(u-.040,y+.084,u+.04,y+.59),lo,hi,.012)
        leaf("metal",tube([(u-.057,y+.534,floor+.94),(u+.057,y+.534,floor+.94)],.015,14),True)
    transom=opening(x,1.55,floor+2.0,floor+2.53,.46)
    leaf("mullion",prism(transom.difference(transom.buffer(-.049)),-.046,.025,"xz",-WALL_Y+.06))
    leaf("glass",prism(transom.buffer(-.049),-.012,.005,"xz",-WALL_Y+.06))


def roof_level(t):
    return EAVE+(RIDGE-EAVE)*(.64*t+.36*t*t)


def panel(vertices, quads, depth):
    n=len(vertices)
    lower=[(x,y,z-depth) for x,y,z in vertices]
    faces=[*quads,*(tuple(i+n for i in face[::-1]) for face in quads)]
    edges={}
    for row in quads:
        for a,b in zip(row,(*row[1:],row[0])):
            key=(min(a,b),max(a,b))
            if key in edges:
                edges[key]=None
            else:
                edges[key]=(a,b)
    faces.extend((b,a,a+n,b+n) for pair in edges.values() if pair for a,b in (pair,))
    return {"vertices":[*vertices,*lower],"faces":faces}


def upper_roof(h):
    for side in "SNEW":
        s=-1 if side in "SW" else 1
        along=side in "SN"
        add=h.group("roof.high."+side,"roof",HISTORY,state="photo_estimated")
        def surface(u,t):
            z=roof_level(t)
            half=ROOF_X-(ROOF_X-RIDGE_X)*t
            x,y=(u*half,s*ROOF_Y*(1-t)) if along else (s*half,u*ROOF_Y*(1-t))
            return x,y,z
        columns=np.linspace(-1,1,59)
        levels=np.linspace(0,1,33) if along else np.linspace(0,.999,28)
        points=[surface(u,t) for t in levels for u in columns]
        w=len(columns)
        faces=[]
        for j in range(len(levels)-1):
            for i in range(w-1):
                ids=(j*w+i,j*w+i+1,(j+1)*w+i+1,(j+1)*w+i)
                if (along and s==-1) or (not along and s==1):faces.append(ids)
                else:faces.append(ids[::-1])
        add("roof_deck",panel(points,faces,.156))
        max_u=ROOF_X if along else ROOF_Y
        span=ROOF_Y if along else ROOF_X-RIDGE_X
        for u in np.arange(-max_u+.10,max_u-.06,.237):
            cap=min(.998,(ROOF_X-abs(u))/(ROOF_X-RIDGE_X)) if along else min(.998,1-abs(u)/ROOF_Y)
            divisions=max(1,math.ceil(span*cap/.70))
            for l,r in zip(np.linspace(0,cap,divisions+1)[:-1],np.linspace(0,cap,divisions+1)[1:]):
                values=np.linspace(l,r+min(cap-r,.015),4)
                if along:
                    trace=[(u,s*ROOF_Y*(1-t),roof_level(t)+.031) for t in values]
                else:
                    trace=[(s*(ROOF_X-(ROOF_X-RIDGE_X)*t),u,roof_level(t)+.031) for t in values]
                add("roof_joint",tube(trace,.066,9),True)
        underside=h.group("roof.soffit."+side,"roof",PHOTO,state="photo_estimated")
        for u in np.arange(-max_u+.3,max_u-.2,.57):
            a=(u,s*ROOF_Y,EAVE-.156) if along else (s*ROOF_X,u,EAVE-.156)
            b=(u,s*(ROOF_Y-1.32),EAVE+.12) if along else (s*(ROOF_X-1.26),u,EAVE+.12)
            beam(underside,"oak",a,b,.115,.112)
    ridge=h.group("roof.main_ridge","roof",HISTORY,state="photo_estimated")
    ridge("roof_band",tube([(-RIDGE_X,0,RIDGE+.043),(RIDGE_X,0,RIDGE+.043)],.148,16),True)
    ridge("roof_joint",tube([(-RIDGE_X,0,RIDGE+.171),(RIDGE_X,0,RIDGE+.171)],.064,14),True)
    for sx in (-1,1):
        for sy in (-1,1):
            curve=[(sx*(ROOF_X-(ROOF_X-RIDGE_X)*t),sy*ROOF_Y*(1-t),roof_level(t)+.053) for t in np.linspace(0,1,22)]
            ridge("roof_joint",tube(curve,.095,12),True)
    h.roof_spec={"eave_display_z_m":EAVE,"main_ridge_display_z_m":RIDGE+.235,"main_ridge_length_m":2*RIDGE_X,
                 "eaves_x_size_m":2*ROOF_X,"eaves_y_size_m":2*ROOF_Y}


def lower_eaves(h):
    for side in "SN":
        s=1 if side=="N" else -1
        # The long earlier low roof is photograph-constrained. The rear return is shorter and separately inferred.
        inner=7.76
        outer=8.92 if s<0 else 8.49
        xa=18.10 if s<0 else 17.64
        roof=h.group("roof.porch."+side,"roof",PHOTO,state="photo_estimated" if s<0 else "inferred")
        poly=[(-xa,s*outer,LO_EAVE-.224),(xa,s*outer,LO_EAVE-.224),
              (xa,s*inner,LO_EAVE+.305),(-xa,s*inner,LO_EAVE+.305)]
        roof("roof_deck",panel(poly,[(0,1,2,3)] if s<0 else [(3,2,1,0)],.123))
        for x in np.arange(-xa+.077,xa-.070,.216):
            trace=[(x,s*(outer+(inner-outer)*t),LO_EAVE-.201+.53*t) for t in (0,.3,.7,1)]
            roof("roof_joint",tube(trace,.064,11),True)
        framework=h.group("facade."+side+".lean_to_supports","trim",PHOTO,level="L1",state="photo_estimated" if s<0 else "inferred",walk="obstacle")
        bounds=sorted((s*7.74,s*7.88))
        rectangle(framework,"oak",(-17.76,bounds[0],17.76,bounds[1]),LO_EAVE+.027,LO_EAVE+.208,.007)
        for x in np.linspace(-17.73,17.73,15):
            if s<0 and abs(abs(x)-ENTRY_X)<1.52:
                continue
            frame_a=(x,s*(WALL_Y+.015),LO_EAVE-.98)
            frame_b=(x,s*(outer-.048),LO_EAVE-.345)
            beam(framework,"oak",frame_a,frame_b,.112,.124)
            beam(framework,"oak",(x,s*(inner-.045),LO_EAVE+.172),frame_b,.123,.096)


def foundation_site(h):
    base=lambda x,y:h.field.z_mapping((x,y))[0]
    floor=FLOORS["L1"]
    panels=[]
    routes={}
    grades={}
    for side in (-1,1):
        x=side*ENTRY_X
        foot_y=FOOT_Y-.90 if side<0 else FOOT_Y
        natural=base(x,foot_y)
        count=max(4,round((floor-natural)/.15))
        rise=float(np.clip((floor-natural)/count,.113,.175))
        foot=floor-count*rise
        grades[f"{side:+d}"]={"native_at_foot_display_m":natural,"regrade_at_foot_display_m":foot,"steps":count,
                              "foot_y_local_m":foot_y,"step_rise_m":rise}
        porch=h.group(f"site.entry.{side}","stair",GROUND,state="photo_estimated",walk="support",level="L1")
        width=2.14
        tread=(OUTER_ENTRY-.242-foot_y)/count
        stations=[]
        for i in range(count):
            y=foot_y+i*tread
            top=foot+(i+1)*rise
            rectangle(porch,"stone",(x-width*.5,y,x+width*.5,y+tread),foot-.32,top)
            stations.append((x,y+tread*.49,top))
        slab_edge=-WALL_Y+.055
        rectangle(porch,"stone",(x-width*.54,OUTER_ENTRY-.242,x+width*.54,slab_edge),foot-.32,floor)
        stations.extend((x,y,floor) for y in (OUTER_ENTRY-.109,OUTER_ENTRY+.12,-8.93,-8.55,-8.23,-7.84,-7.47,-6.91))
        panels.extend((box(x-width*.5,foot_y,x+width*.5,OUTER_ENTRY-.242),
                       box(x-width*.54,OUTER_ENTRY-.242,x+width*.54,slab_edge)))
        routes[side]=(x,foot_y,stations)
    shapes=unary_union((h.plan,*panels))
    area=box(-22.8,-14.8,22.8,13.4)
    context=Polygon(h.local(list(box(*h.terrain_bounds).exterior.coords)))
    def graded(x,y):
        original=base(x,y)
        result=original
        for side in (-1,1):
            entry=grades[f"{side:+d}"]
            measure=math.hypot((x-side*ENTRY_X)/2.85,(y-entry["foot_y_local_m"])/2.05)
            t=max(0.,min(1.,measure))
            weight=1-t*t*(3-2*t)
            result+=weight*(entry["regrade_at_foot_display_m"]-original)
        return result
    samples=np.arange(-25,25.4,.57)
    rects=[box(x,y,nx,ny).intersection(area).difference(shapes) for x,nx in zip(samples,samples[1:])
           for y,ny in zip(samples,samples[1:])]
    surface=mesh_on_ground(h.field,rects)
    vertices=np.asarray(surface["vertices"])
    adjustment=np.array([graded(x,y) for x,y in vertices[:,:2]])-vertices[:,2]
    vertices[:,2]+=adjustment
    surface["vertices"]=vertices.tolist()
    h.group("site.blended_approaches","site",GROUND,walk="support")("terrain",surface,True)
    h.group("context.native","context",GROUND)("terrain",mesh_on_ground(h.field,[context.difference(area)]),True)
    indices=np.asarray(surface["faces"])
    v=vertices[indices,:2]
    a,b=v[:,1]-v[:,0],v[:,2]-v[:,0]
    areas=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
    fill,cut=[float(areas@np.mean(np.maximum(0,adjustment[indices]*m),axis=1)) for m in (1,-1)]
    for tag,x,y in (("north",0,8.15),("east",18.08,1.8),("west",-18.02,.7),("south",0,-8.35),
                    ("approach_left",-ENTRY_X,grades["-1"]["foot_y_local_m"]-.59),
                    ("approach_right",ENTRY_X,grades["+1"]["foot_y_local_m"]-.59),("street",0,-14.22)):
        h.contact(tag,x,y,graded(x,y))
    for side,(x,foot_y,stations) in routes.items():
        yseq=np.linspace(-14.19,foot_y-.064,6)
        h.path(f"street_through_arch_{side:+d}","L1",[(x,y,graded(x,y)) for y in yseq]+stations,.245)
    h.site={"patch_xy_world":list(h.xy_polygon(area).exterior.coords),"display_fill_m3":fill,"display_cut_m3":cut,
            "max_fill_m":float(max(adjustment)),"max_cut_m":float(-min(adjustment)),"portals":grades}
