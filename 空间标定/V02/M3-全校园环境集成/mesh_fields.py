"""Extract and replace pieces of the existing campus TIN without moving its outer seam."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import Point, box


ROOT=Path(__file__).resolve().parent
V02=ROOT.parent
MAP=V02/"M3-校园地图与环境试制"
M2=V02/"M2-全校园体量"
R03=V02/"M3-园东湖岸实景03"
sys.path.insert(0,str(MAP))
from compose_terrain import Output, Terrain, curve_parts, triangles


GRID=.00001


def load(path):
    op=gzip.open if path.suffix==".gz" else open
    with op(path,"rt",encoding="utf-8-sig") as stream:
        return json.load(stream)


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n","utf-8")


def put_gzip(path,data):
    with gzip.open(path,"wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump(data,stream,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def compact(vertices,faces):
    selected,indices=np.unique(faces[:,:3].ravel(),return_inverse=True)
    return vertices[selected], np.column_stack([indices.reshape((-1,3)),faces[:,3]])


def topo(vertices,faces):
    v=np.asarray(vertices,dtype=float)
    f=np.asarray(faces,dtype=int).reshape((-1,4))
    return v,f


def shape2d(g):
    return g.buffer(0)


def polygons(geom):
    if geom.geom_type=="Polygon":
        if not geom.is_empty:
            yield sh.orient_polygons(geom)
    else:
        for geom in getattr(geom,"geoms",()):
            yield from polygons(geom)


def xy_content(field, domain, accept=None):
    indices=field.index.query(domain,predicate="intersects")
    if accept is not None:
        indices=indices[accept(field.faces[indices,3])]
    if len(indices)==0:
        return box(0,0,0,0).buffer(0)
    return shape2d(sh.union_all(field.xy[indices],grid_size=GRID).intersection(domain))


def height_at(field, xy, positive=None):
    p=Point(xy)
    matches=field.index.query(p,predicate="intersects")
    if len(matches)==0:
        matches=field.index.query(p,predicate="dwithin",distance=.00024)
    if positive is not None:
        matches=matches[positive(field.faces[matches,3])]
    return max((field.z(xy,int(j)) for j in matches),default=None)


def expect_z(field, xy):
    value=height_at(field,xy)
    if value is None:
        raise ValueError(f"地表参考缺少支承点 {xy}")
    return value


class CampusTIN:
    def __init__(self,source):
        self.v,self.f=topo(source["vertices"],source["faces"])
        xy=self.v[self.f[:,:3],:2]
        self.low,self.high=xy.min(axis=1),xy.max(axis=1)
        self.materials=source["materials"]

    def index(self,bounds):
        a,b,c,d=bounds
        return np.flatnonzero((self.high[:,0]>=a)&(self.low[:,0]<=c)&(self.high[:,1]>=b)&(self.low[:,1]<=d))

    def surface(self,domain,margin=.18):
        a,b,c,d=domain.bounds
        ix=self.index((a-margin,b-margin,c+margin,d+margin))
        points,faces=compact(self.v,self.f[ix])
        return Terrain(points,faces,self.materials)

    def outside(self,domains):
        # Test only source triangles whose bounding boxes reach an edit, and clip across the seam.
        search=np.unique(np.concatenate([self.index(domain.bounds) for domain in domains]))
        mask=shape2d(sh.union_all(domains,grid_size=GRID))
        coordinates=self.v[self.f[search,:3]]
        extent=sh.polygons(coordinates[:,:,:2])
        sh.prepare(mask)
        hit=sh.intersects(mask,extent)
        chosen=search[hit]
        output=Output()
        if len(chosen):
            vv,ff=compact(self.v,self.f[chosen])
            field=Terrain(vv,ff,self.materials)
            for j,facet in enumerate(field.xy):
                rest=shape2d(sh.difference(facet,mask,grid_size=GRID))
                code=int(field.faces[j,3])
                for boundary in triangles(rest):
                    output.add([(*p,field.z(p,j)) for p in boundary],code)
        keep=np.ones(len(self.f),dtype=bool)
        keep[chosen]=False
        return self.v,self.f[keep],output


def trim_surface(record,domain,inverse=False):
    v,f=topo(record["vertices"],record["faces"])
    field=Terrain(v,f,[])
    target=Output()
    if inverse:
        indices=range(len(field.xy))
    else:
        indices=field.index.query(domain,predicate="intersects")
    for i in indices:
        poly=field.xy[i]
        clip=sh.difference(poly,domain,grid_size=GRID) if inverse else sh.intersection(poly,domain,grid_size=GRID)
        for points in triangles(shape2d(clip)):
            target.add([(*p,field.z(p,i)) for p in points],int(field.faces[i,3]))
    return {"vertices":target.vertices,"faces":target.faces}


def copy_area(target,field,domain,material=None,height=None):
    for j in field.index.query(domain,predicate="intersects"):
        clipped=shape2d(sh.intersection(field.xy[j],domain,grid_size=GRID))
        for polygon in polygons(clipped):
            coords=list(polygon.exterior.coords)[:-1]
            if len(coords)==3 and not polygon.interiors:
                faces=[coords]
            else:
                faces=triangles(polygon)
            for triangle in faces:
                vals=[field.z(xy,int(j)) for xy in triangle]
                if height is not None:
                    vals=[height(p,z) for p,z in zip(triangle,vals,strict=True)]
                code=int(field.faces[j,3]) if material is None else int(material)
                target.add([(*p,z) for p,z in zip(triangle,vals,strict=True)],code)


def append_arrays(vertices,faces,other_vertices,other_faces):
    if not len(other_faces):
        return vertices,faces
    use,more=topo(other_vertices,other_faces)
    more=more.copy()
    more[:,:3]+=len(vertices)
    return np.vstack([vertices,use]),np.vstack([faces,more])


