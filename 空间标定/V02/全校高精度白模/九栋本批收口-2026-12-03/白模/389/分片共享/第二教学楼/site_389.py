"""Fit independently replaceable site triangles to the frozen campus surface."""
import argparse
import gzip
import json
from pathlib import Path

from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import transform, unary_union
from shapely.strtree import STRtree

from survey_389 import COURT_GRADE, Frame, GROUND
from plan_389 import (COURT_PLAN, EXTERIOR, WEST_CLAD_FRONT, WEST_ENTRY_V, WEST_LOWER_GRADE, WEST_STAIR_FRONT,
                      WEST_TOUCH, WEST_UPPER_GRADE, WEST_WALL, u, v, xy)


def interpolate(triangle,x,y):
    a,b,c=triangle
    dx,dy=x-a[0],y-a[1]
    ux,uy=b[0]-a[0],b[1]-a[1]
    vx,vy=c[0]-a[0],c[1]-a[1]
    det=ux*vy-vx*uy
    return a[2]+((dx*vy-dy*vx)*(b[2]-a[2])+(ux*dy-uy*dx)*(c[2]-a[2]))/det


class Surface:
    def __init__(self, data):
        self.rows=[[data["vertices"][i] for i in f] for f in data["faces"]]
        self.plans=[Polygon([v[:2] for v in row]) for row in self.rows]
        self.lookup=STRtree(self.plans)

    def z(self,x,y):
        pt=Point(x,y)
        for i in self.lookup.query(pt.buffer(1e-7)):
            if self.plans[i].distance(pt)<1e-7:
                return interpolate(self.rows[i],x,y)
        raise ValueError(f"No site triangles at {x, y}")


def triangles(geom):
    if geom.geom_type=="Polygon":
        if geom.area>1e-8:
            if len(geom.exterior.coords)==4 and not geom.interiors:
                yield geom
            else:
                for tri in constrained_delaunay_triangles(geom).geoms:
                    if tri.area>1e-8:
                        yield tri
    elif hasattr(geom,"geoms"):
        for item in geom.geoms:
            yield from triangles(item)


class Mesh:
    def __init__(self):
        self.data={"vertices":[],"faces":[],"groups":[]}
        self.index={}

    def add(self,tri,getz,group):
        corners=list(tri.exterior.coords)[:-1]
        if not tri.exterior.is_ccw:
            corners.reverse()
        face=[]
        for x,y in corners:
            key=(round(x,7),round(y,7))
            if key not in self.index:
                self.index[key]=len(self.data["vertices"])
                self.data["vertices"].append((x,y,getz(x,y)))
            face.append(self.index[key])
        if len(set(face))==3:
            self.data["faces"].append(face)
            self.data["groups"].append(group)


def fade(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)


def prep(folder):
    inputs=json.loads((folder/"campus_input.json").read_text(encoding="utf-8"))
    with gzip.open(folder/inputs["context_terrain"],"rt",encoding="utf-8") as stream:
        source=Surface(json.load(stream))
    frame=Frame()

    def world_box(x0,y0,x1,y1):
        return Polygon([frame.xy(x,y) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]])

    court=Polygon([frame.xy(*p) for p in COURT_PLAN])
    outline=Polygon([frame.xy(*p) for p in EXTERIOR], [list(court.exterior.coords)])
    pedestrian=world_box(WEST_TOUCH-.55,v(808),WEST_WALL+.18,v(406))
    paving=world_box(WEST_TOUCH,v(776),WEST_WALL+.06,v(433))
    protected=unary_union(
        [shape(row["geometry_local"]).buffer(1.45,quad_segs=6)
         for row in inputs["nearby_roads"]]
        +[shape(row["shape"]).buffer(.55,quad_segs=6)
          for row in inputs["nearby_buildings"]]
    )
    patch=outline.buffer(4.15,join_style="mitre").union(court).union(pedestrian).difference(protected)
    edge=patch.boundary
    display,context=Mesh(),Mesh()
    height_deltas=[]
    cut,fill=0.,0.
    region=unary_union((paving,court))
    start_z=source.z(*frame.xy(WEST_TOUCH,WEST_ENTRY_V))

    west_front_low,west_front_high = v(826),v(505)

    def grade(x,y,native):
        p=Point(x,y)
        if edge.distance(p)<2e-7:
            return native
        u,v=frame.uv(x,y)
        if court.buffer(1e-6).covers(p):
            return COURT_GRADE
        strength=1.-fade(outline.distance(p)/3.8)
        trimmed=min(native,GROUND-.32)
        if court.distance(p)<.52:
            trimmed=COURT_GRADE
        z=native+(trimmed-native)*strength
        if WEST_TOUCH <= u <= WEST_WALL+.12 and abs(v-WEST_ENTRY_V)<11.90:
            west_y=abs(v-WEST_ENTRY_V)
            fall=fade((u-WEST_TOUCH)/(WEST_STAIR_FRONT-WEST_TOUCH))
            target=start_z+(WEST_LOWER_GRADE-start_z)*fall
            if u>=WEST_STAIR_FRONT+1.40:
                target=WEST_UPPER_GRADE
            weight=(1.-fade((west_y-9.90)/2.0))*fade((u-WEST_TOUCH)/.5)
            z+=(target-z)*weight
        if WEST_CLAD_FRONT-1.1<=u<=WEST_WALL+.75 and west_front_low-.65<=v<=west_front_high+.65:
            in_u=fade((u-WEST_CLAD_FRONT+1.1)/.86)*fade((WEST_WALL+.75-u)/.64)
            in_v=fade((v-west_front_low+.65)/.57)*fade((west_front_high+.65-v)/.57)
            z+=(WEST_UPPER_GRADE-z)*in_u*in_v
        return z

    # Preserve each original triangle plane outside the exact patch. Subdivide
    # its inside to limit grading interpolation and carry the paving edge.
    gx0,gy0,gx1,gy1=patch.bounds
    from math import floor,ceil
    cell=1.8
    grid=[box(i*cell,j*cell,(i+1)*cell,(j+1)*cell)
          for i in range(floor(gx0/cell),ceil(gx1/cell))
          for j in range(floor(gy0/cell),ceil(gy1/cell))]
    cells=STRtree(grid)
    for source_tri, row in zip(source.plans,source.rows):
        get=lambda x,y:interpolate(row,x,y)
        for tri in triangles(source_tri.difference(patch)):
            context.add(tri,get,"context")
        touch=source_tri.intersection(patch)
        if touch.area<1e-8:
            continue
        for idx in sorted(cells.query(touch)):
            area=touch.intersection(grid[idx])
            for part,style in [(area.difference(region),"ground"),(area.intersection(region),"paving")]:
                for tri in triangles(part):
                    f=lambda x,y:grade(x,y,get(x,y))
                    display.add(tri,f,style)
                    delta=[f(x,y)-get(x,y) for x,y in list(tri.exterior.coords)[:-1]]
                    cut+=tri.area*sum(max(0.,-v) for v in delta)/3
                    fill+=tri.area*sum(max(0.,v) for v in delta)/3
                    height_deltas.extend(delta)
    combined=Surface({
        "vertices":display.data["vertices"]+context.data["vertices"],
        "faces":display.data["faces"]+[
            [i+len(display.data["vertices"]) for i in f] for f in context.data["faces"]
        ],
    })
    contacts=[]
    for name,x,y in [
        ("西南墙脚",*xy(313,1095)),("北墙脚",*xy(1010,166)),("东墙脚",*xy(1484,548)),
        ("南墙脚",*xy(1148,981)),("内院西脚",*xy(792,590)),("西广场下站",WEST_STAIR_FRONT-.23,WEST_ENTRY_V),
    ]:
        xx,yy=frame.xy(x,y)
        contacts.append({"id":name,"xyz":[xx,yy,combined.z(xx,yy)]})
    stations=[]
    for i in range(31):
        local_x=(WEST_TOUCH+.71)+(WEST_STAIR_FRONT-.08-(WEST_TOUCH+.71))*i/30
        xw,yw=frame.xy(local_x,WEST_ENTRY_V)
        if patch.buffer(.00002).covers(Point(xw,yw)):
            stations.append([local_x,WEST_ENTRY_V,combined.z(xw,yw)])
    if len(stations)<10:
        raise ValueError("Insufficient supported stations at the west entrance")
    section=[]
    for i in range(108):
        local_x=WEST_TOUCH-1.0+.63*i
        x,y=frame.xy(local_x,WEST_ENTRY_V)
        section.append([local_x,source.z(x,y),combined.z(x,y)])
    data={
      "replacement_outline":mapping(patch),"design_ground_outline":mapping(outline),
      "site":display.data,"context":context.data,
      "area_m2":patch.area,"design_area_m2":outline.area,
      "frozen_overlap_m2":outline.intersection(shape(inputs["frozen_plan"])).area,
      "estimated_cut_m3":cut,"estimated_fill_m3":fill,
      "height_change_range_m":[min(height_deltas),max(height_deltas)],
      "contacts":contacts,"approach_local":stations,"section_uvz":section,
    }
    raw=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    (folder/"site_display.json.gz").write_bytes(gzip.compress(raw,mtime=0))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    prep(p.parse_args().folder)

