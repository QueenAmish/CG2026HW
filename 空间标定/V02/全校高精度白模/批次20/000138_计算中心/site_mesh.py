"""Local display ground, entry steps and continuous samples from the frozen TIN."""
from __future__ import annotations

import math

import numpy as np

from exterior import ENTRY_V, LENGTH, L1
from geometry import BOX_FACES, Solid


TOE = 52.90
TOP = 51.08
ROAD = 55.34
STEP_COUNT = 6
NEAR = [(-.71,20.10,"NW"),(-.71,.52,"SW"),(50.20,.62,"SE"),(50.23,20.19,"NE"),
        (24.0,-.71,"S-mid"),(26.7,15.15,"north-court"),(50.23,12.55,"east-side")]


class Terrain:
    def __init__(self,b,context):
        xyz = np.asarray(context["vertices"])
        self.triangles = xyz[np.asarray(context["faces"])]
        self.min_bounds = self.triangles[:,:,:2].min(axis=1)-1e-7
        self.max_bounds = self.triangles[:,:,:2].max(axis=1)+1e-7
        self.building = b

    def source(self,u,v):
        p=np.array(self.building.world(u,v,0.)[:2])
        bits=np.all((self.min_bounds<=p) & (p<=self.max_bounds),axis=1)
        values=[]
        for a,b,c in self.triangles[bits]:
            ab,ac=b-a,c-a
            denom=ab[0]*ac[1]-ac[0]*ab[1]
            if abs(denom)<1.0e-10:
                continue
            dx,dy=p-a[:2]
            s=(dx*ac[1]-dy*ac[0])/denom
            t=(ab[0]*dy-ab[1]*dx)/denom
            if min(s,t,1.0-s-t)>-1.0e-7:
                values.append(float(a[2]+s*ab[2]+t*ac[2]))
        if not values or max(values)-min(values)>1.0e-5:
            raise ValueError(("Frozen ground ambiguity",(u,v),values))
        return sum(values)/len(values)

    def design(self,u,v):
        base=self.source(u,v)
        along=max(0.,min(1.,(u-49.63)/.65,(55.55-u)/.55))
        across=max(0.,min(1.,(2.0-abs(v-ENTRY_V))/.73))
        return base+.027*along*across


def build_patch(b, terrain):
    west, east, south, north=-2.35,52.10,-2.30,23.14
    x_extent=[west, -1.35, -.71, -.20, .0, 8.5, 18.0, 24.,26.7,35,39.74,45,48,49.63,
              50.20,50.23,50.43,TOP,51.45,51.80,east,52.44,52.70,TOE,53.18,53.51,
              53.91,54.25,54.65,55.02,ROAD,55.55]
    dense=[float(u) for u in np.arange(-.5,50.1,.66)]
    xs=sorted(set(dense+x_extent))
    ys=sorted(set([south,north,.52,.62,-.71,15.15,12.55,20.1,20.19,
                   4.8,5.55,ENTRY_V-2,ENTRY_V-1.38,ENTRY_V-.88,ENTRY_V,
                   ENTRY_V+.88,ENTRY_V+1.38,ENTRY_V+2,10.43,10.8]+
                  [float(v) for v in np.arange(-1.7,23.12,.68)]))
    patch = Solid()
    locations={}
    base={}
    terra={}
    covered=set()
    fill=0.
    cut=0.
    dims=[(west,east,south,north),(east,55.55,5.55,10.43)]
    for i,(a,q) in enumerate(zip(xs,xs[1:])):
        for j,(c,d) in enumerate(zip(ys,ys[1:])):
            u,v=(a+q)*.5,(c+d)*.5
            if any(lo<=u<=hi and sa<=v<=so for lo,hi,sa,so in dims):
                covered.add((i,j))
    def sample(key):
        i,j=key
        if key not in locations:
            xyz=(xs[i],ys[j],terrain.design(xs[i],ys[j]))
            base[key]=terrain.source(xs[i],ys[j])
            terra[key]=xyz[2]
            locations[key]=len(patch.verts)
            patch.verts.append(xyz)
        return locations[key]
    for i,j in sorted(covered):
        a, q, c, d=xs[i],xs[i+1],ys[j],ys[j+1]
        points=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
        avg=0.0
        for tri in [(points[0],points[1],points[2]),(points[0],points[2],points[3])]:
            patch.faces.append(tuple(sample(corner) for corner in tri))
            patch.materials.append("paving" if a>49.62 and abs((c+d)*.5-ENTRY_V)<1.387 else "site")
            delta=sum(terra[t]-base[t] for t in tri)/3.
            avg+=delta*.5
        change=(q-a)*(d-c)*avg
        if change>0:
            fill+=change
        else:
            cut-=change
    b.add("SITE.TIN.patch","106局部显示地形，原基准边缘",patch,"site","site",
          state="documented",sources=("G01","L01"),walk="support")
    for u,v,key in NEAR:
        b.site_contact("wall-"+key,(u,v,terrain.design(u,v)))
    b.site_report={
        "frozen_source": "terrain_input.json.gz",
        "method": "Frozen triangular mesh sampling. At the approach a taper up to 0.027 m creates an independently displayed paved band; an exterior stair bridges to the inferred Z 15.86 m floor.",
        "display_patch_changes": {"estimated_fill_m3":fill,"estimated_cut_m3":cut,
                                  "largest_sample_absolute_m":max(abs(terra[t]-base[t]) for t in terra)},
        "outer_boundary": "no Z displacement at the full-region and taper edges",
        "section_at_v_m": ENTRY_V,
        "section_stations": [
            {"u":u,"frozen_z_m":terrain.source(u,ENTRY_V),"candidate_z_m":terrain.design(u,ENTRY_V)}
            for u in [49.64,TOP,51.64,52.12,TOE,53.18,54.25,ROAD]],
    }


def build_steps(b, terrain):
    start=terrain.design(TOE,ENTRY_V)
    riser=(L1-start)/STEP_COUNT
    tread=(TOE-TOP)/STEP_COUNT
    low,high=ENTRY_V-1.37,ENTRY_V+1.37
    order=[]

    def solid_platform(cid,title,u0,u1,top):
        shape=[(u0,low),(u1,low),(u1,high),(u0,high)]
        foot=[(x,y,min(terrain.design(x,y)-.13,top-.15)) for x,y in shape]
        geometry=Solid()
        geometry.polyhedron(foot+[(x,y,top) for x,y in shape],BOX_FACES,"paving")
        b.add(cid,title,geometry,"site","site",walk="support",sources=("G01","G04","L01"))
    for i in range(STEP_COUNT):
        t0,t1=TOE-(i+1)*tread,TOE-i*tread
        z=start+(i+1)*riser
        solid_platform(f"SITE.entry.step-{i+1:02}",f"东门现场候选 · 第{i+1}踏步及入地实体侧颊",t0,t1,z)
        order.append(((t0+t1)*.5,ENTRY_V,z))
        b.site_contact(f"entry-tread-{i+1:02}",order[-1])
    solid_platform("SITE.entry.landing","东门候选 · 与楼墙和阶梯相接的实心台基平台",LENGTH,TOP,L1)
    for x in (49.92, 50.43, 50.98, 51.17):
        b.probe(f"门台侧颊实底 {x:.2f}",(x,low-.24,15.60),(0,1,0),.65,True,["site"],.218,.269)
    for x in (50.36, 50.94):
        ground_z=terrain.design(x,low)
        b.probe(f"台基贴地 {x:.2f}",(x,low-.22,ground_z+.024),(0,1,0),.63,True,["site"],.197,.258)
    b.site_contact("entry-upper-landing",(LENGTH+.45,ENTRY_V,L1))
    b.site_contact("entry-step-toe",(TOE+.06,ENTRY_V,terrain.design(TOE+.06,ENTRY_V)))
    for v in [low,high]:
        support = Solid()
        support.beam((TOE-.08,v,start+.86),(TOP+.04,v,L1+.86),.027,"rail")
        for u,z in [(TOE-.21,start+riser),(TOE-3.1*tread,start+4*riser),(TOP+.08,L1)]:
            support.beam((u,v,z-.062),(u,v,z+.79),.025,"rail")
        side="south" if v<ENTRY_V else "north"
        b.add(f"SITE.entry.{side}.rail",f"入口台阶{side}栏杆",support,"guardrail","site",
              sources=("G01","L01"),walk="obstacle")
    route=[(u,ENTRY_V,terrain.design(u,ENTRY_V)) for u in [ROAD,54.65,54.25,53.51,53.18,TOE+.06]]
    route.extend(order)
    route.extend([(TOP-.15,ENTRY_V,L1),(LENGTH+.45,ENTRY_V,L1),(LENGTH-.55,ENTRY_V,L1),
                  (47.76,ENTRY_V,L1),(47.76,10.92,L1),(47.76,12.97,L1),
                  (38.15,12.97,L1)])
    b.trace("east-campus-path-to-L1","L1",route,clearance=.25)
    b.site_report["entry_steps"]={"steps":STEP_COUNT,"riser_m":riser,"walk_surface_tread_m":tread,
                                "foot_z":start,"threshold_z":L1,"status":"inferred"}


def build_site(b, context):
    terrain=Terrain(b,context)
    build_patch(b,terrain)
    build_steps(b,terrain)
