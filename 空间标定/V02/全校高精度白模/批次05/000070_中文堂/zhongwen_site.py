"""Scene-only site contact, south approach and reversible grading."""

import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.ops import unary_union

from zhongwen_base import (
    ADD_X, FLOORS, GROUND, HERE, X0, X1, Y0, Y1, mesh_on_ground, prism, rectangle, save, tube,
)

FOOT_Y = -26.45
STAIR_TOP_Y = -23.30
WIDTH = 7.62
PLATFORM_END = Y0 + .853


def ease(distance):
    t = float(np.clip(distance, 0., 1.))
    return (1-t)**2*(1+2*t)


def grade_function(h, foot):
    base=FLOORS["L1"]
    def grade(x,y):
        native=h.native_z(x,y)
        d=Point(x,y).distance(h.plan)
        # A narrow, fading cut at the higher north return, coupled to the wall skirt.
        shift=-max(0.,native-(base+.58))*ease(d/5.4)
        # Match the entrance and broad foot of the observed south stairs with a wide, low-gradient taper.
        if y < -22.9:
            q=math.hypot(max(0.,abs(x)-WIDTH*.5)/3.7, (y-FOOT_Y)/4.5)
            shift+=(foot-native)*ease(q)
        return native+shift
    return grade


def site(h):
    floor=FLOORS["L1"]
    foot=h.native_z(0.,FOOT_Y)
    grade=grade_function(h,foot)
    steps=max(6,round((floor-foot)/.157))
    tread=(STAIR_TOP_Y-FOOT_Y)/steps
    raise_m=(floor-foot)/steps
    step=h.group("site.entry.south_stair","stair",GROUND,state="photo_estimated",walk="support",level="L1")
    trim=h.group("site.entry.south_sidewalls","foundation",GROUND,state="photo_estimated",walk="obstacle",level="L1")
    plan_stair=box(-WIDTH*.5,FOOT_Y,WIDTH*.5,STAIR_TOP_Y)
    plan_top=box(-WIDTH*.5,STAIR_TOP_Y,WIDTH*.5,PLATFORM_END)
    go=[(0,y,grade(0,y)) for y in np.linspace(-35.9,FOOT_Y-.072,9)]
    for n in range(steps):
        y=FOOT_Y+n*tread
        top=foot+(n+1)*raise_m
        rectangle(step,"stone",(-WIDTH*.5,y,WIDTH*.5,y+tread),foot-.435,top)
        rectangle(step,"limestone",(-WIDTH*.5+.006,y-.02,WIDTH*.5-.006,y+.03),top-.038,top-.002)
        for side in (-1,1):
            a,b=sorted((side*(WIDTH*.5-.16),side*(WIDTH*.5+.26)))
            rectangle(trim,"masonry",(a,y,b,y+tread),grade(side*(WIDTH*.5+.18),y)-.14,top+.163,.006)
            rectangle(trim,"limestone",(a-.019,y,b+.019,y+tread),top+.159,top+.222,.013)
        go.append((0.,y+.52*tread,top))
    rectangle(step,"stone",plan_top.bounds,foot-.472,floor)
    for side in (-1,1):
        a,b=sorted((side*(WIDTH*.5-.16),side*(WIDTH*.5+.26)))
        rectangle(trim,"masonry",(a,STAIR_TOP_Y,b,PLATFORM_END),foot-.245,floor+.158)
        rectangle(trim,"limestone",(a-.02,STAIR_TOP_Y,b+.02,PLATFORM_END),floor+.155,floor+.237,.013)
    go.extend((0,y,floor) for y in (STAIR_TOP_Y+.18,-22.36,-21.91,-20.7,-19.70,-18.76,-16.27,-15.25))
    h.path("south_entrance_from_walk","L1",go,.283)

    envelope=unary_union((h.plan,plan_stair,plan_top))
    patch=box(-25.35,-37.9,33.55,26.39)
    context=Polygon(h.local(list(box(*h.terrain_bounds).exterior.coords)))
    if not context.covers(patch):
        raise ValueError("274 场地超出地形输入范围")
    area=patch.difference(envelope)
    spacing=.89
    xs=np.arange(patch.bounds[0],patch.bounds[2]+spacing,spacing)
    ys=np.arange(patch.bounds[1],patch.bounds[3]+spacing,spacing)
    pieces=[box(x,y,u,v).intersection(area) for x,u in zip(xs,xs[1:]) for y,v in zip(ys,ys[1:])]
    surface=mesh_on_ground(h.field,pieces)
    native=np.asarray(surface["vertices"],dtype=float)
    adjustment=np.array([grade(x,y)-z for x,y,z in native])
    display=native.copy()
    display[:,2]+=adjustment
    surface["vertices"]=display.tolist()
    soil=h.group("site.terrain_contact_surface","site",GROUND,walk="support")
    soil("terrain",surface,True)
    h.group("context.native_terrain","context",("V01/校园显示地形",))(
        "terrain",mesh_on_ground(h.field,[context.difference(patch)]),True)
    skirt=h.group("site.masonry_grade_return","foundation",GROUND,walk="obstacle")
    lowest=[]
    for a,b in zip(h.plan.exterior.coords,list(h.plan.exterior.coords)[1:]):
        edge=np.asarray(b)-a
        inward=np.array((-edge[1],edge[0]))/np.linalg.norm(edge)
        if not h.plan.exterior.is_ccw:
            inward=-inward
        if a[1]==Y0 and b[1]==Y0 and min(a[0],b[0]) < 0 < max(a[0],b[0]):
            a,b=sorted((a,b))
            segments=[LineString([a,(-WIDTH*.5,Y0)]),LineString([(WIDTH*.5,Y0),b])]
        else:
            segments=[LineString([a,b])]
        for segment in segments:
            xy=h.field.line(segment,max_step=.32)
            for u,v in zip(xy,xy[1:]):
                mesh=[]
                for x,y,z in (u,v):
                    vertical=grade(x,y)
                    bottom=min(vertical-.125,floor-.242)
                    low_gap=min(0,vertical-floor)
                    lowest.append(float(low_gap))
                    back=(x+inward[0]*.14,y+inward[1]*.14)
                    mesh+=((x,y,bottom),(x,y,floor+.035),(*back,bottom),(*back,floor+.035))
                skirt("rough_stone",{"vertices":mesh,"faces":[(0,4,5,1),(6,2,3,7),(1,5,7,3),
                                                              (2,6,4,0),(0,1,3,2),(4,6,7,5)]})
    retaining=h.group("site.entry_wing_paving","site",GROUND,walk="support")
    paths=[]
    for bounds in ((-21.2,FOOT_Y-1.54,21.94,FOOT_Y-.13),(-24.5,-36.75,25.43,-34.14)):
        paved=box(*bounds).intersection(area)
        for p in pieces:
            overlap=p.intersection(paved)
            if overlap.area > 1e-7:
                paths.append(overlap)
    pads=mesh_on_ground(h.field,paths)
    pads["vertices"]=[(x,y,grade(x,y)+.009) for x,y,_ in pads["vertices"]]
    retaining("foot_pavers",pads,True)
    for side in (-1,1):
        for x in ((-12.48,-12.07) if side<0 else (12.07,12.48)):
            direct=h.field.line(LineString([(x,FOOT_Y-1.52),(x,FOOT_Y-.16)]),.35)
            retaining("roof_band",tube([(a,b,grade(a,b)+.005) for a,b,_ in direct],.015,8),True)
    for key,x,y in (("south_w",-7.2,Y0-.17),("south_e",8.7,Y0-.18),("east",ADD_X+.18,-14.3),
                    ("west",X0-.21,4.28),("north",-3.16,Y1+.17),("approach",0,FOOT_Y-.141)):
        h.contact(key,x,y,grade(x,y))
    h.contact("carved_piers_landing",0,-21.81,floor)
    h.anchors("site.terrain_contact_surface/terrain",(0,len(display)//2))
    outside=[]
    road_add=h.group("context.frozen_road_axes","context",("V01/校园显示地形","ZW-AERIAL"))
    road_records=[]
    for row in h.input["nearby_roads"]:
        g=row.get("geometry_local")
        if not g:
            continue
        from shapely.affinity import affine_transform
        xx,xy=h.matrix[:,0];yx,yy=h.matrix[:,1]
        xoff,yoff=h.local((0,0))
        local=affine_transform(shape(g),[xx,xy,yx,yy,xoff,yoff]).intersection(context.buffer(-.21))
        if local.is_empty:
            continue
        road_records.append({"id":row.get("id") or row.get("osm_id"),"geographic_length_m":float(local.length)})
        width=2.15 if row.get("highway") in ("service","residential","tertiary") else .92
        outside.append(local.buffer(width*.5).difference(patch).intersection(context))
    if outside and unary_union(outside).area:
        roads=mesh_on_ground(h.field,[unary_union(outside)])
        roads["vertices"]=[(x,y,z+.012) for x,y,z in roads["vertices"]]
        road_add("terrazzo",roads,True)
    triangles=np.asarray(surface["faces"],int)
    v=display[triangles,:2]
    edges=v[:,1:]-v[:,:1]
    area_triangle=np.abs(edges[:,0,0]*edges[:,1,1]-edges[:,0,1]*edges[:,1,0])*.5
    cut,fill=[float(area_triangle @ np.mean(np.maximum(0,adjustment[triangles]*k),axis=1)) for k in (-1,1)]
    h.site={"patch_xy_world":list(h.xy_polygon(patch).exterior.coords),
            "grading_status":"display_grading_inferred",
            "entrance_toe_display_z_m":foot,"entrance_rise_m":raise_m,"entrance_tread_m":tread,"entrance_steps":steps,
            "max_visible_base_exposure_m":-min(lowest),
            "terrain_max_cut_m":max(0.,float(-min(adjustment))),"terrain_max_fill_m":max(0.,float(max(adjustment))),
            "terrain_approx_cut_m3":cut,"terrain_approx_fill_m3":fill,"reference_roads":road_records,
            "cross_sections_display_m": [
                {"id":"entry","points":[[0.,float(y),h.native_z(0,y),grade(0,y)] for y in np.arange(-36,-22,.25)]},
                {"id":"north","points":[[-3.,float(y),h.native_z(-3,y),grade(-3,y)] for y in np.arange(20.57,26.3,.25)]}],
           }
    return grade
