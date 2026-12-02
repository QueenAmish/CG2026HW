"""Closed piecewise hipped roof and the separate low tiled shelters."""

from collections import Counter
import math

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.affinity import rotate
from shapely.geometry import Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union

from design import B, CANOPY, EAVE, RIDGE, ROOF
from kit import oval, polygons, rod


EPS=1e-8


def linear(p):
    a=np.asarray(p)
    dx,dy=np.linalg.solve(a[1:3,:2]-a[0,:2],a[1:3,2]-a[0,2])
    return (a[0,2]-dx*a[0,0]-dy*a[0,1],dx,dy)


def query(coeff,x,y):
    return coeff[0]+coeff[1]*x+coeff[2]*y


def hip(a,b,c,d,top,inset):
    eave=EAVE
    centre=(b+d)/2+.13
    x0,x1=a+inset,c-inset
    left0,right0,left1,right1=(a,b,eave),(c,b,eave),(a,d,eave),(c,d,eave)
    r0,r1=(x0,centre,top),(x1,centre,top)
    chunks=((left0,right0,r1,r0),(right1,left1,r0,r1),(left1,left0,r0),(right0,right1,r1))
    return [(Polygon([p[:2] for p in c]),linear(c)) for c in chunks]


def halfspace(coeff):
    ring=[(-80,-80),(80,-80),(80,80),(-80,80)]
    out=[]
    for p,q in zip(ring,ring[1:]+ring[:1]):
        a,b=query(coeff,*p),query(coeff,*q)
        if a>=0:
            out.append(p)
        if a*b<0:
            t=a/(a-b)
            out.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
    return Polygon(out) if len(out)>2 else Polygon()


class HipRoof:
    def __init__(self):
        x0,y0,x1,y1=ROOF.bounds
        self.faces=hip(x0,y0,-5.30,y1,29.17,3.93)+hip(-8.40,y0,8.40,y1,RIDGE,4.56)+hip(5.30,y0,x1,y1,29.17,3.93)
        cleaned=[]
        for i,(shape,formula) in enumerate(self.faces):
            area=shape
            for j,(other,H) in enumerate(self.faces):
                if i==j or not area.intersects(other):
                    continue
                advance=np.array(H)-formula
                if np.linalg.norm(advance)<1e-10:
                    if j<i:
                        area=area.difference(other)
                else:
                    area=area.difference(other.intersection(halfspace(advance)))
            cleaned.extend((s,formula) for s in polygons(area) if s.area>1e-8)
        edges=unary_union([part.boundary for part,H in cleaned])
        self.surfaces=[]
        for shape in polygonize(edges):
            if shape.area<EPS:
                continue
            p=shape.representative_point()
            if not ROOF.buffer(1e-8).covers(p):
                continue
            self.surfaces.append((shape,self.formula(p.x,p.y)))
        if abs(sum(s.area for s,H in self.surfaces)-ROOF.area)>.000050:
            raise ValueError("Roof overlay did not cover the expected eave envelope")

    def formula(self,x,y):
        p=Point(x,y)
        options=[h for s,h in self.faces if s.distance(p)<=1e-6]
        if not options:
            raise ValueError(f"Roof profile query is outside the envelope {x,y}")
        return max(options,key=lambda p:query(p,x,y))

    def __call__(self,x,y):
        return query(self.formula(x,y),x,y)


def compound(patches,thickness):
    """One solid roof; intersections share coordinates and have no internal end panels."""
    tops,coords,faces=[],{},[]
    for shape,h in patches:
        for p in polygons(shape):
            for tri in constrained_delaunay_triangles(p).geoms:
                if tri.area<EPS:
                    continue
                f=[]
                for x,y in list(orient(tri,sign=1).exterior.coords)[:-1]:
                    key=(round(x,7),round(y,7),round(query(h,x,y),7))
                    if key not in coords:
                        coords[key]=len(tops)
                        tops.append(key)
                    f.append(coords[key])
                faces.append(f)
    n=len(tops)
    borders=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    all_faces=faces+[[i+n for i in f[::-1]] for f in faces]
    for f in faces:
        for a,b in zip(f,f[1:]+f[:1]):
            if borders[tuple(sorted((a,b)))]==1:
                all_faces.append((b,a,a+n,b+n))
    verts=tops+[(x,y,z-thickness) for x,y,z in tops]
    return verts,all_faces


def formed_tile(shape,h,cross0,rot):
    coords=[]
    for x,y in list(orient(shape,sign=1).exterior.coords)[:-1]:
        coords.append((x,y))
    dense=[]
    for a,b in zip(coords,coords[1:]+coords[:1]):
        n=max(1,math.ceil(math.dist(a,b)/.071))
        dense.extend((a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n))
    c,s=math.cos(rot),math.sin(rot)
    ups=[]
    for a,b in dense:
        x,y=a*c-b*s,a*s+b*c
        t=max(0.,min(1.,(b-cross0)/.281))
        ups.append((x,y,query(h,x,y)+.038+.059*math.sin(math.pi*t)**1.55))
    n=len(ups)
    return (ups+[(x,y,z-.042) for x,y,z in ups],
            [tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)])


def tile_slope(add,shape,H):
    angle=math.atan2(H[2],H[1])
    degrees=math.degrees(angle)
    patch=rotate(shape,-degrees,origin=(0,0))
    x0,y0,x1,y1=patch.bounds
    for s in range(math.floor(x0/.438),math.ceil(x1/.438)):
        low,high=s*.438+.011,(s+1)*.438-.006
        for j in range(math.floor(y0/.281),math.ceil(y1/.281)):
            u=.281*j
            region=patch.intersection(box(low,u+.008,high,u+.273))
            for part in polygons(region):
                if part.area>.007:
                    add("roof_tile",formed_tile(part,H,u,angle),True)


def north_shelters(g):
    canopy=g.component("north-low-tile-eaves","北面分段低瓦檐与上下支承","roof","","Roof",
                       "photo_estimated",("JH-02","JH-04","JH-05","JH-07"))
    tiles=g.component("north-under-eave-tiles","北低檐瓦垄、梁椽与木封边","tile","","Roof",
                       "photo_estimated",("JH-02","JH-04","JH-07"))
    y0,y1=B-.21,ROOF.bounds[3]+.026
    K=(CANOPY+.36*y1/(y1-y0),0.,-.36/(y1-y0))
    for a,b in ((-20.31,-4.59),(4.59,20.31)):
        shape=box(a,y0,b,y1)
        canopy("roof_shell",compound([(shape,K)],.144))
        tile_slope(tiles,shape,K)
        tiles("roof_edge",rod([(x,y1,CANOPY+.051) for x in np.linspace(a,b,39)],.074,12),True)
        tiles("wood",rod([(x,y1-.032,CANOPY-.121) for x in np.linspace(a,b,37)],.052,12),True)
        for x in np.arange(a+.14,b-.095,.265):
            tiles("wood",rod([(x,y1,CANOPY-.134),(x,y0+.008,CANOPY+.213)],.046,10),True)


def main_roof(g,field):
    refs=("JH-02","JH-04","JH-06","JH-09","JH-12")
    basis=g.component("hipped-roof-surface","复合坡屋面闭合板，三组短脊与真实交线","roof","","Roof",
                      "photo_estimated",refs,walk="obstacle")
    finish=g.component("hipped-roof-fired-tile-fields","复合坡面瓦垄，瓦片按交线截边","tile","","Roof",
                       "photo_estimated",refs)
    trim=g.component("hipped-roof-cornice-ridges","挑檐回边、坡交脊、檐椽与脊饰","trim","","Roof",
                     "photo_estimated",refs)
    basis("roof_shell",compound(field.surfaces,.21))
    for poly,h in field.surfaces:
        tile_slope(finish,poly,h)
    dirs={}
    for shape,h in field.surfaces:
        for ring in (shape.exterior,*shape.interiors):
            for a,b in zip(ring.coords,list(ring.coords)[1:]):
                if math.dist(a,b)<.34:
                    continue
                tag=tuple(sorted((tuple(round(v,5) for v in a),tuple(round(v,5) for v in b))))
                joins=dirs.setdefault(tag,[])
                if not any(np.linalg.norm(np.asarray(h)-x)<1e-5 for x in joins):
                    joins.append(np.asarray(h))
    zheight=field
    for (a,b),joins in dirs.items():
        if len(joins)<2:
            continue
        x,y=(np.array(a)+b)*.5
        if ROOF.boundary.distance(Point(x,y))<1e-5:
            continue
        poly=[(u,v,zheight(u,v)+.105) for u,v in np.linspace(a,b,max(4,math.ceil(math.dist(a,b)/.24)))]
        trim("roof_edge",rod(poly,.083,10),True)
    for a,b in zip(ROOF.exterior.coords,list(ROOF.exterior.coords)[1:]):
        a,b=np.asarray(a),np.asarray(b)
        n=math.ceil(math.dist(a,b)/.26)
        outward=a-b
        angle=np.asarray([outward[1],-outward[0]])/np.linalg.norm(outward)
        center=(a+b)*.50
        if not ROOF.contains(Point(*(center+angle*.01))):
            angle=-angle
        path=[tuple(p) for p in np.linspace(a,b,n+1)]
        for dz,r,m in ((-.151,.073,"wood"),(-.035,.094,"roof_edge"),(.053,.062,"roof_edge")):
            trim(m,rod([(x,y,field(x,y)+dz) for x,y in path],r,12),True)
        for p in path[1:-1]:
            x,y=p
            u,v=np.array(p)+angle*.73
            trim("wood",rod([(x,y,field(x,y)-.216),(u,v,field(u,v)-.247)],.042,10),True)
    for x,v in ((0.,.15),(-13.0,.13),(13.0,.13)):
        z=field(x,v)
        trim("roof_edge",oval(x,v,z+.091,.174,.115,.106,24,13),True)
    north_shelters(g)
