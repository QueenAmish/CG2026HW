"""Derive a bounded clip in the signed basement wall from the saved slab faces."""

import json
from pathlib import Path

import numpy as np
from shapely import LineString, Point, Polygon, constrained_delaunay_triangles, get_parts, set_precision, unary_union
from shapely.geometry import mapping
from shapely.geometry.polygon import orient


HERE = Path(__file__).resolve().parent
WORK = HERE / "工作"
INPUT = WORK / "松涛园真实楼板墙与穿入测点.json"
OUTPUT = HERE / "松涛园地下区限界.json"
POLYGON_FILE = HERE / "松涛园地下裁接范围.geojson"
MIN_Z = 9.034
MAX_Z = 13.178
IN_WALL = .172


def section_on_level(data, height):
    xyz = np.asarray(data["xyz"])
    loops = [Polygon(p[:, :2]) for f in data["faces"] if np.max(abs((p := xyz[f])[:, 2] - height)) < .0003]
    planar = [polygon for polygon in loops if polygon.area > 1e-6]
    if not planar:
        raise ValueError(f"No signed faces at Z={height:.6f}")
    return unary_union(planar, grid_size=.00005)


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def main():
    captured = json.loads(INPUT.read_text(encoding="utf8"))
    models = captured["geometry"]
    slab = section_on_level(models["slab-B1"], 9.05)
    wall = section_on_level(models["basement-structure"], 11.05)
    if wall.geom_type != "Polygon" or len(wall.interiors) != 1 or not wall.is_valid:
        raise ValueError("The signed lower perimeter no longer yields one closed wall")
    wall_exterior = Polygon(wall.exterior)
    plate_difference = wall_exterior.symmetric_difference(slab).area
    if plate_difference > .01:
        raise ValueError(f"The signed plate and foundation disagree by {plate_difference:.6f}m²")
    native_clip = set_precision(wall_exterior.buffer(-IN_WALL, join_style=2), .00005)
    if native_clip.geom_type != "Polygon" or native_clip.interiors or not native_clip.is_valid:
        raise ValueError("Unexpected basement footprint or inner courtyard boundary")
    native_clip = orient(native_clip, sign=1.0)
    path = LineString(native_clip.exterior.coords)
    fully_backed = path.difference(wall.buffer(.003)).length
    if fully_backed > .05:
        raise ValueError(f"The cut leaves the signed lower wall by {fully_backed:.3f}m along its perimeter")
    outline = [list(xy) for xy in native_clip.exterior.coords[:-1]]
    cells = [list(orient(tri, sign=1.).exterior.coords[:-1]) for tri in get_parts(constrained_delaunay_triangles(native_clip))]
    if abs(sum(Polygon(cell).area for cell in cells) - native_clip.area) > .003:
        raise ValueError("Basement polygon triangulation leaves an unaccounted area")
    controls = [[x, y, ground["z"]] for x, y, low, ceiling, ground in captured["grid"]
                if ground and MIN_Z < ground["z"] < MAX_Z and native_clip.contains(point := Point(x, y))
                and native_clip.exterior.distance(point) > .33]
    protected = [row["world"] for row in captured["working_paths"] if row["path"] in (
                 "north-court-to-L1-core", "south-court-to-L1-lobby", "east-lane-to-service-L1")
                 and not native_clip.covers(Point(row["world"][:2]))]
    meta = {"source_sha256": captured["sources"], "native_basement_area_m2": slab.area,
            "polygon_area_m2": native_clip.area, "clip_bounds_world_xy": native_clip.bounds, "wall_vs_slab_area_difference_m2": plate_difference,
            "inset_within_saved_wall_m": IN_WALL, "foundation_top_z_m": 11.05,
            "remove_only_in_z_m": [MIN_Z, MAX_Z], "outline": outline, "cells": cells,
            "old_visible_floor_z_m": 9.05, "ceiling_underside_z_m": 13.18,
            "cut_edge_length_m": path.length, "unbacked_length_at_foundation_top_m": fully_backed,
            "void_controls": controls, "protected_grade_xy": protected,
            "preserved": ["north forecourt and native open approach", "south and east entry steps and original sidewalks",
                          "all other plot and sports geometry", "L1 floor and upper floor return galleries"]}
    save(OUTPUT, meta)
    save(POLYGON_FILE, {"type": "FeatureCollection", "crs_description": "V01 local East/North metres",
          "features": [{"type": "Feature", "id": "R171/000278/UNDERGROUND-VOID", "geometry": mapping(native_clip),
                        "properties": {"kind": "building_void", "source_component": "slab-B1 + basement-structure",
                                       "maximum_z_m": MAX_Z, "minimum_z_m": MIN_Z}}]})
    print(json.dumps({k: meta[k] for k in ("native_basement_area_m2", "polygon_area_m2", "clip_bounds_world_xy",
                                           "cut_edge_length_m", "unbacked_length_at_foundation_top_m")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
