"""Build terrain patches and slab holes in metric 550 local coordinates."""
import gzip
import json
from pathlib import Path
from math import floor,ceil
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon,box,Point,shape
from shapely.geometry.polygon import orient
from plan_550 import FLOORS,ENTRY,WEST_DOOR,STAIRS,local

P=Path(__file__).resolve().parent

def triangles(g):
    if g.is_empty: return []
    if g.geom_type!="Polygon": return [t for item in getattr(g,"geoms",()) for t in triangles(item)]
    return [list(orient(p).exterior.coords)[:-1] for p in constrained_delaunay_triangles(g).geoms if p.area>1e-8]

def smooth(x):
    t=max(0.,min(1.,x))
    return t*t*(3-2*t)

def site(foot):
    with gzip.open(P/"terrain_input.json.gz","rt",encoding="utf8") as f: data=json.load(f)
    domain=foot.buffer(2.42,join_style=2).union(box(26.13,-10.01,32.28,.05)).union(box(-4.25,5.51,.09,8.81)).difference(foot)
    v,f,raw=[],[],[]
    lookup={}
    for source in data["faces"]:
        p=[(*local(x,y),z) for i in source for x,y,z in [data["vertices"][i]]]
        region=Polygon([x[:2] for x in p]).intersection(domain)
        if region.area<=1e-8: continue
        a,b,c=p
        dx,dy,dz=(b[i]-a[i] for i in range(3))
        ex,ey,ez=(c[i]-a[i] for i in range(3))
        det=dx*ey-ex*dy
        x0,y0,x1,y1=region.bounds
        scale=.87
        for ix in range(floor(x0/scale),ceil(x1/scale)):
            for iy in range(floor(y0/scale),ceil(y1/scale)):
                for triangle in triangles(region.intersection(box(ix*scale,iy*scale,(ix+1)*scale,(iy+1)*scale))):
                    ids=[]
                    for x,y in triangle:
                        key=(round(x,7),round(y,7))
                        if key not in lookup:
                            rx,ry=x-a[0],y-a[1]
                            datum=a[2]+(rx*ey-ex*ry)/det*dz+(dx*ry-rx*dy)/det*ez
                            q=smooth(1-Point(x,y).distance(foot)/2.395)
                            capped=min(FLOORS[1]-.16,max(FLOORS[1]-.64,datum))
                            lookup[key]=len(v)
                            v.append((x,y,datum+q*(capped-datum)))
                            raw.append(datum)
                        ids.append(lookup[key])
                    if len(set(ids))==3: f.append(ids)
    return {"verts":v,"faces":f,"reference":raw}

def main():
    data=json.loads((P/"campus_input.json").read_text(encoding="utf8"))
    poly=shape(data["frozen_plan"])
    foot=orient(Polygon([local(x,y) for x,y in poly.exterior.coords]))
    upper=foot
    for x,X,y,Y,*_ in STAIRS.values():
        upper=upper.difference(box(x,y,X,Y))
    packet={"ring":list(foot.exterior.coords)[:-1],"ground":triangles(foot),"upper":triangles(upper),"roof":triangles(foot),"grade":site(foot)}
    with gzip.open(P/"construction_550.json.gz","wt",encoding="utf8") as f: json.dump(packet,f,separators=(",",":"))

if __name__=="__main__": main()
