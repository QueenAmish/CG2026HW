"""Reopen the archived B3-B1 prototype and prepare isolated grounding experiments."""

import argparse
import csv
import gzip
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from time import perf_counter
from zipfile import ZipFile

import numpy as np
from pyproj import Transformer
from rasterio.io import MemoryFile
from shapely import intersects_xy
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V02 = HERE.parent
B3B1 = V02 / "M2-B3-B1"
PROJECT = V02.parents[1]
DECISION = V02 / "样板区选区决策.json"
ARCHIVE = V02 / "M2-B3-B1_园东湖亲新广场_交付包.zip"
DEFAULT_BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
sys.path.insert(0, str(B3B1))
from prepare_prototype import (B3A, DEM, gis_seed, local_xy, load_project, protected_inputs, read_json, require,
                               sha256_file, source_vectors, to_utm, write_json)
from raster_diagnostics import GroundGrid, base_trial, exterior_support
from site_geometry import building_contact
from terrain_surface import HeightField, mesh_on_ground, parts

from contact_geometry import closed_solid, footprint_projection, platform_surfaces, profile, volume_under_plane

PRIOR_NAME = "B3-B1_园东湖亲新广场_垂直原型.blend"
PRIOR_PREFIX = B3B1.relative_to(PROJECT).as_posix()
PRIOR_DOCUMENTS = ("基底试显配置.json", "高程采样及异常.json", "Blender回读校验.json", "原型自动化验收.json", PRIOR_NAME)


def freeze_check():
    return {
        **protected_inputs(),
        **{p.relative_to(PROJECT).as_posix(): sha256_file(p) for p in (ARCHIVE, *(B3B1 / n for n in PRIOR_DOCUMENTS))},
    }


def read_archived_prototype(blender):
    temp_base = Path(gettempdir()).resolve(strict=True)
    with ZipFile(ARCHIVE) as archive, TemporaryDirectory(prefix="sysu-b3b11-review-", dir=temp_base) as scratch:
        root = Path(scratch).resolve(strict=True)
        require(root.parent == temp_base and root.name.startswith("sysu-b3b11-review-"), "解包校验目录异常")
        names = archive.namelist()
        require(len(names) == len(set(names)) and archive.testzip() is None, "上一轮交付 ZIP 完整性校验失败")
        manifest_lines = archive.read("文件校验清单.sha256").decode("utf-8").splitlines()
        checksums = {line.split("  ", 1)[1]: line.split("  ", 1)[0] for line in manifest_lines}
        for name, digest in checksums.items():
            require(hashlib.sha256(archive.read(name)).hexdigest() == digest, f"上轮 ZIP 内 SHA-256 错误 {name}")
        for name in names:
            require((root / name).resolve().is_relative_to(root), "交付包存在越界路径")
        for name in PRIOR_DOCUMENTS:
            require(checksums[f"{PRIOR_PREFIX}/{name}"] == sha256_file(B3B1 / name), f"原型与交付包副本不一致 {name}")
        archive.extractall(root)
        prior = root / PRIOR_PREFIX
        original_readback = read_json(prior / "Blender回读校验.json")
        subprocess.run([str(blender), "--background", "--factory-startup", "--disable-autoexec",
                        "--python-exit-code", "1", "--python", str(prior / "blender_prototype.py"),
                        "--", "verify", str(prior)], cwd=prior, check=True)
        reopened = read_json(prior / "Blender回读校验.json")
        require(reopened["building"] == original_readback["building"] and reopened["status"] == "passed",
                "解包后实际打开的建筑底面与原报告不一致")
        base = read_json(prior / "基底试显配置.json")
        with gzip.open(prior / "数据" / "场景几何与映射.json.gz", "rt", encoding="utf-8") as source:
            payload = json.load(source)
        record = {
            "archive": ARCHIVE.name, "archive_sha256": sha256_file(ARCHIVE), "archive_entries": len(names),
            "entry_checksums_verified": len(checksums), "blender_reopened_from_extracted_copy": reopened["blender"],
            "objects_reopened": len(reopened["objects"]), "original_matches_current_prototype": True,
        }
    return base, payload, reopened["building"], record


def sampling_inventory(grid, buildings, site, policy, region_id):
    pixel_centres = {tuple(map(int, index)): (xy, float(h)) for index, xy, h in zip(grid.row_col, grid.xy, grid.height, strict=True)}
    baseline = read_json(B3A / "垂直采样诊断.json")["by_region"][region_id]["building_base"]
    result = []
    used = set()
    for part in buildings:
        key = part["part_id"]
        item = site.get(("building", key))
        if not item:
            continue
        trial = base_trial(grid, part["geometry"], policy)
        require({"geometry_revision": part["geometry_revision"], **trial} == baseline[key],
                f"外围样本复算与冻结 B3A-01 对照不符 {key}")
        used.add(key)
        anchor = exterior_support(part["geometry"]).centroid
        for ring in (trial["inner"], trial["outer"]):
            raw = []
            for r, c in ring["valid_indices_row_col_0_based"]:
                (e, n), h = pixel_centres[(r, c)]
                quadrant = ("N" if n >= anchor.y else "S") + ("E" if e >= anchor.x else "W")
                raw.append({"row": r, "col": c, "E_m": float(e), "N_m": float(n), "H_EGM2008_m": h, "quadrant": quadrant})
            ring["valid_source_pixels"] = raw
            ring["quadrants"] = sorted({p["quadrant"] for p in raw})
            require(len(ring["quadrants"]) == ring["quadrants_occupied"], "外围采样的象限标签数不一致")
        result.append({
            "part_id": key, "entity_id": part["entity_id"], "osm_source_id": part["source_id"],
            "geometry_revision": part["geometry_revision"], "name": part["name"],
            "crosses_region_edge": item["crosses_region_edge"], "risk_flags": part["risk_flags"],
            "true_base_H_m": None, "active_display_base_H_m": None,
            "sampling_screen": "passes_perimeter_screen" if trial["passing_radius_m"] else "hold_due_to_insufficient_or_inconsistent_support",
            "sampling": trial,
        })
    require(len(result) == 37 and used == set(baseline), "样板区 37 个已登记部件未全部入表")
    return sorted(result, key=lambda row: row["part_id"])


def inventory_summary(rows):
    outer = [r["sampling"]["outer"]["valid_native_pixels"] for r in rows]
    return {
        "parts": len(rows), "passing_parts": sum(r["sampling"]["passing_radius_m"] is not None for r in rows),
        "held_parts": sum(r["sampling"]["passing_radius_m"] is None for r in rows),
        "with_no_valid_35m_pixel": sum(r["sampling"]["inner"]["valid_native_pixels"] == 0 for r in rows),
        "with_no_valid_60m_pixel": sum(count == 0 for count in outer),
        "with_fewer_than_5_valid_60m_pixels": sum(count < 5 for count in outer),
        "cross_boundary_parts": sum(r["crosses_region_edge"] for r in rows),
        "active_display_base_records": 0,
    }


def write_inventory(output, rows, policy, summary):
    write_json(output / "37个部件基底分析.json", {"region_id": "B3A-01", "source": DEM, "vertical_datum": "EGM2008",
                                                "sampling_policy": policy, "summary": summary, "parts": rows})
    with (output / "37个部件基底分析.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        csv_out = csv.writer(stream)
        stat_keys = ["min", "q1", "median", "q3", "max", "iqr"]
        base_cols = ["part_id", "geometry_revision", "entity_id", "osm_source_id", "名称", "跨区"]
        for radius in (35, 60):
            base_cols += [f"{radius}m有效原像元", f"{radius}m象限数", f"{radius}m象限",
                          *(f"{radius}m_{name}_EGM2008_m" for name in stat_keys)]
        csv_out.writerow(base_cols + ["双环中位差m", "过筛半径m", "筛查状态", "异常与待审标记", "真实基底H_m", "生效显示基底H_m"])
        for row in rows:
            trial = row["sampling"]
            values = [row[k] for k in ("part_id", "geometry_revision", "entity_id", "osm_source_id", "name", "crosses_region_edge")]
            for ring in (trial["inner"], trial["outer"]):
                stat = ring["sample_egm2008_m"] or {}
                values += [ring["valid_native_pixels"], ring["quadrants_occupied"], "|".join(ring["quadrants"]),
                           *(stat.get(k) for k in stat_keys)]
            csv_out.writerow(values + [trial["absolute_median_difference_m"], trial["passing_radius_m"], row["sampling_screen"],
                                       "|".join(row["risk_flags"]), row["true_base_H_m"], row["active_display_base_H_m"]])


def raw_contact_cells(content, field, outline, origin):
    with MemoryFile(content) as memory, memory.open() as raster:
        proj = Transformer.from_crs(raster.crs, 32649, always_xy=True)
        out = []
        for (r, c, h), (x, y, _) in zip(field.raw, field.nodes, strict=True):
            col, row = int(c), int(r)
            corners = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                e, n = proj.transform(*(raster.transform * (col + u, row + v)))
                corners.append((e - origin["easting_m"], n - origin["northing_m"]))
            size = Polygon(corners).intersection(outline).area
            if size > 1e-6:
                out.append({"row": row, "col": col, "H_EGM2008_m": float(h), "center_xy_local_m": [x, y],
                            "pixel_corners_local_xy_m": corners,
                            "center_inside_footprint": outline.covers(Point(x, y)),
                            "center_distance_to_outline_m": outline.distance(Point(x, y)), "overlap_area_m2": size,
                            "overlap_pct_of_footprint": 100 * size / outline.area})
        return out


def opposite_diagonal(field):
    x0, y0, nx, ny = field.meta["native_window_col_row_width_height"]
    faces = []
    for row in range(y0, y0 + ny - 1):
        for col in range(x0, x0 + nx - 1):
            a, b, c, d = [field.original.get((row + dr, col + dc), -1) for dr, dc in ((0, 0), (1, 0), (1, 1), (0, 1))]
            faces.extend(f for f in ((a, b, d), (b, c, d)) if min(f) >= 0)
    return HeightField(field.nodes, field.raw, faces, field.meta)


def compare_interpolations(content, field, footprint, origin, base, interval):
    xmin, ymin, xmax, ymax = footprint.bounds
    x, y = np.meshgrid(np.arange(xmin + interval / 2, xmax, interval), np.arange(ymin + interval / 2, ymax, interval))
    covered = intersects_xy(footprint, x, y)
    original_extrema = field.sample_footprint(footprint)
    alternative = opposite_diagonal(field)
    alternative_extrema = alternative.sample_footprint(footprint)
    positions = np.vstack((np.column_stack([x[covered], y[covered]]),
                           np.asarray(original_extrema + alternative_extrema)[:, :2]))
    with MemoryFile(content) as memory, memory.open() as raster:
        piv = Transformer.from_crs(32649, raster.crs, always_xy=True)
        lon, lat = piv.transform(positions[:, 0] + origin["easting_m"], positions[:, 1] + origin["northing_m"])
        cols, rows = ~raster.transform * (lon, lat)
        u, v = cols - .5, rows - .5
        i, j = np.floor(v).astype(int), np.floor(u).astype(int)
        h = raster.read(1).astype(float)
        fx, fy = u - j, v - i
        bilinear = ((1 - fx) * (1 - fy) * h[i, j] + (1 - fx) * fy * h[i + 1, j]
                    + fx * (1 - fy) * h[i, j + 1] + fx * fy * h[i + 1, j + 1]) - field.meta["h0_display_m"]

    z0 = np.asarray([field.z_mapping(xy)[0] for xy in positions])
    z1 = np.asarray([alternative.z_mapping(xy)[0] for xy in positions])
    comparison = {}
    for name, estimate, extrema in (("frozen_NW_SE", z0, original_extrema),
                                    ("other_diagonal_NE_SW", z1, alternative_extrema), ("native_bilinear", bilinear, None)):
        measures = np.asarray(extrema)[:, 2] if extrema else estimate
        comparison[name] = {
            "ground_z_min_max_m": [float(measures.min()), float(measures.max())],
            "flat_underside_clearance_min_max_m": [float(base - measures.max()), float(base - measures.min())],
            "max_sampled_difference_from_frozen_surface_m": float(np.max(np.abs(estimate - z0))),
            "extrema_basis": "exact_triangle_footprint_intersection" if extrema else "sampling_grid_and_facet_vertices",
        }
    return {"test_points": len(positions), "interior_grid_interval_m": interval, "surfaces": comparison}


def slope_metrics(field, footprint, ring):
    coords = np.asarray([[p["E_m"], p["N_m"]] for p in ring["valid_source_pixels"]])
    values = np.asarray([p["H_EGM2008_m"] for p in ring["valid_source_pixels"]])
    design = np.column_stack([np.ones(len(coords)), coords - coords.mean(axis=0)])
    coefficients = np.linalg.lstsq(design, values, rcond=None)[0]
    rmse = float(np.sqrt(np.mean((design @ coefficients - values) ** 2)))
    magnitude = float(np.linalg.norm(coefficients[1:]))
    facets = []
    for index in field.tree.query(footprint, predicate="intersects"):
        plane = field.regions[index]
        if plane.intersection(footprint).area < 1e-7:
            continue
        p = field.nodes[field.faces[index]]
        gradient = np.linalg.solve(p[1:, :2] - p[0, :2], p[1:, 2] - p[0, 2])
        facets.append(float(np.linalg.norm(gradient) * 100))
    return {
        "perimeter_plane_slope_percent": magnitude * 100,
        "perimeter_plane_slope_deg": math.degrees(math.atan(magnitude)),
        "perimeter_plane_fit_rmse_m": rmse,
        "perimeter_plane_fit_r2": 1 - rmse ** 2 / float(np.var(values)),
        "interpolated_facets_under_footprint_slope_percent_min_max": [min(facets), max(facets)],
        "status": "terrain_indicator_only",
    }


def span_check(outer, site, part_id):
    impacts = []
    for (kind, key), item in site.items():
        if (kind not in {"building", "road", "water", "open_space"} or key == part_id or
                kind == "open_space" and item.get("open_kind") == "sports_centre"):
            continue
        proximity = item["geometry"].distance(outer)
        if proximity <= 12:
            impacts.append({"kind": kind, "id": key, "boundary_distance_to_display_area_m": proximity,
                            "source_plan_intersects_display_area": item["geometry"].intersects(outer)})
    require(not any(hit["source_plan_intersects_display_area"] for hit in impacts), "平台对照与登记的相邻设施发生平面冲突")
    return sorted(impacts, key=lambda p: p["boundary_distance_to_display_area_m"])


def variant_object(stable_id, name, layer, color, mesh, props):
    return {"stable_id": stable_id, "name": name, "layer": layer, "color": color, "mesh": mesh,
            "provenance": props}


def build_variants(cfg, outline, field, body, context, site):
    base = body["location"][2]
    top = base + body["properties"]["display_height_m"]
    part_id = cfg["part_id"]
    source = {
        "part_id": part_id, "geometry_revision": cfg["geometry_revision"],
        "source_record_ids": body["properties"]["source_record_ids"],
        "height_evidence_ids": body["properties"]["height_evidence_ids"],
        "vertical_datum": cfg["vertical_datum"], "h0_display_m": cfg["h0_display_m"],
        "review_status": "isolated_experiment_not_approved",
    }
    body_mesh = {k: body[k] for k in ("vertices", "edges", "faces", "location")}
    common_body = variant_object(f"{part_id}/frozen-body", "000128 · 水平主体", "Building_Body", "#a06543", body_mesh,
                                 source | {"display_base_z_m": base, "relative_height_preview_m": top - base})
    terrain = mesh_on_ground(field, [context])
    terrain_obj = variant_object("FABDEM/display-context", "原 B3 显示地形", "Terrain_Display", "#d9e0d5", terrain,
                                 {"data_source": DEM, "method": "B3 frozen triangulation"})
    common_input_surface = mesh_on_ground(field, [outline])
    edge_match = footprint_projection(body_mesh).symmetric_difference(outline).area
    require(edge_match < 1e-6, "当前主体 Mesh 的原 XY 与登记几何不符")
    shared = [terrain_obj, common_body]
    strategies = {"REF": shared}
    tests = {}
    start = perf_counter()
    foundation = closed_solid(common_input_surface, base)
    support = variant_object(f"{part_id}/A/foundation", "A · 独立基础体", "Foundation_Display", "#467f89", foundation,
                             source | {"data_source": DEM, "display_role": "unmeasured_hypothetical_foundation"})
    strategies["A"] = [*shared, support]
    tests["A"] = {
        "body_xy_and_z_preserved": True, "foundation_vertices": len(foundation["vertices"]),
        "foundation_faces": len(foundation["faces"]), "support_area_m2": outline.area,
        "foundation_display_volume_m3": volume_under_plane(common_input_surface, base),
        "foundation_thickness_min_max_m": [base - max(v[2] for v in common_input_surface["vertices"]),
                                             base - min(v[2] for v in common_input_surface["vertices"])],
        "effective_support_clearance_m": 0.0, "effective_support_burial_m": 0.0,
        "foundation_top_interface_z_m": base, "kernel_seconds": perf_counter() - start,
    }
    start = perf_counter()
    conformed = closed_solid(common_input_surface, top)
    object_b = variant_object(f"{part_id}/B/conformed-body", "B · 可变底面试体", "Building_Diagnostic", "#a06543",
                              conformed, source | {"data_source": DEM, "display_role": "diagnostic_only", "roof_display_z_m": top})
    strategies["B"] = [terrain_obj, object_b]
    tests["B"] = {
        "underface_z_min_max_m": [min(v[2] for v in common_input_surface["vertices"]),
                                  max(v[2] for v in common_input_surface["vertices"])],
        "relative_roof_minus_underface_min_max_m": [top - max(v[2] for v in common_input_surface["vertices"]),
                                                     top - min(v[2] for v in common_input_surface["vertices"])],
        "diagnostic_body_vertices": len(conformed["vertices"]), "diagnostic_body_faces": len(conformed["faces"]),
        "roof_z_preserved": True, "effective_support_clearance_m": 0.0, "effective_support_burial_m": 0.0,
        "kernel_seconds": perf_counter() - start,
    }
    start = perf_counter()
    platform, ramp, outside, inner, outer, metrics = platform_surfaces(field, outline, context, base, cfg["platform"])
    proximity = span_check(outer, site, part_id)
    support_status = source | {"data_source": DEM, "display_role": "unmeasured_site_treatment", "algorithm_version": 1}
    strategies["C"] = [
        common_body,
        variant_object("FABDEM/C/outside", "C · 原地形外域", "Terrain_Display", "#d9e0d5", outside, terrain_obj["provenance"]),
        variant_object(f"{part_id}/C/platform", "C · 水平平台", "Site_Platform_Display", "#aebf99", platform, support_status),
        variant_object(f"{part_id}/C/transition", "C · 过渡坡面", "Site_Transition_Display", "#bac99e", ramp, support_status),
    ]
    tests["C"] = {
        **metrics, "body_xy_and_z_preserved": True, "flat_pad_vertices": len(platform["vertices"]),
        "flat_pad_faces": len(platform["faces"]), "outside_faces": len(outside["faces"]), "neighbor_checks": proximity,
        "effective_support_clearance_m": 0.0, "effective_support_burial_m": 0.0,
        "kernel_seconds": perf_counter() - start,
    }
    line = LineString(cfg["section_local_xy"])
    interval = next(parts(outline.intersection(line), "LineString"))
    section = {
        "section_xy": cfg["section_local_xy"], "distance_m": line.length,
        "footprint_s_interval_m": sorted(line.project(Point(p)) for p in (interval.coords[0], interval.coords[-1])),
        "terrain_curve": profile(terrain, line), "platform_curve": profile(platform, line),
        "transition_curve": profile(ramp, line), "unaltered_c_terrain_curve": profile(outside, line),
    }
    return strategies, tests, section


def main(output, blender):
    before = freeze_check()
    cfg = read_json(HERE / "实验参数.json")
    decision = read_json(DECISION)
    require(decision["decision_status"] == "human_confirmed" and decision["selected_region_id"] == cfg["region_id"]
            and decision["active_display_profile"] is None, "选址或显示审批状态不符")
    previous_base, prior, actual, archive_report = read_archived_prototype(blender)
    reference, buildings, elements, campus_geo, rasters, _, _, _ = load_project()
    origin = reference["origin"]
    site = gis_seed(origin)
    scope = site["analysis_scope", cfg["region_id"]]["geometry"]
    part_id = cfg["part_id"]
    body = next(r for r in prior["objects"] if r["stable_id"] == part_id)
    parcel = next(r for r in buildings if r["part_id"] == part_id)
    require(parcel["geometry_revision"] == cfg["geometry_revision"] == body["properties"]["geometry_revision"],
            "隔离实验必须使用 000128 的冻结 R001")
    outline = local_xy(parcel["geometry"], origin)
    _, water, _, _ = source_vectors(elements, campus_geo)
    grid = GroundGrid.load(rasters[DEM], to_utm(campus_geo),
                           unary_union([r["geometry"] for r in buildings if r["geometry"] is not None]),
                           unary_union([r["geometry"] for r in water]))
    policy = read_json(B3A / "显示集成参数草案.json")["base_sampling"]
    all_rows = sampling_inventory(grid, buildings, site, policy, cfg["region_id"])
    rollup = inventory_summary(all_rows)
    trial = next(r["sampling"] for r in all_rows if r["part_id"] == part_id)
    field = HeightField.load(rasters[DEM], scope, origin, cfg["h0_display_m"], prior["config"]["terrain_context_m"])
    native_old = next(r for r in prior["objects"] if r["stable_id"] == "DEM/FABDEM/native")
    require(field.reference()["native_rows_cols_H"] == native_old["native_rows_cols_H"] and
            field.reference()["vertices"] == native_old["vertices"] and
            field.reference()["faces"] == native_old["faces"], "参考地形与原型不一致")
    base_z = previous_base["display_base_z_m"]
    require(base_z == body["location"][2] == 14.32 and actual["faces"] == body["faces"], "原型建筑状态不符")
    floor = [v for v in actual["vertices_world_xyz_m"] if abs(v[2] - actual["z_base_m"]) < .001]
    flat_range = [min(p[2] for p in floor), max(p[2] for p in floor)]
    require(len(floor) > 2 and flat_range[0] == flat_range[1], "回读的底面并非同一水平值")
    cells = raw_contact_cells(rasters[DEM], field, outline, origin)
    ground = building_contact(field, outline, base_z)
    comparison = compare_interpolations(rasters[DEM], field, outline, origin, base_z, cfg["interpolation_test_grid_m"])
    extent = box(*outline.buffer(cfg["view_context_m"]).bounds)
    strategies, tests, section = build_variants(cfg, outline, field, body, extent, site)
    require(freeze_check() == before, "冻结文件在复核期间发生变化")
    output.mkdir(parents=True, exist_ok=True)
    write_inventory(output, all_rows, policy, rollup)
    audit = {
        "input_archive_review": archive_report, "selection_decision": decision,
        "prototype_check": {
            "part_id": part_id, "geometry_revision": cfg["geometry_revision"], "footprint_area_m2": outline.area,
            "footprint_bounds_local_m": list(outline.bounds), "building_readback_floor_vertex_count": len(floor),
            "building_readback_floor_z_min_max_m": flat_range, "display_base_z_m": base_z, "display_top_z_m": previous_base["display_top_z_m"],
            "grid_ground_spacing_at_site_ew_ns_m": [
                math.dist(field.nodes[field.original[a], :2], field.nodes[field.original[b], :2])
                for a, b in (((19, 46), (19, 47)), ((19, 47), (20, 47)))
            ],
            "raw_pixel_centers_inside_footprint": sum(c["center_inside_footprint"] for c in cells),
            "raw_pixels_touching_outline_area": cells, "sampling": trial, "surface_contact": ground,
            "slope_indicators": slope_metrics(field, outline, trial["outer"]), "interpolation_comparison": comparison,
        },
        "study": tests, "37_part_summary": rollup, "section": section,
        "input_fingerprints_before_and_after": before,
    }
    write_json(output / "原型复核与策略比较.json", audit)
    payload = {"config": cfg, "origin_v01": origin, "body_preview_base_z_m": base_z,
               "body_preview_roof_z_m": previous_base["display_top_z_m"],
               "review_extent_local_m": list(extent.bounds), "terrain_reference": native_old, "variants": strategies,
               "outline_local_xy": list(outline.exterior.coords), "tested_support_underfoot_egm2008": ground}
    (output / "实验几何与来源.json.gz").write_bytes(
        gzip.compress(json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8"), mtime=0)
    )
    print(f"{len(all_rows)} registry parts checked; {rollup['passing_parts']} pass the sample screening; isolated A/B/C assembled")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--blender", type=Path, default=DEFAULT_BLENDER)
    arguments = parser.parse_args()
    main(arguments.output, arguments.blender)
