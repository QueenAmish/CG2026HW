"""Extract the footprint slabs and a small independent terrain clip for 609."""
from pathlib import Path
import gzip
import json
import math

from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, box, shape
from layout_609 import STAIR


ROOT = Path(__file__).resolve().parent


def basis(campus):
    ring = campus["frozen_plan"]["coordinates"][0]
    origin, end = ring[1], ring[0]
    length = math.dist(origin, end)
    u = ((end[0] - origin[0]) / length, (end[1] - origin[1]) / length)
    return {"translation": origin, "u": u, "v": (-u[1], u[0])}


def local(point, frame):
    x, y = (point[i] - frame["translation"][i] for i in range(2))
    a, b = frame["u"]
    c, d = frame["v"]
    return x * a + y * b, x * c + y * d


def triangles(g):
    if g.is_empty:
        return []
    if g.geom_type == "GeometryCollection":
        return [t for component in g.geoms for t in triangles(component)]
    if g.geom_type not in {"Polygon", "MultiPolygon"}:
        return []
    return [list(p.exterior.coords)[:-1] for p in constrained_delaunay_triangles(g).geoms if p.area > 1e-8]


def plane_fit(x, y, corners):
    a,b,c = corners
    ux,uy = b[0]-a[0],b[1]-a[1]
    vx,vy = c[0]-a[0],c[1]-a[1]
    m = ux*vy-uy*vx
    s=((x-a[0])*vy-(y-a[1])*vx)/m
    t=(ux*(y-a[1])-uy*(x-a[0]))/m
    return a[2]+s*(b[2]-a[2])+t*(c[2]-a[2])


def main():
    campus = json.loads((ROOT/"campus_input.json").read_text(encoding="utf8"))
    f = basis(campus)
    ring = [local(p, f) for p in campus["frozen_plan"]["coordinates"][0]]
    plan = Polygon(ring)
    raw = json.load(gzip.open(ROOT/"terrain_input.json.gz", "rt", encoding="utf8"))
    local_nodes = [(*local(p,f),p[2]) for p in raw["vertices"]]
    # Smaller footprint for the single-building scene. The adjacent lake and road remain in V01.
    display_window = box(-13,-25,64,36)
    undercroft = plan.intersection(box(-1,8.95,24.3,14.75))
    source_lake = json.loads((ROOT/"west_lake_reference_input.json").read_text(encoding="utf8"))
    water = source_lake["geometry_local"]["coordinates"]
    lake = Polygon([local(p,f) for p in water[0]],[[local(q,f) for q in r] for r in water[1:]])
    lake_clip = lake.intersection(display_window)
    patches = []
    for face in raw["faces"]:
        pts = [local_nodes[i] for i in face]
        planar = Polygon([q[:2] for q in pts])
        if planar.area < 1e-8:
            continue
        cut = planar.intersection(display_window).difference(undercroft).difference(lake_clip)
        for tri in triangles(cut):
            patches.append([[x,y,plane_fit(x,y,pts)] for x,y in tri])
    road = next(r for r in campus["nearby_roads"] if r["osm_id"]=="way/301016544")
    data = {
        "frame":f,"ring":ring[:-1],"slabs":[triangles(plan),triangles(plan.difference(box(*STAIR)))],
        "terrain_triangles":patches,"undercroft_mask_m2":undercroft.area,
        "lake_reference_triangles":triangles(lake_clip),
        "frozen_plan_area_m2":plan.area,
        "road":[local(p,f) for p in road["geometry_local"]["coordinates"]],
    }
    with gzip.open(ROOT/"geometry_609.json.gz","wt",encoding="utf8") as f_out:
        json.dump(data,f_out,ensure_ascii=False,separators=(",",":"))


if __name__=="__main__":
    main()
