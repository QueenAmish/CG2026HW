"""Natural contact surfaces around the four independent entrances and service edges."""

from __future__ import annotations

import gzip
import json

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Point, box, shape
from shapely.ops import unary_union

from lq_common import HERE, L1, PLAN, SITE_SOURCES, ENTRY_SOURCES, add_box, loft, pieces, rail, slope_slab, stair_strip
from lq_theatre import curve, raked_height
from terrain_surface import HeightField


SITE_VIEW = (-48.0, -32.0, 48.4, 32.5)
ENTRY_WIDTH = 31.4
FRONT_WALL = 29.72
TOP_LANDING = PLAN["site"]["east_landing_u_m"]
MID_HIGH, MID_LOW = PLAN["site"]["east_landing_edges_u_m"]
FOOT = PLAN["site"]["east_approach_u_m"]
WEST_RAMP_START = PLAN["site"]["west_ramp_start_u_m"]
SERVICE_Z = 16.04
SERVICE_POS = (-27.91, 4.4)
GALLERY_Z = 17.045
SIDE_SZ = raked_height(4.58+curve(-15.06,"L1"))
NORTH_STAIRS=(-10.94,-7.58,15.60,17.75)
NORTH_GALLERY=(-7.58,15.60,10.44,17.75)
SOUTH_PLAT=(1.9,-17.08,6.26,-15.4)
SOUTH_TREADS=(2.53,-19.22,4.62,-17.08)


def cubic(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def source_field(hall):
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
        raw=json.load(stream)
    vertices=np.asarray([hall.local(v) for v in raw["vertices"]])
    return HeightField(vertices,np.empty((0,3)),raw["faces"],{"kind":raw["kind"]})


def z_in_plane_triangle(nodes, raw_delta_sign):
    """Integrate one sign over a triangle by clipping across its signed linear level."""
    clipped=[]
    for p,q in zip(nodes, nodes[1:]+nodes[:1]):
        a,b=p[2]*raw_delta_sign,q[2]*raw_delta_sign
        if a>=0.:
            clipped.append(p)
        if (a<0.<b) or (b<0.<a):
            fraction=a/(a-b)
            clipped.append((p[0]+(q[0]-p[0])*fraction,p[1]+(q[1]-p[1])*fraction,0.))
    total=0.
    if len(clipped)>=3:
        a=clipped[0]
        for b,c in zip(clipped[1:],clipped[2:]):
            area=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*.5
            total+=area*raw_delta_sign*(a[2]+b[2]+c[2])/3.
    return total


def subdivision(A,B,C,count):
    if count==0:
        yield A,B,C
        return
    ab,bc,ca=(A+B)*.5,(B+C)*.5,(C+A)*.5
    for spec in ((A,ab,ca),(ab,B,bc),(ca,bc,C),(ab,bc,ca)):
        yield from subdivision(*spec,count-1)


def existing_and_shaped(hall,field,entry_low):
    roads=[]
    for item in hall.campus["nearby_roads"]:
        g=shape(item["geometry_local"])
        coordinates=[hall.local((x,y,0.))[:2] for x,y in g.coords]
        roads.append(LineString(coordinates))
    protected=unary_union(roads)
    neighbours={}
    e,n=hall.east,hall.north
    matrix=[*e,*n,-float(hall.center@e),-float(hall.center@n)]
    for item in hall.campus["nearby_buildings"]:
        if item["part_id"].endswith(("000106","000137")):
            neighbours[item["part_id"]]=affine_transform(shape(item["shape"]),matrix)
    neighbours_union=unary_union(list(neighbours.values()))

    def solve(u,v,z):
        toe=0.
        if FOOT-1e-7<=u<=42.5 and abs(v)<=ENTRY_WIDTH*.5+3.2:
            scope=cubic((42.5-u)/(42.5-FOOT))*cubic((ENTRY_WIDTH*.5+3.2-abs(v))/3.2)
            toe+=scope*(entry_low+v*.003-z)
        if abs(toe)>1e-10:
            p=Point(u,v)
            toe*=cubic((protected.distance(p)-1.2)/1.4)*cubic((neighbours_union.distance(p)-1.8)/1.3)
        return z+toe

    def existing(u,v):
        return field.z_mapping((u,v))[0]

    def after(u,v):
        return solve(u,v,existing(u,v))

    hall.z_at=after
    return existing,after,solve,protected,neighbours


def build_terrain(hall,field,solve,occupied):
    region=box(*SITE_VIEW)
    terrain=region.difference(occupied)
    vertices,faces,lookup=[],[],{}
    cut=fill=0.
    affected=0.
    extreme=0.
    for face_id in sorted(field.tree.query(region,predicate="intersects")):
        part=terrain.intersection(field.regions[face_id])
        for piece in pieces(part):
            for t in constrained_delaunay_triangles(piece).geoms:
                ps=np.asarray(t.exterior.coords[:-1])
                for tr in subdivision(*ps,2):
                    ids,vertices_delta=[],[]
                    for p in tr:
                        u,v=map(float,p)
                        z0=field.z_mapping((u,v),int(face_id))[0]
                        z=solve(u,v,z0)
                        dz=z-z0
                        extreme=max(extreme,abs(dz))
                        key=(round(u,7),round(v,7))
                        if key not in lookup:
                            lookup[key]=len(vertices)
                            vertices.append((u,v,z))
                        ids.append(lookup[key])
                        vertices_delta.append((u,v,dz))
                    if len(set(ids))!=3:
                        continue
                    ab,ac=np.array(tr[1])-tr[0],np.array(tr[2])-tr[0]
                    signed=float(ab[0]*ac[1]-ab[1]*ac[0])
                    if abs(signed)<1e-12:
                        continue
                    faces.append(ids if signed>0. else ids[::-1])
                    if any(abs(n[2])>1e-8 for n in vertices_delta):
                        affected+=abs(signed)*.5
                        cut+=z_in_plane_triangle(vertices_delta,-1)
                        fill+=z_in_plane_triangle(vertices_delta,1)
    put=hall.component("site.context","site",SITE_SOURCES,level="site",walk="support",group="site_ground")
    put("ground",dict(vertices=vertices,faces=faces))
    hall.site.update(dict(context_box_uv_m=SITE_VIEW,terrain_triangles=len(faces),site_reference_vertices=len(vertices),
                          terrain_scope=field.meta,effective_earthwork_area_m2=affected,
                          non_structural_grade_fill_m3=fill,non_structural_grade_cut_m3=cut,
                          terrain_max_vertical_change_m=extreme,terrain_footprint_cutout_area_m2=float(region.intersection(occupied).area)))


def east_entry(hall,entry_low):
    half=ENTRY_WIDTH*.5
    start=hall.component("site.east.wide_steps","stair",ENTRY_SOURCES,level="site",state="photo_estimated",walk="support",group="site_hardscape")
    midz=(entry_low+L1)*.5
    nl,nu=PLAN["site"]["east_stair_run_counts"]
    a=stair_strip(start,"x",FOOT,MID_LOW,(-half,half),entry_low,midz,nl,body_depth=.47,to_grade=True)
    b=stair_strip(start,"x",MID_HIGH,TOP_LANDING,(-half,half),midz,L1,nu,body_depth=.83,to_grade=True)
    add_box(start,"stone",MID_HIGH,-half,MID_LOW,half,entry_low-.5,midz,0.)
    add_box(start,"stone",FRONT_WALL,-half,TOP_LANDING,half,entry_low-.38,L1,0.)
    # Stone joints are raked in the lines of the stone, not raised strips across foot support.
    for s in (-1,1):
        y=s*(half+.22)
        side=hall.component(f"site.east.stair_edge.{s}","site",ENTRY_SOURCES,level="site",walk="obstacle",group="site_hardscape")
        order=[(FOOT,y,entry_low+.19),(MID_LOW,y,midz+.19),(MID_HIGH,y,midz+.19),(TOP_LANDING,y,L1+.16),(FRONT_WALL,y,L1+.16)]
        for p,q in zip(order,order[1:]):
            x0,x1=sorted((p[0],q[0]));y0,y1=y-.22,y+.22
            s0,s1=(q[2],p[2]) if p[0]>q[0] else (p[2],q[2])
            side("stone",slope_slab(box(x0,y0,x1,y1),lambda x,y:s0+(s1-s0)*(x-x0)/(x1-x0),.71))
    for key,u,v,z in (("east_tread",33.4,0.,midz),("east_before_threshold",30.19,0.,L1),("east_beyond_foot",37.,0.,hall.z_at(37.,0.)),
                      ("east_north_stone",30.35,14.7,L1),("east_south_stone",30.35,-14.7,L1)):
        hall.contact(key,(u,v,z))
    steps=[(37.5,0.,hall.z_at(37.5,0.)),(36.12,0.,hall.z_at(36.12,0.)),*a,(33.34,0.,midz),*b,(30.44,0.,L1),(29.93,0.,L1)]
    hall.stairs.append({"id":"site.east.wide_steps","steps":len(a)+len(b),"system":"two_runs_and_landing","z0":entry_low,"z1":L1,
                        "run_riser_counts":[len(a),len(b)],"intermediate_landing_u_m":[MID_HIGH,MID_LOW],"intermediate_landing_z_m":midz})
    hall.site["east_on_entry_z_m"]=entry_low
    hall.site["east_riser_each_m"]=(L1-entry_low)/(nl+nu)
    return steps


def east_plaza(hall,east_bound):
    """A flush, jointed forecourt. The small grout setbacks share terrain grades."""
    xmin,ymin,xmax,ymax=east_bound
    put=hall.component("site.east.cut_stone_forecourt","site",ENTRY_SOURCES,level="site",state="photo_estimated",
                       walk="support",group="site_hardscape")
    chain=np.linspace(xmin,xmax,7)
    strips=np.linspace(ymin,ymax,34)
    delta=.009
    for a,b in zip(chain,chain[1:]):
        for c,d in zip(strips,strips[1:]):
            put("paver",slope_slab(box(a+delta*.5,c+delta*.5,b-delta*.5,d-delta*.5),hall.z_at,.045))
    for a,b in zip(chain,chain[1:]):
        slab=box(a,ymin,b,ymax)
        put("stone",slope_slab(slab,lambda u,v:hall.z_at(u,v)-.012,.085))
    hall.site["east_jointed_paving_area_m2"]=(xmax-xmin)*(ymax-ymin)


def side_connections(hall,existing):
    side_thresholds(hall,existing)
    west0=WEST_RAMP_START
    end=-27.91
    vn=SERVICE_POS[1]
    put=hall.component("site.west.landing_and_ramp","site",SITE_SOURCES,level="site",walk="support",group="site_hardscape")
    def ramp_at(u,v):
        return existing(west0,v)+(SERVICE_Z-existing(west0,v))*(u-west0)/(end-west0)
    for j in range(6):
        p,q=west0+(end-west0)*j/6,west0+(end-west0)*(j+1)/6
        put("paver",slope_slab(box(p,vn-1.46,q,vn+1.46),ramp_at,.25))
    kerbs=hall.component("site.west.ramp_continuous_kerbs","site",SITE_SOURCES,level="site",walk="obstacle",group="site_hardscape")
    for s in (-1,1):
        yi,yo=vn+s*1.46,vn+s*1.64
        profile=[]
        for u in np.linspace(west0,end,13):
            t=(u-west0)/(end-west0)
            z=ramp_at(u,yi)+(.015+.072*t)
            profile.append([(u,yi,z-.19),(u,yo,existing(u,yo)-.115),(u,yo,z-.019),(u,yi,z)])
        kerbs("stone",loft(profile if s>0 else [p[::-1] for p in profile]))
    hall.contact("west_service_landing",(end-.01,vn,SERVICE_Z+(existing(west0,vn)-SERVICE_Z)*.01/(end-west0)))
    return west0


def side_thresholds(hall,existing):
    refs=SITE_SOURCES
    a,b,y0,y1=NORTH_STAIRS
    y=(y0+y1)*.5
    low=existing(a,y)
    north=hall.component("site.north.longitudinal_gallery","site",refs,level="site",state="photo_estimated",
                         walk="support",group="site_hardscape")
    steps=stair_strip(north,"x",a,b,(y0,y1),low,GALLERY_Z,6,body_depth=.51,to_grade=True)
    add_box(north,"stone",*NORTH_GALLERY,min(existing(b,y1),existing(NORTH_GALLERY[2],y1))-.24,GALLERY_Z,0.)
    nr=hall.component("site.north.gallery_guard","rail",refs,level="site",walk="obstacle",group="site_hardscape")
    rail(nr,[(a,y1-.063,low),(a+(b-a)*.49,y1-.063,(low+GALLERY_Z)*.50),(b,y1-.063,GALLERY_Z)],.88)
    rail(nr,[(float(u),y1-.061,GALLERY_Z) for u in np.linspace(b+.10,10.36,11)],.87)
    hall.site["north_gallery_toe_z_m"]=low
    hall.site["north_gallery_traversal_v_m"]=y
    hall.stairs.append(dict(id="site.north.longitudinal_gallery",steps=len(steps),z0=low,z1=GALLERY_Z,orientation="along_U"))
    hall.contact("north_landing",(-5.61,y,GALLERY_Z))
    hall.contact("north_terrain_edge",(-12.04,y,existing(-12.04,y)))

    south=hall.component("site.south.side_landing","site",refs,level="site",state="photo_estimated",
                         walk="support",group="site_hardscape")
    add_box(south,"stone",*SOUTH_PLAT,existing(3.7,-17.)-.26,SIDE_SZ,0.)
    a0,outer,b0,land=SOUTH_TREADS
    center=(a0+b0)*.5
    base=existing(center,outer)
    ss=stair_strip(south,"y",outer,land,(a0,b0),base,SIDE_SZ,7,body_depth=.58,to_grade=True)
    railing=hall.component("site.south.stair_rail","rail",refs,level="site",walk="obstacle",group="site_hardscape")
    for x in (a0+.049,b0-.049):
        rail(railing,[(x,outer,base),(x,(outer+land)*.5,(base+SIDE_SZ)*.5),(x,land,SIDE_SZ)],.84)
    hall.contact("south_landing",(4.9,-16.14,SIDE_SZ))
    hall.contact("south_terrain_edge",(center,-20.15,existing(center,-20.15)))
    hall.stairs.append(dict(id="site.south.side_landing",steps=len(ss),z0=base,z1=SIDE_SZ,orientation="along_V"))

    for sign,door,z0 in ((1,-4.05,GALLERY_Z),(-1,4.58,SIDE_SZ)):
        side="north" if sign>0 else "south"
        y_wall=15.6 if sign>0 else -15.4
        inner=sign*15.06
        cut=box(door-.78,min(y_wall,inner),door+.78,max(y_wall,inner))
        put=hall.component(f"site.{side}.through_sill","floor",refs,level="L1",walk="support",group="side_threshold")
        def surface(u,v):
            h=raked_height(u+curve(inner,"L1"))
            t=(v-y_wall)/(inner-y_wall)
            return z0+t*(h-z0)
        put("stone",slope_slab(cut,surface,.215))
        first=[(a-.255,y,existing(a-.255,y)),*steps,(-7.25,y,z0),(door,y,z0)] if sign>0 else [
            (center,outer-.26,existing(center,outer-.26)),*ss,(center,land+.21,z0),(door,land+.39,z0)]
        path=first+[(door,y_wall+sign*.12,z0),(door,y_wall,z0),
                    (door,(y_wall+inner)*.5,surface(door,(y_wall+inner)*.5)),
                    (door,inner-sign*.27,raked_height(door+curve(inner-sign*.27,"L1")))]
        hall.path("L1-exterior-"+side+"-walk", "L1",path,.146)


def build_site(hall):
    field=source_field(hall)
    entry_low=field.z_mapping((FOOT,0.))[0]
    existing,after,solve,roads,neighbours=existing_and_shaped(hall,field,entry_low)
    east=box(FRONT_WALL,-ENTRY_WIDTH*.5,FOOT,ENTRY_WIDTH*.5)
    w=box(WEST_RAMP_START,SERVICE_POS[1]-1.46,-27.91,SERVICE_POS[1]+1.46)
    a,b,v0,v1=NORTH_STAIRS
    n=box(*NORTH_GALLERY).union(box(a,v0,b,v1))
    s=box(*SOUTH_PLAT).union(box(*SOUTH_TREADS))
    plaza=box(FOOT,-16.11,41.40,16.11)
    structures=unary_union((east,w,n,s,plaza))
    for key,geom in neighbours.items():
        if geom.intersects(structures) or geom.intersects(hall.footprint):
            raise ValueError(f"邻栋与本栋显示场地发生相交 {key}")
    hall.site["neighbour_minimum_separations_m"]={key:{"shell":float(geom.distance(hall.footprint)),
            "entry_and_site_structures":float(geom.distance(structures)),"combined_intersection_m2":float(geom.intersection(structures.union(hall.footprint)).area)}
            for key,geom in neighbours.items()}
    hall.site["nearest_road_centerline_to_site_structures_m"]=float(roads.distance(structures))
    build_terrain(hall,field,solve,hall.footprint.union(structures))
    east_plaza(hall,plaza.bounds)
    hall.east_path=east_entry(hall,entry_low)
    west0=side_connections(hall,existing)
    hall.west_path=[(u,SERVICE_POS[1],existing(west0,SERVICE_POS[1])+(SERVICE_Z-existing(west0,SERVICE_POS[1]))*(u-west0)/(-27.91-west0))
                    for u in (-31.05,-30.55,-30.,-29.35,-28.72,-28.24,-27.95)]
    for key,(u,v) in dict(east_corner=(30.32,18.55),west_heel=(-28.24,-18.41),north_wall=(-2.9,15.77),south_wall=(-4.75,-15.61)).items():
        if key=="north_wall":
            hall.contact(key,(u,v,GALLERY_Z))
        else:
            hall.contact(key,(u,v,hall.z_at(u,v)))
    hall.anchor("site.context",8)
    hall.anchor("site.east.wide_steps",0)
