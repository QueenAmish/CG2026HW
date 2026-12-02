"""Terrain contact, forecourt, independent thresholds and entrance stair spans."""

import gzip
import json

import numpy as np
from shapely.geometry import Point, Polygon, box, mapping
from shapely.ops import unary_union

from shan_common import (DOOR_Y, DOOR_ZONE_E, DOOR_ZONE_W, EAST_DOOR, ENTRY_Y, FLOORS,
                         FROZEN_SITE, HERE, LIONS, PLAN, SLAB, SLOPE_START, HeightField,
                         cuboid, mesh_on_ground, poly, prism, save)

SITE_BOX=box(-56.1,-18.9,11.5,50.1)
WEST_TOE=-39.17
WEST_WIDTH=(10.25,26.94)
WEST_TREAD=.391
WEST_COUNT=3
WEST_TOP=WEST_TOE+WEST_TREAD*WEST_COUNT
EAST_TOE=-22.94
EAST_WIDTH=(15.79,21.29)
EAST_TREAD=.315
EAST_COUNT=6
EAST_TOP=EAST_TOE-EAST_COUNT*EAST_TREAD
EAST_APPROACH=11.12


def smooth_falloff(value):
    t=max(0.,min(1.,value))
    return 1.-t*t*t*(10.-15.*t+6.*t*t)


def field_local(model):
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
        a=json.load(f)
    xyz=np.array([model.inside(v) for v in a["vertices"]])
    return HeightField(xyz,[],a["faces"],{})


def refine(mesh):
    vertices=[tuple(v) for v in mesh["vertices"]]
    faces=mesh["faces"]
    for _ in range(2):
        edge_ids={}
        next_faces=[]

        def midpoint(i,j):
            key=tuple(sorted((i,j)))
            if key not in edge_ids:
                edge_ids[key]=len(vertices)
                vertices.append(tuple((vertices[i][axis]+vertices[j][axis])*.5 for axis in (0,1,2)))
            return edge_ids[key]

        for a,b,c in faces:
            x,y,z=midpoint(a,b),midpoint(b,c),midpoint(c,a)
            next_faces.extend(((a,x,z),(x,b,y),(z,y,c),(x,y,z)))
        faces=next_faces
    return vertices,faces


def integrated_region(points):
    """Return fill and cut volume of a height delta linear on one triangle."""
    sizes=[]
    for sign in (1.,-1.):
        region=[]
        for a,b in zip(points,[*points[1:],points[0]],strict=True):
            va,vb=sign*a[2],sign*b[2]
            if va>0:
                region.append(a)
            if (va>0)!=(vb>0):
                t=va/(va-vb)
                region.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),0.))
        total=0.
        if len(region)>2:
            a=region[0]
            for b,c in zip(region[1:],region[2:]):
                area=.5*abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
                total+=area*(abs(a[2])+abs(b[2])+abs(c[2]))/3.
        sizes.append(total)
    return sizes


def thresholds(model):
    z=FLOORS["L1"]
    portals=(("west", DOOR_ZONE_W, "site.west.top_stone", "floor.F.L1",
              ("SH-WEST","SH-WCLOSE","SH-LOBBY")),
             ("east", DOOR_ZONE_E, "floor.F.L1", "site.east.top_stone",
              ("SH-COURT","SH-DRONE","SH-SITE")))
    for tag,(x0,x1),first,last,refs in portals:
        name=f"site.{tag}.flush_threshold"
        model.add(name,"stone",cuboid(x0,DOOR_Y[0],x1,DOOR_Y[1],z-SLAB,z),
                  "floor",refs,state="inferred",level="L1",walk="support")
        model.thresholds.append({"id":tag,"threshold":name,"first":first,"last":last,
                                 "x_bounds_m":[x0,x1],"y_bounds_m":list(DOOR_Y),"display_z_m":z,
                                 "semantics":"flush display edge detail candidate"})


def steps(model):
    z=FLOORS["L1"]
    a,b=WEST_WIDTH
    base=10.16
    refs=("SH-WEST","SH-WCLOSE","SH-SITE")
    for i in range(WEST_COUNT):
        x=WEST_TOE+i*WEST_TREAD
        ht=SLOPE_START+(z-SLOPE_START)*(i+1)/WEST_COUNT
        model.add("site.west.stairs","stone",cuboid(x,a,x+WEST_TREAD,b,base,ht),"stair",refs,
                  state="photo_estimated",level="site",walk="support")
        if i<WEST_COUNT-1:
            model.add("site.west.tread_nosings","lintel",cuboid(x-.019,a+.017,x+.026,b-.017,ht-.025,ht-.007),
                      "detail",refs,state="photo_estimated",level="site")
    model.add("site.west.top_stone","paving",cuboid(WEST_TOP,a,DOOR_ZONE_W[0],b,z-SLAB,z),
              "floor",refs,state="photo_estimated",level="L1",walk="support")
    model.add("site.west.top_stone_base","stone_dark",cuboid(WEST_TOP,a,DOOR_ZONE_W[0],b,base,z-SLAB),
              "foundation",refs,state="inferred",walk="obstacle",level="site")
    model.anchor("site.west.stairs",7)
    w=box(WEST_TOE,a,DOOR_ZONE_W[0],b)
    a,b=EAST_WIDTH
    refs=("SH-COURT","SH-SITE","SH-DRONE")
    for i in range(EAST_COUNT):
        outer=EAST_TOE-i*EAST_TREAD
        ht=EAST_APPROACH+(z-EAST_APPROACH)*(i+1)/EAST_COUNT
        model.add("site.east.stairs","stone",cuboid(outer-EAST_TREAD,a,outer,b,9.95,ht),
                  "stair",refs,level="site",walk="support")
    model.add("site.east.top_stone","paving",cuboid(DOOR_ZONE_E[1],a,EAST_TOP,b,z-SLAB,z),
              "floor",refs,level="L1",walk="support")
    model.add("site.east.top_stone_base","stone_dark",cuboid(DOOR_ZONE_E[1],a,EAST_TOP,b,9.95,z-SLAB),
              "foundation",refs,level="site",walk="obstacle")
    e=box(EAST_DOOR,a,EAST_TOE,b)
    thresholds(model)
    return unary_union([w,e])


def grading(x,y,z):
    # The west apron is held at the tread toe and plinth pads, then eased to the existing walk.
    qx=max(-42.16-x,x-(WEST_TOE+.017),0.)
    qy=max(9.43-y,y-27.47,0.)
    w=smooth_falloff(qx/5.50)*smooth_falloff(qy/4.10)
    west=z+(SLOPE_START-z)*w

    # The eastern contact fades in both axes and the central garden retains its downhill slope.
    qx=max(EAST_TOE-.27-x,x-(EAST_TOE+.71),0.)
    qy=max(EAST_WIDTH[0]-.16-y,y-(EAST_WIDTH[1]+.16),0.)
    e=smooth_falloff(qx/4.78)*smooth_falloff(qy/2.74)
    return west+(EAST_APPROACH-west)*e


def paving_joints(model,field):
    """Cut joined inlays once on the actual display triangles to avoid crossing surfaces."""
    stripes=[box(x-.015,10.52,x+.015,26.72) for x in np.arange(-46.21,-39.19,1.386)]
    stripes.extend(box(-46.21,y-.014,-39.23,y+.014) for y in np.arange(10.55,26.72,1.72))
    mesh=mesh_on_ground(field,[unary_union(stripes)])
    mesh["vertices"]=[(x,y,z+.0034) for x,y,z in mesh["vertices"]]
    model.add("site.west.apron_grid","stone",mesh,"detail",
              ("SH-WEST","SH-SITE"),state="photo_estimated",level="site")


def ground(model):
    base=field_local(model)
    replacement=poly(SITE_BOX.intersection(unary_union(base.regions)))
    steps_mask=steps(model)
    working=poly(replacement.difference(PLAN.union(steps_mask)))
    orig=mesh_on_ground(base,[working])
    old,faces=refine(orig)
    points=[(x,y,grading(x,y,z)) for x,y,z in old]
    delta=[after[2]-before[2] for after,before in zip(points,old,strict=True)]
    paved=[]
    void=[]
    amounts=np.zeros(2)
    for f in faces:
        first=[(points[i][0],points[i][1],delta[i]) for i in f]
        amounts+=integrated_region(first)
        x,y=np.mean([points[i][:2] for i in f],axis=0)
        west_gate=-48<x<WEST_TOE+.32 and 9.05<y<27.82
        court=-26.2<x<5.8 and 10.1<y<27.04
        street=(x<-51.7 and x>-53.2) or (-16.5<y<-14.3 and x<-21.)
        (paved if west_gate or court or street else void).append(f)
    horizon=HeightField(np.asarray(points),[],void+paved,{})
    model.add("site.campus_ground","terrain",{"vertices":points,"faces":void+paved},"site",
              ("SH-SITE","SH-WEST","SH-COURT",FROZEN_SITE),level="site",walk="support",smooth=True)
    row=model.meshes["site.campus_ground"]
    row["surface_materials"]=["terrain","path"]
    row["face_materials"]=[0]*len(void)+[1]*len(paved)
    paving_joints(model,horizon)
    minimum=FLOORS["L1"]-SLAB
    model.add("site.integrated_plinth","stone_dark",prism(PLAN,9.35,minimum),"foundation",
              ("SH-GIS","SH-SITE",FROZEN_SITE),level="site",walk="obstacle")

    def surface(x,y):
        return (x,y,horizon.z_mapping((x,y))[0])

    for key,x,y in (
        ("sw_wall",-43.98-.14,-4.45),("north_wall",-19.8,43.71),("east_wall",.19,4.7),
        ("southeast_wall",-9.27,-8.71),("west_entry",-39.72,ENTRY_Y),("court_exit",-22.54,ENTRY_Y),
    ):
        model.contact(key,surface(x,y))
    for i,(x,y,_) in enumerate(LIONS,1):
        pts=[surface(x+a,y+b) for a,b in ((-.30,-.26),(-.30,.26),(.30,-.26),(.30,.26),(0.,0.))]
        for j,p in enumerate(pts):
            model.contact(f"sculpture_{i}_plinth_{j}",p)
    z=FLOORS["L1"]
    w_route=[surface(x,ENTRY_Y) for x in (-52.,-48.7,-45.1,-41.82,-39.64)]
    w_route.extend((WEST_TOE+(i+.52)*WEST_TREAD,ENTRY_Y,
                    SLOPE_START+(z-SLOPE_START)*(i+1)/WEST_COUNT) for i in range(WEST_COUNT))
    w_route.extend([(-37.1,ENTRY_Y,z),(-35.65,ENTRY_Y,z),(-34.90,ENTRY_Y,z),(-34.44,ENTRY_Y,z)])
    e_route=[(-27.5,ENTRY_Y,z),(-26.5,ENTRY_Y,z),(-25.80,ENTRY_Y,z)]
    e_route.extend((EAST_TOE-(i+.50)*EAST_TREAD,ENTRY_Y,
                    EAST_APPROACH+(z-EAST_APPROACH)*(i+1)/EAST_COUNT) for i in reversed(range(EAST_COUNT)))
    e_route.extend(surface(x,ENTRY_Y) for x in (-22.53,-21.3,-20.2,-19.31,-18.2))
    model.path("west_forecourt_into_portico","L1",w_route,clearance=.21)
    model.path("east_door_to_courtyard","L1",e_route,clearance=.21)
    grades=[]
    for tag,xs,ys in (("west_east_entry",np.linspace(-52.,0.,131),[ENTRY_Y]*131),
                      ("south_north",[-17.]*125,np.linspace(-16.5,47.,125))):
        rows=[]
        for x,y in zip(xs,ys,strict=True):
            raw=base.z_mapping((x,y))[0]
            rows.append({"x_m":float(x),"y_m":float(y),"old_z_m":raw,"study_z_m":grading(x,y,raw),
                         "under_footprint":PLAN.covers(Point(x,y))})
        grades.append({"id":tag,"samples":rows})
    save(HERE/"场地接地.json",{"mode":"height display candidate","cut_m3":float(amounts[1]),
        "fill_m3":float(amounts[0]),"max_fill_m":max(0.,max(delta)),"max_cut_m":max(0.,-min(delta)),
        "contact_profile":grades,"north_ground_locked":True,"road_grade_locked_outside_patch":True,
        "entrance_stations_m":{"west":list(w_route),"east":list(e_route)},
        "source_replacement_local_geometry":mapping(replacement),
        "palettes_are_visual_only":True})
    return replacement
