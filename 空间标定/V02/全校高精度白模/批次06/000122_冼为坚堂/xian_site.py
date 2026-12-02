"""Localized venue access on the saved campus TIN with separate surface seams."""

import math
from collections import Counter

import numpy as np
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.ops import unary_union

from xian_base import (
    E, ENTRY, ENTRY_STONE, FLOORS, LAND, N, PLAN, S, SW, W, across, mesh_on_ground, prism, rectangle, tube,
)

APRON_START=-13.035
APRON_END=-11.69
LEFT_STAIR=-19.67
RIGHT_STAIR=-8.15
RAMP_LINE=LineString([(-28.53,-15.28),(-24.39,-15.052),(-22.26,-14.72),
                     (-21.18,-13.89),(-20.53,-12.94),(-20.53,-11.738)])
RAMP_HALF=.68


def soil_grade(h,foot):
    def f(x,y):
        native=h.ground(x,y)
        d=math.hypot(max(0,abs(x-ENTRY)-5.70)/3.5,(y-APRON_START)/3.75)
        t=max(0.,1-min(1.,d))
        return native+(foot-native)*t*t*(3-2*t)
    return f


def site(h):
    z=FLOORS["L1"]
    foot=h.ground(ENTRY,APRON_START)
    grade=soil_grade(h,foot)
    inlet=box(LEFT_STAIR,APRON_START,RIGHT_STAIR,APRON_END)
    landing=box(ENTRY_STONE[0],APRON_END,ENTRY_STONE[1],S+.162)
    steps=h.group("site.main_three_stone_steps","stair",LAND,state="photo_estimated",walk="support",level="L1")
    sides=h.group("site.entry.outer_wall_base","foundation",LAND,state="inferred",walk="obstacle")
    tread=(APRON_END-APRON_START)/3
    rise=(z-foot)/3
    route=[(-8.34,-23.70,grade(-8.34,-23.70)),(-10.27,-19.11,grade(-10.27,-19.11)),
           (-11.66,-16.41,grade(-11.66,-16.41)),(ENTRY,-14.58,grade(ENTRY,-14.58)),
           (ENTRY,APRON_START-.072,grade(ENTRY,APRON_START-.072))]
    for k in range(3):
        y=APRON_START+k*tread
        top=foot+(k+1)*rise
        rectangle(steps,"stone",(LEFT_STAIR,y,RIGHT_STAIR,y+tread),foot-.198,top)
        rectangle(steps,"limestone",(LEFT_STAIR+.004,y-.023,RIGHT_STAIR-.005,y+.091),top-.044,top-.002)
        for x in np.linspace(LEFT_STAIR+.71,RIGHT_STAIR-.76,9):
            rectangle(steps,"marquee_joint",(x-.0035,y+.016,x+.0035,y+tread-.019),top-.007,top-.001)
        route.append((ENTRY,y+tread*.52,top))
    rectangle(steps,"terrace_tile",landing.bounds,foot-.162,z)
    for y in np.arange(APRON_END+.16,S+.093,.503):
        rectangle(steps,"stone",(ENTRY_STONE[0]+.034,y-.006,ENTRY_STONE[1]-.039,y+.007),z-.007,z-.001)
    route.extend((ENTRY,y,z) for y in (APRON_END+.16,-10.7,-8.5,-6.45,-6.12,-5.65,-4.3,-3.4))
    h.path("south_approach_to_lobby","L1",route,.282)

    a,b=h.local((0.,0.))
    px,py=h.matrix[:,0]
    qx,qy=h.matrix[:,1]
    world_to_local=[px,py,qx,qy,a,b]
    neighbors=[affine_transform(shape(v["shape"]),world_to_local) for v in h.input["nearby_buildings"]]
    pad=box(-36.72,-25.88,36.54,14.2)
    full=Polygon(h.local(list(box(*h.terrain_bounds).exterior.coords)))
    if not full.covers(pad):
        raise ValueError("场地设计超出有效冻结地形")
    exclusions=unary_union(neighbors)
    ramp_outline=RAMP_LINE.buffer(RAMP_HALF,cap_style=2,join_style=2).difference(
        unary_union((PLAN.buffer(.028),inlet,landing,exclusions.buffer(.05))))
    ramp_length=RAMP_LINE.length
    ramp_low=h.ground(*RAMP_LINE.coords[0])
    def at_ramp(x,y):
        pos=RAMP_LINE.project(Point(x,y))
        return ramp_low+(z-ramp_low)*min(1,pos/ramp_length)
    ramp=h.group("site.accessible_ramp_preview","floor",LAND,state="photo_estimated",walk="support")
    # Overlay clips retain exactly the same horizontal breaklines as the original TIN.
    rmesh=mesh_on_ground(h.field,[ramp_outline])
    subgrade=rmesh["vertices"]
    rmesh["vertices"]=[(x,y,at_ramp(x,y)) for x,y,_ in subgrade]
    ramp("stone",rmesh,True)
    slope_faces=np.asarray(rmesh["faces"],int)
    rv=np.asarray(rmesh["vertices"])
    nv=np.asarray(subgrade)
    d=rv[:,2]-nv[:,2]
    t=rv[slope_faces,:2]; sides_xy=t[:,1:]-t[:,:1]
    patch_area=np.abs(sides_xy[:,0,0]*sides_xy[:,1,1]-sides_xy[:,0,1]*sides_xy[:,1,0])*.5
    wedge_fill,wedge_cut=[float(patch_area @ np.maximum(d[slope_faces]*s,0).mean(axis=1)) for s in (1,-1)]
    boundary=Counter(tuple(sorted((one,two))) for face in rmesh["faces"]
                     for one,two in zip(face,face[1:]+face[:1]))
    skirt=h.group("site.ramp_return_structure","foundation",LAND,state="inferred",walk="obstacle")
    ring_count=0
    for (a,b),count in boundary.items():
        if count!=1:
            continue
        coords=[]
        for ix in (a,b):
            x,y,tall=rmesh["vertices"][ix]
            bottom=min(nv[ix,2]-.101,tall-.104)
            coords.extend(((x,y,bottom),(x,y,tall)))
        skirt("rough_stone",{"vertices":coords,"faces":[(0,2,3,1)]})
        ring_count+=1
    rail=h.group("site.ramp_and_landing_rail","railing",LAND,state="photo_estimated",walk="obstacle")
    for offset in (-.597,.597):
        line=RAMP_LINE.offset_curve(offset)
        path=h.field.line(line,max_step=.32)
        rail("metal",tube([(x,y,at_ramp(x,y)+.864) for x,y,_ in path],.028,12),True)
        for i in np.linspace(.27,line.length-.28,13):
            x,y=line.interpolate(i).coords[0]
            across(rail,"metal",(x,y,at_ramp(x,y)),(x,y,at_ramp(x,y)+.875),.021,11)
    ramp_path=[]
    for t in np.linspace(.13,ramp_length-.19,22):
        x,y=RAMP_LINE.interpolate(t).coords[0]
        ramp_path.append((x,y,at_ramp(x,y)))
    ramp_path.extend(((-20.53,APRON_END+.08,z),(-19.59,-10.22,z),(-17.16,-9.71,z),(ENTRY,-9.71,z)))
    h.path("west_accessible_approach","L1",ramp_path,.192)

    rest=pad.difference(unary_union((PLAN,inlet,landing,ramp_outline,exclusions)))
    spacing=.82
    xs=np.arange(pad.bounds[0],pad.bounds[2]+spacing,spacing)
    ys=np.arange(pad.bounds[1],pad.bounds[3]+spacing,spacing)
    bands=[rest.intersection(box(x,y,u,v)) for x,u in zip(xs,xs[1:]) for y,v in zip(ys,ys[1:])]
    soil=mesh_on_ground(h.field,bands)
    nodes=np.asarray(soil["vertices"],dtype=float)
    archive=nodes.copy()
    adjustment=np.array([grade(x,y)-z for x,y,z in archive])
    nodes[:,2]+=adjustment
    soil["vertices"]=nodes.tolist()
    terrain=h.group("site.transition_surface","site",LAND,state="inferred",walk="support")
    key=terrain("terrain",soil,True)
    h.anchors(key,(0,len(nodes)//2))
    context=h.group("context.native_outer","context",("V01/校园显示地形",))
    context("terrain",mesh_on_ground(h.field,[full.difference(pad),pad.intersection(exclusions)]),True)

    # The ground skin ends on precisely the same slab edge on the six sides.
    for a,b in zip(PLAN.exterior.coords,list(PLAN.exterior.coords)[1:]):
        n=np.asarray(b)-a
        n=np.array((-n[1],n[0]))/np.linalg.norm(n)*(1 if PLAN.exterior.is_ccw else -1)
        strip=LineString([a,b])
        opening=box(ENTRY_STONE[0],S-.020,ENTRY_STONE[1],S+.020)
        for seg in getattr(strip.difference(opening),"geoms",(strip.difference(opening),)):
            if seg.is_empty or seg.geom_type!="LineString": continue
            samples=h.field.line(seg,max_step=.48)
            for u,v in zip(samples,samples[1:]):
                data=[]
                for x,y,_ in (u,v):
                    lo=min(grade(x,y)-.108,z-.229)
                    xx,yy=x+n[0]*.136,y+n[1]*.136
                    data.extend(((x,y,lo),(x,y,z+.069),(xx,yy,lo),(xx,yy,z+.069)))
                sides("rough_stone",{"vertices":data,"faces":[(0,4,5,1),(6,2,3,7),(1,5,7,3),
                             (2,6,4,0),(0,1,3,2),(4,6,7,5)]})
    vface=np.asarray(soil["faces"],dtype=int)
    projected=nodes[vface,:2]
    span=projected[:,1:]-projected[:,:1]
    areas=np.abs(span[:,0,0]*span[:,1,1]-span[:,0,1]*span[:,1,0])*.5
    fill,cut=[float(areas@np.mean(np.maximum(0,adjustment[vface]*s),axis=1)) for s in (1,-1)]
    for tag,x,y in (("east",E+.13,-.35),("west",W-.152,-4.18),("north",-7.95,N+.16),
                    ("south_east",3.2,S-.154),("south_wing",-27.1,SW-.121),("at_toe",ENTRY,APRON_START-.158)):
        h.contact(tag,x,y,grade(x,y))
    h.contact("entrance_slab",ENTRY,-10.45,z)
    h.contact("ramp_lower",*ramp_path[0])
    h.site={"representation":"independent_terrain_preview",
            "patch_xy_world":list(h.xy_polygon(pad).exterior.coords),
            "steps":3,"step_rise_m":rise,"step_tread_m":tread,"first_tread_toe_display_z_m":foot,
            "ramp_length_m":ramp_length,"ramp_grade_average":(z-ramp_low)/ramp_length,
            "ramp_surface_fill_preview_m3":wedge_fill,"ramp_surface_cut_preview_m3":wedge_cut,
            "ramp_boundary_edges_contact":ring_count,
            "terrain_fill_m3":fill,"terrain_cut_m3":cut,"max_fill_m":max(0.,float(max(adjustment))),
            "max_cut_m":max(0.,float(-min(adjustment))),
            "entry_profile_local": [[float(y),h.ground(ENTRY,y),grade(ENTRY,y)] for y in np.arange(-20,APRON_START,.15)],
            "neighbor_polygons_preserved":[r["part_id"] for r in h.input["nearby_buildings"]]}
