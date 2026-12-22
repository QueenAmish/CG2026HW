"""Derive 471 display slabs, roof steps, facades and bounded visible grade from frozen inputs."""
import gzip
import json
from pathlib import Path

from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, box, shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union, transform

from plan_269 import (ENTRY, FLOORS, STAIR, TOP_FLOORS, WING_RECTANGLES, local)

ROOT = Path(__file__).resolve().parent
SOURCE = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8-sig"))
WINGS = {key:box(*item) for key,item in WING_RECTANGLES.items()}
LAYERS = {n:unary_union([g for key,g in WINGS.items() if TOP_FLOORS[key]>=n]) for n in FLOORS}


def local_geom(g):
    return transform(lambda x, y, z=None: local(x,y), g)


def triangles(geom):
    if geom.is_empty:
        return []
    return [list(item.exterior.coords)[:-1] for item in constrained_delaunay_triangles(geom).geoms
            if item.geom_type=="Polygon" and item.area>1e-8]


def eased(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)


def edgings(poly):
    if poly.geom_type=="MultiPolygon":
        return [edge for face in poly.geoms for edge in edgings(face)]
    xy=list(orient(poly,1).exterior.coords)
    return [(a,b) for a,b in zip(xy,xy[1:]) if abs(a[0]-b[0])+abs(a[1]-b[1])>1e-4]


def site_records():
    terrain = json.load(gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8"))
    border=box(-9,-5,63.5,52.0)
    for adjacent in SOURCE["nearby_buildings"]:
        footprint=adjacent.get("geometry_local") or adjacent.get("frozen_plan") or adjacent.get("plan")
        if footprint:
            border=border.difference(local_geom(shape(footprint)).buffer(.22))
    extent=border.difference(LAYERS[1])
    vertices=[]
    faces=[]
    reference=[]
    row_index={}
    for face in terrain["faces"]:
        pts=[terrain["vertices"][j] for j in face]
        q=[(*local(x,y),z) for x,y,z in pts]
        patch=Polygon([v[:2] for v in q])
        if patch.area<1e-7 or not patch.intersects(extent):
            continue
        ab=(q[1][0]-q[0][0],q[1][1]-q[0][1],q[1][2]-q[0][2])
        ac=(q[2][0]-q[0][0],q[2][1]-q[0][1],q[2][2]-q[0][2])
        det=ab[0]*ac[1]-ab[1]*ac[0]
        if abs(det)<1e-9:
            continue
        available=patch.intersection(extent)
        xa, ya, xb, yb=available.bounds
        for vx in range(int(xa//1.25),int(xb//1.25)+1):
            for vy in range(int(ya//1.25),int(yb//1.25)+1):
                clip=available.intersection(box(vx*1.25,vy*1.25,(vx+1)*1.25,(vy+1)*1.25))
                for tri in triangles(clip):
                    if Polygon(tri).area<1e-7: continue
                    indices=[]
                    for x,y in tri:
                        key=(round(x,6),round(y,6))
                        if key not in row_index:
                            du=( (x-q[0][0])*ac[1]-(y-q[0][1])*ac[0] )/det
                            dv=( (y-q[0][1])*ab[0]-(x-q[0][0])*ab[1] )/det
                            z=q[0][2]+du*ab[2]+dv*ac[2]
                            court=eased((4.4-abs(x-ENTRY))/2.6)*eased((y-22.4)/4)*eased((31.7-y)/1.38)
                            display=z+court*min(.22,max(-.20,16.16-z))
                            row_index[key]=len(vertices)
                            vertices.append((x,y,display))
                            reference.append(z)
                        indices.append(row_index[key])
                    if len(set(indices))==3:
                        if Polygon(tri).exterior.is_ccw is False: indices.reverse()
                        faces.append(indices)
    return dict(vertices=vertices,faces=faces,reference=reference)


def main():
    packet={"facades":{},"slabs":{},"roofs":{},"site":site_records()}
    for n,shape_n in LAYERS.items():
        slot=shape_n
        if n>1: slot=slot.difference(box(STAIR["south"][0],STAIR["south"][2],STAIR["south"][1],STAIR["south"][3]))
        if 1<n<=5: slot=slot.difference(box(STAIR["north"][0],STAIR["north"][2],STAIR["north"][1],STAIR["north"][3]))
        packet["slabs"][n] = triangles(slot)
        packet["facades"][n] = edgings(shape_n)
    for key,region in WINGS.items():
        packet["roofs"][key]={"plan":triangles(region), "edge":edgings(region)}
    frozen=local_geom(shape(SOURCE["frozen_plan"]))
    packet["shape"]={
        "intersection_over_union":LAYERS[1].intersection(frozen).area/LAYERS[1].union(frozen).area,
        "source_m2":frozen.area,
        "display_outside_wall_m2":LAYERS[1].area,
    }
    with gzip.open(ROOT/"derived_269.json.gz","wt",encoding="utf8") as f:
        json.dump(packet,f,separators=(",",":"))
    print(packet["shape"],len(packet["site"]["faces"]),flush=True)


if __name__=="__main__":
    main()
