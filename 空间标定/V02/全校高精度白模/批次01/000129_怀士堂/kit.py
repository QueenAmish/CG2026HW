"""Locally-metered and reproducible mesh primitives for the Swasey Hall project."""

import math
from collections import OrderedDict

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import GeometryCollection, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union


def polygons(shape):
    if shape.geom_type == "Polygon" and shape.area > 1e-10:
        yield shape
    elif hasattr(shape, "geoms"):
        for child in shape.geoms:
            yield from polygons(child)


def mesh(vertices, faces):
    return list(vertices), list(faces)


def prism(shape, bottom, top):
    """Extrude all polygons, retaining their actual holes and oriented normals."""
    if top <= bottom:
        raise ValueError((bottom, top))
    vertices, faces, coords = [], [], {}

    def ref(pt, z):
        key = (round(pt[0], 8), round(pt[1], 8), round(z, 8))
        if key not in coords:
            coords[key] = len(vertices)
            vertices.append(key)
        return coords[key]

    for poly in polygons(shape):
        poly = orient(poly, sign=1)
        for triangle in constrained_delaunay_triangles(poly).geoms:
            if triangle.area < 1e-10:
                continue
            ps = list(orient(triangle, sign=1).exterior.coords)[:-1]
            faces.extend(([ref(p, top) for p in ps], [ref(p, bottom) for p in reversed(ps)]))
        for ring in (poly.exterior, *poly.interiors):
            for a, b in zip(ring.coords, list(ring.coords)[1:]):
                if math.dist(a, b) > 1e-8:
                    faces.append([ref(a, bottom), ref(b, bottom), ref(b, top), ref(a, top)])
    return vertices, faces


def cube(x0, y0, x1, y1, z0, z1):
    if not (x0 < x1 and y0 < y1 and z0 < z1):
        raise ValueError((x0, y0, x1, y1, z0, z1))
    vertices = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return vertices, faces


def loft(rings, capped=True):
    n = len(rings[0])
    faces = [(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i)
             for k in range(len(rings)-1) for i in range(n)]
    if capped:
        faces.extend((tuple(range(n-1,-1,-1)), tuple(range((len(rings)-1)*n,len(rings)*n))))
    return [p for ring in rings for p in ring], faces


def eased(x0, y0, x1, y1, z0, z1, radius=.025):
    r = min(radius, .24*(x1-x0), .24*(y1-y0), .24*(z1-z0))
    if r <= 0:
        raise ValueError((x0,y0,x1,y1,z0,z1))

    def ring(z, offset, chamfer):
        a,b,c,d = x0+offset,y0+offset,x1-offset,y1-offset
        return [(x,y,z) for x,y in ((a+chamfer,b),(c-chamfer,b),(c,b+chamfer),(c,d-chamfer),
                                    (c-chamfer,d),(a+chamfer,d),(a,d-chamfer),(a,b+chamfer))]

    return loft([ring(z0,r,.4*r),ring(z0+.35*r,.26*r,.82*r),ring(z0+r,0,r),
                 ring(z1-r,0,r),ring(z1-.35*r,.26*r,.82*r),ring(z1,r,.4*r)])


def ellipse(x,y,z,rx,ry,n=24,rotation=0.):
    return [(x+rx*math.cos(a),y+ry*math.sin(a),z) for a in np.linspace(rotation,rotation+math.tau,n,endpoint=False)]


def revolve(x,y,profile,n=24,rotation=0.):
    return loft([ellipse(x,y,z,r,r,n,rotation) for z,r in profile])


def oval(x,y,z,rx,ry,rz,n=18,rings=12):
    return loft([ellipse(x,y,z+rz*math.sin(a),rx*math.cos(a),ry*math.cos(a),n)
                 for a in np.linspace(-math.pi/2+.035,math.pi/2-.035,rings)])


def rod(points, radius, sides=10):
    p = np.asarray(points,dtype=float)
    dif = np.diff(p,axis=0)
    lengths = np.linalg.norm(dif,axis=1)
    if any(lengths < 1e-6):
        raise ValueError(points)
    vec = dif / lengths[:,None]
    tangents = np.vstack((vec[0],vec[:-1]+vec[1:],vec[-1]))
    angles = np.arange(sides)*math.tau/sides
    rings=[]
    for center, t in zip(p,tangents,strict=True):
        t=t/np.linalg.norm(t)
        u=np.cross(t,(0.,0.,1.) if abs(t[2])<.9 else (1.,0.,0.))
        u=u/np.linalg.norm(u)
        v=np.cross(t,u)
        rings.append((center+radius*(np.cos(angles)[:,None]*u+np.sin(angles)[:,None]*v)).tolist())
    return loft(rings)


def shift(item,x=0.,y=0.,z=0.,angle=0.):
    sine,cosine=math.sin(angle),math.cos(angle)
    return [(x+a*cosine-b*sine,y+a*sine+b*cosine,z+c) for a,b,c in item[0]], item[1]


def ell_arch(mid,half,base,spring,rise,segments=32):
    cap=[(mid+half*math.cos(t),spring+rise*math.sin(t)) for t in np.linspace(0,math.pi,segments+1)]
    return Polygon([(mid-half,base),(mid+half,base),*cap])


class Plane:
    """An oriented vertical wall plane with U along the facade and D into the building."""
    def __init__(self,origin,tangent,inward):
        self.origin=origin
        self.u=tangent
        self.d=inward
        self.inv=tangent[0]*inward[1]-tangent[1]*inward[0]>0

    def xyz(self,u,z,d=0.):
        return (self.origin[0]+u*self.u[0]+d*self.d[0],self.origin[1]+u*self.u[1]+d*self.d[1],z)

    def extrude(self,shape,near,far):
        vertices, faces = prism(shape,near,far)
        return [self.xyz(u,z,d) for u,z,d in vertices], [f[::-1] for f in faces] if self.inv else faces

    def block(self,u0,z0,u1,z1,near,far):
        vertices,faces=cube(u0,z0,u1,z1,near,far)
        return [self.xyz(u,z,d) for u,z,d in vertices], [f[::-1] for f in faces] if self.inv else faces


def merge(items):
    vertices,faces=[],[]
    for v,f in items:
        n=len(vertices);vertices.extend(v);faces.extend(tuple(i+n for i in face) for face in f)
    return vertices,faces


class Registry:
    def __init__(self, origin, tangent, north):
        self.rows=OrderedDict()
        self.rooms=[]
        self.origin=origin
        self.u=tangent
        self.v=north

    def out(self,x,y,z):
        return (self.origin[0]+x*self.u[0]+y*self.v[0],
                self.origin[1]+x*self.u[1]+y*self.v[1],z)

    def component(self,id,label,role,level,group,state,sources,walk=None,room=None):
        if id in self.rows:
            raise ValueError(id)
        row=dict(id=id,name=label,role=role,level=level,group=group,state=state,sources=list(sources),
                 walk=walk,room=room,vertices=[],faces=[],materials=[],smooth=[])
        self.rows[id]=row

        def add(mat,item,smooth=False):
            vertices,faces=item
            if not vertices or not faces:
                return
            finishes=[mat]*len(faces) if isinstance(mat,str) else list(mat)
            if len(finishes)!=len(faces):
                raise ValueError(f"Face finish count differs for {id}")
            n=len(row["vertices"])
            row["vertices"].extend(tuple(float(k) for k in p) for p in vertices)
            row["faces"].extend(tuple(n+int(i) for i in f) for f in faces)
            row["materials"].extend(finishes)
            row["smooth"].extend([smooth]*len(faces))
        return add

    def room(self,id,level,name,use,state,fixture_ids=()):
        self.rooms.append(dict(id=id,level=level,name=name,use=use,state=state,fixture_ids=list(fixture_ids)))

    def rows_world(self):
        for row in self.rows.values():
            if row["vertices"]:
                yield dict(row,vertices=[self.out(*p) for p in row["vertices"]])


def brick_pattern(add,plane,shape,origin,course=.086,length=.238,gap=.007,thickness=.012,mat="brick"):
    """Model brick edges and joints in relief, with stones clipped to the actual openings."""
    x0,z0,x1,z1=shape.bounds
    j0=math.floor((z0-origin)/course)
    j1=math.ceil((z1-origin)/course)
    for row in range(j0,j1):
        a=max(origin+row*course+.5*gap,z0+.003)
        b=min(origin+(row+1)*course-.5*gap,z1-.003)
        if b-a<.012:
            continue
        start=(row%2)*length*.5+math.floor(x0/length-1)*length
        for i in range(math.ceil((x1-start)/length)):
            l=max(x0+.003,start+i*length+.5*gap)
            r=min(x1-.003,start+(i+1)*length-.5*gap)
            if r-l<.009:
                continue
            brick=box(l,a,r,b)
            if shape.covers(brick):
                add(mat,plane.block(l,a,r,b,-thickness,.006))
            elif shape.intersects(brick):
                for fragment in polygons(shape.intersection(brick)):
                    if fragment.area>.00035:
                        add(mat,plane.extrude(fragment,-thickness,.006))


def cut_panel(frame,outline,holes,thickness,add,material="wall",brick=None):
    blob=outline.difference(unary_union(holes)) if holes else outline
    add(material,frame.extrude(blob,0,thickness))
    if brick:
        brick_pattern(add,frame,blob,*brick)
    return blob
