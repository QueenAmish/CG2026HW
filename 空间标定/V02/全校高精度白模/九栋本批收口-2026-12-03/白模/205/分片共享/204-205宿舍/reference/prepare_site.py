"""Clip and grade this courtyard dorm against the frozen triangulation."""

import argparse
import gzip
import json
import math
import statistics
from pathlib import Path

from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.strtree import STRtree

from yard_layout import YardPlan


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def polygons(g):
    if g.is_empty:
        return
    if g.geom_type == "Polygon" and g.area > 1e-9:
        yield g
    elif hasattr(g, "geoms"):
        for item in g.geoms:
            yield from polygons(item)


def triangles(g):
    for part in polygons(g):
        if len(part.exterior.coords) == 4 and not part.interiors:
            yield part
        else:
            yield from (p for p in constrained_delaunay_triangles(part).geoms if p.area > 1e-9)


def plane_height(vertices, x, y):
    a, b, c = vertices
    dx, dy = x - a[0], y - a[1]
    ux, uy = b[0] - a[0], b[1] - a[1]
    vx, vy = c[0] - a[0], c[1] - a[1]
    det = ux * vy - vx * uy
    s = (dx * vy - dy * vx) / det
    t = (ux * dy - uy * dx) / det
    return a[2] + s * (b[2] - a[2]) + t * (c[2] - a[2])


class Surface:
    def __init__(self, vertices, faces):
        self.rows = [[vertices[i] for i in face] for face in faces]
        self.polygons = [Polygon([v[:2] for v in row]) for row in self.rows]
        self.tree = STRtree(self.polygons)

    def z(self, x, y):
        point = Point(x, y)
        for radius in (0., 2e-7):
            for i in self.tree.query(point.buffer(radius) if radius else point):
                if self.polygons[i].distance(point) <= radius:
                    return plane_height(self.rows[i], x, y)
        raise ValueError(f"显示地形没有覆盖 {(x, y)}")


class Mesh:
    def __init__(self):
        self.vertices, self.faces, self.groups = [], [], []
        self.keys = {}

    def add(self, triangle, getz, group="ground"):
        corners = list(triangle.exterior.coords)[:-1]
        if not triangle.exterior.is_ccw:
            corners.reverse()
        ids = []
        for x, y in corners:
            key = round(x, 8), round(y, 8)
            if key not in self.keys:
                self.keys[key] = len(self.vertices)
                self.vertices.append([x, y, getz(x, y)])
            ids.append(self.keys[key])
        if len(set(ids)) == 3:
            self.faces.append(ids)
            self.groups.append(group)

    def data(self):
        return {"vertices": self.vertices, "faces": self.faces, "groups": self.groups}


def get_road(frame, inputs, gate,road_id):
    ray=LineString([frame.xy(*gate.station(d)) for d in (0.,26.)])
    ref = next(row for row in inputs["nearby_roads"] if row["osm_id"] == road_id)
    hit = ray.intersection(shape(ref["geometry_local"]))
    intersections = [hit] if hit.geom_type == "Point" else list(getattr(hit, "geoms", []))
    p = min((p for p in intersections if p.geom_type == "Point" and not p.is_empty), key=ray.project)
    return ray.project(p), (p.x, p.y)


def cells(bounds, pitch=1.5):
    x0, y0, x1, y1 = bounds
    for i in range(math.floor(x0 / pitch), math.ceil(x1 / pitch)):
        for j in range(math.floor(y0 / pitch), math.ceil(y1 / pitch)):
            yield box(i * pitch, j * pitch, (i + 1) * pitch, (j + 1) * pitch)


def prepare(folder):
    inputs = read(folder / "campus_input.json")
    opts = read(folder / "design.json")
    with gzip.open(folder / inputs["context_terrain"], "rt", encoding="utf-8") as stream:
        exact = json.load(stream)
    source = Surface(exact["vertices"], exact["faces"])
    frame = YardPlan(inputs["frozen_plan"])
    length, depth = frame.length, frame.depth
    outline=orient(Polygon(frame.uv_outline),sign=1.)
    footprint=Polygon([frame.xy(u,v) for u,v in outline.exterior.coords])
    gate=frame.door(opts)
    road_dist,road_xy=get_road(frame,inputs,gate,opts["entry_road"])
    road_edge=road_dist-opts["road_shoulder_m"]
    half_path = opts["entry_half_width_m"]
    if road_edge <= 2.3:
        raise ValueError("入口与邻路间的可用净深不足")

    def terrain(u, v):
        return source.z(*frame.xy(u, v))

    under = [terrain(x,y) for i in range(19) for j in range(7)
             if outline.covers(Point((x:=length*i/18),(y:=depth*j/6)))]
    landing_guess = terrain(*gate.station(2.3))
    floor_z = opts.get("floor_z_override_m")
    if floor_z is None:
        floor_z = round(max(statistics.median(under) + opts["pad_clearance_m"], landing_guess + .22), 3)
    top_depth, tread = 1.28, .285
    steps = max(1, min(math.ceil((floor_z - landing_guess) / .161), math.floor((road_edge - top_depth - .64) / tread)))
    stair_end = top_depth + steps * tread
    low_top = min(terrain(*gate.station(stair_end)), floor_z - steps * .105)
    if (floor_z - low_top) / steps > .192:
        raise ValueError("地形与入楼阶差要求调整入口参数")
    outer_z = terrain(*gate.station(road_edge))

    # The site mesh replaces ground only inside its exact polygon. The connected
    # access strip reaches the road shoulder. Adjoining source triangles are clipped.
    margin = 3.15
    apron = Polygon([frame.xy(x,y) for x,y in outline.buffer(margin,join_style="mitre").exterior.coords])
    # Match the source at this edge in both Y and across the entry width. Opening
    # the apron shape into this strip gives a continuous terrain/paving interface.
    wide = half_path + .62
    way = Polygon([frame.xy(*gate.uv(gate.lateral+t,d)) for t, d in [
        (-wide, -.12), (+wide, -.12), (+wide, road_edge), (-wide, road_edge),
    ]])
    walking = Polygon([frame.xy(*gate.uv(gate.lateral+t,d)) for t,d in [
        (-half_path,0.),(+half_path,0.),(+half_path,road_edge),(-half_path,road_edge),
    ]])
    protect=unary_union([
        shape(r["geometry_local"]).buffer(opts["protected_road_widths_m"][r["osm_id"]]/2+.028,quad_segs=6)
        for r in inputs["nearby_roads"] if r["osm_id"] in opts["protected_road_widths_m"]
    ])
    patch = apron.union(way).difference(protect)
    edge = patch.boundary
    new_mesh, ref_mesh = Mesh(), Mesh()
    diffs, cut, fill, limits = [], 0., 0., []

    def smooth(x):
        x = min(1., max(0., x))
        return x * x * (3. - 2. * x)

    def grade(x, y, native):
        point = Point(x, y)
        if edge.distance(point) < 2e-7:
            return native
        u, v = frame.uv(x, y)
        dist = footprint.distance(point)
        limit = floor_z - .215 + .10 * min(1.0, dist)
        strength=1.0-smooth((dist-.48)/(margin-.49))
        low_support=floor_z - 1.87
        near_wall=(1.0-smooth((footprint.boundary.distance(point)-.23)/1.49))
        modest_fill=max(0.,min(opts["low_toe_fill_m"],low_support - native))
        z = native + (min(0.,limit-native) + modest_fill*near_wall)*strength
        lateral,d=gate.coords(u,v)
        transverse=abs(lateral-gate.lateral)
        if -.03 <= d <= road_edge and transverse < wide:
            along = min(1., max(0., (d - stair_end) / (road_edge - stair_end)))
            target = low_top + along * (outer_z - low_top) + (native - terrain(*gate.station(d))) * along
            if d < stair_end:
                target = min(low_top, z)
            strength = (1. - smooth((transverse - half_path) / .62)) * min(1., (road_edge - d) / .35)
            z += (target - z) * strength
        return z

    for tri, plane in zip(source.polygons, source.rows):
        get = lambda x, y: plane_height(plane, x, y)
        for item in triangles(tri.difference(patch)):
            ref_mesh.add(item, get)
        touch = tri.intersection(patch)
        if touch.area <= 1e-9:
            continue
        for cell in cells(touch.bounds):
            cell_polygon=cell.intersection(touch)
            for piece,style in [(cell_polygon.difference(walking),"ground"),
                                (cell_polygon.intersection(walking),"paving")]:
                for item in triangles(piece):
                    func = lambda x,y: grade(x, y, get(x,y))
                    new_mesh.add(item,func,style)
                    dz = [func(x, y) - get(x, y) for x, y in list(item.exterior.coords)[:-1]]
                    diffs.extend(dz)
                    fill += item.area * sum(max(0., d) for d in dz) / 3.
                    cut += item.area * sum(max(0., -d) for d in dz) / 3.

    display = Surface(new_mesh.vertices, new_mesh.faces)
    stations = []
    for d in [road_edge - .07 - i * (road_edge - stair_end - .25) / 18 for i in range(19)]:
        u,v=gate.station(d)
        stations.append([u,v,display.z(*frame.xy(u,v))])
    z_from_site = display.z(*frame.xy(*gate.station(stair_end + .055)))
    rise = (floor_z - z_from_site) / steps
    if not .04 <= rise <= .20:
        raise ValueError(f"入楼踏步高度异常 {rise:.4f}")
    for (x0,y0),(x1,y1) in zip(outline.exterior.coords, list(outline.exterior.coords)[1:]):
        span=math.dist((x0,y0),(x1,y1))
        parts = math.ceil(span / .65)
        normal=((y0-y1)/span,(x1-x0)/span)
        row = []
        for i in range(parts + 1):
            t = i/parts
            u,v = x0 + t*(x1-x0),y0 + t*(y1-y0)
            z=display.z(*frame.xy(u, v))
            point=[u,v,z]
            if opts["low_toe_fill_m"]:
                point.append(display.z(*frame.xy(u-.33*normal[0],v-.33*normal[1])))
            row.append(point)
        limits.append({"nodes":row,"inset_uv_m":[normal[0]*.24,normal[1]*.24]})
    contacts = [{"id": name, "xyz": [*frame.xy(u, v), display.z(*frame.xy(u,v))]} for name,u,v in [
        ("西端坡脚",-.38,depth*.50), ("东端坡脚",length+.38,depth*.50),
        ("南侧墙脚",length*.43,-.38), ("北侧墙脚",length*.61,frame.spine+.38)]]
    contacts.append({"id":"入楼坡脚","xyz":list(frame.xyz(stations[0]))})
    section = []
    for i in range(121):
        d = -.8 + i * (road_edge + .8) / 120.
        u,v = gate.station(d)
        x,y = frame.xy(u,v)
        section.append([d, source.z(x,y), display.z(x,y)])
    data = {
        "part_id": inputs["part_id"], "floor_z_m": floor_z,
        "site": new_mesh.data(), "context": ref_mesh.data(),
        "replacement_outline": mapping(patch), "design_ground_outline":mapping(footprint),
        "protected_road_widths_m":opts["protected_road_widths_m"],
        "footing_edges_local": limits,
        "contacts": contacts, "frozen_ground_estimates_m": [min(under), max(under)],
        "estimated_cut_m3": round(cut,4), "estimated_fill_m3": round(fill,4),
        "largest_cut_m": round(-min(diffs),5), "largest_fill_m": round(max(diffs),5),
        "entry": {
            "side":opts["entry_side"], "lateral_m":gate.lateral, "wall_coordinate_m":gate.wall,
            "road":opts["entry_road"], "road_distance_m":road_dist,
            "road_xy_m":road_xy, "shoulder_edge_distance_m":road_edge,
            "approach_local":stations, "wall_to_top_platform_end_m":top_depth,
            "steps":steps, "stair_end_m":stair_end, "step_rise_m":rise,
            "section":section, "stair_tread_m":tread,
        }
    }
    payload = json.dumps(data, ensure_ascii=False, separators=(",",":"), allow_nan=False).encode("utf-8")
    (folder / "site_display.json.gz").write_bytes(gzip.compress(payload, mtime=0))
    summary={k:v for k,v in data.items() if k not in {"site","context","footing_edges_local","replacement_outline","entry"}}
    summary["entry"]={k:v for k,v in data["entry"].items() if k not in {"section","approach_local"}}
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("building", type=Path)
    prepare(p.parse_args().building.resolve())
