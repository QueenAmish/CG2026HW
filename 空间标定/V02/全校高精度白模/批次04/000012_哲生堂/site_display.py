"""A welded 571 display terrain and literal site-to-door surfaces."""
import gzip
import json
import math
from collections import Counter

import numpy as np
from shapely import Point, Polygon, STRtree, constrained_delaunay_triangles
from shapely.geometry import LineString, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from design import A,B,BASE,BODY,EVID_SITE,INPUT,L1_THRESH_N,L1_THRESH_S,ROOT,local
from kit import Plane, polygons, prism


def ease(t):
    t = max(0., min(1., t))
    return t*t*(3.-2.*t)


def volume(area, delta):
    pos=[d for d in delta if d>0.]
    if len(pos) in (0,3):
        return max(0.,area*sum(delta)/3)
    if len(pos)==1:
        a=pos[0]
        return area*a/3*math.prod(a/(a-d) for d in delta if d<=0)
    return area*sum(delta)/3+volume(area,[-d for d in delta])


class Terrain:
    def __init__(self):
        with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf-8") as f:
            data=json.load(f)
        arr=np.asarray(data["vertices"])
        points=np.c_[local(arr[:,:2]),arr[:,2]]
        self.faces=[]
        self.planes=[]
        for indexes in data["faces"]:
            tri=points[indexes]
            pg=Polygon(tri[:,:2])
            if pg.area<1e-10:
                continue
            slope=np.linalg.solve(tri[1:,:2]-tri[0,:2],tri[1:,2]-tri[0,2])
            self.faces.append(pg)
            self.planes.append((tri[0,2]-tri[0,:2]@slope,*slope))
        self.index=STRtree(self.faces)
        self.lines={}
        for r in INPUT["nearby_roads"]:
            self.lines[r["osm_id"]]=LineString(local(r["geometry_local"]["coordinates"]))
        center=LineString([(0,-25),(0,21)])
        self.roadN=self.lines["way/301016514"].intersection(center).y
        self.roadS=self.lines["way/301016538"].intersection(center).y

    def raw(self,u,v):
        p=Point(u,v)
        for i in self.index.query(p.buffer(1e-7)):
            if self.faces[i].distance(p)<1e-7:
                z,dx,dy=self.planes[i]
                return float(z+dx*u+dy*v)
        raise ValueError(f"Untied display terrain at {u:.4f}, {v:.4f}")

    def delta(self,u,v,raw):
        dx=max(0., abs(u)-A)
        dy=max(0., abs(v)-B)
        near_wall=max(BASE-.281,min(BASE+.126,raw))
        correction=near_wall-raw
        width=3.66 if correction<0 else 5.10
        wall=(1-ease(math.hypot(dx,dy)/width))*correction
        if v>=B-.02:
            toe=L1_THRESH_N[1]
            inner_road=self.roadN-1.17
            delta0=L1_THRESH_N[3]-self.raw(0,toe)
            ramp=(1-ease((v-toe)/(inner_road-toe)))*delta0
            w=1-ease((abs(u)-1.46)/2.40)
            return (1-w)*wall+w*ramp
        if v<=-B+.02:
            toe=L1_THRESH_S[1]
            inner_road=self.roadS+1.20
            delta0=BASE-self.raw(0,toe)
            ramp=(1-ease((toe-v)/(toe-inner_road)))*delta0
            w=1-ease((abs(u)-1.13)/2.15)
            return (1-w)*wall+w*ramp
        return wall

    def height(self,u,v):
        z=self.raw(u,v)
        return z+self.delta(u,v,z)

    def tesselate(self,zones):
        vertices,faces,raw_z,materials=[],[],[],[]
        lut={}
        for mat,zone in zones:
            for i in self.index.query(zone,predicate="intersects"):
                region=self.faces[i].intersection(zone)
                for p in cells(region,.72):
                    for tri in constrained_delaunay_triangles(p).geoms:
                        if tri.area<1e-9:
                            continue
                        face=[]
                        for u,v in list(orient(tri,sign=1.).exterior.coords)[:-1]:
                            key=(round(u,8),round(v,8))
                            if key not in lut:
                                lut[key]=len(vertices)
                                b,x,y=self.planes[i]
                                h=b+x*key[0]+y*key[1]
                                z=h+self.delta(*key,h)
                                vertices.append((*key,float(z)))
                                raw_z.append(float(h))
                            face.append(lut[key])
                        faces.append(face)
                        materials.append(mat)
        faces,materials=stitch(vertices,faces,materials,raw_z)
        totals=[0.,0.,0.]
        for i,j,k in faces:
            a,b,c=(vertices[idx] for idx in (i,j,k))
            area=.5*abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
            dz=[vertices[id][2]-raw_z[id] for id in (i,j,k)]
            totals[0]+=area
            totals[1]+=volume(area,dz)
            totals[2]+=volume(area,[-d for d in dz])
        grade={"edited_surface_m2":totals[0],"fill_display_m3":totals[1],"cut_display_m3":totals[2],
               "max_fill_m":max(a[2]-b for a,b in zip(vertices,raw_z)),
               "max_cut_m":max(b-a[2] for a,b in zip(vertices,raw_z)),
               "source_TIN_roles":"Reference preserved, signed surface departure in independent site mesh."}
        return (vertices,faces),materials,grade


def cells(region,spacing):
    if region.is_empty:
        return
    a,b,c,d=region.bounds
    for i in range(math.floor(a/spacing),math.ceil(c/spacing)):
        for j in range(math.floor(b/spacing),math.ceil(d/spacing)):
            yield from polygons(region.intersection(box(i*spacing,j*spacing,(i+1)*spacing,(j+1)*spacing)))


def stitch(vertices,faces,materials,raw):
    edge_use=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    open_edges=[edge for edge,n in edge_use.items() if n==1]
    border=sorted({n for edge in open_edges for n in edge})
    hints=STRtree([Point(vertices[k][:2]) for k in border])
    joins={}
    margin=2.e-7
    for a,b in open_edges:
        x,y=vertices[a][:2]
        p,q=vertices[b][:2]
        dx,dy=p-x,q-y
        dist=math.hypot(dx,dy)
        if dist<4*margin:
            continue
        search=box(min(x,p)-margin,min(y,q)-margin,max(x,p)+margin,max(y,q)+margin)
        candidates=[]
        for n in hints.query(search):
            k=border[n]
            u,v=vertices[k][:2]
            run=((u-x)*dx+(v-y)*dy)/dist
            offset=abs((u-x)*dy-(v-y)*dx)/dist
            if margin<run<dist-margin and offset<margin:
                candidates.append((run,k))
        if candidates:
            ints=[k for _,k in sorted(candidates)]
            joins[(a,b)],joins[(b,a)]=ints,ints[::-1]
    amended,finish=[],[]
    for f,mat in zip(faces,materials):
        full=[]
        for a,b in zip(f,f[1:]+f[:1]):
            full.extend((a,*joins.get((a,b),())))
        if len(full)==3:
            amended.append(f)
            finish.append(mat)
        else:
            k=len(vertices)
            vertices.append(tuple(sum(vertices[j][n] for j in f)/3 for n in range(3)))
            raw.append(sum(raw[j] for j in f)/3)
            amended.extend((a,b,k) for a,b in zip(full,full[1:]+full[:1]))
            finish.extend([mat]*len(full))
    return amended,finish


def add_context(g,T):
    extent=box(-32.4,-21.8,31.0,22.0)
    thresholds=unary_union([box(-1.36,B-.026,1.36,L1_THRESH_N[1]-.00001),
                            box(-1.18,L1_THRESH_S[1]+.00001,1.18,-B+.025)])
    site=extent.difference(unary_union([BODY.buffer(-.002),thresholds]))
    streets=unary_union([T.lines[key].buffer(w,cap_style=2,join_style=2)
                         for key,w in (("way/301016514",1.08),("way/301016538",1.06),
                                       ("way/301016426",1.0),("way/300949482",1.52))]).intersection(site)
    N=box(-1.52,L1_THRESH_N[1]-.001,1.52,T.roadN+.55).intersection(site).difference(streets)
    S=box(-1.20,T.roadS-.42,1.20,L1_THRESH_S[1]+.001).intersection(site).difference(streets)
    court=unary_union((N,S))
    joints=[]
    for field in (N,S):
        f0,g0,f1,g1=field.bounds
        for i in range(math.floor(f0/.57),math.ceil(f1/.57)):
            for j in range(math.floor(g0/.55),math.ceil(g1/.55)):
                u=i*.57+(j%2)*.25
                stone=box(u+.010,j*.55+.010,u+.552,(j+1)*.55-.010).intersection(field)
                if stone.area>.008:
                    joints.append(stone)
    slabs=unary_union(joints)
    zones=[("grade",site.difference(unary_union((streets,court)))),("road",streets),
           ("stone_soft",slabs),("paving_joint",court.difference(slabs))]
    mesh,mats,grade=T.tesselate(zones)
    add=g.component("site-ground","校园参考地形的连续局部显示接合","site","","Site","inferred",EVID_SITE,"support")
    add(mats,mesh,True)

    def step(id,a,b,ha,hb):
        plane=Plane((0,0),(0,1),(1,0))
        add=g.component(id,"北门闭合石阶" if id.startswith("north") else "南侧试显门台",
                        "stair","L1","Site","photo_estimated" if id.startswith("north") else "inferred",EVID_SITE,"support")
        if id.startswith("north"):
            shape=Polygon([(a,13.81),(b,13.81),(b,hb),(b-.045,hb+.014),(a,ha)])
            add("stone",plane.extrude(shape,-1.36,1.36))
        else:
            add("stone",prism(box(-1.18,a,1.18,b),13.86,BASE))
        return add

    step("north-entry-step",B-.005,L1_THRESH_N[1],BASE,BASE-.014)
    step("south-service-landing",L1_THRESH_S[1],-B+.005,BASE,BASE)
    steps=g.component("north-portal-cheek-stones","北门口两侧雕形挡边石","stonework","L1","Site","photo_estimated",("ZS-11",),"obstacle")
    plane=Plane((0,0),(0,1),(1,0))
    side=Polygon([(B,14.30),(9.61,14.31),(9.64,14.47),(9.55,14.57),(9.39,14.61),
                  (9.36,14.76),(9.21,14.79),(9.18,14.90),(9.02,14.94),(8.92,15.07),
                  (B,15.12)])
    for a,b in ((-1.55,-1.35),(1.35,1.55)):
        steps("stone_light",plane.extrude(side,a,b))

    contacts=[]
    for name,u,v in (("NW",-A-.04,B+.06),("NE",A+.04,B+.06),
                     ("SW",-A-.04,-B-.06),("SE",A+.04,-B-.06),
                     ("W-foot",-A-.028,.15),("E-foot",A+.028,.15),
                     ("north-low",0.,L1_THRESH_N[2]),("south-slope",0.,-10.91),
                     ("north-road",0.,T.roadN),("south-road",0.,T.roadS)):
        contacts.append({"id":name,"xyz":g.out(u,v,T.height(u,v))})
    path_n=[(0.,v,T.height(0.,v)) for v in (T.roadN,13.60,12.75,11.88,11.1,10.38,9.62,9.30)]
    path_n.extend([(0.,9.045,BASE),(0.,8.63,BASE),(0.,8.40,BASE),(0.,8.16,BASE),(0.,7.88,BASE)])
    path_s=[(0.,v,T.height(0.,v)) for v in (T.roadS,-16.1,-14.,-12.18,-10.5,-9.47)]
    path_s.extend((0.,v,BASE) for v in (-9.26,-8.67,-8.31,-8.02,-7.8))
    return contacts,grade,path_n,path_s

