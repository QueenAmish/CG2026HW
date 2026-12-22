"""Produce source-aligned display grades, floor polygons and entrance samples."""

import argparse
import gzip
import json
import math
from pathlib import Path
from statistics import median

from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from frame import BuildingFrame, front_rooms
from terrain_math import Mesh, Surface, cells, plane_height, triangles


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def cut_tin(source, patch, paving, z_at):
    result, context = Mesh(), Mesh()
    cuts, fills, worst_cut, worst_fill = 0., 0., 0., 0.
    for reference, plane in zip(source.polygons, source.rows, strict=True):
        exact = lambda x, y: plane_height(plane, x, y)
        for tri in triangles(reference.difference(patch)):
            context.add(tri, exact)
        overlap = reference.intersection(patch)
        if overlap.area < 1e-9:
            continue
        for cell in cells(overlap.bounds, pitch=1.20):
            domain = overlap.intersection(cell)
            for geom, style in ((domain.difference(paving), "ground"), (domain.intersection(paving), "paving")):
                for tri in triangles(geom):
                    grade = lambda x, y: z_at(x, y, exact(x, y))
                    result.add(tri, grade, style)
                    edits = [grade(x, y) - exact(x, y) for x, y in list(tri.exterior.coords)[:-1]]
                    cuts += tri.area * sum(max(0, -d) for d in edits) / 3
                    fills += tri.area * sum(max(0, d) for d in edits) / 3
                    worst_cut, worst_fill = max(worst_cut, -min(edits)), max(worst_fill, max(edits))
    return result, context, [cuts, fills, worst_cut, worst_fill]


def smooth(u):
    t = min(1., max(0., u))
    return t * t * (3 - 2 * t)


def prepare(folder):
    inputs = read(folder / "campus_input.json")
    opts = read(folder / "design.json")
    frame = BuildingFrame(inputs["frozen_plan"])
    n, w = frame.depth, frame.length
    local = orient(unary_union([box(*bounds) for bounds in frame.outline_parts]), sign=1)
    footprint = Polygon([frame.xy(*p) for p in local.exterior.coords])
    frozen = shape(inputs["frozen_plan"])
    if footprint.intersection(frozen).area / footprint.union(frozen).area < .996:
        raise ValueError("平面正交归并超出图源允许误差")

    with gzip.open(folder / inputs["context_terrain"], "rt", encoding="utf-8") as stream:
        terrain = json.load(stream)
    surface = Surface(terrain["vertices"], terrain["faces"])
    ground = lambda u, v: surface.z(*frame.xy(u, v))
    near_id = "way/301016481"
    road = next(x for x in inputs["nearby_roads"] if x["osm_id"] == near_id)
    line = shape(road["geometry_local"])

    def road_crossing(u):
        path = LineString([frame.xy(u, n), frame.xy(u, n + 21)])
        cross = line.intersection(path)
        if cross.geom_type != "Point" or cross.is_empty:
            raise ValueError(f"门前路径无法定位岭南路 {folder} {u}")
        return cross, path.project(cross)

    # A continuous 2.4 m graded apron around the shell. The north sidewalk
    # follows the real road direction and ends outside its centerline.
    side = .20
    left, right = side, w - side
    _, d0 = road_crossing(left)
    _, d1 = road_crossing(right)
    outer = lambda u: n + d0 + (d1 - d0) * (u - left) / (right - left) - 1.63
    slab = [ground(*frame.uv(*p)) for p in list(footprint.exterior.coords)[:-1]]
    floor = round(max(median(slab) + opts["entry_raise_m"], max(ground(u, n) for u in (1, w*.50, w-1)) + .065), 3)
    lane = [(left, n-.055), (right, n-.055), (right, outer(right)), (left, outer(left))]
    walk = Polygon([frame.xy(*p) for p in lane])
    apron = footprint.buffer(2.40, join_style="mitre")
    patch = apron.union(walk)
    rim = patch.boundary

    def grade(x, y, z):
        point = Point(x, y)
        if point.distance(rim) < 1e-7:
            return z
        u, v = frame.uv(x, y)
        d = footprint.distance(point)
        level = floor - .210 + min(.14, d * .08)
        z += min(0., level - z) * (1. - smooth((d - .30) / 2.04))
        if left <= u <= right and n - .057 <= v <= outer(u):
            longitudinal = smooth((v - n - .45) / (outer(u) - n - .45))
            target = floor * (1. - longitudinal) + z * longitudinal
            side_strength = smooth(min(u - left, right - u) / .75)
            z += (target - z) * side_strength
        return z

    modeled, context, work = cut_tin(surface, patch, walk, grade)
    display = Surface(modeled.vertices, modeled.faces)
    paths = {}
    for room in front_rooms(opts, w):
        u = room["center"]
        z = floor
        # Stations follow the actual support surface including every doorway threshold.
        start = outer(u) - .07
        stations = [start + (n + .03 - start) * i / 20 for i in range(21)]
        paths[room["id"]] = [[u, v, display.z(*frame.xy(u, v))] for v in stations]
        paths[room["id"]].append([u, n - .24, z])
    entry = next(room for room in front_rooms(opts, w) if room["kind"] == "entry")
    first = paths[entry["id"]][0]
    crossing, road_dist = road_crossing(entry["center"])
    contacts = [(w*.45, n + .3), (sum(frame.wings[1])*.5, -.32), (-.30, n - 2.45),
                (w + .31, n - 1.9)]
    contacts = [{"id": f"wall-foot-{index+1}", "xyz": [*frame.xy(*p), display.z(*frame.xy(*p))]}
                for index, p in enumerate(contacts)]
    contacts.append({"id":"street-approach","xyz":frame.xyz(first)})

    skirt = []
    for a, b in zip(local.exterior.coords[:-1], local.exterior.coords[1:], strict=True):
        count = math.ceil(math.dist(a,b) / .62)
        normal = [(a[1] - b[1]) / math.dist(a,b) * .24, (b[0] - a[0]) / math.dist(a,b) * .24]
        stations = []
        for i in range(count + 1):
            u, v = (a[j] + (b[j] - a[j]) * i / count for j in range(2))
            stations.append((u, v, display.z(*frame.xy(u,v))))
        skirt.append({"nodes":stations, "inside_offset":normal})
    combos = [
        local, local.difference(unary_union([box(*r) for r in frame.holes])),
    ]
    slabs = [[list(orient(tri, sign=1).exterior.coords)[:-1] for tri in triangles(poly)] for poly in combos]
    u = entry["center"]
    samples = []
    for i in range(81):
        v = n - .5 + (outer(u) - n + .5) * i / 80
        x, y = frame.xy(u,v)
        samples.append([v - n, surface.z(x,y), display.z(x,y)])
    report = {
        "floor_z_m":floor, "site":modeled.data(), "context":context.data(),
        "replacement_outline":mapping(patch), "design_ground_outline":mapping(footprint),
        "frozen_outline_area_m2":frozen.area, "design_outline_area_m2":footprint.area,
        "outline_symmetric_difference_m2":footprint.symmetric_difference(frozen).area,
        "cut_m3":work[0], "fill_m3":work[1], "max_cut_m":work[2], "max_fill_m":work[3],
        "slabs":slabs, "outline_uv":list(local.exterior.coords)[:-1],
        "site_contacts":contacts, "footing":skirt, "front_routes":paths,
        "entry_approach":{
            "road_osm_id":near_id, "side":"north", "outer_xy_m":list(frame.xy(*first[:2])),
            "road_center_xy_m":[crossing.x,crossing.y], "wall_to_road_m":road_dist,
            "route":entry["id"], "section":samples,
        },
    }
    (folder/"site_display.json.gz").write_bytes(gzip.compress(json.dumps(report,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode(),mtime=0))
    print({k:report[k] for k in ("floor_z_m","cut_m3","fill_m3","max_cut_m","max_fill_m","outline_symmetric_difference_m2")})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("building", type=Path)
    prepare(p.parse_args().building.resolve())
