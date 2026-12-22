from pathlib import Path
import math
import gzip
import json

from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from plan_049 import CORE_STATIONS, LEVELS, axis_u, shell

ROOT=Path(__file__).resolve().parent


def triangles(geom):
    if geom.is_empty:
        return []
    if geom.geom_type=="GeometryCollection":
        return [row for part in geom.geoms for row in triangles(part)]
    return [list(face.exterior.coords)[:-1] for face in constrained_delaunay_triangles(geom).geoms
            if face.geom_type=="Polygon" and face.area>1e-9]


base=Polygon(shell(1)).buffer(0)
regular_holes=[box(axis_u(v)-4.69,v-2.32,axis_u(v)-1.21,v+2.51) for v in CORE_STATIONS]
lobby_border=[(12.28+1.44*math.sin(i*math.pi/24),61.23+(75.53-61.23)*i/24) for i in range(25)]
slabs={}
for n in LEVELS:
    cap=Polygon(shell(n)).buffer(0)
    holes=regular_holes if n>0 else []
    if n==2:
        holes=holes+[Polygon([*lobby_border,(20.68,75.53),(20.68,61.23)])]
    slabs[str(n)]=triangles(cap.difference(unary_union(holes)))
slabs["roof"]=triangles(Polygon(shell(15)).buffer(0))
ground=[]
for x in range(-25,36):
    for y in range(-9,126):
        ground.extend(triangles(box(x,y,x+1,y+1).difference(base)))
slabs["ground"]=ground
with gzip.open(ROOT/"plates_049.json.gz","wt",encoding="utf8",compresslevel=8) as fh:
    json.dump(slabs,fh,separators=(",",":"))
print({key:len(value) for key,value in slabs.items()})

