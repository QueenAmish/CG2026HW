"""Frozen terrain clipping and separate, gently fading ramps for both north portals."""

import gzip
import json
import math
from collections import Counter

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.strtree import STRtree

from design import (A, B, BODY, C, GATES, GATE_HALF, L1, LANDINGS, PLINTH_BOTTOM, ROOT, RUN, TIN, TOE, warp)
from kit import Plane, brick_pattern, polygons, prism


COURT = box(-31.2, -21.2, 37.3, 29.3)
ENTRY_CUT = unary_union([box(g["x"]-GATE_HALF,B-.021,g["x"]+GATE_HALF,TOE-.000008) for g in GATES])


def cut_fill(area,dz):
    positive = [d for d in dz if d>0]
    if len(positive) in (0,3):
        return max(0.,area*sum(dz)/3)
    if len(positive)==1:
        a=positive[0]
        return area*a/3*math.prod(a/(a-d) for d in dz if d<=0)
    return area*sum(dz)/3+cut_fill(area,[-d for d in dz])


def approach_ease(t):
    # A constant grade through most of the approach, eased into both adjoining surfaces.
    m=.14
    if t<m:
        return t*t/(2*m*(1-m))
    if t>1-m:
        return 1-(1-t)**2/(2*m*(1-m))
    return (t-m/2)/(1-m)


class Terrain:
    def __init__(self):
        with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as stream:
            d=json.load(stream)
        raw=np.asarray(d["vertices"])
        cv=np.c_[warp(raw[:,:2]),raw[:,2]]
        self.surface,self.planes=[],[]
        for i in d["faces"]:
            p=cv[i]
            shape=Polygon(p[:,:2])
            if shape.area<1e-10:
                continue
            slope=np.linalg.solve(p[1:,:2]-p[0,:2],p[1:,2]-p[0,2])
            self.planes.append((p[0,2]-p[0,:2]@slope,*slope))
            self.surface.append(shape)
        self.tree=STRtree(self.surface)
        street=self.road("way/301016503")
        self.gates=[]
        for g in GATES:
            x=g["x"]
            hit=street.intersection(LineString([(x,TOE+.1),(x,TOE+12)]))
            if hit.geom_type!="Point":
                raise ValueError(f"Could not tie the {g['name']} approach to its frozen road")
            toe_change=g["toe_z"]-self.raw(x,TOE)
            self.gates.append(dict(g,road_y=hit.y,delta=toe_change))

    def raw(self,x,v):
        pt=Point(x,v)
        for i in sorted(self.tree.query(pt.buffer(1e-7))):
            if self.surface[i].distance(pt)<1e-6:
                b,u,w=self.planes[i]
                return float(b+u*x+w*v)
        raise ValueError(f"No frozen TIN at {(x,v)}")

    def grade(self,x,v,raw=None):
        if raw is None:
            raw=self.raw(x,v)
        if v<B-.03:
            return raw
        for g in self.gates:
            lateral=abs(x-g["x"])
            limit=g["road_y"]-.91
            if lateral>=5.98 or v>=limit:
                continue
            # Keep the present road itself fixed, blending in the two yards only.
            t=min(1.,max(0.,(v-TOE)/(limit-TOE)))
            u=min(1.,max(0.,(lateral-1.24)/4.74))
            def ease(s):
                return s*s*(3-2*s)
            toe_slope=self.raw(g["x"],min(TOE,max(B,v)))-self.raw(g["x"],TOE)
            departure=g["delta"]-.54*toe_slope
            return raw+(1-ease(u))*(1-approach_ease(t))*departure
        return raw

    def road(self,id):
        r=next(row for row in C["nearby_roads"] if row["osm_id"]==id)
        return LineString(warp(r["geometry_local"]["coordinates"]))

    def grd_mesh(self,zonings):
        vertices,faces,mats,lookup,raw_heights=[],[],[],{},[]
        for mat,zone in zonings:
            for i in sorted(self.tree.query(zone)):
                region=self.surface[i].intersection(zone)
                if region.area<=1e-8:
                    continue
                orig,slope_x,slope_v=self.planes[i]
                for subset in pieces(region,.77):
                    for t in constrained_delaunay_triangles(subset).geoms:
                        if t.area<=1e-8:
                            continue
                        fr=[]
                        for x,v in list(orient(t,sign=1).exterior.coords)[:-1]:
                            key=(round(x,8),round(v,8))
                            raw=float(orig+slope_x*key[0]+slope_v*key[1])
                            if key not in lookup:
                                lookup[key]=len(vertices)
                                vertices.append((*key,self.grade(*key,raw)))
                                raw_heights.append(raw)
                            index=lookup[key]
                            fr.append(index)
                        faces.append(fr)
                        mats.append(mat)
        faces,mats=stitch_touching_edges(vertices,faces,mats,raw_heights)
        fill=cut=area=0.
        dz=[p[2]-h for p,h in zip(vertices,raw_heights)]
        for i,j,k in faces:
            a,b,c=(vertices[v] for v in (i,j,k))
            area_here=.5*abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
            d=(dz[i],dz[j],dz[k])
            fill+=cut_fill(area_here,d)
            cut+=cut_fill(area_here,[-v for v in d])
            area+=area_here
        max_delta=max(map(abs,dz))
        stats={"max_display_edit_m":max_delta,"cut_display_m3":cut,"fill_display_m3":fill,
               "retained_ground_area_m2":area}
        return mats,vertices,faces,stats


def pieces(geom,step):
    a,b,c,d=geom.bounds
    for i in range(math.floor(a/step),math.ceil(c/step)):
        for j in range(math.floor(b/step),math.ceil(d/step)):
            p=geom.intersection(box(i*step,j*step,(i+1)*step,(j+1)*step))
            yield from polygons(p)


def stitch_touching_edges(vertices,faces,mats,raw_heights):
    """Insert collinear paving corners into adjacent faces after the plan clips."""
    count=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    open_edges=[edge for edge,num in count.items() if num==1]
    border=sorted({v for edge in open_edges for v in edge})
    tree=STRtree([Point(vertices[v][:2]) for v in border])
    inserted={}
    tol=2e-7
    for a,b in open_edges:
        x,y=vertices[a][:2]
        u,v=vertices[b][0]-x,vertices[b][1]-y
        length=math.hypot(u,v)
        if length<4*tol:
            continue
        scan=box(min(x,x+u)-tol,min(y,y+v)-tol,max(x,x+u)+tol,max(y,y+v)+tol)
        candidates=[]
        for q in tree.query(scan):
            k=border[q]
            px,py=vertices[k][0]-x,vertices[k][1]-y
            along=(px*u+py*v)/length
            across=abs(px*v-py*u)/length
            if tol<along<length-tol and across<tol:
                candidates.append((along,k))
        if candidates:
            nodes=[p for _,p in sorted(candidates)]
            inserted[(a,b)],inserted[(b,a)]=nodes,nodes[::-1]
    joined,finish=[],[]
    for f,mat in zip(faces,mats):
        loop=[]
        for a,b in zip(f,f[1:]+f[:1]):
            loop.extend((a,*inserted.get((a,b),())))
        if len(loop)==3:
            joined.append(f)
            finish.append(mat)
            continue
        center=len(vertices)
        vertices.append(tuple(sum(vertices[j][axis] for j in f)/3 for axis in range(3)))
        raw_heights.append(sum(raw_heights[j] for j in f)/3)
        joined.extend((a,b,center) for a,b in zip(loop,loop[1:]+loop[:1]))
        finish.extend([mat]*len(loop))
    return joined,finish


def context(g,terrain):
    refs=("JH-01","JH-02","JH-04","JH-05",TIN)
    yard=g.component("site-ground","原展示地形分段裁片及东、西侧独立铺地","site","","Site",
                     "inferred",refs,walk="support")
    site=COURT.difference(unary_union((BODY.buffer(-.008),ENTRY_CUT)))
    road=unary_union([terrain.road(k).buffer(1.06,cap_style=2,join_style=2)
                      for k in ("way/301016503","way/301016426","way/301016538")]).intersection(site)
    aprons=[]
    strips={"pave_a":[],"pave_b":[]}
    for gate in terrain.gates:
        mid=gate["x"]
        lane=box(mid-1.41,TOE-.018,mid+1.41,gate["road_y"]+.066).intersection(site).difference(road)
        aprons.append(lane)
        for j in range(16):
            v=TOE-.075+j*.43
            for i in range(7):
                x=mid-1.58+i*.52+.26*(j%2)
                p=box(x+.008,v+.008,x+.508,v+.42).intersection(lane)
                if p.area>.003:
                    strips["pave_a" if (i+2*j)%7 else "pave_b"].append(p)
    front=unary_union(aprons)
    paver={m:unary_union(q) for m,q in strips.items()}
    remaining=front.difference(unary_union(list(paver.values())))
    material_zones=[("grade",site.difference(unary_union((road,front)))),("road",road),("stone_soft",remaining),
                    *paver.items()]
    verts,faces,stats=add_ground(yard,terrain,material_zones)
    close_context(g,verts,faces,refs)
    # Physical walks and their reference grade values are used directly in the mesh readback.
    contacts=[]
    for ident,x,v in (("north-west",-20.17,8.04),("north-east",20.01,8.182),("south-west",-20.05,-8.584),
                      ("south-east",20.15,-8.681),("south-mid",-.51,-8.30),("west-mid",-20.05,-.62)):
        contacts.append(dict(id=ident,xyz=g.out(x,v,terrain.grade(x,v))))
    for q in terrain.gates:
        x=q["x"]
        for suffix,v in (("toe",TOE+.16),("road",q["road_y"]-.42)):
            contacts.append(dict(id=q["name"]+"-"+suffix,xyz=g.out(x,v,terrain.grade(x,v))))
    return contacts,stats


def add_ground(yard,terrain,material_zones):
    mats,verts,faces,stats=terrain.grd_mesh(material_zones)
    yard(mats,(verts,faces),True)
    return verts,faces,stats


def close_context(g,verts,faces,refs):
    cap=g.component("site-trim","展示场地裁片边面及托底","site","","Site","inferred",refs)
    outer=COURT.boundary
    edges=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    for (i,j),occurs in edges.items():
        if occurs!=1:
            continue
        a,b=verts[i],verts[j]
        if max(outer.distance(Point(p[:2])) for p in (a,b))>1e-7:
            continue
        if outer.distance(Point((a[0]+b[0])/2,(a[1]+b[1])/2))>1e-7:
            continue
        cap("grade_edge",([a,b,(*b[:2],14.31),(*a[:2],14.31)],[(0,1,2,3)]))
    cap("grade_edge",prism(COURT,14.288,14.31))


def entry_steps(g,terrain):
    traces={}
    settings=[]
    for k,body in zip(terrain.gates,LANDINGS):
        x,z=k["x"],k["toe_z"]
        name=k["name"]
        edge=k["landing"]
        gradient=k["rise"]
        clip=Plane((0.,0.),(0,1),(1,0))
        profile=[(TOE,PLINTH_BOTTOM)]
        points=[(x,v,terrain.grade(x,v)) for v in np.linspace(k["road_y"],TOE+.135,12)]
        for i in range(k["treads"]):
            v1=TOE-i*RUN
            v0=TOE-(i+1)*RUN
            H=z+(i+1)*gradient
            profile.extend(((v1,H-.049),(v1+.013,H-.026),(v1-.005,H),(v0,H)))
            points.append((x,(v1+v0)*.5,H))
        profile.append((edge,PLINTH_BOTTOM))
        refs=("JH-02","JH-04","JH-05",TIN)
        add=g.component(f"north-{name}-closed-steps",f"北{name}券门闭合石阶","stair","L1","Site",
                        "inferred",refs,walk="support")
        add("stone_soft",clip.extrude(Polygon(profile),x-GATE_HALF,x+GATE_HALF))
        support=g.component(f"north-{name}-stone-podium",f"北{name}券门整石承台与墙脚回边","foundation",
                            "L1","Site","inferred",refs,walk="obstacle")
        support("mortar",prism(body,PLINTH_BOTTOM,L1-.225))
        for sign in (-1,1):
            q=Plane((x+sign*GATE_HALF,B),(0,1),(-sign,0))
            brick_pattern(support,q,box(.0,PLINTH_BOTTOM,edge-B,L1-.225),L1-.22,.235,.48,.008,.014,"stone")
            support("stone",q.block(.012,L1-.267,edge-B,L1-.214,-.044,.012))
        points.extend((x,v,L1) for v in (edge-.08,(edge+B)*.5,B+.037,B-.044,B-.27,B-.65,B-1.1))
        traces[name]=points
        settings.append(dict(k,road_z_m=terrain.raw(x,k["road_y"]),native_toe_m=terrain.raw(x,TOE),run_m=RUN))
    return traces,settings
