"""Slice the evidence-led L-plan into triangulated slabs with explicit stair openings."""
from pathlib import Path
import gzip
import json

import shapely
from shapely.geometry import Polygon, box


ROOT=Path(__file__).resolve().parent
PLAN=json.loads((ROOT/"构造与平面预审.json").read_text(encoding="utf8"))


def triangles(poly):
    mesh=shapely.constrained_delaunay_triangles(poly)
    assert abs(sum(item.area for item in mesh.geoms)-poly.area)<1e-5
    return [list(tri.exterior.coords)[:-1] for tri in mesh.geoms if tri.area>1e-9]


def make():
    body=Polygon(PLAN["ring"])
    assert body.is_valid and body.area>1400
    upper=body
    for key in ("primary_stair","secondary_stair"):
        s=PLAN[key]
        upper=upper.difference(box(s["x0"]+1.45,s["y0"]+.47,s["x1"]-.07,s["y1"]-.62))
    payload={"shell":triangles(body),"upper":triangles(upper),"area":body.area}
    content=json.dumps(payload,ensure_ascii=False,separators=(",",":")).encode()
    (ROOT/"floorplates_071.json.gz").write_bytes(gzip.compress(content,mtime=0))


if __name__=="__main__":
    make()
