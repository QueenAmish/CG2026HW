"""Replay the frozen V01 inputs and save an unapproved GBA match audit."""

import argparse
import gzip
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

import numpy
import pyproj
import rasterio
import shapely
from rasterio.io import MemoryFile
from shapely.geometry import LineString, Polygon, box, shape
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree


HERE = Path(__file__).resolve().parent
CALIBRATION = HERE.parents[1]
PROJECT = CALIBRATION.parent
FROZEN = CALIBRATION / "V01"
MATCH_NAME = "osm_gba_matches_v01.json"
AUDIT_NAME = "m2_v01_input_audit.json"
MIN_IOU = 0.5

sys.dont_write_bytecode = True
sys.path.insert(0, str(CALIBRATION))
import prepare_calibration as v01


def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    return digest_bytes(path.read_bytes())


def frozen_hashes():
    paths = list(FROZEN.rglob("*")) + list((PROJECT / "资料").glob("*"))
    paths += list(CALIBRATION.glob("*.py")) + list(CALIBRATION.glob("*V01*.md"))
    return {p.relative_to(PROJECT).as_posix(): digest(p) for p in sorted(set(paths)) if p.is_file()}


def json_repr(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def reference_id(element):
    return f'{element["type"]}/{element["id"]}'


def repaired_polygon(geometry):
    return unary_union(v01.parts_of(shapely.make_valid(geometry), "Polygon"))


def osm_polygon(element, nodes, ways):
    if element["type"] == "way":
        return repaired_polygon(Polygon([nodes[node] for node in element["nodes"]]))
    rings = {"outer": [], "inner": []}
    for m in element["members"]:
        role = m["role"] or "outer"
        if m["type"] == "way" and role in rings and m["ref"] in ways:
            rings[role].append(LineString([nodes[node] for node in ways[m["ref"]]["nodes"]]))
    exterior = unary_union(list(polygonize(rings["outer"])))
    holes = unary_union(list(polygonize(rings["inner"])))
    return repaired_polygon(exterior.difference(holes))


def read_sources(reference):
    for name, info in reference["input_files"].items():
        assert digest(PROJECT / "资料" / name) == info["sha256"], name
    with gzip.open(v01.OSM, "rt", encoding="utf-8") as raw:
        osm = json.load(raw)
    with ZipFile(v01.PACK) as pack:
        assert pack.testzip() is None
        metadata = json.loads(pack.read("sources.json"))
        rasters = {}
        vectors = {}
        for name, source in metadata["files"].items():
            content = pack.read(name)
            assert digest_bytes(content) == source["sha256"], name
            if name.endswith(".geojson"):
                vectors[name] = json.loads(content)["features"]
            if name.endswith(".tif"):
                with MemoryFile(content) as mem, mem.open() as raster:
                    band = raster.read(1, masked=True)
                    rasters[name] = {
                        "shape_columns_rows": [raster.width, raster.height],
                        "crs": str(raster.crs), "pixel_size": list(raster.res),
                        "bounds": list(raster.bounds), "valid_pixels": int(band.count()),
                        "nodata": raster.nodata, "minimum": float(band.min()), "maximum": float(band.max()),
                        "vertical_datum": raster.tags().get("VERTICAL_DATUM"),
                    }
    return osm, metadata, vectors, rasters


def matches_for(elements, osm_geometries, gba_features):
    sources = [f for f in gba_features if isinstance(f["properties"].get("estimated_height_m"), (int, float)) and f["properties"]["estimated_height_m"] > 0]
    gba_geometries = [repaired_polygon(shape(f["geometry"])) for f in sources]
    tree = STRtree(gba_geometries)
    pairs = []
    candidates = defaultdict(list)
    for i, current in enumerate(osm_geometries):
        for j0 in tree.query(current, predicate="intersects"):
            j = int(j0)
            other = gba_geometries[j]
            common = current.intersection(other).area
            ratio = common / (current.area + other.area - common)
            if ratio >= MIN_IOU:
                pairs.append((ratio, i, j))

    matched = {}
    used = set()
    for ratio, i, j in sorted(pairs, reverse=True):
        source = sources[j]["properties"]
        candidate = {
            "gba_source_id": f'{source["footprint_origin"]}/{source["gba_id"]}',
            "iou_crs84": ratio,
            "height_estimated_m": source["estimated_height_m"],
            "raw_model_variance": source.get("model_variance"),
        }
        candidates[i].append(candidate)
        if i not in matched and j not in used:
            matched[i] = candidate
            used.add(j)

    rows = []
    for i, element in enumerate(elements):
        result = matched.get(i)
        rows.append({
            "osm_source_id": reference_id(element),
            "osm_version": element.get("version"),
            "osm_name": element.get("tags", {}).get("name"),
            "height_measured_m": None,
            "height_estimated_m": result["height_estimated_m"] if result else None,
            "height_status": "estimated_reference" if result else "unknown",
            "selection_status": "reference_match" if result else ("candidate_assigned_to_other_osm_feature" if candidates[i] else "no_candidate_at_threshold"),
            "selected_gba": result,
            "eligible_candidates": candidates[i],
            "approved_for_blockout": False,
        })
    return rows, len(pairs), len(matched)


def intersection_pairs(geometries, other=None):
    same_set = other is None
    other = geometries if same_set else other
    tree = STRtree(other)
    for i, a in enumerate(geometries):
        for j0 in tree.query(a, predicate="intersects"):
            j = int(j0)
            if same_set and j <= i:
                continue
            b = other[j]
            area = a.intersection(b).area
            if area >= 1.0:
                yield i, j, area, area / (a.area + b.area - area)


def candidate_grid(campus, buildings, size):
    west, south, east, north = campus.bounds
    cells = []
    for x in range(math.floor(west / size), math.ceil(east / size)):
        for y in range(math.floor(south / size), math.ceil(north / size)):
            cell = box(x * size, y * size, (x + 1) * size, (y + 1) * size)
            if cell.intersection(campus).area > 0:
                cells.append(cell)
    tree = STRtree(cells)
    owners = Counter()
    spanning = 0
    for building in buildings:
        point = building.representative_point()
        owners[math.floor(point.x / size), math.floor(point.y / size)] += 1
        if sum(building.intersection(cells[int(i)]).area > 1e-6 for i in tree.query(building, predicate="intersects")) > 1:
            spanning += 1
    return {"size_m": size, "intersecting_cells": len(cells), "cells_with_building_owners": len(owners),
            "max_owners_in_cell": max(owners.values()), "buildings_spanning_cells": spanning}


def inspect_geometry(osm, vectors, payload):
    elements = {reference_id(e): e for e in osm["elements"]}
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in osm["elements"] if e["type"] == "node"}
    ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}
    buildings = [elements[obj["properties"]["source_id"]] for obj in payload["layers"]["buildings"]]
    osm_geometries = [osm_polygon(e, nodes, ways) for e in buildings]
    assert len({reference_id(e) for e in buildings}) == len(buildings)
    assert all(g.is_valid and not g.is_empty for g in osm_geometries)
    osm_ids = {reference_id(e): g for e, g in zip(buildings, osm_geometries)}
    projected = [v01.project_geometry(g) for g in osm_geometries]
    campus = v01.project_geometry(shape(vectors["south-campus-osm-boundary.geojson"][0]["geometry"]))
    poly_pairs = [
        {"a": reference_id(buildings[i]), "b": reference_id(buildings[j]), "area_m2": area, "iou": ratio}
        for i, j, area, ratio in intersection_pairs(projected)
    ]

    road_inputs = [elements[item["properties"]["source_id"]] for item in payload["layers"]["roads"]]
    road_paths = []
    for obj in payload["layers"]["roads"]:
        x0, y0, _ = obj["anchor"]
        road_paths.append(unary_union([LineString([(x0 + x, y0 + y) for x, y, _ in path]) for path in obj["paths"]]))
    projected_tree = STRtree(projected)
    crossing = []
    for raw, road in zip(road_inputs, road_paths):
        for i0 in projected_tree.query(road, predicate="intersects"):
            i = int(i0)
            length = road.intersection(projected[i]).length
            if length >= 1.0:
                crossing.append({"road": reference_id(raw), "building": reference_id(buildings[i]), "inside_m": length,
                                 "source_grade_tags": {key: raw["tags"][key] for key in ("highway", "layer", "bridge", "tunnel", "covered") if key in raw["tags"]}})

    overture = vectors["south-campus-overture-buildings.geojson"]
    overture_osm, supplemental = [], []
    for feature in overture:
        if any(s.get("dataset") == "OpenStreetMap" for s in feature["properties"].get("sources", [])):
            overture_osm.append(feature)
        else:
            supplemental.append(feature)
    osm_source_ids = set()
    newer_local_osm = []
    for feature in overture_osm:
        for src in feature["properties"].get("sources", []):
            if src.get("dataset") != "OpenStreetMap":
                continue
            ref, version = src["record_id"].split("@")
            kind = {"w": "way", "r": "relation", "n": "node"}[ref[0]]
            source_id = f"{kind}/{ref[1:]}"
            if source_id in osm_ids:
                osm_source_ids.add(source_id)
                if int(version) != elements[source_id].get("version"):
                    newer_local_osm.append({"osm_source_id": source_id, "v01_version": elements[source_id].get("version"), "overture_source_version": int(version)})
    supplemental_geometries = [v01.project_geometry(repaired_polygon(shape(f["geometry"]))) for f in supplemental]
    gba = vectors["south-campus-gba-lod1-height-estimates.geojson"]
    matched, candidates, matched_total = matches_for(buildings, osm_geometries, gba)

    return matched, candidates, matched_total, {
        "osm": {
            "buildings": len(buildings), "ways_relations": dict(Counter(e["type"] for e in buildings)),
            "building_geometry_types": dict(Counter(g.geom_type for g in osm_geometries)),
            "buildings_with_inner_rings": sum(any(p.interiors for p in v01.parts_of(g, "Polygon")) for g in osm_geometries),
            "building_levels_tag_count": sum("building:levels" in e["tags"] for e in buildings),
            "building_height_tag_count": sum("height" in e["tags"] for e in buildings),
            "building_overlaps_at_least_one_m2": poly_pairs,
            "road_objects": len(road_inputs), "road_splines": sum(len(o["paths"]) for o in payload["layers"]["roads"]),
            "road_types": dict(Counter(e["tags"]["highway"] for e in road_inputs)),
            "road_source_tag_counts": {k: sum(k in e["tags"] for e in road_inputs) for k in ("width", "lanes", "layer", "bridge", "tunnel", "covered")},
            "road_building_plan_crossings_at_least_one_m": crossing,
            "water_objects": len(payload["layers"]["water"]),
            "water_source_ids": [o["properties"]["source_id"] for o in payload["layers"]["water"]],
        },
        "overture": {
            "raw_feature_count": len(overture), "repeated_osm_source_rows": len(overture_osm),
            "known_osm_source_ids": len(osm_source_ids), "osm_source_version_differences": newer_local_osm,
            "supplemental_count": len(supplemental), "valid_height_count": sum(isinstance(f["properties"].get("height"), (int, float)) and f["properties"]["height"] > 0 for f in overture),
            "supplemental_osm_overlaps_at_least_one_m2": sum(1 for _ in intersection_pairs(supplemental_geometries, projected)),
        },
        "gba": {"records": len(gba), "footprint_origins": dict(Counter(f["properties"]["footprint_origin"] for f in gba)), "positive_height_records": sum(f["properties"]["estimated_height_m"] > 0 for f in gba)},
        "candidate_work_grids": [candidate_grid(campus, projected, size) for size in (250, 500)],
    }


def blender_read_check(blender, payload, frozen_blend):
    with tempfile.TemporaryDirectory(prefix="sysu-m2-blender-review-") as temp:
        scratch = Path(temp)
        input_json = scratch / "payload.json"
        input_json.write_text(json_repr(payload), encoding="utf-8")
        subprocess.run([
            str(blender), "--background", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
            "--python", str(HERE / "blender_read_probe.py"), "--", str(input_json), str(CALIBRATION), str(frozen_blend), str(scratch),
        ], check=True)
        return tuple(json.loads((scratch / name).read_text(encoding="utf-8")) for name in ("v01-readback.json", "blender-probe.json"))


def audit(blender, output_dir):
    out = output_dir.resolve()
    assert HERE.parents[0] in out.parents or out == HERE.parents[0], "Results must stay below the separate V02 workspace"
    assert not any((out / name).exists() for name in (AUDIT_NAME, MATCH_NAME)), "Choose an unused output directory"
    baseline_hashes = frozen_hashes()
    reference = json.loads((FROZEN / "坐标基准与校验_V01.json").read_text(encoding="utf-8"))
    osm, metadata, vectors, rasters = read_sources(reference)
    payload = v01.prepare()
    for key in ("projected_crs", "origin", "axis", "metres_per_blender_unit", "grid_meridian_convergence_degrees_at_origin"):
        assert payload["reference"][key] == reference[key], key

    rows, pair_count, matched, geometry = inspect_geometry(osm, vectors, payload)
    frozen_blend = FROZEN / "中大南校园_坐标标定_V01.blend"
    readback, sample = blender_read_check(blender, payload, frozen_blend)
    assert readback["layer_object_counts"] == reference["validation"]["layer_object_counts"]
    errors = []
    for point in readback["points"]:
        x, y, _z = point["actual_xyz_m"]
        lon, lat = v01.INVERSE.transform(x + v01.EASTING0, y + v01.NORTHING0)
        errors.append(v01.GEOD.inv(*point["lon_lat"], lon, lat)[2])
    assert len(errors) == 11 and max(errors) < 0.001
    assert len(rows) == 296 and matched == 288 and len(rows) - matched == 8
    assert geometry["overture"]["supplemental_count"] == 166
    assert geometry["osm"]["road_objects"] == 171 and geometry["osm"]["water_objects"] == 6
    assert frozen_hashes() == baseline_hashes, "Frozen project files changed during review"

    match_digest = digest_bytes(json_repr(rows).encode("utf-8"))
    match_data = {
        "status": "reproduced_reference_only_pending_human_review", "algorithm": {
            "area_crs": "CRS84 as used by the V01 comparison", "iou_minimum_inclusive": MIN_IOU,
            "method": "sort by descending IoU then descending source indices and select each OSM and GBA feature once",
        },
        "counts": {"osm": len(rows), "gba": geometry["gba"]["records"], "eligible_pairs": pair_count, "matched": matched, "unknown": len(rows) - matched},
        "source_files": reference["input_files"], "gba_license": metadata["files"]["south-campus-gba-lod1-height-estimates.geojson"]["license"],
        "canonical_records_sha256": match_digest, "records": rows,
    }
    audit_data = {
        "scope": "V01 read-only assessment and in-memory sample, no saved scene",
        "frozen_file_hashes_before_after_agree": True, "frozen_file_sha256": baseline_hashes,
        "software_observed": {"python": sys.version.split()[0], "blender": readback["blender_version"], "numpy": numpy.__version__, "shapely": shapely.__version__, "geos": shapely.geos_version_string, "rasterio": rasterio.__version__, "pyproj": pyproj.__version__, "proj": pyproj.proj_version_str},
        "source_archive_members_verified": metadata["files"],
        "reference": {k: reference[k] for k in ("projected_crs", "origin", "axis", "metres_per_blender_unit", "grid_meridian_convergence_degrees_at_origin", "vertical_preview_reference")},
        "geometry": geometry, "rasters": rasters,
        "v01_readback": readback, "max_xy_roundtrip_error_m": max(errors), "blender_sample": sample,
        "match_records_sha256": match_digest,
    }
    out.mkdir(parents=True, exist_ok=True)
    for name, data in ((MATCH_NAME, match_data), (AUDIT_NAME, audit_data)):
        with (out / name).open("x", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")
    print(json_repr({"files": [str(out / MATCH_NAME), str(out / AUDIT_NAME)], "counts": match_data["counts"], "frozen_files_verified": len(baseline_hashes), "sample_objects": len(sample["sample_objects_reimported"])}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", type=Path, default=v01.DEFAULT_BLENDER)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    arguments = parser.parse_args()
    audit(arguments.blender, arguments.output_dir)
