"""Prepare the real mesh components and checkable route coordinates prior to Blender packaging."""

import gzip
import hashlib
import json
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.strtree import STRtree

from exterior import B1, FROZEN, L1, L2, L3, exterior_stairs, front, rear_areaway, roof, sidewalls
from interior import PORCH_FINISH_JOIN_Y, alumni, floors, level_one, paths, stairs, upper
from kit import Registry, polygons, prism

ROOT=Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))


def write(name,data):
    (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def digests():
    return {name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
            for name in ("campus_input.json","terrain_input.json.gz","evidence.json")}


class Site:
    def __init__(self,registry):
        with (ROOT/"terrain_input.json.gz").open("rb") as source:
            data=json.loads(gzip.decompress(source.read()))
        V = np.asarray(data["vertices"])
        x=V[:,:2]-registry.origin
        local=np.c_[x@registry.u,x@registry.v,V[:,2]]
        self.points=[]
        self.shape=[]
        for f in data["faces"]:
            f=local[f]
            p=Polygon(f[:,:2])
            if p.area<1e-10:
                continue
            self.shape.append(p)
            self.points.append(f)
        self.tree=STRtree(self.shape)
        self.height=[self.linear(p) for p in self.points]

    @staticmethod
    def linear(p):
        X=p[:,:2]
        zz=p[:,2]
        u,v=np.linalg.solve(X[1:]-X[0],zz[1:]-zz[0])
        H=zz[0]-X[0]@np.array([u,v])
        return lambda x,y: float(H+u*x+v*y)

    def find(self,x,y):
        p=Point(x,y)
        idx=sorted(self.tree.query(p.buffer(1e-8)))
        for i in idx:
            mask=self.shape[i]
            if mask.distance(p)<1e-6:
                return self.height[i](x,y)
        raise ValueError(f"Unknown frozen terrain sample {(x,y)}")

    def add(self,add,mat,mask,offset=0):
        A=0;volume=0
        for i in sorted(self.tree.query(mask)):
            region=self.shape[i].intersection(mask)
            H=self.height[i]
            if region.area<1e-9:
                continue
            for poly in polygons(region):
                for tri in constrained_delaunay_triangles(poly).geoms:
                    if tri.area < 1e-9:
                        continue
                    ps=list(orient(tri,sign=1).exterior.coords)[:-1]
                    xyz=[(x,y,H(x,y)+offset) for x,y in ps]
                    add(mat,(xyz,[(0,1,2)]))
                    A+=tri.area
                    volume+=tri.area*(sum(p[2] for p in xyz)/3)
        return A,volume

    def paved_ground(self,zones,grade,spacing):
        """Clip the display TIN and assign each triangle to one finish on a shared surface."""
        vertices,faces,finishes,raw_heights=[],[],[],[]
        indices={}
        for mat,zone in zones:
            for i in sorted(self.tree.query(zone)):
                clipped=self.shape[i].intersection(zone)
                if clipped.area<=1e-9:
                    continue
                h=self.height[i]
                for piece in grid_slices(clipped,spacing):
                    for poly in polygons(piece):
                        for tri in constrained_delaunay_triangles(poly).geoms:
                            if tri.area<=1e-9:
                                continue
                            face=[]
                            for x,y in list(orient(tri,sign=1).exterior.coords)[:-1]:
                                key=(round(x,8),round(y,8))
                                if key not in indices:
                                    raw=h(*key)
                                    indices[key]=len(vertices)
                                    vertices.append((*key,grade(*key,raw)))
                                    raw_heights.append(raw)
                                face.append(indices[key])
                            faces.append(face)
                            finishes.append(mat)
        faces,finishes=join_t_junctions(vertices,raw_heights,faces,finishes)
        area,fill,cut=0.,0.,0.
        deltas=[v[2]-h for v,h in zip(vertices,raw_heights)]
        for f in faces:
            a,b,c=(vertices[i] for i in f)
            A=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*.5
            ds=[deltas[i] for i in f]
            area+=A
            fill+=positive_volume(A,ds)
            cut+=positive_volume(A,[-h for h in ds])
        stats={"top_area_m2":round(area,6),"fill_m3":round(fill,6),"cut_m3":round(cut,6),
               "maximum_fill_m":round(max(deltas),6),"maximum_cut_m":round(-min(deltas),6)}
        return finishes,(vertices,faces),stats

    def difference(self,mask,z):
        ans=0.
        for i in sorted(self.tree.query(mask)):
            area=self.shape[i].intersection(mask)
            if area.area<=1e-8:
                continue
            f=self.height[i]
            for p in polygons(area):
                q=p.centroid
                ans+=p.area*max(0.,f(q.x,q.y)-z)
        return float(ans)


def grid_slices(shape,step):
    x0,y0,x1,y1=shape.bounds
    for iy in range(math.floor(y0/step),math.ceil(y1/step)):
        for ix in range(math.floor(x0/step),math.ceil(x1/step)):
            piece=shape.intersection(box(ix*step,iy*step,(ix+1)*step,(iy+1)*step))
            if piece.area>1e-9:
                yield piece


def positive_volume(area,heights):
    """Integrate the part of a linear triangle delta above zero."""
    positive=[h for h in heights if h>0]
    signed=area*sum(heights)/3
    if len(positive) in (0,3):
        return max(0.,signed)
    if len(positive)==2:
        return signed+positive_volume(area,[-h for h in heights])
    h=positive[0]
    return area*h/3*math.prod(h/(h-d) for d in heights if d<=0)


def join_t_junctions(vertices,raw_heights,faces,finishes):
    """Reuse abutting paving vertices along clipped edges, including the profile heights."""
    valence=Counter(tuple(sorted((p,q))) for f in faces for p,q in zip(f,f[1:]+f[:1]))
    exposed=[edge for edge,count in valence.items() if count==1]
    perimeter=sorted({i for edge in exposed for i in edge})
    tree=STRtree([Point(vertices[i][:2]) for i in perimeter])
    inserted={}
    tol=2e-7
    for a,b in exposed:
        x,y=vertices[a][:2]
        u,v=vertices[b][0]-x,vertices[b][1]-y
        length=math.hypot(u,v)
        if length<4*tol:
            continue
        scan=box(min(x,x+u)-tol,min(y,y+v)-tol,max(x,x+u)+tol,max(y,y+v)+tol)
        stations=[]
        for j in tree.query(scan):
            k=perimeter[j]
            px,py=vertices[k][0]-x,vertices[k][1]-y
            along=(px*u+py*v)/length
            across=abs(px*v-py*u)/length
            if tol<along<length-tol and across<tol:
                stations.append((along,k))
        if stations:
            nodes=[k for _,k in sorted(stations)]
            inserted[(a,b)]=nodes
            inserted[(b,a)]=nodes[::-1]
    triangles,materials=[],[]
    for f,mat in zip(faces,finishes):
        outline=[]
        for a,b in zip(f,f[1:]+f[:1]):
            outline.extend((a,*inserted.get((a,b),())))
        if len(outline)==3:
            triangles.append(f)
            materials.append(mat)
            continue
        centre=len(vertices)
        vertices.append(tuple(sum(vertices[i][k] for i in f)/3 for k in range(3)))
        raw_heights.append(sum(raw_heights[i] for i in f)/3)
        triangles.extend((a,b,centre) for a,b in zip(outline,outline[1:]+outline[:1]))
        materials.extend([mat]*len(outline))
    return triangles,materials


class NorthApron:
    south_y=1.05
    north_y=7.15
    core_half_width=10.6
    limit_half_width=18.4

    def __init__(self,site):
        self.site=site

    @lru_cache(maxsize=6000)
    def cross_section(self,x):
        a,b=self.south_y,self.north_y
        run=b-a
        south,north=self.site.find(x,a),self.site.find(x,b)
        south_tangent=(south-self.site.find(x,a-.24))/.24
        north_tangent=(self.site.find(x,b+.24)-north)/.24
        limit=2.9*(north-south)/run
        left,right=sorted((0.,limit))
        return south,north,max(left,min(right,south_tangent)),max(left,min(right,north_tangent))

    def __call__(self,x,y,raw=None):
        if raw is None:
            raw=self.site.find(x,y)
        if abs(x)>=self.limit_half_width or not self.south_y<y<self.north_y:
            return raw
        run=self.north_y-self.south_y
        t=(y-self.south_y)/run
        blend=t*t*(3-2*t)
        south,north,v0,v1=self.cross_section(x)
        profile=(1-blend)*south+blend*north+run*t*(1-t)*((1-t)*v0-t*v1)
        u=min(1.,(self.limit_half_width-abs(x))/(self.limit_half_width-self.core_half_width))
        weight=u*u*(3-2*u)
        return raw+weight*(profile-raw)


def context(reg,site,grade,outline,nmask,smask):
    court=Polygon([(-24.7,-43.1),(26.4,-43.1),(26.4,30.20),(0.,29.80),
                   (-10.,28.55),(-24.7,26.25)])
    subtraction=unary_union([outline.buffer(-.012),nmask,smask])
    ground=court.difference(subtraction)
    add=reg.component("campus-ground","场地显示面、入口缓坡与同网铺砌","site","","Site",
                      "inferred",(FROZEN,"HS-03","HS-06"),walk="support")
    path=box(-3.50,0.,3.50,10.42)
    nearby=box(-15.17,.012,15.17,2.87)
    paving=unary_union([path,nearby]).intersection(ground)
    paver_light,paver_shade=[],[]
    for j in range(22):
        y=1.33+.412*j
        for k in range(14):
            x=-3.5+.52*k+.25*(j%2)
            p=box(x+.008,y+.009,x+.511,y+.406).intersection(path).intersection(ground)
            if p.area>.003:
                (paver_light if (k+j)%5 else paver_shade).append(p)
    light,shade=map(unary_union,(paver_light,paver_shade))
    zones=(("terrain",ground.difference(paving)),("paving",paving.difference(unary_union((light,shade)))),
           ("paving_tile",light),("paving_tile_shade",shade))
    mats,(vertices,faces),earthwork=site.paved_ground(zones,grade,.62)
    if abs(earthwork["top_area_m2"]-ground.area)>1e-4:
        raise ValueError("Ground coverage changed across the paving finishes")
    add(mats,(vertices,faces),smooth=True)
    # Use the actual upper mesh boundary as the top of the presentation crop.
    edge=reg.component("terrain-slice-edge","场地裁片剖边及托底","site","","Site",
                       "inferred",(FROZEN,))
    direction={tuple(sorted((i,j))):(i,j) for f in faces for i,j in zip(f,f[1:]+f[:1])}
    valence=Counter(tuple(sorted((i,j))) for f in faces for i,j in zip(f,f[1:]+f[:1]))
    boundary=court.boundary
    for ij,count in valence.items():
        if count!=1:
            continue
        i,j=direction[ij]
        a=vertices[i]
        b=vertices[j]
        if max(boundary.distance(Point(p[:2])) for p in (a,b))>1e-7:
            continue
        edge("terrain_edge",([(*a[:2],15.40),(*b[:2],15.40),b,a],[(0,1,2,3)]))
    edge("terrain_edge",prism(court,15.37,15.40))
    apron=smask.buffer(.21,join_style=2).difference(smask)
    trim=reg.component("alumni-well-top","南一层阶井外缘石铺带","paving","","Site","inferred",
                       ("HS-15",FROZEN),walk="support")
    site.add(trim,"paving",apron.difference(outline),.012)
    rear_cut_est=site.difference(smask.difference(outline),B1)
    result={
        "field_geometry": "frozen_display_tin_with_local_continuous_paved_north_apron",
        "ground_area_m2": earthwork["top_area_m2"],
        "north_apron_grid_spacing_m":.62,
        "north_apron_limit_local_xy_m":[-grade.limit_half_width,grade.south_y,grade.limit_half_width,grade.north_y],
        "north_apron_display_earthwork_against_frozen_tin":earthwork,
        "site_slice_boundary_local_xy":list(court.exterior.coords),
        "visual_building_excavation_assigned": False,
        "rear_entry_footprint_m2": float(smask.area),
        "rear_cut_upper_bound_m3": round(rear_cut_est,5),
        "detail": "北缓坡按原网端点高程与邻接坡度进行局部三次插值，横向渐退。石铺与地面共用一层网格，边界内均为推定显示表面。南阶井计算值为开口按最低地板估算的显示挖方上界。",
    }
    return result


def prepare():
    proof=read("evidence.json")
    catalog=read("campus_input.json")
    if proof["part_id"]!=catalog["part_id"]:
        raise AssertionError("IDs diverged")
    rows=proof["geometry_basis"]
    axes=Registry(np.asarray(rows["origin_north_front_midpoint_xy"]),np.asarray(rows["x_hat"]),np.asarray(rows["north_hat"]))
    P=Polygon(rows["outline_in_building_xy"])
    field=Site(axes)
    ref=Polygon(catalog["frozen_plan"]["coordinates"][0])
    test=Polygon([axes.out(x,y,0)[:2] for x,y in P.exterior.coords])
    agreement=ref.symmetric_difference(test).area
    if agreement>.00002:
        raise AssertionError(agreement)
    grade=NorthApron(field)
    cut_n,p_n,site_n,rise=exterior_stairs(axes,grade)
    cut_s,p_s=rear_areaway(axes,field.find)
    grading=context(axes,field,grade,P,cut_n,cut_s)
    front(axes,P)
    sidewalls(axes,P)
    roof(axes,P)
    plans=floors(axes,P)
    flies=stairs(axes)
    alumni(axes)
    stage_pass=level_one(axes,P)
    upper(axes)
    routes=paths(axes,p_n,p_s,flies,stage_pass)
    data=list(axes.rows_world())
    # Control points are stable vertices in actual geometry at separate plan directions and elevations.
    byid={d["id"]:d for d in data}
    picks=[
        ("north-stone-steps",0),("hall-southwest-facet",1),
        ("roof-tower-west",6),("roof-tower-east",6),
        ("floor-B1",0),("l1-led-screen",0),
    ]
    contacts=[dict(id=s["label"],xyz=axes.out(*s["local_xy"],field.find(*s["local_xy"])))
              for s in rows["terrain_samples"] if s["label"] in ("NW前角","NE前角","SW礼堂","SE礼堂","S尾侧","W翼退角")]
    contacts.append(dict(id="main-entrance-approach",xyz=axes.out(*site_n)))
    model={
        **{k:catalog[k] for k in ("part_id","entity_id","geometry_revision","osm_id")},
        "scene":"怀士堂 492 | Swasey Hall",
        "collection":"Campus_Model",
        "source_facts_unchanged":True,
        "geometry_status":"可编辑高精度白模，附证据标记和显示估计",
        "white_model_profile_approved":False,
        "world_coordinates":catalog["coordinates"],
        "levels":[dict(id=k,floor_z_m=z,state="inferred") for k,z in (("B1",B1),("L1",L1),("L2",L2),("L3",L3))],
        "rooms":axes.rooms,
        "control_points":[dict(component_id=k,vertex_index=i,expected_xyz=byid[k]["vertices"][i]) for k,i in picks],
        "paths":routes,
        "site_contacts":contacts,
        "architectural_base_observed_level_m":None,
        "true_building_height_m":None,
        "roof_shape_model_height_m":34.34,
        "design_representation":{
            "campus_basis_transform": {"origin":list(axes.origin),"x_hat":list(axes.u),"y_hat":list(axes.v)},
            "frozen_plot_area_m2":float(ref.area),
            "redisplayed_frozen_footprint_symmetric_difference_m2":float(agreement),
            "model_ground_anchor": "B1 footprint exactly matches R001. On L1 a separately supported porch and projecting eaves are reconstructed as observed.",
            "level_support_m2":{k:float(v.area) for k,v in plans.items()},
            "north_threshold":{
                "slab_component_id":"floor-L1",
                "merged_component_id":"north-porch-floor",
                "finish_join_local_y_m":PORCH_FINISH_JOIN_Y,
                "previous_coplanar_overlap_length_m":.336,
                "top_level_m":L1,
            },
            "north_modeled_riser_count":10,
            "north_modeled_riser_m":rise,
            "modeled_auditorium_seating":250,
            "screen_body_w_h_m":[6.4,3.3],"backing_panel_w_m":8.35,
            "roof_octagonal_vent_count":3,
            "grading":grading,
        },
        "input_sha256":digests(),
    }
    with gzip.open(ROOT/"geometry.json.gz","wt",encoding="utf-8",compresslevel=4) as f:
        json.dump(data,f,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    write("model.json",model)
    print(f"{len(data)} components, {len(axes.rooms)} rooms, {sum(len(d['faces']) for d in data):,} faces")


if __name__=="__main__":
    prepare()
