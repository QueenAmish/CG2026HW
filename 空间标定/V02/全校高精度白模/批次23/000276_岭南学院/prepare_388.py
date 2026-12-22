"""Triangulate the 388 floors and a bounded strip of frozen display terrain."""
import gzip,json
from pathlib import Path
from math import floor
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon,Point,box
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
from plan_388 import FLOORS,STAIR,TOP,WING_1,CENTER,local

ROOT=Path(__file__).resolve().parent

def triangles(poly):
    if poly.is_empty:
        return []
    if poly.geom_type!="Polygon":
        return [tri for item in getattr(poly,"geoms",()) for tri in triangles(item)]
    return [list(orient(t).exterior.coords)[:-1] for t in constrained_delaunay_triangles(poly).geoms if t.area>1e-8]

def smooth(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)

def contacts(foot):
    source=json.load(gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8"))
    scope=foot.buffer(2.05,join_style=2).union(box(6.75,11.4,13.04,16.82)).difference(foot)
    entries,faces,reference=[],[],[]
    unique={}
    for cell in source["faces"]:
        pts=[(*local(x,y),z) for j in cell for x,y,z in [source["vertices"][j]]]
        cut=Polygon([p[:2] for p in pts]).intersection(scope)
        if cut.area<1e-8:
            continue
        a,b,c=pts
        dx,dy,dz=[b[i]-a[i] for i in range(3)]
        ex,ey,ez=[c[i]-a[i] for i in range(3)]
        det=dx*ey-ex*dy
        x0,y0,x1,y1=cut.bounds
        scale=.72
        for i in range(floor(x0/scale),floor(x1/scale)+1):
            for j in range(floor(y0/scale),floor(y1/scale)+1):
                patch=cut.intersection(box(i*scale,j*scale,(i+1)*scale,(j+1)*scale))
                for tri in triangles(patch):
                    indexes=[]
                    for x,y in tri:
                        key=round(x,7),round(y,7)
                        if key not in unique:
                            px,py=x-a[0],y-a[1]
                            raw=a[2]+(px*ey-ex*py)/det*dz+(dx*py-px*dy)/det*ez
                            influence=smooth(1-Point(x,y).distance(foot)/2.01)
                            desired=max(FLOORS[1]-.48,min(FLOORS[1]-.11,raw))
                            if abs(x-CENTER)<1.83 and y>=11.80:
                                q=smooth((1.83-abs(x-CENTER))/.64)*smooth((15.85-y)/2.2)*smooth((y-11.35)/.48)
                                desired=(1-q)*desired+q*(FLOORS[1]-.35)
                                influence=max(influence,q*.98)
                            unique[key]=len(entries)
                            entries.append((x,y,raw+(desired-raw)*influence))
                            reference.append(raw)
                        indexes.append(unique[key])
                    if len(set(indexes))==3: faces.append(indexes)
    return {"vertices":entries,"faces":faces,"reference_z":reference}

def main():
    ground=orient(Polygon(WING_1))
    upper=box(TOP[0],TOP[2],TOP[1],TOP[3])
    x,X,y,Y=STAIR
    upper_inside=upper.difference(box(x,y,X,Y))
    east,west,north,south=TOP[2],TOP[3],TOP[1],TOP[0]
    bridge=box(south+.023,east+.017,north-.022,west-.023)
    terrace=ground.difference(bridge)
    data={"ground_outline":list(ground.exterior.coords)[:-1],"slabs":{"base":triangles(ground),"upper":triangles(upper_inside),
          "terrace":triangles(terrace),"roof":triangles(upper)},"site":contacts(ground)}
    with gzip.open(ROOT/"construction_388.json.gz","wt",encoding="utf8") as file:
        json.dump(data,file,separators=(",",":"))

if __name__=="__main__":
    main()
