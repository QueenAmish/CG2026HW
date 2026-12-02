"""Campus paths, open areas and low-poly vegetation based on open references."""

import math

import numpy as np
import shapely
from pyproj import Transformer
from rasterio.io import MemoryFile
from shapely.geometry import LineString, Point, shape
from shapely.ops import unary_union

from campus_inputs import PILOT_WALK, local_xy, parts, read_json, require
from campus_terrain import EPS_AREA, MeshBuffer, sample_surface

PALETTE = [
    ("背景地表", "#a3af90"), ("步行与场地", "#c8bfad"), ("车行道", "#929b98"),
    ("水平水面试显", "#6a99ac"), ("参考岸线", "#79a0a6"), ("运动场", "#aeba95"),
    ("草坪和绿地", "#a6b582"),
]


def local_features(items, origin):
    return [r | {"local": local_xy(r["geometry"], origin)} for r in items]


def road_geometry(roads, campus, cfg):
    by_material = {1: [], 2: []}
    rows, separate = [], []
    for row in roads:
        flag = row["grade_tags"]
        highway = row["osm_tags"]["highway"]
        if row["route_role"] != "centerline":
            state, width = "area_boundary_reference", None
        elif flag.get("tunnel", "no") not in {"no", "false", "0"} or flag.get("layer") == "-1":
            state, width = "underground_reference", None
        elif flag.get("bridge", "no") not in {"no", "false", "0"}:
            state, width = "bridge_preview", 2.0
            separate.append((row, width))
        else:
            state = "at_grade_preview" if highway != "steps" else "stepped_way_plan_preview"
            width = cfg["nominal_road_widths_m"].get(highway, 2.2)
            material = 2 if highway in {"residential", "service"} else 1
            by_material[material].append(row["local"].buffer(width / 2, cap_style="flat", join_style="round"))
        rows.append({"osm_id": row["stable_id"], "name": row["name"], "highway": highway,
                     "width_display_m": width, "status": state, "source_grade_tags": flag,
                     "node_count": len(row["node_ids"]), "length_m": row["local"].length})
    source_road_areas = {k: unary_union(v).intersection(campus) for k, v in by_material.items()}
    artistic = shape(read_json(PILOT_WALK)["walkway"]["proposed_centerline"])
    walk_extension = artistic.buffer(0.9, cap_style="flat").intersection(campus)
    updated = {1: source_road_areas[1].union(walk_extension), 2: source_road_areas[2]}
    return rows, updated, separate, unary_union(list(source_road_areas.values()))


def campus_skin(display, campus, roads_by_material, water, opens, building_union, water_union):
    category_shapes = [
        (3, unary_union([r["core"] for r in water if r["core"] is not None])),
        (4, unary_union([r["ring"] for r in water if r["ring"] is not None])),
        (2, roads_by_material[2].difference(water_union.union(building_union))),
        (1, roads_by_material[1].difference(water_union.union(building_union))),
    ]
    for material, group in ((1, {"square"}), (5, {"pitch", "track", "stadium", "swimming_pool"}), (6, {"grass", "park", "wood"})):
        basic = unary_union([r["local"] for r in opens if r["open_kind"] in group]).difference(building_union.union(water_union))
        category_shapes.append((material, basic))
    welded = MeshBuffer()
    seen = None
    stats = []
    areas = {}
    for material, geometry in category_shapes:
        accepted = geometry.intersection(campus)
        if seen is not None:
            accepted = accepted.difference(seen)
        if accepted.area <= EPS_AREA:
            continue
        cut = sample_surface(display, accepted)
        welded.extend(cut, material)
        areas.setdefault(material, []).append(accepted)
        seen = accepted if seen is None else seen.union(accepted)
        stats.append({"material": PALETTE[material][0], "area_m2": accepted.area, "triangles": len(cut["faces"])})
    remainder = campus if seen is None else campus.difference(seen)
    base = sample_surface(display, remainder)
    welded.extend(base, 0)
    stats.append({"material": PALETTE[0][0], "area_m2": remainder.area, "triangles": len(base["faces"])})
    return welded.result(), stats, areas


def bridge_deck(display, record, width, water_modes, water_geoms):
    shape = record["local"]
    section = list(parts(shape, "LineString"))[0]
    a, b = section.coords[0], section.coords[-1]
    start, end = (display.z_mapping(p)[0] for p in (a, b))
    levels = [r["display_water_z_m"] + .35 for g, r in zip(water_geoms, water_modes, strict=True)
              if r["display_water_z_m"] is not None and section.intersection(g).length > .25]
    deck = max(start, end, *levels)
    pts = list(section.segmentize(3).coords)
    vertices, faces = [], []
    for i, (x, y) in enumerate(pts):
        idx0, idx1 = max(0, i - 1), min(i + 1, len(pts) - 1)
        tx, ty = (g - f for f, g in zip(pts[idx0], pts[idx1], strict=True))
        span = math.hypot(tx, ty)
        offsets = section.project(Point(x, y))
        fraction = offsets / section.length
        z = start + (end - start) * fraction
        if levels:
            z = max(z, min(deck, start + (deck - start) * min(1, fraction * 5),
                           end + (deck - end) * min(1, (1 - fraction) * 5)))
        dx, dy = -ty / span * width / 2, tx / span * width / 2
        vertices.extend([[x + dx, y + dy, z], [x - dx, y - dy, z]])
        if i:
            n = 2 * i
            faces.append([n - 2, n - 1, n + 1, n])
    return {"vertices": vertices, "faces": faces}, {"preview_only": True, "source_flag": "OSM bridge",
                                                   "end_height_m": [start, end], "trial_water_buffer_m": .35 if levels else None}


def raster_at(pixel_content, x, y, origin):
    with MemoryFile(pixel_content) as mem, mem.open() as src:
        forward = Transformer.from_crs(32649, src.crs, always_xy=True)
        e, n = forward.transform(x + origin["easting_m"], y + origin["northing_m"])
        c, r = (~src.transform) * (e, n)
        col, row = c.astype(int), r.astype(int)
        mask = (c >= 0) & (r >= 0) & (col < src.width) & (row < src.height)
        grid = src.read(1, masked=True)
        values = np.zeros(len(c), dtype=float)
        values[mask] = grid[row[mask], col[mask]].astype(float).filled(0)
    return values


def campus_trees(display, campus, guard, opened, elements, rasters, origin, cfg):
    rng = np.random.default_rng(cfg["tree_preview_seed"])
    xmin, ymin, xmax, ymax = campus.bounds
    step = cfg["tree_preview_grid_m"]
    xx, yy = np.meshgrid(np.arange(xmin, xmax, step), np.arange(ymin, ymax, step))
    x, y = xx.ravel() + rng.uniform(-2.4, 2.4, xx.size), yy.ravel() + rng.uniform(-2.4, 2.4, xx.size)
    canopy = raster_at(rasters["south-campus-meta-wri-canopy-height.tif"], x, y, origin)
    cover = raster_at(rasters["south-campus-esa-worldcover-2021.tif"], x, y, origin)
    wood = unary_union([g["local"] for g in opened if g["open_kind"] in {"wood", "park"}])
    use = shapely.contains_xy(campus, x, y) & ~shapely.intersects_xy(guard, x, y)
    use &= (canopy >= 4.2) & ((cover == 10) | (canopy >= 6.5) | shapely.contains_xy(wood, x, y))
    score = np.minimum(canopy, 18) + rng.uniform(0, 5, x.size)
    ids = np.flatnonzero(use)
    chosen = sorted(ids, key=lambda i: float(-score[i]))[:cfg["tree_preview_cap"]]
    rows, row_paths = [], []
    for i in chosen:
        size = float(np.clip(canopy[i] * .81, 3.3, 17))
        radius = min(2.6, size * float(rng.uniform(.13, .23)))
        z = display.z_mapping((x[i], y[i]))[0]
        rows.append({"id": f"CHM_{i:05d}", "xyz": [float(x[i]), float(y[i]), z],
                     "proxy_height_m": size, "proxy_radius_m": radius,
                     "meta_wri_pixel_value_m": float(canopy[i]), "worldcover_class": int(cover[i]),
                     "style": int(rng.integers(0, 4)), "source_role": "procedural_canopy_context"})
    native_nodes = {e["id"]: (e["lon"], e["lat"]) for e in elements if e["type"] == "node"}
    transform = Transformer.from_crs(4326, 32649, always_xy=True)

    def local_coords(lon_lat):
        e, n = transform.transform(*lon_lat)
        return e - origin["easting_m"], n - origin["northing_m"]

    actual_tree_points = 0
    for e in elements:
        role = e.get("tags", {}).get("natural")
        if e["type"] == "node" and role == "tree":
            xy = local_coords(native_nodes[e["id"]])
            if campus.covers(Point(xy)):
                actual_tree_points += 1
        if e["type"] != "way" or role != "tree_row":
            continue
        line = LineString([local_coords(native_nodes[k]) for k in e["nodes"]]).intersection(campus)
        for index, part in enumerate(parts(line, "LineString")):
            record = {"osm_id": f"way/{e['id']}", "path_index": index, "coordinates_local_xy": list(part.coords),
                      "mapped_axis_length_m": part.length, "procedural_points": 0}
            for n, station in enumerate(np.linspace(0, part.length, max(2, int(part.length / 6.2) + 1))):
                p = part.interpolate(station)
                if guard.covers(p):
                    continue
                a, b = p.coords[0]
                rows.append({"id": f"ROW_{e['id']}_{index}_{n}", "xyz": [a, b, display.z_mapping((a, b))[0]],
                             "proxy_height_m": 6.2, "proxy_radius_m": 1.45, "style": n % 4,
                             "source_role": "procedural_tree_on_mapped_osm_row", "osm_id": record["osm_id"]})
                record["procedural_points"] += 1
            row_paths.append(record)
    return {"mapped_individual_tree_count_in_v01": actual_tree_points, "mapped_tree_row_paths": row_paths,
            "canopy_based_procedural_count": len(chosen), "trees": rows,
            "source_role": "native CHM and land cover guide point generation; no surveyed trunk locations"}
