"""One outside sill, separate inside steps and small independent ground adjustments."""

import gzip
import json

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import unary_union

from rong_common import (ANNEX, ENTRY_HALF, ENTRY_Z, FLOORS, FOOTPRINT, HERE, OUTSIDE_TOE_Z,
                         STEP_BEGIN, STEP_END, WALL, XW, XE, YN, YS, cuboid, dump, polygons, prism)
from terrain_surface import HeightField, mesh_on_ground

OUTER_NOP=-.635
SILL_SEAM=-1.498
TREADS=3
FROZEN="V01/校园显示地形"
EXTENT=box(-40.7,-31.2,37.2,23.0)


def approach_geometry(model):
    refs=("RG-GATE21","RG-NW26","RG-SITE")
    hf=ENTRY_HALF
    model.add("site.north.flush_sill","stone",cuboid(-hf,SILL_SEAM,hf,OUTER_NOP,OUTSIDE_TOE_Z,ENTRY_Z),
              "stair",refs,state="photo_estimated",level="L1",walk="support")
    model.add("site.north.recessed_landing","stone",cuboid(-hf,STEP_BEGIN,hf,SILL_SEAM,ENTRY_Z-.232,ENTRY_Z),
              "floor",refs,level="L1",walk="support")
    series=model.group("site.north.inner_steps","stair",refs,level="L1",walk="support")
    tread=(STEP_BEGIN-STEP_END)/TREADS
    zs=np.linspace(ENTRY_Z,FLOORS["L1"],TREADS+1)[1:]
    profile=[]
    for i,z in enumerate(zs):
        forward=STEP_BEGIN-i*tread
        profile.extend(((forward,float(z)),(forward-tread,float(z))))
    profile.extend(((STEP_END,12.24),(STEP_BEGIN,12.24)))
    staircase=prism(Polygon(profile),-hf,hf,"yz")
    vertices=staircase["vertices"]
    staircase["faces"]=[f for f in staircase["faces"] if not all(abs(vertices[i][1]-STEP_END)<1e-7 for i in f)]
    series("stone",staircase)
    # The first-floor slab closes the upper part of this butt joint.
    lower={"vertices":[(-hf,STEP_END,12.24),(hf,STEP_END,12.24),(hf,STEP_END,12.902),(-hf,STEP_END,12.902)],
           "faces":[(3,2,1,0)]}
    series("stone",lower)
    model.anchor("site.north.flush_sill",6)
    model.thresholds.extend([
        {"name":"outside_to_threshold","seam_local_y_m":OUTER_NOP,
         "outer_component":"site.context","inner_component":"site.north.flush_sill",
         "outer_z_m":OUTSIDE_TOE_Z,"inner_z_m":ENTRY_Z,"status":"one visible exterior riser"},
        {"name":"sill_to_inner_landing","seam_local_y_m":SILL_SEAM,
         "outer_component":"site.north.flush_sill","inner_component":"site.north.recessed_landing",
         "outer_z_m":ENTRY_Z,"inner_z_m":ENTRY_Z,"status":"flush butt joint"},
        {"name":"stair_top_to_first_floor","seam_local_y_m":STEP_END,
         "outer_component":"site.north.inner_steps.stone","inner_component":"building.floor.L1",
         "outer_z_m":FLOORS["L1"],"inner_z_m":FLOORS["L1"],"status":"flush last internal tread"},
    ])
    return box(-hf,YN,hf,OUTER_NOP),[(0.,STEP_BEGIN-(i+.51)*tread,float(z)) for i,z in enumerate(zs)]


def old_surface(model):
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
        a=json.load(f)
    return HeightField(np.asarray([model.local(p) for p in a["vertices"]]),[],a["faces"],{})


def bell(distance,transition):
    t=max(0.,min(1.,distance/transition))
    return 1.-t*t*t*(10.-15.*t+6.*t*t)


def small_adjustment(x,y,base):
    side=max(0.,abs(x)-2.20)
    long=max(0.,-1.28-y,y-4.87)
    north=bell(side,3.42)*bell(long,4.12)
    level=base+(OUTSIDE_TOE_Z-base)*north
    # Only the raised wall edge at the north-west end is relieved near the lower grilles.
    strip=bell(max(0.,x+8.98,-x-17.53),1.7)*bell(abs(y+1.018),1.71) if y>=YN else 0.
    return level-max(0.,level-12.66)*strip


def subdivide(vertices,faces):
    for _ in range(2):
        midpoint={}
        next_faces=[]
        def node(a,b):
            edge=tuple(sorted((a,b)))
            if edge not in midpoint:
                midpoint[edge]=len(vertices)
                vertices.append(tuple((x+y)*.5 for x,y in zip(vertices[a],vertices[b],strict=True)))
            return midpoint[edge]
        for a,b,c in faces:
            i,j,k=node(a,b),node(b,c),node(c,a)
            next_faces.extend(((a,i,k),(i,b,j),(k,j,c),(i,j,k)))
        faces=next_faces
    return vertices,faces


def signed_area_height(rows,sign):
    outline=[]
    for a,b in zip(rows,rows[1:]+rows[:1],strict=True):
        qa,qb=sign*a[2],sign*b[2]
        if qa>0:
            outline.append(a)
        if (qa>0)!=(qb>0):
            f=qa/(qa-qb)
            outline.append((a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1]),0.))
    result=0.
    if len(outline)>2:
        a=outline[0]
        for b,c in zip(outline[1:],outline[2:]):
            area=.5*abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))
            result+=area*(abs(a[2])+abs(b[2])+abs(c[2]))/3.
    return result


def build_site(model):
    sill,steps=approach_geometry(model)
    frozen=old_surface(model)
    domain=polygons(EXTENT.intersection(unary_union(frozen.regions)))
    exterior=polygons(domain.difference(FOOTPRINT.union(sill)))
    approach=Polygon(((-7.6,YN-.01),(7.85,YN-.01),(6.06,15.6),(-5.48,15.6)))
    walk_strip=box(-23.68,-17.42,-20.14,1.285)
    paths=[]
    for feature in model.campus["nearby_roads"]:
        line=shape(feature["geometry_local"])
        for component in getattr(line,"geoms",[line]):
            if component.geom_type=="LineString":
                points=[model.local((x,y,0.))[:2] for x,y in component.coords]
                paths.append(LineString(points).buffer(2.40 if "路" in (feature.get("name") or "") else .90))
    paving_mask=unary_union([approach,walk_strip,*paths])
    natural=mesh_on_ground(frozen,[polygons(exterior.difference(paving_mask))])
    paving=mesh_on_ground(frozen,[polygons(exterior.intersection(paving_mask))])
    na,nf=subdivide([tuple(v) for v in natural["vertices"]],natural["faces"])
    pa,pf=subdivide([tuple(v) for v in paving["vertices"]],paving["faces"])
    initial=na+pa
    faces=nf+[tuple(i+len(na) for i in f) for f in pf]
    xyz=[(x,y,small_adjustment(x,y,z)) for x,y,z in initial]
    changed=[a[2]-b[2] for a,b in zip(xyz,initial,strict=True)]
    fill=cut=0.
    for f in faces:
        coords=[(*xyz[i][:2],changed[i]) for i in f]
        fill+=signed_area_height(coords,1.)
        cut+=signed_area_height(coords,-1.)
    model.add("site.context","ground",{"vertices":xyz,"faces":faces},"site",("RG-SITE","RG-NW26",FROZEN),
              level="site",walk="support",smooth=True)
    mesh=model.meshes["site.context"]
    mesh["surface_materials"]=["ground","paving"]
    mesh["face_materials"]=[0]*len(nf)+[1]*len(pf)
    final=HeightField(np.asarray(xyz),[],faces,{})
    base_ring=WALL.difference(WALL.buffer(-.51,join_style=2))
    model.add("site.historic_base_strip","granite",prism(base_ring,9.56,10.22),"foundation",
              ("RG-CE","RG-ALUMNI-B1","RG-SITE"),level="site")
    model.add("site.cafe_support","granite",prism(box(*ANNEX),11.66,FLOORS["L1"]-.218),"foundation",
              ("RG-NW26","RG-WEST11","RG-SITE"),level="site")

    def surface(x,y):
        return (x,y,final.z_mapping((x,y))[0])

    for name,x,y in (
        ("norwest",XW-.16,YN+.135),("northeast",XE+.165,YN+.142),
        ("southeast",XE+.157,YS-.17),("southwest",ANNEX[0]-.16,YS+.40),
        ("west_annex",ANNEX[0]-.135,-8.62),("north_sill_toe",0.,-.41),("north_road_link",0.,13.96)):
        model.contact(name,surface(x,y))
    road=[surface(0.,y) for y in (14.12,12.18,9.14,6.29,4.38,2.08,.15,-.42)]
    entry=[(0.,y,ENTRY_Z) for y in (-.735,-1.142,-1.649,-2.26,-2.522)]
    model.path("north_forecourt_and_entrance","L1",[*road,*entry,*steps,(0.,-4.14,FLOORS["L1"])],.178)
    approach=[]
    for row,xs,ys in (("north_entrance",[0.]*99,np.linspace(-7.6,14.45,99)),
                      ("west_arch_wall",np.linspace(-25.,-16.8,61),[-8.5]*61)):
        members=[]
        for x,y in zip(xs,ys,strict=True):
            raw=frozen.z_mapping((x,y))[0]
            members.append({"u_m":float(x),"v_m":float(y),"old_z_m":raw,
                            "adjusted_z_m":small_adjustment(x,y,raw),"inside_building":FOOTPRINT.covers(Point(x,y))})
        approach.append({"id":row,"stations":members})
    dump("场地接地.json",{"cut_display_m3":cut,"fill_display_m3":fill,"max_cut_m":max(0.,-min(changed)),
           "max_fill_m":max(0.,max(changed)),"extent_local":mapping(domain),"profiles":approach,
           "north_outer_riser_count":1,"north_outer_step_delta_m":ENTRY_Z-OUTSIDE_TOE_Z,
           "interior_transition_count":TREADS,"interior_riser_display_m":(FLOORS["L1"]-ENTRY_Z)/TREADS,
           "volume_scope":"外露坡面显示差，台基、地板、室内阶与地下室实体单列。"})
    return domain,surface
