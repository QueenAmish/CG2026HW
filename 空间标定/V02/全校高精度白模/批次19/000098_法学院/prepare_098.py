from pathlib import Path
import gzip,json
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from plan_098 import E,N,S,W,CORE,FLOORS

ROOT=Path(__file__).resolve().parent
foot=box(W,S,E,N)
core=box(17.76,3.84,24.19,8.58)
new_site=box(-7.5,-8.0,48.5,24.0)
lim=new_site
proof={"neighbor_policy":"The existing 507 site remains authoritative in its saved footprint."}
neighbor_triangles=json.loads((ROOT/"507接边参考三角片.json").read_text(encoding="utf8"))
near=unary_union([Polygon(t) for t in neighbor_triangles if Polygon(t).area>1e-7 and Polygon(t).intersects(new_site)])
proof["original_projected_site_overlap_m2"]=near.intersection(new_site).area
lim=lim.difference(near)
proof["clipped_site_overlap_m2"]=lim.intersection(near).area
limit=lim.difference(foot)

def triangles(g):
    if g.is_empty: return []
    if g.geom_type=="GeometryCollection":
        return [t for part in g.geoms for t in triangles(part)]
    return [list(p.exterior.coords)[:-1] for p in constrained_delaunay_triangles(g).geoms if p.geom_type=="Polygon" and p.area>1e-10]

records={str(n):triangles(foot.difference(core) if n>0 else foot) for n in FLOORS}
records["site"]=[]
for ix in range(-12,66):
    for iy in range(-12,35):
        tile=box(ix*.75,iy*.75,(ix+1)*.75,(iy+1)*.75)
        poly=tile.intersection(limit)
        records["site"].extend(triangles(poly))
records["context"]=proof
with gzip.open(ROOT/"plates_098.json.gz","wt",encoding="utf8") as f:
    json.dump(records,f,separators=(",",":"))
print("plates",len(records["site"]),proof)

