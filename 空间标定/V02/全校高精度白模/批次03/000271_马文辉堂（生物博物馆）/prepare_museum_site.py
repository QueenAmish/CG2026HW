"""Cut the frozen terrain for the 475 display patch and generate structural floor faces."""

import gzip
import json
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box, shape, mapping
from shapely.ops import nearest_points, unary_union
from shapely.strtree import STRtree

from museum_dimensions import (ATRIUM, CONTEXT, DIR, L1, LIFT, OUTLINE, PRIMARY, RADIUS, SECONDARY,
                               SHELL_APPROACH, STUDY, TOWERS, front, to_local, to_world)


def triangles(geom):
    block=[]
    for part in shapely.get_parts(geom):
        if part.geom_type!="Polygon" or part.area<1e-7:
            continue
        block.extend(list(shapely.orient_polygons(p).exterior.coords)[:3] for p in
                     shapely.constrained_delaunay_triangles(part).geoms if p.area>1e-10)
    return block


def clip_local(g):
    return Polygon([to_local(*p) for p in g.exterior.coords])


def reference_surface():
    with gzip.open(DIR/"terrain_input.json.gz","rt",encoding="utf-8") as f:
        raw=json.load(f)
    src=np.asarray([(*to_local(x,y),z) for x,y,z in raw["vertices"]])
    faces=src[raw["faces"]]
    a=faces[:,0]
    b=faces[:,1]-a
    c=faces[:,2]-a
    det=b[:,0]*c[:,1]-c[:,0]*b[:,1]
    poly=[Polygon(p[:,:2]) for p in faces]
    index=STRtree(poly)

    def get_z(x,y):
        p=Point(x,y)
        ids=index.query(p.buffer(1e-7),predicate="intersects")
        if not len(ids):
            return None
        ix=min(ids,key=lambda i:poly[i].distance(p))
        vx=x-a[ix,0]
        vy=y-a[ix,1]
        uu=(vx*c[ix,1]-vy*c[ix,0])/det[ix]
        vv=(vy*b[ix,0]-vx*b[ix,1])/det[ix]
        return float(a[ix,2]+uu*b[ix,2]+vv*c[ix,2])

    return poly,get_z


def smooth(t):
    f=max(0.,min(1.,float(t)))
    return f*f*(3-2*f)


def build_data():
    faces,native_z=reference_surface()
    shell=Polygon(OUTLINE)
    assert shell.is_valid
    adjacent=[clip_local(shape(r["shape"])) for r in CONTEXT["nearby_buildings"]]
    domain=box(-32.2,-33.2,25.6,29.82).difference(unary_union([shell,*adjacent]))
    east_connection=to_local(*STUDY["existing_terrain"]["statistics"]["东侧教学组团通路交接点"]["local_xy_m"])
    garden_connection=to_local(*STUDY["existing_terrain"]["statistics"]["园南路交接点"]["local_xy_m"])
    foot=front(RADIUS+1.94)
    front_court=Polygon([front(RADIUS-.26,-4.11),front(RADIUS+2.34,-4.47),front(RADIUS+5.3,-5.22),
                         front(RADIUS+7.3,-2.91),front(RADIUS+7.9,4.41),front(RADIUS+3.08,5.89),
                         front(RADIUS+.1,3.55)])
    ramp0=front(RADIUS+.22,2.96)
    ramp_start=front(RADIUS+.67,3.58)
    ramp_end=front(RADIUS+1.87,10.02)
    ramp_landing=front(RADIUS+2.11,11.08)
    ramp_line=LineString([ramp0,ramp_start,ramp_end,ramp_landing])
    east_route=LineString([foot,front(RADIUS+4.88,2.44),(16.19,-8.02),east_connection])
    garden_route=LineString([foot,front(RADIUS+6.23,-2.93),(9.76,-19.11),garden_connection])
    east_path=east_route.buffer(1.56,cap_style="flat",join_style="round")
    south_path=garden_route.buffer(1.61,cap_style="flat",join_style="round")
    apron=front_court.union(ramp_line.buffer(.96,cap_style="flat",join_style="mitre"))
    decorated=apron.union(east_path).union(south_path)
    base_height=native_z(*foot)
    assert base_height is not None
    ramp_last=native_z(*ramp_landing)
    assert ramp_last is not None
    # Relieve small level changes around the landing while retaining the native terrain at distant ends.
    ring=apron.buffer(2.41)
    accesses=east_path.union(south_path).difference(apron)
    sections=(("walk",apron),("site",domain.difference(decorated)),("stone_light",accesses))

    def modified(x,y):
        z=native_z(x,y)
        if z is None:
            raise ValueError((x,y))
        p=Point(x,y)
        if not ring.covers(p):
            return z
        t=max(0.,1.-smooth(apron.distance(p)/2.41))
        within_range=math.dist((x,y),foot)
        w=smooth((within_range-1.2)/6.89)
        return z * (1-t) + t * ((1-w)*SHELL_APPROACH+w*z)

    raster={"vertices":[],"faces":[],"colors":[]}
    points={}
    cut,fill,delta=0.,0.,0.
    for cell in faces:
        q=cell.intersection(domain)
        if q.is_empty or q.area<=1e-8:
            continue
        x0,y0,x1,y1=q.bounds
        step=.72
        for j in range(math.floor(y0/step),math.ceil(y1/step)):
            for i in range(math.floor(x0/step),math.ceil(x1/step)):
                clip=q.intersection(box(i*step,j*step,(i+1)*step,(j+1)*step))
                for hue,section in sections:
                    if clip.is_empty:
                        continue
                    for face in triangles(clip.intersection(section)):
                        ids=[]
                        sampled=[]
                        for x,y in face:
                            key=(round(x,8),round(y,8))
                            if key not in points:
                                h=modified(x,y)
                                d=h-native_z(x,y)
                                points[key]=(len(raster["vertices"]),d)
                                raster["vertices"].append((x,y,h))
                            lid,d=points[key]
                            ids.append(lid)
                            sampled.append(d)
                        if len(set(ids))==3:
                            raster["faces"].append(ids)
                            raster["colors"].append(hue)
                            size=Polygon(face).area
                            fill+=size*sum(max(0,d) for d in sampled)/3
                            cut+=size*sum(max(0,-d) for d in sampled)/3
                            delta=max(delta,*(abs(d) for d in sampled))

    def path(geometry):
        n=max(2,math.ceil(geometry.length/.82))
        coords=[list(geometry.interpolate(i/n,normalized=True).coords[0]) for i in range(n+1)]
        return [[x,y,modified(x,y)] for x,y in coords]

    contact=[]
    for key,(x,y) in {
        "entry_centre_lower":foot,"east_fin_foot":(13.96,-2.57),"west_shoulder_foot":(-3.22,-15.34),
        "south_wing_foot":(-15.60,-13.88),"west_wing_foot":(-25.21,-8.30),
        "north_west_foot":(-.60,19.85),"yard_east_end":east_connection,"yard_south_end":garden_connection,
    }.items():
        p=Point(x,y)
        if not domain.covers(p):
            q=nearest_points(p,domain.buffer(-.14))[1]
            x,y=q.x,q.y
        contact.append({"id":key,"xyz":[x,y,modified(x,y)]})

    floor_plan={"L1":shell}
    shaft=unary_union([box(*PRIMARY),box(*SECONDARY),box(*LIFT)])
    plan_top=shell.difference(shaft)
    floor_plan["L2"]=plan_top.difference(Polygon(ATRIUM))
    for k in ("L3","L4","L5"):
        floor_plan[k]=plan_top
    roof=shell
    plate_faces={k:triangles(p) for k,p in floor_plan.items()}
    plate_faces["roof"]=triangles(roof)
    roof_pods={}
    for k,r,_ in TOWERS:
        p=roof.buffer(-.049).intersection(box(*r))
        assert p.geom_type=="Polygon" and p.area>3.
        roof_pods[k]={"triangles":triangles(p),"ring":list(shapely.orient_polygons(p).exterior.coords)[:-1]}
    return {"site_vertices":raster["vertices"],"site_faces":raster["faces"],"site_colors":raster["colors"],
            "approach_centre":list(foot),"east_route":path(east_route),"garden_route":path(garden_route),"site_contacts":contact,
            "ramp_points":[[*ramp0,L1],[*ramp_start,L1],[*ramp_end,ramp_last+.008],[*ramp_landing,ramp_last+.008]],
            "road_ties":[{"id":"way/300949478","xyz":[*east_connection,native_z(*east_connection)]},
                         {"id":"way/301016544","xyz":[*garden_connection,native_z(*garden_connection)]}],
            "work_preview":{"cut_m3":cut,"fill_m3":fill,"maximum_adjustment_m":delta,
                            "definition":"vertex quadrature over clipped approach surface excluding structures"},
            "floor_faces":plate_faces,"floor_areas_m2":{k:p.area for k,p in floor_plan.items()},
            "roof_pods":roof_pods,
            "scene_shell_projection":mapping(Polygon([to_world(*q) for q in OUTLINE]))}


if __name__=="__main__":
    data=build_data()
    (DIR/"site_input.json.gz").write_bytes(gzip.compress(json.dumps(data,ensure_ascii=False,separators=(",",":")).encode(),mtime=0))
    print(json.dumps({"triangles":len(data["site_faces"]),"areas":data["floor_areas_m2"],
                      "grade":data["work_preview"],"ties":data["road_ties"]},ensure_ascii=False))
