"""Read the frozen campus inputs and reproduce the B3-A candidate inventory."""

import argparse
import csv
import gzip
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

import networkx as nx
import shapely
from shapely.affinity import translate
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import transform, unary_union

sys.dont_write_bytecode = True
from raster_diagnostics import CANOPY, DEM, WORLDCOVER, GroundGrid, base_trial, raster_summary

HERE = Path(__file__).resolve().parent
V02 = HERE.parent
CALIBRATION = V02.parent
B2 = V02 / "M2-B2"
B21 = V02 / "M2-B2.1复核"
sys.path[:0] = [str(CALIBRATION), str(V02 / "M2审查"), str(B2)]

import prepare_calibration as v01
from audit_m2 import osm_polygon
from registry_input import (DEFAULT_DATABASE, MATCH_PATH, Registry, read_json, read_registry,
                            require, sha256_file, verify_inputs, write_json)

V01_METADATA = CALIBRATION / "V01" / "坐标基准与校验_V01.json"
PLAN = B2 / "results/display_preview.json"
HEIGHT_AUDIT = B2 / "results/height_audit.json"
PAYLOAD = B2 / "results/scene/mesh_payload.json"
BLEND = B2 / "results/scene/B2_建筑样本.blend"
REVIEW = B21 / "几何误差详情.json"
REVIEW_LOCK = B21 / "只读校验.json"
EXTRA_INPUTS = (DEFAULT_DATABASE, PLAN, HEIGHT_AUDIT, PAYLOAD, BLEND, REVIEW, REVIEW_LOCK,
                B2 / "geometry_mesh.py", B2 / "geometry_parameters.json",
                B2 / "results/validation_report.json")
BOUNDARY_MEMBER = "south-campus-osm-boundary.geojson"
AREA_MIN = 1e-6
LENGTH_MIN = 1e-6


def fingerprints():
    return {
        **verify_inputs(),
        **{p.relative_to(CALIBRATION.parent).as_posix(): sha256_file(p) for p in EXTRA_INPUTS},
    }


def load_project():
    reference = read_json(V01_METADATA)
    plan = read_json(PLAN)
    parts, origin, _, pending_overlaps = read_registry()
    require(reference["origin"] == origin == plan["origin"], "V01、B1.1、B2 原点不一致")
    require(reference["projected_crs"] == "EPSG:32649" and reference["metres_per_blender_unit"] == 1,
            "V01 米制或工作 CRS 不一致")
    payload = read_json(PAYLOAD)
    require(payload["source_plan_sha256"] == sha256_file(PLAN), "B2 样本与试显计划指纹不符")
    prior = read_json(REVIEW_LOCK)
    previous_locks = {Path(p).name: h for p, h in prior["source_hashes"].items()}
    for path in (BLEND, PLAN, PAYLOAD, DEFAULT_DATABASE, CALIBRATION.parent / MATCH_PATH):
        require(previous_locks[path.name] == sha256_file(path), f"B2.1 复核后输入变化 {path.name}")
    reviewed = {row["part_id"]: row["geometry_revision"] for row in read_json(REVIEW) if row["passed"]}
    require(reviewed == {row["part_id"]: row["geometry_revision"] for row in payload["objects"]}
            and len(reviewed) == 9, "B2.1 几何复核与样本 ID 或版本不一致")
    audits = {row["part_id"]: row for row in read_json(HEIGHT_AUDIT)["records"]}
    previews = {row["part_id"]: row for row in plan["rows"]}
    require(len(audits) == 288 and len(previews) == 297, "B2 证据基数变化")

    with Registry() as registry:
        db = registry.connection
        issues = [dict(row) for row in db.execute("SELECT * FROM geometry_issues ORDER BY issue_id")]
        relations = [dict(row) for row in db.execute(
            "SELECT * FROM entity_relationships WHERE review_status='pending' ORDER BY relationship_id")]
        approved = {row[0] for row in db.execute("SELECT part_id FROM eligible_generation_representations")}
    records = []
    for part in parts:
        part_id = part.part_id
        selected = part.baseline["selected_evidence_id"] if part.baseline else None
        audit = audits.get(part_id)
        preview = previews[part_id]
        revision = part.revision["geometry_revision_id"] if part.revision else None
        require(revision == preview["geometry_revision_id"] and (audit is None) == (selected is None)
                and (audit is None or audit["geometry_revision_id"] == revision and audit["evidence_id"] == selected),
                f"B2 高度筛查的几何版本或证据归属发生变化 {part_id}")
        risk = []
        if part_id in pending_overlaps:
            risk.append("pending_xy_relationship")
        if part.osm_source_id == "relation/4003088":
            risk.append("courtyard_scope_review")
        risk.extend(issue["issue_kind"] for issue in issues if issue["part_id"] == part_id)
        if not selected and part.geometry is not None:
            risk.append("frozen_height_match_missing")
        if audit and audit["grade"] in {"C", "D"}:
            risk.append("gba_height_review")
        records.append({
            "kind": "building",
            "stable_id": part_id,
            "entity_id": part.entity_id,
            "part_id": part_id,
            "name": "北门东侧围合院楼" if part.osm_source_id == "relation/4003088" else part.name,
            "registry_name": part.name,
            "source_id": part.osm_source_id,
            "source_record_id": part.revision["source_record_id"] if part.revision else None,
            "geometry_revision": revision,
            "geometry": part.geometry,
            "grouping_status": part.grouping_status,
            "measured_relative_height_count": sum(h["height_type"] == "measured_height" for h in part.heights),
            "frozen_gba_evidence_id": selected,
            "gba_grade": audit["grade"] if audit else None,
            "b2_preview_method": preview["display_height_method"],
            "b2_preview_status": preview["display_height_status"],
            "display_approved": part_id in approved or preview["display_approval_id"] is not None,
            "b21_xy_readback_passed": reviewed.get(part_id) == revision and revision is not None,
            "risk_flags": risk,
        })
    with gzip.open(v01.OSM, "rt", encoding="utf-8") as stream:
        elements = json.load(stream)["elements"]
    with ZipFile(v01.PACK) as pack:
        metadata = json.loads(pack.read("sources.json"))["files"]
        for name in (BOUNDARY_MEMBER, DEM, WORLDCOVER, CANOPY):
            require(hashlib.sha256(pack.read(name)).hexdigest() == metadata[name]["sha256"],
                    f"原数据包文件指纹不符 {name}")
        features = json.loads(pack.read(BOUNDARY_MEMBER))["features"]
        boundary = unary_union([shape(f["geometry"]) for f in features])
        rasters = {key: pack.read(key) for key in (DEM, WORLDCOVER, CANOPY)}
    return reference, records, elements, boundary, rasters, metadata, issues, relations


def to_utm(geometry):
    return transform(v01.FORWARD.transform, geometry)


def to_geographic(geometry):
    return transform(v01.INVERSE.transform, geometry)


def positive_parts(geometry, kind):
    pieces = v01.parts_of(geometry, kind)
    return [part for part in pieces if (part.length > LENGTH_MIN if kind == "LineString" else part.area > AREA_MIN)]


def source_vectors(elements, campus_geographic):
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in elements if e["type"] == "node"}
    ways = {e["id"]: e for e in elements if e["type"] == "way"}
    roads, water, openness = [], [], []
    projected_nodes = {}
    for e in elements:
        if e["type"] not in {"way", "relation"}:
            continue
        tags = e.get("tags", {})
        source_id = f'{e["type"]}/{e["id"]}'
        common = {"stable_id": source_id, "source_id": source_id, "source_version": e["version"],
                  "source_record_id": f"SRC/osm_v01/{source_id}", "name": tags.get("name"), "osm_tags": tags}
        if e["type"] == "way" and "highway" in tags:
            ids = e["nodes"]
            road = LineString([nodes[i] for i in ids]).intersection(campus_geographic)
            if segments := [p for p in v01.parts_of(road, "LineString") if p.length > 0]:
                roads.append({
                    **common, "kind": "road", "geometry": to_utm(unary_union(segments)), "node_ids": ids,
                    "v01_campus_line_parts": len(segments),
                    "route_role": "area_boundary" if tags.get("area") == "yes" else "centerline",
                    "grade_tags": grade_tags(tags),
                })
                projected_nodes.update({i: v01.FORWARD.transform(*nodes[i]) for i in ids if i not in projected_nodes})
        water_candidate = tags.get("natural") == "water"
        open_type = open_kind(tags)
        if not water_candidate and not open_type:
            continue
        if e["type"] == "way" and (len(e["nodes"]) < 4 or e["nodes"][0] != e["nodes"][-1]):
            continue
        footprint = osm_polygon(e, nodes, ways)
        if footprint.is_empty:
            continue
        inside = [p for p in v01.parts_of(footprint.intersection(campus_geographic), "Polygon") if p.area > 0]
        if inside:
            feature = {**common, "geometry": to_utm(unary_union(inside))}
            if water_candidate:
                water.append({**feature, "kind": "water", "water_elevation_status": "unknown"})
            else:
                openness.append({**feature, "kind": "open_space", "open_kind": open_type})
    require(len(roads) == 171 and sum(r["v01_campus_line_parts"] for r in roads) == 175 and len(water) == 6,
            "OSM 路网或水面与 V01 层基数不同")
    return roads, water, openness, projected_nodes


def open_kind(tags):
    if tags.get("building") not in (None, "no"):
        return None
    if tags.get("place") == "square" or tags.get("area") == "yes" and tags.get("highway") == "pedestrian":
        return "square"
    if tags.get("landuse") == "grass":
        return "grass"
    if tags.get("natural") == "wood":
        return "wood"
    if tags.get("leisure") in {"park", "pitch", "stadium", "track", "swimming_pool", "sports_centre"}:
        return tags["leisure"]
    return None


def grade_tags(tags):
    result = {key: tags[key] for key in ("bridge", "tunnel", "layer", "level", "covered", "indoor", "location")
              if key in tags}
    if tags["highway"] == "steps":
        result["steps"] = True
    return result


def road_graph(roads, scope, projected_nodes):
    graph = nx.MultiGraph()
    for road in roads:
        if road["route_role"] != "centerline":
            continue
        ids = road["node_ids"]
        road_id = road["stable_id"]
        for index, (start_id, end_id) in enumerate(zip(ids, ids[1:])):
            start, end = projected_nodes[start_id], projected_nodes[end_id]
            if start == end:
                continue
            segment = LineString([start, end])
            for piece, line in enumerate(positive_parts(segment.intersection(scope), "LineString")):
                ends = []
                for role, coord in enumerate((line.coords[0], line.coords[-1])):
                    original_id = next((i for i, xy in ((start_id, start), (end_id, end))
                                        if math.dist(coord, xy) < 1e-5), None)
                    ends.append(("osm", original_id) if original_id is not None
                                else ("cut", road_id, index, piece, role))
                graph.add_edge(*ends, length_m=line.length, way_id=road_id)
    require({e["way_id"] for _, _, e in graph.edges(data=True)}
            == {r["stable_id"] for r in roads if r["route_role"] == "centerline"},
            "路网共享节点分析未覆盖候选中心线")
    sizes = sorted((sum(d["length_m"] for _, _, d in graph.subgraph(c).edges(data=True))
                    for c in nx.connected_components(graph)), reverse=True)
    return {
        "connected_components": len(sizes),
        "nodes": graph.number_of_nodes(),
        "segments_between_nodes": graph.number_of_edges(),
        "nodes_degree_3_or_more": sum(degree >= 3 for _, degree in graph.degree()),
        "component_lengths_m": sizes,
        "largest_component_pct_of_length": 100 * sizes[0] / sum(sizes) if sizes else 0,
    }


def clip_features(features, scope, metric):
    selected = []
    for row in features:
        if row["geometry"] is None or not row["geometry"].intersects(scope):
            continue
        clipped = row["geometry"].intersection(scope)
        pieces = positive_parts(clipped, "LineString" if metric == "length" else "Polygon")
        if not pieces:
            continue
        inside = unary_union(pieces)
        clipped_value = getattr(inside, metric)
        full_value = getattr(row["geometry"], metric)
        selected.append({
            **row, "geometry_in_scope": inside,
            f"in_scope_{metric}_{'m' if metric == 'length' else 'm2'}": clipped_value,
            "in_scope_fraction": min(1.0, clipped_value / full_value),
            "crosses_region_edge": clipped_value < full_value - 1e-4,
        })
    return selected


def overlap_review(buildings, scope):
    shapes = [r["geometry_in_scope"] for r in buildings]
    lookup = shapely.STRtree(shapes)
    result = []
    for index, (building, geometry) in enumerate(zip(buildings, shapes)):
        for other in sorted(i for i in lookup.query(geometry) if i > index):
            area = geometry.intersection(shapes[other]).area
            if area >= 1.0:
                result.append({"part_ids": [building["part_id"], buildings[other]["part_id"]], "in_scope_m2": area})
    return sorted(result, key=lambda row: -row["in_scope_m2"])


def position_issues(issues, buildings, selected_part_ids, scope):
    entities = {b["part_id"]: b["entity_id"] for b in buildings}
    result = []
    for row in issues:
        if row["issue_status"] != "open":
            continue
        location = None
        if row["locator_lon"] is not None and row["locator_lat"] is not None:
            location = to_utm(Point(row["locator_lon"], row["locator_lat"]))
        if row["part_id"] in selected_part_ids or location is not None and scope.covers(location):
            result.append({**row, "geometry": location, "entity_id": row["entity_id"] or entities.get(row["part_id"])})
    return result


def positive_width_tag(value):
    return bool(value and (match := re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(?:m)?\s*", value))
                and float(match[1]) > 0)


def shoreline_context(water, buildings, centerlines, grid, radius):
    geometry = water["geometry"]
    masked_water = water["geometry_in_scope"]
    return {
        **grid.measure(geometry, radius),
        "water_elevation_status": "unknown",
        "status": "diagnostic_only",
        "building_overlap_in_scope": [
            {"part_id": b["part_id"], "area_m2": overlap}
            for b in buildings if (overlap := b["geometry_in_scope"].intersection(masked_water).area) >= 1
        ],
        "road_overlay_in_scope": [
            {"way_id": r["stable_id"], "length_m": inside, "grade_tags": r["grade_tags"]}
            for r in centerlines if (inside := r["geometry_in_scope"].intersection(masked_water).length) >= .1
        ],
    }


def summarize(region, campus, origin, buildings, roads, water, openness, issues, relations, rasters, grid, nodes, policy):
    local = Polygon(region["local_vertices"])
    nominal = translate(local, xoff=origin["easting_m"], yoff=origin["northing_m"])
    scope = nominal.intersection(campus).normalize()
    require(scope.is_valid and scope.geom_type == "Polygon" and scope.area > 0, f"候选区不连续 {region['id']}")
    selected_buildings = clip_features(buildings, scope, "area")
    selected_roads = clip_features(roads, scope, "length")
    selected_water = clip_features(water, scope, "area")
    selected_open = clip_features(openness, scope, "area")
    selected_ids = {b["part_id"] for b in selected_buildings}
    relevant_issues = position_issues(issues, buildings, selected_ids, scope)
    part_ids = selected_ids | {i["part_id"] for i in relevant_issues}
    raster = {
        "fabdem": raster_summary(rasters[DEM], scope, "values"),
        "worldcover": raster_summary(rasters[WORLDCOVER], scope, "classes"),
        "canopy": raster_summary(rasters[CANOPY], scope, "values", policy["canopy_preview_thresholds_m"]),
    }
    base = {b["part_id"]: {
        "geometry_revision": b["geometry_revision"],
        **base_trial(grid, b["geometry"], policy["base_sampling"])
    } for b in selected_buildings}
    centerlines = [r for r in selected_roads if r["route_role"] == "centerline"]
    shore = {w["stable_id"]: shoreline_context(w, selected_buildings, centerlines, grid,
                                              policy["base_sampling"]["outer_radius_m"]) for w in selected_water}
    grades = {r["stable_id"]: r["grade_tags"] for r in centerlines if r["grade_tags"]}
    real_road_length = sum(r["in_scope_length_m"] for r in centerlines)
    connectivity = road_graph(selected_roads, scope, nodes)
    require(math.isclose(sum(connectivity["component_lengths_m"]), real_road_length, abs_tol=.01),
            f"中心线与共享节点图裁切长度不一致 {region['id']}")
    entities = sorted({r["entity_id"] for r in selected_buildings})
    active_areas = [r["geometry_in_scope"] for r in selected_open if r["open_kind"] != "wood"]
    geo_scope = to_geographic(scope)
    xmin, ymin, xmax, ymax = scope.bounds
    gha = scope.area / 10000
    stat = {
        "id": region["id"], "name": region["name"], "focus": region["focus"],
        "analysis_bounds_crs84_lonlat": list(geo_scope.bounds), "analysis_bounds_epsg32649_en_m": list(scope.bounds),
        "analysis_bounds_local_xy_m": [xmin - origin["easting_m"], ymin - origin["northing_m"],
                                       xmax - origin["easting_m"], ymax - origin["northing_m"]],
        "span_east_north_m": [xmax - xmin, ymax - ymin],
        "area_m2": scope.area,
        "buildings": {
            "part_count": len(selected_buildings), "entity_count": len(entities),
            "draft_entity_ids": entities, "parts_per_hectare": len(selected_buildings) / gha,
            "footprint_union_pct": 100 * unary_union([b["geometry_in_scope"] for b in selected_buildings]).area / scope.area,
            "part_ids": sorted(b["part_id"] for b in selected_buildings),
            "cross_boundary_part_ids": sorted(b["part_id"] for b in selected_buildings if b["crosses_region_edge"]),
            "frozen_gba_count": sum(b["frozen_gba_evidence_id"] is not None for b in selected_buildings),
            "gba_a_b_count": sum(b["gba_grade"] in {"A", "B"} for b in selected_buildings),
            "gba_grades": dict(Counter(b["gba_grade"] or "unmatched" for b in selected_buildings)),
            "relative_height_measured_parts": sum(b["measured_relative_height_count"] > 0 for b in selected_buildings),
            "approved_display_parts": sum(b["display_approved"] for b in selected_buildings),
            "b2_preview_methods": dict(Counter(b["b2_preview_method"] for b in selected_buildings)),
            "b21_xy_passed_ids": sorted(b["part_id"] for b in selected_buildings if b["b21_xy_readback_passed"]),
            "unmatched_ids": [b["part_id"] for b in selected_buildings if not b["frozen_gba_evidence_id"]],
            "issues": [{k: v for k, v in issue.items() if k != "geometry"} for issue in relevant_issues],
            "pending_relationships": [
                row for row in relations
                if part_ids.intersection({row["subject_part_id"], row["object_part_id"]})
                or set(entities).intersection({row["subject_entity_id"], row["object_entity_id"]})
            ],
            "overlap_pairs_at_least_1_m2": overlap_review(selected_buildings, scope),
        },
        "roads": {
            "v01_way_count": len(selected_roads), "centerline_way_count": len(centerlines),
            "way_ids": sorted(r["stable_id"] for r in selected_roads),
            "area_boundary_ids": sorted(r["stable_id"] for r in selected_roads if r["route_role"] == "area_boundary"),
            "centerline_length_m": real_road_length,
            "centerline_highway_counts": dict(Counter(r["osm_tags"]["highway"] for r in centerlines)),
            "positive_numeric_width_tag_count": sum(positive_width_tag(r["osm_tags"].get("width")) for r in centerlines),
            "grade_tags_by_way": grades,
            "shared_node_connectivity": connectivity,
        },
        "water": {
            "count": len(selected_water),
            "water_ids": sorted(w["stable_id"] for w in selected_water),
            "area_in_scope_m2": sum(w["in_scope_area_m2"] for w in selected_water),
            "waterbodies": [{"id": r["stable_id"], "name": r["name"], "area_in_scope_m2": r["in_scope_area_m2"],
                             "in_scope_fraction": r["in_scope_fraction"]} for r in selected_water],
        },
        "open_space": {
            "count_excluding_wood": len(active_areas),
            "union_area_m2_excluding_wood": unary_union(active_areas).area,
            "surface_ids": sorted(r["stable_id"] for r in selected_open),
            "kind_counts": dict(Counter(r["open_kind"] for r in selected_open)),
        },
        "raster": raster,
        "display_base_trial": {
            "parts_sampled": len(base),
            "passes_proposed_thresholds": sum(v["passing_radius_m"] is not None for v in base.values()),
            "fewer_than_minimum_outer_pixels": sum(
                v["outer"]["valid_native_pixels"] < policy["base_sampling"]["min_valid_native_pixels"] for v in base.values()),
            "status": "diagnostic_only",
        },
    }
    features = [
        {"kind": "analysis_scope", "stable_id": region["id"], "geometry": scope, "name": region["name"]},
        {"kind": "layout_boundary", "stable_id": f'{region["id"]}/layout', "geometry": nominal},
        {"kind": "campus_boundary", "stable_id": f"way/{v01.BOUNDARY_ID}", "geometry": campus},
        *selected_buildings, *selected_roads, *selected_water, *selected_open,
        *({"kind": "geometry_issue", "stable_id": r["issue_id"], **r} for r in relevant_issues),
    ]
    return stat, features, {"building_base": base, "perimeter_ground_near_water": shore}


def export_geojson(features, region_id):
    result = {"type": "FeatureCollection", "name": region_id, "features": []}
    for row in features:
        geometry = row["geometry_in_scope"] if row["kind"] == "road" else row["geometry"]
        result["features"].append({
            "type": "Feature", "id": f'{row["kind"]}/{row["stable_id"]}',
            "geometry": mapping(to_geographic(geometry)) if geometry is not None else None,
            "properties": {k: v for k, v in row.items() if k not in {"geometry", "geometry_in_scope"}},
        })
    return result


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def write_outputs(output, stats, inputs, feature_sets, diagnostics, metadata):
    output.mkdir(parents=True, exist_ok=True)
    (output / "gis").mkdir(exist_ok=True)
    write_json(output / "候选区域指标.json", stats)
    write_json(output / "垂直采样诊断.json", {"status": "display_only_no_assignment", "by_region": diagnostics})
    write_json(output / "只读输入校验.json", inputs)
    write_json(output / "数据来源.json", {
        "osm": {"snapshot": v01.OSM.name, "source": v01.OSM_URL, "attribution": "© OpenStreetMap contributors",
                "license": "ODbL 1.0", "campus_boundary_osm_id": f"way/{v01.BOUNDARY_ID}"},
        "archive": v01.PACK.name,
        "members": {key: metadata[key] for key in (BOUNDARY_MEMBER, DEM, WORLDCOVER, CANOPY)},
        "building_registry": DEFAULT_DATABASE.name,
        "height_preview": PLAN.name,
        "geometry_review": REVIEW.name,
    })
    id_rows = []
    for region_id, features in feature_sets.items():
        write_json(output / "gis" / f"{region_id}.geojson", export_geojson(features, region_id))
        for row in features:
            if row["kind"] in {"analysis_scope", "layout_boundary", "campus_boundary"}:
                continue
            id_rows.append((region_id, row["kind"], row["stable_id"], row.get("entity_id"), row.get("part_id"),
                            row.get("source_id"), row.get("source_record_id"), row.get("geometry_revision"),
                            row.get("name"), row.get("b21_xy_readback_passed"), row.get("gba_grade"),
                            row.get("b2_preview_method"), row.get("in_scope_fraction"),
                            "|".join(row.get("risk_flags", [])), row.get("issue_status")))
    write_csv(output / "候选区域对象ID.csv", [
        "候选区", "类型", "稳定ID", "实体ID", "部件ID", "原OSM ID", "来源记录ID", "几何版本", "标签",
        "B2.1 XY回读通过", "GBA等级", "B2显示方法", "范围内比例", "风险", "问题状态",
    ], id_rows)
    flattened = []
    for s in stats["candidates"]:
        b, r, w, g = s["buildings"], s["roads"], s["water"], s["raster"]
        z = g["fabdem"]["numeric_summary_m"]
        flattened.append([s["id"], s["name"], round(s["area_m2"] / 10000, 2),
                          *map(lambda x: round(x, 2), s["span_east_north_m"]),
                          b["entity_count"], b["part_count"], round(b["parts_per_hectare"], 2),
                          round(b["footprint_union_pct"], 2), b["frozen_gba_count"], b["gba_a_b_count"],
                          b["relative_height_measured_parts"], b["approved_display_parts"], len(b["b21_xy_passed_ids"]),
                          r["v01_way_count"], r["centerline_way_count"], round(r["centerline_length_m"], 2),
                          r["shared_node_connectivity"]["connected_components"],
                          round(r["shared_node_connectivity"]["largest_component_pct_of_length"], 2),
                          w["count"], round(w["area_in_scope_m2"], 2), round(s["open_space"]["union_area_m2_excluding_wood"], 2),
                          round(g["worldcover"]["classes"]["10"]["pct_of_valid_centers"], 2),
                          round(g["canopy"]["at_least_2m"]["pct_of_valid_centers"], 2),
                          round(g["canopy"]["at_least_5m"]["pct_of_valid_centers"], 2),
                          g["fabdem"]["valid_numeric_pixels"], round(z["min"], 2), round(z["median"], 2),
                          round(z["max"], 2), s["display_base_trial"]["passes_proposed_thresholds"]])
    write_csv(output / "候选区域统计.csv", [
        "候选区", "名称", "面积ha", "东西跨度m", "南北跨度m", "草案建筑实体数", "轮廓部件数", "部件每公顷",
        "轮廓覆盖率%", "冻结GBA数", "A或B候选数", "实测相对高度部件数", "显示批准数", "B2.1回读样件",
        "V01道路ID数", "实际中心线ID数", "中心线长度m", "路网连通分量数", "最大分量长度占比%",
        "水体数", "水域面积m2", "开放空间去重面积m2", "WorldCover树木%", "树冠像元≥2m%", "树冠像元≥5m%",
        "FABDEM原始像元数", "FABDEM最低m", "FABDEM中位m", "FABDEM最高m", "通过显示基底试算筛查部件数",
    ], flattened)


def main(output):
    before = fingerprints()
    config = read_json(HERE / "候选区配置.json")
    policy = read_json(HERE / "显示集成参数草案.json")
    reference, buildings, elements, campus_geo, rasters, metadata, issues, relations = load_project()
    campus = to_utm(campus_geo)
    roads, water, openness, nodes = source_vectors(elements, campus_geo)
    grid = GroundGrid.load(rasters[DEM], campus,
                           unary_union([r["geometry"] for r in buildings if r["geometry"] is not None]),
                           unary_union([w["geometry"] for w in water]))
    origin = reference["origin"]
    stats, features, diagnostics = [], {}, {}
    for candidate in config["candidates"]:
        summary, geometry_set, trials = summarize(candidate, campus, origin, buildings, roads, water, openness,
                                                  issues, relations, rasters, grid, nodes, policy)
        stats.append(summary)
        features[candidate["id"]] = geometry_set
        diagnostics[candidate["id"]] = trials
    require(len(stats) == 3 and len(features) == 3 and all(s["water"]["count"] for s in stats)
            and config["selected_region_id"] is None and policy["active_display_profile"] is None,
            "样板区仅有三个待审候选，当前没有启用显示配置")
    after = fingerprints()
    require(before == after, "冻结输入发生变化")
    write_outputs(output, {"status": config["selection_status"], "selected_region_id": None,
                           "horizontal_crs": reference["projected_crs"], "v01_origin": origin,
                           "global_frozen_counts": {"building_footprints": 296, "gba_matches": 288,
                                                    "road_way_ids": 171, "water_footprints": 6},
                           "candidates": stats},
                  {"initial_and_final_match": True, "frozen_files_sha256": after}, features, diagnostics, metadata)
    print("wrote three candidate inventories and native DEM diagnostics")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    main(parser.parse_args().output)
