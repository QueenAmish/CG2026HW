"""小型可编辑网格几何与命名工具。使用局部建筑轴，导入 Blender 时统一回到 V01。"""
from __future__ import annotations

from collections import Counter
import math

from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union


MATERIALS = {
    "brick": (0.57, 0.568, 0.554), "brick_dark": (0.48, 0.475, 0.46),
    "stone": (0.70, 0.697, 0.681), "trim": (0.84, 0.838, 0.818),
    "roof": (0.60, 0.608, 0.605), "terrace": (0.64, 0.663, 0.648),
    "plaster": (0.75, 0.742, 0.717), "steel": (0.39, 0.403, 0.40),
    "frame": (0.38, 0.415, 0.412), "glass": (0.51, 0.57, 0.57),
    "case": (0.62, 0.59, 0.55), "fabric": (0.55, 0.565, 0.56),
    "foam": (0.70, 0.712, 0.71), "screen": (0.255, 0.283, 0.28),
    "board": (0.86, 0.87, 0.865), "floor": (0.65, 0.641, 0.613),
    "ceiling": (0.76, 0.77, 0.753), "light": (0.92, 0.925, 0.905),
    "ground": (0.66, 0.663, 0.627), "paving": (0.73, 0.719, 0.686),
    "plant": (0.53, 0.581, 0.535), "water": (0.59, 0.654, 0.638),
    "paper": (0.88, 0.857, 0.809),
}


def polygons(geom):
    if geom.is_empty:
        return
    if geom.geom_type == 'Polygon':
        if geom.area > 1e-7:
            yield geom
    elif geom.geom_type in ('MultiPolygon', 'GeometryCollection'):
        for part in geom.geoms:
            yield from polygons(part)


def cuboid(bounds, z0, z1):
    x0, y0, x1, y1 = bounds
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        raise ValueError((bounds,z0,z1))
    return ([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
             (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])


def prism(geom, z0, z1):
    """Closed prism with explicitly triangulated caps, including interior loops."""
    vertices, faces, by_point = [], [], {}
    def point(x,y,z):
        key=(round(x,7),round(y,7),round(z,7))
        if key not in by_point:
            by_point[key]=len(vertices)
            vertices.append(key)
        return by_point[key]
    for area in polygons(geom):
        area=orient(area,1.)
        for tri in constrained_delaunay_triangles(area).geoms:
            triangle=list(orient(tri,1.).exterior.coords)[:-1]
            faces.append(tuple(point(x,y,z1) for x,y in triangle))
            faces.append(tuple(point(x,y,z0) for x,y in reversed(triangle)))
        for ring in (area.exterior,*area.interiors):
            coords=list(ring.coords)
            for p,q in zip(coords,coords[1:]):
                faces.append((point(*p,z0),point(*q,z0),point(*q,z1),point(*p,z1)))
    return vertices,faces


def union(parts):
    return unary_union(parts)


def axis(start,end):
    length=math.dist(start,end)
    if length<1e-6:
        raise ValueError("zero length edge")
    a=(end[0]-start[0])/length
    b=(end[1]-start[1])/length
    return a,b,length


def oriented(data,start,end):
    a,b,_=axis(start,end)
    points, faces=data
    return ([(start[0]+a*x-b*y,start[1]+b*x+a*y,z) for x,y,z in points],faces)


def panel(geom,start,end,inner,outer):
    """Extrude a 2D along-wall station/elevation profile along the wall normal."""
    a,b,_=axis(start,end)
    points,faces=prism(geom,inner,outer)
    return ([(start[0]+a*s-b*d,start[1]+b*s+a*d,z) for s,z,d in points],
            [tuple(reversed(face)) for face in faces])


def line_box(start,end,width,z0,z1):
    _,_,length=axis(start,end)
    return oriented(cuboid((0,-width/2,length,width/2),z0,z1),start,end)


def tube(start,end,radius,n=12,radius_end=None):
    start=tuple(start); end=tuple(end)
    dz=tuple(b-a for a,b in zip(start,end))
    length=math.sqrt(sum(x*x for x in dz))
    if length<1e-6:
        raise ValueError("zero length tube")
    z=tuple(x/length for x in dz)
    def cross(a,b):
        return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    guide=(1,0,0) if abs(z[0])<.85 else (0,1,0)
    a=cross(z,guide)
    norm=math.sqrt(sum(x*x for x in a))
    a=tuple(x/norm for x in a)
    b=cross(z,a)
    vertices=[]
    for origin,scale in ((start,radius),(end,radius if radius_end is None else radius_end)):
        for i in range(n):
            ang=math.tau*i/n
            vertices.append(tuple(p+scale*(x*math.cos(ang)+y*math.sin(ang)) for p,x,y in zip(origin,a,b)))
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))
    return vertices,faces


def translated(data,x=0.,y=0.,z=0.,angle=0.):
    c=math.cos(angle); s=math.sin(angle)
    return ([(u*c-v*s+x,u*s+v*c+y,w+z) for u,v,w in data[0]],data[1])


def merge(chunks):
    points,faces=[],[]
    for verts,polys in chunks:
        offset=len(points)
        points.extend(verts)
        faces.extend(tuple(offset+i for i in face) for face in polys)
    return points,faces


def multilayer(parts):
    """Give each separately editable part of a single asset its own material slot."""
    names=[]
    meshes=[]
    mats=[]
    for mat,mesh in parts:
        if mat not in names:
            names.append(mat)
        meshes.append(mesh)
        mats.extend([names.index(mat)]*len(mesh[1]))
    return merge(meshes), names, mats


class Model:
    def __init__(self,design):
        self.data=design
        self.rows=[]
        self.index={}
        self.prototypes={}
        self.paths=[]
        self.site_contacts=[]
        self.rooms={}
        self.labels=[]
        self.counts=Counter()
        self.state="inferred"
        self.src=["E-GIS"]
        self.palette=MATERIALS.copy()
        self.level="shell"
        self.room=None
        self.setback={}

    def edit(self,begin,state=None,level=None,room=None):
        self.src=[begin] if isinstance(begin,str) else begin
        self.state=state or "inferred"
        self.level=level or "shell"
        self.room=room

    def key(self,prefix):
        self.counts[prefix]+=1
        return f"{prefix}.{self.counts[prefix]:03}"

    def add(self,id,data,role,mat,walk=None,extra=None,face_materials=None):
        vertices,faces=data
        if not faces:
            return None
        if id in self.index:
            raise ValueError(f"duplicate component {id}")
        surfaces=[mat] if isinstance(mat,str) else mat
        row={"id":id,"vertices":vertices,"faces":faces,"materials":surfaces,"role":role,
            "state":self.state,"sources":self.src,"level":self.level,"room":self.room}
        if walk:
            row["walk"]=walk
        if face_materials is not None:
            row["face_materials"]=face_materials
        if extra:
            row["extra"]=extra
        self.rows.append(row)
        self.index[id]=row
        return id

    def many(self,id,parts,role,walk=None,extra=None):
        if not parts:
            return None
        geometry, mats, faces=multilayer(parts)
        return self.add(id,geometry,role,mats,walk,extra,faces)

    def box(self,id,bounds,z0,z1,role,mat,walk=None,extra=None):
        return self.add(id,cuboid(bounds,z0,z1),role,mat,walk,extra)

    def vol(self,id,geom,z0,z1,role,mat,walk=None,extra=None):
        return self.add(id,prism(geom,z0,z1),role,mat,walk,extra)

    def beam(self,id,start,end,width,z0,z1,role,mat,walk=None):
        return self.add(id,line_box(start,end,width,z0,z1),role,mat,walk)

    def instance(self,id,prototype,at,angle,role,walk=None,extra=None):
        if id in self.index:
            raise ValueError(f"duplicate component {id}")
        row={"id":id,"prototype":prototype,"origin":at,"angle":angle,"role":role,
             "state":self.state,"sources":self.src,"level":self.level,"room":self.room}
        if walk:
            row["walk"]=walk
        if extra:
            row["extra"]=extra
        self.rows.append(row)
        self.index[id]=row
        return id

    def proto(self,key,parts):
        geometry,mats,faces=multilayer(parts)
        self.prototypes[key]={"vertices":geometry[0],"faces":geometry[1],"materials":mats,"face_materials":faces}

    def fixture(self,asset_id):
        if asset_id is not None:
            self.rooms[self.room]["fixture_ids"].append(asset_id)
        return asset_id

    def route(self,id,level,points,clear=.18):
        self.paths.append(dict(id=id,level=level,points=points,clearance_m=clear))


def ring_points(coords, radius=.85, subdivisions=5):
    result=[]
    arr=list(coords)
    if arr[0]==arr[-1]:
        arr=arr[:-1]
    for i,b in enumerate(arr):
        a,c=arr[i-1], arr[(i+1)%len(arr)]
        a0,a1,l=axis(b,a)
        c0,c1,m=axis(b,c)
        r=min(radius,l*.25,m*.25)
        p=(b[0]+a0*r,b[1]+a1*r)
        q=(b[0]+c0*r,b[1]+c1*r)
        for j in range(subdivisions+1):
            t=j/subdivisions
            result.append(tuple((1-t)**2*x+2*(1-t)*t*y+t*t*z for x,y,z in zip(p,b,q)))
    return result


def strip(coords,width):
    from shapely.geometry import LineString
    return LineString(coords).buffer(width/2,cap_style="flat",join_style="mitre")

