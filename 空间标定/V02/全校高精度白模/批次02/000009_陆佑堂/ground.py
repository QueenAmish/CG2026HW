"""Local contact against frozen terrain with a bounded east forecourt."""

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

from design import (A, B, C, FOOTPRINT, L1, LANDING, LANDING_HALF, ROOT, STEPS, TIN, TOE, warp)
from kit import Plane, brick_pattern, eased, polygons, prism


COURT = box(-32.2, -21.2, 39., 22.8)
ENTRY_CUT = box(A-.021, -LANDING_HALF, TOE-.000008, LANDING_HALF)


def cut_fill(area,dz):
    positive = [d for d in dz if d>0]
    if len(positive) in (0,3):
        return max(0.,area*sum(dz)/3)
    if len(positive)==1:
        a=positive[0]
        return area*a/3*math.prod(a/(a-d) for d in dz if d<=0)
    return area*sum(dz)/3+cut_fill(area,[-d for d in dz])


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
        if x<=21.60 or x>=28.25 or abs(v)>=3.72:
            return raw
        # The toe and approach use the same native east-side trend. A half-cosine
        # envelope softly takes out transverse ripples only inside the apron.
        w=max(0.,min(1.,(abs(v)-1.61)/2.11))
        envelope=(.5+.5*math.cos(math.pi*w))*math.sin(math.pi*(x-21.60)/6.65)**2
        center=self.raw(x,0.)
        slope=(self.raw(x,3.72)-self.raw(x,-3.72))/7.44
        delta=center+slope*v-raw
        return raw+envelope*max(-.13,min(.13,delta))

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
                for subset in polygons(region):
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


def north_south_context(g,terrain):
    refs=("LY-01","LY-03","LY-08",TIN)
    yard=g.component("site-ground","原展示地形裁片、东门铺地与两个近侧路口","site","","Site",
                     "inferred",refs,walk="support")
    site=COURT.difference(unary_union((FOOTPRINT.buffer(-.009),ENTRY_CUT)))
    west_curb=terrain.road("way/301016426").buffer(1.03,cap_style=2,join_style=2)
    north_branch=terrain.road("way/301016496").buffer(.94,cap_style=2,join_style=2)
    road=unary_union((west_curb,north_branch)).intersection(site)
    front=box(TOE-.008,-2.46,28.35,2.46).intersection(site).difference(road)
    strips={"pave_a":[],"pave_b":[]}
    for j in range(12):
        v=-2.46+j*.42
        for i in range(12):
            x=TOE-.2+i*.58+.29*(j%2)
            p=box(x+.009,v+.008,x+.57,v+.41).intersection(front)
            if p.area>.003:
                strips["pave_a" if (i+2*j)%7 else "pave_b"].append(p)
    paver={m:unary_union(q) for m,q in strips.items()}
    remaining=front.difference(unary_union(list(paver.values())))
    material_zones=[("grade",site.difference(unary_union((road,front)))),("road",road),("stone_soft",remaining),
                    *paver.items()]
    verts,faces,stats=add_ground(yard,terrain,material_zones)
    close_context(g,verts,faces,refs)
    # Physical walks and their reference grade values are used directly in the mesh readback.
    contacts=[]
    for ident,x,v in (("north-west",-20.2,8.48),("north-east",20.0,8.5),("south-west",-20.1,-8.96),
                      ("south-east",20.28,-8.7),("south-mid",-.51,-9.03),("west-mid",-20.08,-.62)):
        contacts.append(dict(id=ident,xyz=g.out(x,v,terrain.grade(x,v))))
    x,v=23.48,.015
    contacts.append(dict(id="east-pavement",xyz=g.out(x,v,terrain.grade(x,v))))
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
        cap("grade_edge",([a,b,(*b[:2],12.92),(*a[:2],12.92)],[(0,1,2,3)]))
    cap("grade_edge",prism(COURT,12.895,12.92))


def entry_steps(g,terrain):
    z0=terrain.grade(TOE,0.)
    rise=(L1-z0)/STEPS
    run=(TOE-LANDING)/STEPS
    profile=[(TOE,13.57)]
    points=[(28.02,0,terrain.grade(28.02,0)),(26.25,0,terrain.grade(26.25,0)),(23.3,0,terrain.grade(23.3,0))]
    for i in range(STEPS):
        x1=TOE-i*run
        x0=TOE-(i+1)*run
        h=z0+(i+1)*rise
        profile.extend(((x1,h-.049),(x1+.018,h-.035),(x1+.018,h-.017),(x1-.007,h),(x0,h)))
        points.append(((x1+x0)*.5,0,h))
    profile.append((LANDING,13.57))
    stair=g.component("east-three-stone-treads","东入口三阶与闭合石鼻口","stair","L1","Site","photo_estimated",
                      ("LY-03","LY-12","LY-14",TIN),walk="support")
    frame=Plane((0.,0.),(1,0),(0,1))
    stair("stone_soft",frame.extrude(Polygon(profile),-LANDING_HALF,LANDING_HALF))
    foundation=g.component("east-entry-podium","东门楼面下闭合石承台与墙脚回边","foundation","L1","Site",
                            "inferred",("LY-03","LY-12",TIN),walk="obstacle")
    fascia=box(A-.019,-LANDING_HALF,LANDING,LANDING_HALF)
    foundation("mortar",prism(fascia,13.572,L1-.221))
    for side in (-1,1):
        p=Plane((A,side*LANDING_HALF),(1,0),(0,-side))
        band=box(0.,13.578,LANDING-A,L1-.223)
        brick_pattern(foundation,p,band,L1-.221,.219,.475,.008,.012,"stone")
        foundation("stone",p.block(0,L1-.256,LANDING-A,L1-.210,-.039,.012))
    low=g.component("east-step-edgings","东门外平台与微坡的两组低石边","site","L1","Site","inferred",
                    ("LY-03","LY-12",TIN),walk="obstacle")
    for side in (-1,1):
        v=side*(LANDING_HALF+.176)
        for i in range(3):
            x=LANDING+i*run
            z=z0+(STEPS-i)*rise
            low("stone",eased(x-.025,v-.159,x+run-.004,v+.159,z-.20,z+.043,.02))
    points.extend((x,0,L1) for x in (21.24,20.24,19.53,19.32,18.98,18.38))
    return points,{"east_approach_orig_m":z0,"east_tread_rise_m":rise,"east_tread_run_m":run}
