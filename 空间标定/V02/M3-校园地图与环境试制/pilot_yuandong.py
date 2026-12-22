"""Generate the first walking segment in the confirmed Yuandong pilot area."""

import argparse
import json
from math import ceil, hypot
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, box, shape

from compose_terrain import HERE, PROJECT, Output, Terrain, curve_parts, load, triangles


ROUTE_NODES = [
    (588.6, -102.0), (588.3, -94.3), (586.7, -87.2), (584.4, -81.2),
    (587.3, -76.9), (593.7, -73.0), (600.7, -67.9), (605.0, -65.8),
    (604.0, -56.0), (602.8, -45.1), (601.8, -34.2), (600.7, -23.4),
    (602.0, -14.5), (607.9, -11.1), (624.0, -9.1),
]
LAKE = "way/262345157"
SQUARE = "way/262345156"
YUANDONG = "way/301016542"
STREET_BRANCH = "way/301016465"
OFFSET = .019

PAINT = {
    "walk": ("步行铺面", "#c8bca1"), "square": ("广场细分铺面", "#cebfaa"),
    "joint": ("石板分缝", "#aaa08c"), "curb": ("路缘石", "#ddd2b8"),
    "shore": ("局部湖岸试显", "#969183"), "seat": ("石椅试显", "#b8ac97"),
}


def add_facets(target, terrain, domain, offset):
    for idx in terrain.index.query(domain, predicate="intersects"):
        cut = sh.intersection(terrain.xy[idx], domain, grid_size=.00001)
        for outline in triangles(cut):
            target.add([(*xy, terrain.z(xy, idx) + offset) for xy in outline], 0)


def prism(target, xy, bottom, top):
    down = [(x, y, bottom[i]) for i, (x, y) in enumerate(xy)]
    up = [(x, y, top[i]) for i, (x, y) in enumerate(xy)]
    target.add([up[0], up[1], up[2]], 0)
    target.add([up[0], up[2], up[3]], 0)
    for a, b in zip(range(4), (1, 2, 3, 0)):
        target.add([down[a], down[b], up[b]], 0)
        target.add([down[a], up[b], up[a]], 0)


def oriented_box(x, y, dx, dy, halfwidth, halflength):
    return [(x + a * dx - b * dy, y + a * dy + b * dx)
            for a, b in ((-halflength, -halfwidth), (halflength, -halfwidth),
                         (halflength, halfwidth), (-halflength, halfwidth))]


def ribbon_beams(path, mesh, terrain, width, height, skip, pitch=1.0):
    count = max(1, ceil(path.length / pitch))
    for a, b in zip(np.linspace(0, path.length, count + 1)[:-1], np.linspace(0, path.length, count + 1)[1:]):
        first, second = path.interpolate(float(a)), path.interpolate(float(b))
        x, y = first.x, first.y
        dx, dy = second.x - x, second.y - y
        length = hypot(dx, dy)
        if length < .01:
            continue
        mid = (x + second.x) * .5, (y + second.y) * .5
        if skip(Point(mid)):
            continue
        ring = oriented_box(*mid, dx / length, dy / length, width * .5, max(.004, length * .5 - .006))
        measured = [terrain.z(p) for p in ring]
        if any(z is None for z in measured):
            continue
        prism(mesh, ring, [z - .014 for z in measured], [z + height for z in measured])


def guide_stations(route, terrain, paved):
    zlist, stations = [], []
    for d in np.linspace(0, route.length, ceil(route.length / .65) + 1):
        point = route.interpolate(float(d))
        before = route.interpolate(max(0.0, float(d) - 1.3))
        after = route.interpolate(min(route.length, float(d) + 5.0))
        z = terrain.z((point.x, point.y))
        if z is None:
            raise ValueError(f"路线切出显示地形 {point}")
        if paved.covers(point):
            z += OFFSET
        norm = hypot(after.x - before.x, after.y - before.y)
        forward = ((after.x - before.x) / norm, (after.y - before.y) / norm)
        zlist.append(z)
        stations.append({"chainage_m": float(d), "foot_xyz_m": [point.x, point.y, z], "forward": forward})
    return stations, max((abs(a - b) for a, b in zip(zlist, zlist[1:])), default=0)


def pilot(root, project):
    config = load(project / "空间标定/V02/样板区选区决策.json")
    if config["selected_region_id"] != "B3A-01":
        raise ValueError("样板区决定与本试制不同")
    geo = load(project / "空间标定/V02/M2-全校园体量/校内空间数据.json")
    lake = next(shape(row["geometry_local"]) for row in geo["water"] if row["osm_id"] == LAKE)
    square = next(shape(row["geometry_local"]) for row in geo["open_areas"] if row["osm_id"] == SQUARE)
    roads = {row["osm_id"]: shape(row["geometry_local"]) for row in geo["roads"]}
    structures = sh.union_all([shape(row["shape"]) for row in geo["mass_outlines"]], grid_size=.00001)
    composite = load(root / "组合地表.json.gz")
    terrain = Terrain(composite["vertices"], composite["faces"], composite["materials"])

    route = LineString(ROUTE_NODES)
    if route.distance(lake) < 1.45 or route.distance(structures) < .75:
        raise ValueError(f"步行线过于贴近岸线或建筑 {route.distance(lake):.3f} / {route.distance(structures):.3f}")
    road_crossings = sh.union_all([roads[YUANDONG].buffer(2.5), roads[STREET_BRANCH].buffer(1.8)])
    plaza = square.intersection(box(596, -24, 630, 0))
    walk = route.buffer(.96, quad_segs=5).difference(road_crossings.union(plaza))
    walk = walk.difference(lake.buffer(.20).union(structures.buffer(.20)))
    surfaces = {}
    for name, domain in (("walk", walk), ("square", plaza)):
        target = surfaces[name] = Output()
        add_facets(target, terrain, domain, OFFSET)

    # Physical narrow seams registered to the square's skewed plan.
    joints = surfaces["joint"] = Output()
    coords = list(square.exterior.coords)
    v = np.asarray(coords[0]) - np.asarray(coords[3]); v /= np.linalg.norm(v)
    n = np.asarray([-v[1], v[0]])
    reference = np.array(coords[3])
    grid = []
    for d in np.arange(-1.26, 38.0, 1.26):
        p = reference + d * n
        grid.append(LineString([p - 4 * v, p + 47 * v]).buffer(.012, cap_style="flat"))
    for d in np.arange(0, 45.0, 1.68):
        p = reference + d * v
        grid.append(LineString([p - 4 * n, p + 38 * n]).buffer(.012, cap_style="flat"))
    add_facets(joints, terrain, sh.intersection(sh.union_all(grid), plaza, grid_size=.00001), OFFSET + .003)

    curb = surfaces["curb"] = Output()
    for edge in curve_parts(route.offset_curve(-.96).intersection(box(583, -65.8, 609, -18))):
        ribbon_beams(edge, curb, terrain, .16, .095, lambda p: p.distance(road_crossings) < .48, pitch=.94)

    shore = surfaces["shore"] = Output()
    shore_span = lake.boundary.intersection(box(580.55, -105.5, 586.0, -85.25))
    for edge in curve_parts(shore_span):
        ribbon_beams(edge, shore, terrain, .28, .185, lambda p: False, pitch=1.22)

    seats = surfaces["seat"] = Output()
    seat_locations = []
    for point, direction in [((590.3, -95.9), (.05, .999)), ((591.5, -84.3), (.57, .822))]:
        if Point(point).distance(route) < 1.65 or Point(point).distance(structures) < 1.3:
            continue
        top_z = terrain.z(point) + .48
        ring = oriented_box(*point, *direction, .246, .892)
        prism(seats, ring, [top_z - .118] * 4, [top_z] * 4)
        for shift in (-.57, .57):
            foot = (point[0] + shift * direction[0], point[1] + shift * direction[1])
            leg = oriented_box(*foot, *direction, .193, .105)
            prism(seats, leg, [terrain.z(p) - .034 for p in leg], [top_z - .11] * 4)
        seat_locations.append([*point, top_z])

    stations, increment = guide_stations(route, terrain, walk.union(plaza))
    records = [{"key": key, "name": PAINT[key][0], "hex": PAINT[key][1], "vertices": mesh.vertices,
                "faces": mesh.faces, "review_state": "inferred_display_geometry"}
               for key, mesh in surfaces.items() if mesh.faces]
    result = {"region_id": config["selected_region_id"], "region_name": config["selected_region_name"],
              "route_length_m": route.length, "station_count": len(stations), "eye_height_m": 1.65,
              "route_preview_width_m": 1.92, "maximum_sampled_height_increment_m": increment,
              "minimum_centreline_distance_to_water_m": route.distance(lake),
              "minimum_centreline_distance_to_building_m": route.distance(structures),
              "walk_area_m2": walk.area, "plaza_area_m2": plaza.area,
              "trial_shore_length_m": shore_span.length, "display_seats": seat_locations,
              "route_source_ids": [LAKE, SQUARE, YUANDONG, STREET_BRANCH], "surface_z_offset_m": OFFSET,
              "scope": "East lake east bank, public street crossing and west square entry. All incremental dimensions are display estimates.",
              "sources": {"campus_map": "https://cse.sysu.edu.cn/node/1343",
                          "square_use": "https://zdtw.sysu.edu.cn/article/6627",
                          "shore_2019": "https://zwc.sysu.edu.cn/article/206",
                          "shore_2024": "https://zwc.sysu.edu.cn/node/686",
                          "historical_granite_seats": "https://xiaobao.sysu.edu.cn/index.aspx?conid=224"}}
    (root / "环境样段.json").write_text(json.dumps(result | {"stations": stations, "objects": records}, ensure_ascii=False,
                                                 separators=(",", ":")) + "\n", "utf-8")
    (root / "环境样段统计.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(json.dumps({key: value for key, value in result.items() if key not in {"sources", "scope"}}, ensure_ascii=False))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project", type=Path, default=PROJECT)
    cli.add_argument("--root", type=Path, default=HERE)
    args = cli.parse_args()
    pilot(args.root.resolve(), args.project.resolve())
