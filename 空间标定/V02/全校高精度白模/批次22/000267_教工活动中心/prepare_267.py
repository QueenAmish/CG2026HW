"""Generate the slab triangles, façade stations and bounded grade from frozen inputs."""
import gzip
import json
from math import floor
from pathlib import Path

from shapely import constrained_delaunay_triangles
from shapely.geometry import Point, Polygon, box, shape
from shapely.geometry.polygon import orient
from plan_267 import FLOORS, OCT_INTERIOR, SHAFT, ENTRY, local, world

ROOT=Path(__file__).resolve().parent

def triangles(poly):
    if poly.is_empty:
        return []
    if poly.geom_type!="Polygon":
        return [tri for part in getattr(poly,"geoms",()) for tri in triangles(part)]
    return [list(orient(t).exterior.coords)[:-1] for t in constrained_delaunay_triangles(poly).geoms if t.area>1e-8]


def smooth(v):
    v=min(1.,max(0.,v))
    return v*v*(3-2*v)


def grade(foot):
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as stream:
        source=json.load(stream)
    # South side ends well before the separate 609 restaurant platform.
    scope=foot.buffer(3.15,join_style=2).union(box(27.8,5.4,34.6,13.3)).difference(foot)
    verts,faces,reference=[],[],[]
    lookup={}
    for row in source["faces"]:
        if len(row)!=3:
            raise ValueError("frozen terrain is triangulated")
        pts=[(*local(x,y),z) for i in row for x,y,z in [source["vertices"][i]]]
        region=Polygon([p[:2] for p in pts]).intersection(scope)
        if region.area<=1e-8:
            continue
        a,b,c=pts
        dx,dy,dz=(b[i]-a[i] for i in range(3))
        ex,ey,ez=(c[i]-a[i] for i in range(3))
        det=dx*ey-ex*dy
        mnx,mny,mxx,mxy=region.bounds
        d=1.0
        for ix in range(floor(mnx/d),floor(mxx/d)+1):
            for iy in range(floor(mny/d),floor(mxy/d)+1):
                cell=region.intersection(box(ix*d,iy*d,(ix+1)*d,(iy+1)*d))
                for leaf in triangles(cell):
                    indices=[]
                    for x,y in leaf:
                        key=(round(x,7),round(y,7))
                        if key not in lookup:
                            rx,ry=x-a[0],y-a[1]
                            raw=a[2]+(rx*ey-ex*ry)/det*dz+(dx*ry-rx*dy)/det*ez
                            point=Point(x,y)
                            influence=smooth(1-point.distance(foot)/3.05)
                            # Keep a small exposed plinth and steer the grade back to the original TIN.
                            target=min(FLOORS[1]-.11,max(FLOORS[1]-.34,raw))
                            adjust=influence*(target-raw)
                            lookup[key]=len(verts)
                            verts.append((x,y,raw+adjust))
                            reference.append(raw)
                        indices.append(lookup[key])
                    if len(set(indices))==3:
                        faces.append(indices)
    return dict(vertices=verts,faces=faces,reference=reference)


def main():
    campus=json.loads((ROOT/"campus_input.json").read_text(encoding="utf-8-sig"))
    supplied=shape(campus["frozen_plan"])
    foot=orient(Polygon([local(x,y) for x,y in supplied.exterior.coords]))
    a,b,c,d=SHAFT
    outline=foot.difference(box(a,c,b,d))
    octagon=foot.intersection(Polygon(OCT_INTERIOR))
    quad=foot.difference(octagon)
    data={
      "perimeter":list(foot.exterior.coords)[:-1],
      "slabs":{"L1":triangles(foot),"upper":triangles(outline),"roof":triangles(foot)},
      "roof_octagon":triangles(octagon),
      "roof_wings":triangles(quad),
      "site":grade(foot),
      "outline_area_m2":foot.area,
    }
    with gzip.open(ROOT/"construction_267.json.gz","wt",encoding="utf8") as f:
        json.dump(data,f,separators=(",",":"))

if __name__=="__main__":
    main()
