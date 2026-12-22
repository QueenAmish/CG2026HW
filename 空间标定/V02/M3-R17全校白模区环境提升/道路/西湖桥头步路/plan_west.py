"""Set out the two dry approach pieces against the saved West Lake ground."""

import json
from pathlib import Path

import numpy as np
from shapely import Polygon, LineString, Point, box, unary_union
from shapely.geometry import mapping

from map_west import load, terrain_categories


HERE = Path(__file__).resolve().parent
FOOTPRINT = HERE / "桥头实铺与草木避让.geojson"
PRECHECK = HERE / "桥头几何落位预审.json"
NORTH = "R171/609/WESTLAKE/NORTH-APPROACH"
SOUTH = "R171/609/WESTLAKE/SOUTH-LANDING"
NEAR_LAKE = box(-485., -410., -443., -352.)


def ribbon(centers, widths, first_normal):
    centers = np.asarray(centers, dtype=float)
    guide = np.vstack((centers[1] - centers[0], centers[2:] - centers[:-2], centers[-1] - centers[-2]))
    guide /= np.linalg.norm(guide, axis=1)[:, None]
    across = guide[:, [1, 0]] * [1., -1.]
    if np.dot(across[0], first_normal) < 0.:
        across *= -1.
    across[0] = first_normal
    edges = across * np.asarray(widths)[:, None] * .5
    right, left = centers + edges, centers - edges
    shape = Polygon(np.vstack((right, np.flipud(left))))
    if not shape.is_valid:
        raise ValueError("Check the order and width of the path stations")
    return shape, LineString(centers), LineString([left[-1], right[-1]])


def union_terrain(groups, include):
    cells = []
    for kind, component, mat, triangles in groups:
        if not include(kind, component, mat):
            continue
        cells.extend(face for tri in triangles if (face := Polygon(tri[:, :2])).area > .000002 and NEAR_LAKE.intersects(face))
    return unary_union(cells, grid_size=.0001).intersection(NEAR_LAKE)


def features(metadata, package, bridge):
    origin = np.asarray(bridge["origin"])
    down, across = np.asarray(bridge["frame"])
    terminus = origin + down * bridge["length"]
    start = origin + down * .003
    nose = [start + across * .97, start - across * .97]
    northway = Polygon([nose[0], (-455.04, -368.75), (-455.22, -367.78), (-455.90, -367.19), (-457.20, -366.93),
                        (-458.66, -366.97), (-460.37, -366.85), (-462.77, -366.90), (-462.83, -369.20),
                        (-460.58, -369.14), (-459.17, -369.10), (-458.37, -369.14), (-457.64, -369.08), nose[1]])
    n_axis = LineString([start, (-455.83, -368.42), (-456.28, -367.99), (-457.13, -367.93),
                         (-458.47, -368.03), (-459.95, -368.00), (-462.65, -368.04)])
    north_cap = LineString([(-462.77, -366.90), (-462.83, -369.20)])
    south, s_axis, _ = ribbon([terminus - down * .003, (-473.22, -399.55), (-473.85, -399.78),
                               (-474.41, -399.83), (-474.86, -399.85)],
                              (1.94, 1.94, 2.00, 1.95, 1.72), -across)
    groups = list(terrain_categories(metadata, package))
    old_paving = union_terrain(groups, lambda kind, cid, mat: "临水石面 · e893d3930" in mat and cid == "CAMPUS/TERRAIN/-2/-2/0")
    water = union_terrain(groups, lambda kind, cid, mat: kind == "水面")
    remove = old_paving.buffer(-.018)
    clipped = northway.difference(remove)
    if clipped.geom_type != "Polygon":
        clipped = max(clipped.geoms, key=lambda shape: shape.area)
    axes = {NORTH: n_axis.intersection(clipped.buffer(.002)), SOUTH: s_axis}
    placements = {NORTH: clipped, SOUTH: south}
    colors = {NORTH: "北桥头石铺短接", SOUTH: "西南桥头站坪"}
    out = []
    for key, poly in placements.items():
        if not poly.is_valid or poly.overlaps(water) or poly.intersection(water).area > .0001:
            raise ValueError(f"Approach overlaps or crosses the signed water mesh: {key}")
        distances = sorted((poly.distance(Point(x, y)), x, y) for _, _, _, (x, y, z), hidden in metadata["trees"] if not hidden)
        if distances[0][0] < .65:
            raise ValueError(f"Approach reaches within the protected trunk area: {distances[0]}")
        out.append({"type": "Feature", "id": key, "geometry": mapping(poly), "properties": {
            "id": key, "kind": "paving", "name": colors[key], "area_m2": round(poly.area, 3),
            "source_component": "CAMPUS/R17/BRIDGE/WESTLAKE/BODY",
            "public_tile": "CAMPUS/TERRAIN/-2/-2/0",
            "source_state": "photo_estimated" if key == NORTH else "inferred",
            "closest_saved_tree_m": round(distances[0][0], 3),
        }})
    proof = {"source": metadata["source"], "parts": {key: {
        "area_m2": round(poly.area, 4), "bounds": poly.bounds, "preexisting_shore_walk_contact_m2": poly.intersection(old_paving).area,
        "closest_saved_water_m": poly.distance(water), "centerline": mapping(axes[key]),
    } for key, poly in placements.items()}, "planned_cap_on_existing_shore_walk_m": north_cap.intersection(old_paving).length,
        "unclipped_northern_cap_width_m": north_cap.length, "south_connections": "only the existing bridge and dry ground at the landing"}
    return out, proof


def main():
    features_list, proof = features(*load())
    FOOTPRINT.write_text(json.dumps({"type": "FeatureCollection", "crs_description": "V01 local east/north in metres",
                                    "features": features_list}, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    PRECHECK.write_text(json.dumps(proof, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps(proof, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
