"""Prepare the local land surface and exact planar boolean cuts for 309."""

from __future__ import annotations

import gzip
import json
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

from residence_dimensions import (BASE, CELLAR, CELLAR_STAIR, CONTEXT, DOOR_X, FOLDER, LANDSCAPE_BOUNDS,
                                  MAIN_STAIR, NORTH, OUTLINE, PORCH_FOOT, PORCH_L, PORCH_N,
                                  PORCH_R, SPIRAL_STAIR, STATUE, VERANDA_Y, WEST_MAIN, local, world)


def triangles(poly):
    output = []
    for part in shapely.get_parts(poly):
        if part.geom_type == "Polygon" and part.area > 1e-7:
            for tile in shapely.constrained_delaunay_triangles(part).geoms:
                if tile.area > 1e-9:
                    output.append(list(shapely.orient_polygons(tile).exterior.coords)[:3])
    return output


def reference():
    with gzip.open(FOLDER / "terrain_input.json.gz", "rt", encoding="utf-8") as file:
        raw = json.load(file)
    xyz = np.array([(*local(x, y), z) for x, y, z in raw["vertices"]])
    corners = xyz[raw["faces"]]
    polygons = [Polygon(p[:, :2]) for p in corners]
    index = STRtree(polygons)
    a = corners[:, 0]
    ab = corners[:, 1] - a
    ac = corners[:, 2] - a
    det = ab[:, 0] * ac[:, 1] - ac[:, 0] * ab[:, 1]

    def sample(x, y):
        p = Point(x, y)
        matches = index.query(p.buffer(1e-7), predicate="intersects")
        if not len(matches):
            return None
        i = min(matches, key=lambda n: polygons[n].distance(p))
        dx, dy = x - a[i, 0], y - a[i, 1]
        f = (dx * ac[i, 1] - dy * ac[i, 0]) / det[i]
        g = (dy * ab[i, 0] - dx * ab[i, 1]) / det[i]
        return float(a[i, 2] + f * ab[i, 2] + g * ac[i, 2])

    return polygons, sample


def edge_points():
    y = PORCH_N + .26
    roads = []
    for row in CONTEXT["nearby_roads"]:
        coords = row["geometry_local"]["coordinates"]
        if row["geometry_local"]["type"] == "LineString":
            roads.append((LineString([local(*xy) for xy in coords]), row["osm_id"]))
    samples = []
    for line, road_id in roads:
        x_section = line.intersection(LineString([(-60., y), (80., y)]))
        if x_section.geom_type == "Point" and not x_section.is_empty:
            samples.append((x_section.x, y, road_id))
    assert len(samples) == 2, samples
    return sorted(samples)


def smoothstep(t):
    t = max(0., min(1., t))
    return t * t * (3. - 2. * t)


def make_site():
    polygons, sample = reference()
    (west_end, axis_y, west_id), (east_end, _axis_y, east_id) = edge_points()
    takeoff = max(PORCH_R + .26, DOOR_X + .91)
    west_join = PORCH_L - .48
    xw, yw = west_end, axis_y
    xe, ye = east_end, axis_y
    base_w, base_e = sample(xw, yw), sample(xe, ye)
    assert base_w is not None and base_e is not None
    north_branch = LineString([(DOOR_X, axis_y), (DOOR_X - .13, axis_y + 1.36),
                               (1.73, 13.18), (.28, 14.15), (STATUE[0], STATUE[1] + .48), (-10.55, 14.09),
                               (-18.55, 13.97), (west_end, 13.62)])
    white_line = LineString([(west_end, axis_y), (west_join, axis_y - .10), (DOOR_X, axis_y),
                             (15.1, axis_y + .17), (east_end, axis_y)])
    white_center = white_line.buffer(.83, cap_style="flat", join_style="round")
    apron = Polygon([(DOOR_X - 1.31, NORTH), (DOOR_X + 1.31, NORTH), (DOOR_X + 1.31, PORCH_N - .74),
                      (DOOR_X + 1.83, PORCH_N + .68), (DOOR_X - 1.66, PORCH_N + .68),
                      (DOOR_X - 1.31, PORCH_N - .78)])
    bronze_pad = box(STATUE[0] - 2.03, STATUE[1] - 1.02, STATUE[0] + 1.64, STATUE[1] + 1.72)
    stone_branch = north_branch.buffer(.59, cap_style="flat", join_style="round").union(bronze_pad)
    white = white_center.union(apron)
    brick_foot = LineString([(WEST_MAIN + .61, NORTH + .38), (PORCH_L - .04, NORTH + .38)]).buffer(.43, cap_style="flat")
    bronze_z = sample(*STATUE)
    assert bronze_z is not None
    shell = Polygon(OUTLINE)
    trench = box(*CELLAR_STAIR)
    detached = box(-17.95, -8.2, -12.48, -6.04)
    holes = unary_union([shell, trench, detached])
    white_ring = white.buffer(3.1)
    brick_ring = stone_branch.buffer(2.2)

    def longitudinal_profile(start, end, start_height, end_height):
        fit = np.linspace(start, end, max(12, math.ceil(abs(end-start)/.72)))
        known = np.asarray([sample(x, axis_y) for x in fit])
        penalty = np.diff(np.eye(len(fit)), n=2, axis=0)
        system = np.eye(len(fit)) + 28. * penalty.T @ penalty
        # Both ends are constraints: the entrance datum and the existing road height.
        z = np.linalg.solve(system[1:-1, 1:-1], known[1:-1] - system[1:-1, 0]*start_height -
                            system[1:-1, -1]*end_height)
        return fit, np.r_[start_height,z,end_height]

    pxw,pzw=longitudinal_profile(xw,west_join,base_w,PORCH_FOOT)
    pxe,pze=longitudinal_profile(takeoff,xe,PORCH_FOOT,base_e)

    def white_height(x):
        if x >= takeoff:
            return float(np.interp(x,pxe,pze))
        if x <= west_join:
            return float(np.interp(x,pxw,pzw))
        return PORCH_FOOT

    def brick_height(x, y):
        east_weight = smoothstep((y - axis_y) / (STATUE[1] - axis_y - 1.24))
        west_weight = smoothstep((STATUE[0] - 3 - x) / 14.)
        slope = PORCH_FOOT + east_weight * (bronze_z - PORCH_FOOT)
        return (1. - west_weight) * slope + west_weight * sample(x, y)

    def adjusted(x, y):
        z = sample(x, y)
        if z is None:
            raise ValueError((x, y))
        p = Point(x, y)
        w_wall = (1. - smoothstep(shell.distance(p) / 2.0)) if shell.distance(p) < 2.0 else 0.
        w_detached = (1. - smoothstep(detached.distance(p) / 1.35)) if detached.distance(p) < 1.35 else 0.
        z = z * (1. - w_wall) + BASE * w_wall
        z = z * (1. - w_detached) + detached_z * w_detached
        if brick_ring.covers(p):
            w = 1. - smoothstep(stone_branch.distance(p) / 2.2)
            z = z * (1. - w) + brick_height(x, y) * w
        if white_ring.covers(p):
            w = 1. - smoothstep(white.distance(p) / 3.1)
            z = z * (1. - w) + white_height(x) * w
        return z

    detached_z = sample(-15.1, -7.15)
    assert detached_z is not None
    patch = box(*LANDSCAPE_BOUNDS)
    regions = [("cement", white), ("paving", stone_branch.union(brick_foot).difference(white)),
               ("lawn", patch.difference(white.union(stone_branch).union(brick_foot)))]
    result = {"vertices": [], "faces": [], "surface": []}
    cached = {}
    fill = cut = peak = 0.

    def add_vertex(x, y):
        key = (round(x, 8), round(y, 8))
        if key not in cached:
            z = adjusted(x, y)
            cached[key] = len(result["vertices"]), z - sample(x, y)
            result["vertices"].append([x, y, z])
        return cached[key]

    for source in polygons:
        clipped = source.intersection(patch).difference(holes)
        if clipped.is_empty or clipped.area < 1e-6:
            continue
        lowx, lowy, highx, highy = clipped.bounds
        spacing = .64
        if (lowx > 27. or highx < -19.) and (lowy > 19. or highy < -8.):
            spacing = .96
        for row in range(math.floor(lowy / spacing), math.ceil(highy / spacing)):
            for col in range(math.floor(lowx / spacing), math.ceil(highx / spacing)):
                gram = clipped.intersection(box(col * spacing, row * spacing,
                                                (col + 1) * spacing, (row + 1) * spacing))
                if gram.area < 1e-8:
                    continue
                for surface, region in regions:
                    for tile in triangles(gram.intersection(region)):
                        values = [add_vertex(x, y) for x, y in tile]
                        result["faces"].append([n for n, _ in values])
                        result["surface"].append(surface)
                        size = Polygon(tile).area
                        fill += size * sum(max(0., d) for _, d in values) / 3
                        cut += size * sum(max(0., -d) for _, d in values) / 3
                        peak = max(peak, *(abs(d) for _, d in values))

    def marked(id, x, y):
        z = adjusted(x, y)
        return {"id": id, "xyz": [x, y, z], "frozen_z_m": sample(x, y)}

    west_route = [marked(f"west_{i}", x, axis_y - .08) for i, x in enumerate(
                  np.linspace(west_end + .035, west_join, 25).tolist())]
    east_route = [marked(f"east_{i}", x, axis_y + .035) for i, x in enumerate(
                  np.linspace(east_end - .035, takeoff, 30).tolist())]
    monument_route = [marked(f"court_{i}", *north_branch.interpolate(t).coords[0])
                      for i, t in enumerate(np.linspace(0., 7., 12))]
    monument_route = [row for row in monument_route if math.dist(row["xyz"][:2], STATUE) > 1.33]
    perimeter = [marked(f"wall_approach_{i}", *p) for i, p in enumerate(
        [(-7.6, -6.376), (11.5, -6.376), (12.18, 4.11), (8.4, NORTH + .10),
         (-6.84, NORTH + .10), (-12.20, .53), (-9.09, -1.7), (DOOR_X, NORTH + 1.21),
         (DOOR_X, PORCH_N + .14), (east_end - .04, axis_y), (west_end + .04, axis_y)])]
    p = Point(CELLAR_STAIR[0] - .035, (CELLAR_STAIR[1] + CELLAR_STAIR[3]) / 2)
    cellar_top = adjusted(p.x, p.y)
    lift_route = [marked("cellar_ground", p.x, p.y), marked("cellar_lawn_w", p.x - 1.2, p.y)]
    pavers = []
    for row in range(12):
        y = STATUE[1] - 1.0 + row * .226
        for col in range(17):
            x = STATUE[0] - 2.01 + col * .216 + (row % 2) * .041
            if bronze_pad.contains(Point(x + .097, y + .104)):
                pavers.append([x, y, adjusted(x + .097, y + .104)])
    traversed = [
        {"name": "西端接既有园路", "road_id": west_id, "local_xyz_m": [west_end, axis_y, base_w],
         "past_profile_elevation_m": base_w},
        {"name": "东端接既有园路", "road_id": east_id, "local_xyz_m": [east_end, axis_y, base_e],
         "past_profile_elevation_m": base_e},
    ]
    return {"terrain": result, "site_contacts": perimeter, "east_route": east_route, "west_route": west_route,
            "monument_route": monument_route, "cellar_approach": lift_route, "cellar_head_z_m": cellar_top,
            "statue_ground_z_m": bronze_z, "statue_pavers": pavers, "loose_annex_grade_m": detached_z,
            "road_connections": traversed, "site_patch_bounds": LANDSCAPE_BOUNDS,
            "maximum_white_road_profile_grade_fraction": float(max(np.max(np.abs(np.diff(pzw)/np.diff(pxw))),
                                                                     np.max(np.abs(np.diff(pze)/np.diff(pxe))))),
            "site_patch_outer_geojson": mapping(Polygon([world(*p) for p in patch.exterior.coords])),
            "display_earthworks_m3": {"fill_estimate_m3": fill, "cut_estimate_m3": cut, "max_abs_m": peak,
                                     "method": "triangle vertex quadrature excluding building/garden utility cellar openings"},
            "main_ground_outline": mapping(Polygon([world(*p) for p in [*OUTLINE, OUTLINE[0]]]))}


def faces_for_floors():
    outline = Polygon(OUTLINE)
    upper = outline.difference(unary_union([box(*MAIN_STAIR), box(*SPIRAL_STAIR)]))
    boards={"floor":[],"floor_alt":[]}
    room_side=upper.intersection(box(-13.,VERANDA_Y+.06,13.,NORTH+.005))
    lo, _bottom, hi, _top=room_side.bounds
    for col in range(math.floor(lo/.133),math.ceil(hi/.133)):
        left=col*.133+.0027
        right=(col+1)*.133-.0027
        shift=(col%4)*.538
        for row in range(-4,4):
            y0=2.18*row+shift+.0024
            y1=y0+2.176
            tile=box(left,y0,right,y1)
            grain="floor_alt" if (23*col+row*7)%11 in {2,3,7} else "floor"
            boards[grain].extend(triangles(tile.intersection(room_side)))
    return {"ground": triangles(outline), "second": triangles(upper), "cellar": triangles(box(*CELLAR)),
            "upper_finish_boards":boards}


if __name__ == "__main__":
    site = make_site()
    site["floors"] = faces_for_floors()
    data = json.dumps(site, ensure_ascii=False, separators=(",", ":")).encode()
    (FOLDER / "site_model_input.json.gz").write_bytes(gzip.compress(data, mtime=0))
    s = site["terrain"]
    print(json.dumps({"vertices": len(s["vertices"]), "triangles": len(s["faces"]), "end": site["road_connections"],
                      "display_earthworks": site["display_earthworks_m3"], "bronze_grade": site["statue_ground_z_m"],
                      "cellar_grade": site["cellar_head_z_m"], "west_annex": site["loose_annex_grade_m"]}, ensure_ascii=False))
