"""Trim the display patch to the shared courtyard line and derive solid deck cutouts."""
import gzip
import json
from pathlib import Path

from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon,box
from plan_173 import COMMON_ORIGIN,COMMON_NORMAL,E,FLOORS,MAIN,N,STAIRS,UPPER,local,world,boundary_y

ROOT=Path(__file__).resolve().parent


def triangles(geom):
    if geom.is_empty:
        return []
    if geom.geom_type=="GeometryCollection":
        return [t for part in geom.geoms for t in triangles(part)]
    result=[]
    for item in constrained_delaunay_triangles(geom).geoms:
        if item.geom_type=="Polygon" and item.area>1e-8:
            pts=list(item.exterior.coords)[:-1]
            result.append(pts if item.exterior.is_ccw else pts[::-1])
    return result


def smooth(v):
    v=min(1.,max(0.,v))
    return v*v*(3-2*v)



def grade():
    with gzip.open(ROOT/"terrain_input.json.gz","rt",encoding="utf8") as input:
        original=json.load(input)
    # Keep the southward bounding line off the adjacent site's north approach.
    limits=Polygon([(-8,-8.2),(58.7,-8.2),(58.7,boundary_y(58.7)),(-8,boundary_y(-8))])
    extent=limits.difference(box(0,0,E,N))
    vertices,values,faces=[],[],[]
    index={}
    for item in original["faces"]:
        pts=[(*local(x,y),z) for j in item for x,y,z in [original["vertices"][j]]]
        tri=Polygon([pt[:2] for pt in pts])
        if tri.area<=1e-9 or not tri.intersects(extent): continue
        shape=extent.intersection(tri)
        a,b,c=pts
        dx,dy,dz=(b[i]-a[i] for i in range(3))
        ex,ey,ez=(c[i]-a[i] for i in range(3))
        factor=dx*ey-ex*dy
        x0,y0,x1,y1=shape.bounds
        for i in range(int(x0//1.55),int(x1//1.55)+1):
            for j in range(int(y0//1.55),int(y1//1.55)+1):
                cell=shape.intersection(box(i*1.55,j*1.55,(i+1)*1.55,(j+1)*1.55))
                for leaf in triangles(cell):
                    ids=[]
                    for x,y in leaf:
                        key=(round(x,7),round(y,7))
                        if key not in index:
                            rx,ry=x-a[0],y-a[1]
                            raw=a[2]+(rx*ey-ex*ry)/factor*dz+(dx*ry-rx*dy)/factor*ez
                            pad=.088*smooth((8.15-abs(x-MAIN))/3.4)*smooth((y-20.8)/3.2)*smooth((29.2-y)/4.2)
                            index[key]=len(vertices)
                            vertices.append((x,y,raw+pad))
                            values.append(raw)
                        ids.append(index[key])
                    if len(set(ids))==3: faces.append(ids)
    return {"vertices":vertices,"faces":faces,"reference":values}


def main():
    sub={}
    for n in FLOORS:
        outline=box(0,0,E,N) if n<6 else box(*UPPER)
        if n>=2:
            for mode in ("centre","west"):
                if n==6 and mode=="west": continue
                a,b,c,d=STAIRS[mode][:4]
                outline=outline.difference(box(a,c,b,d))
        sub[n]=triangles(outline)
    with gzip.open(ROOT/"construction_173.json.gz","wt",encoding="utf8") as f:
        json.dump({"slabs":sub,"site":grade()},f,separators=(",",":"))


if __name__=="__main__":
    main()
