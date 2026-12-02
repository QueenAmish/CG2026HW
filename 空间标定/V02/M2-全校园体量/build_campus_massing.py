"""Build all registered campus massing against one interpolated, terrain-joined display surface."""

import argparse
import csv
import gzip
import json
from collections import Counter
from itertools import pairwise
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Point, mapping
from shapely.ops import unary_union

from campus_environment import PALETTE, bridge_deck, campus_skin, campus_trees, local_features, road_geometry
from campus_inputs import (DECISION, DEM, HEIGHT_PLAN, HERE, V02, build_mesh, input_lock, load_project, local_xy,
                           projected_mesh_area, read_json, require, save_json, source_vectors, to_utm)
from campus_terrain import (EPS_AREA, combine_display, facade_ground, grade_buildings, native_field, sample_surface, water_display)


def scene_object(identifier, name, group, data, color, props):
    return {"stable_id": identifier, "name": name, "layer": group, "mesh": data,
            "color": color, "provenance": props}


def body_preview_shapes(buildings):
    """Give overlapping plan areas a visual owner while preserving both source shapes."""
    chosen, edited, root = [], [], []
    order = sorted(buildings, key=lambda r: (not r["part_id"].endswith("000062"), -r["local"].area, r["part_id"]))
    for row in order:
        full = row["local"]
        donors = [(r["part_id"], area) for r in chosen if (area := r["local"].intersection(full).area) > .0001]
        if donors:
            target = full.difference(unary_union([r["local"] for r in chosen if r["part_id"] in {k for k, _ in donors}]))
            require(target.area > .10, "相交备用轮廓没有可显示的独立范围")
            chosen.append(row | {"local": target})
            edited.append({"part_id": row["part_id"], "source_area_m2": full.area, "display_area_m2": target.area,
                           "display_geometry_rule": "clip shared plan area from the secondary preview only",
                           "priority_overlapping_parts": [{"part_id": k, "area_m2": a} for k, a in donors]})
            root.append(row)
        else:
            chosen.append(row)
    return sorted(chosen, key=lambda r: r["part_id"]), edited, root


def contact_caps(ground, roof):
    vertices, bottom = ground["vertices"], ground["faces"]
    n = len(vertices)
    boundary = Counter(tuple(sorted((a, b))) for f in bottom for a, b in pairwise([*f, f[0]]))
    walls = [[a, b, b + n, a + n] for f in bottom for a, b in pairwise([*f, f[0]])
             if boundary[tuple(sorted((a, b)))] == 1]
    faces = [f[::-1] for f in bottom] + [[j + n for j in f] for f in bottom] + walls
    counts = Counter(tuple(sorted((a, b))) for face in faces for a, b in pairwise([*face, face[0]]))
    require(set(counts.values()) == {2}, "贴地体量的分量未封闭")
    pts = np.asarray(vertices + [[x, y, roof] for x, y, _ in vertices])
    loc = [float(np.mean(pts[:, 0])), float(np.mean(pts[:, 1])), 0.0]
    return {"location": loc, "vertices": (pts - loc).tolist(), "faces": faces, "edges": []}


def create_body(row, origin, field, heights, grade, b2_tolerance, geometry_altered, alternative=False):
    uid = row["part_id"]
    geom = row["local"]
    record = heights[uid]
    h = record["display_height_m"]
    basis = record["display_height_method"]
    if uid.endswith("000286"):
        h = 17.895625
        basis = "B2.1 lower courtyard-volume sensitivity"
    require(h is not None and h > 0, "必须有独立的显示高度")
    ground = sample_surface(field, geom)
    low, high, center = facade_ground(ground)
    area_error = abs(projected_mesh_area(ground) - geom.area)
    require(area_error < .001, f"部件 {uid} 的地面覆盖不完整")
    is_level = grade["local_mode"] == "balanced_platform" and not alternative
    if is_level:
        z = grade["H_display_m"]
        err = max(abs(low - z), abs(high - z))
        require(err < .001, f"部件 {uid} 整平面与建筑底面不一致")
        from shapely.affinity import translate

        in_utm = translate(geom, xoff=origin["easting_m"], yoff=origin["northing_m"])
        native = build_mesh(in_utm, origin, h, z, b2_tolerance)
        mesh = {k: native[k] for k in ("location", "vertices", "faces", "edges")}
        roof = z + h
        contact = low, high
    else:
        roof = max(center + h, high + min(h * .60, 2.2))
        mesh = contact_caps(ground, roof)
        err = 0.0
        contact = low, high
    props = {
        "part_id": uid, "entity_id": row["entity_id"], "geometry_revision": row["geometry_revision"],
        "osm_id": row["source_id"], "role": "preview_massing_unapproved_source_height",
        "nominal_relative_display_height_m": h, "height_display_method": basis,
        "height_evidence_ids": record["height_evidence_ids"], "source_record_ids": record["source_record_ids"],
        "true_base_H_m": None, "true_height_m": None, "profile_approved": False,
        "base_mode": "balanced_platform" if is_level else "conforming_bottom_flat_roof",
        "original_outline_shown_in_main": not geometry_altered and not alternative,
        "alternate_reference": alternative, "display_ground_contact_range_m": list(contact),
        "display_roof_z_m": roof, "display_outline_area_m2": geom.area,
        "contact_plan_area_error_m2": area_error, "analytical_contact_max_error_m": err,
    }
    name = "北门东侧围合院楼" if uid.endswith("000286") else row["name"]
    layer = "Overlapping_Source_Alternatives" if alternative else "Building_Massing"
    obj = scene_object(uid + ("/alt_original" if alternative else ""), name or uid[-6:], layer, mesh, "#e4dfd1", props)
    return obj, props


def pending_markers(issues, origin, field):
    ref = Transformer.from_crs(4326, 32649, always_xy=True)
    result = []
    for item in issues:
        if item["issue_kind"] != "missing_footprint" or item["locator_lon"] is None:
            continue
        e, n = ref.transform(item["locator_lon"], item["locator_lat"])
        x, y = e - origin["easting_m"], n - origin["northing_m"]
        z = field.z_mapping((x, y))[0]
        result.append({"issue_id": item["issue_id"], "part_id": item["part_id"], "local_xyz": [x, y, z],
                       "status": "address_locator_preview_only"})
    return result


def write_building_table(folder, rows, edits, grade):
    edits = {r["part_id"]: r for r in edits}
    keys = ["part_id", "entity_id", "geometry_revision", "osm_id", "nominal_relative_display_height_m",
            "height_display_method", "base_mode", "display_roof_z_m", "display_outline_area_m2",
            "display_ground_contact_range_m", "analytical_contact_max_error_m", "true_base_H_m", "true_height_m"]
    with (folder / "296部件体量与接地.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(keys + ["grade_reason", "cut_preview_m3", "fill_preview_m3", "max_cut_preview_m",
                                "max_fill_preview_m", "visual_footprint_trim"])
        for row in rows:
            g = grade[row["part_id"]]
            writer.writerow([row[k] for k in keys] + [g.get(k) for k in ("grade_reason", "cut_preview_m3",
                              "fill_preview_m3", "max_cut_preview_m", "max_fill_preview_m")] + [row["part_id"] in edits])


def run(output):
    locked = input_lock()
    cfg = read_json(HERE / "体量参数.json")
    selection = read_json(DECISION)
    require(selection["active_display_profile"] is None, "保持原项目选区和审批状态")
    reference, registered, elements, campus_geo, rasters, metadata, issues, relations = load_project()
    origin = reference["origin"]
    campus = local_xy(to_utm(campus_geo), origin)
    all_parts = local_features([r for r in registered if r["geometry"] is not None], origin)
    active, edits, original_alt = body_preview_shapes(all_parts)
    require(len(active) == 296, "冻结登记中可建模的部件数量改变")
    site_union = unary_union([p["local"] for p in active])
    coverage_diff = abs(sum(p["local"].area for p in active) - site_union.area)
    require(coverage_diff < .001, "主场景平面体量相交")
    roads, water, opens, _ = source_vectors(elements, campus_geo)
    roads, water, opens = (local_features(layer, origin) for layer in (roads, water, opens))
    fields_terrain, native, terrain_stats = native_field(rasters[DEM], origin, cfg["terrain_native_subdivision"])
    road_rows, road_areas, bridges, ground_roads = road_geometry(roads, campus, cfg)
    water_union = unary_union([g["local"] for g in water])
    pool_guard = unary_union([r["local"].buffer(.35) for r in opens if r["open_kind"] == "swimming_pool"])
    avoid = ground_roads.union(water_union).union(pool_guard)
    ground_grade, shapes, patches, pad_positions = grade_buildings(fields_terrain, active, campus, avoid, cfg)
    water_modes, water_effects = water_display(fields_terrain, water, cfg)
    shared, display_reference = combine_display(fields_terrain, campus, list(zip(shapes, patches, strict=True)) + water_effects)
    require(abs(projected_mesh_area(display_reference) - campus.area) < .02, "最终地形与完整校园范围不闭合")
    skin, surface_stats, _ = campus_skin(shared, campus, road_areas, water_modes, opens, site_union, water_union)
    require(abs(projected_mesh_area(skin) - campus.area) < .02, "道路、水面与校园地表拼接面积不一致")
    print(f"terrain {len(skin['faces'])} triangles; {len(shapes)} balanced sites; modelling {len(active)} buildings", flush=True)

    plan = {p["part_id"]: p for p in read_json(HEIGHT_PLAN)["rows"]}
    tolerance = read_json(V02 / "M2-B2" / "geometry_parameters.json")["checks"]
    edited = {p["part_id"] for p in edits}
    bodies, individuals = [], []
    for p in active:
        item, qa = create_body(p, origin, shared, plan, ground_grade[p["part_id"]], tolerance, p["part_id"] in edited)
        bodies.append(item)
        individuals.append(qa)
    campus_objects = bodies[:]
    for p in original_alt:
        body, qa = create_body(p, origin, shared, plan, ground_grade[p["part_id"]], tolerance, False, alternative=True)
        campus_objects.append(body)
    layers = [r["local"] for r in opens if r["open_kind"] in {"pitch", "track", "stadium", "square", "swimming_pool"}]
    avoid_plant = unary_union([site_union.buffer(2.9), water_union.buffer(1.2), unary_union(list(road_areas.values())).buffer(.55),
                               unary_union(layers).buffer(.3)])
    vegetation = campus_trees(shared, campus, avoid_plant, opens, elements, rasters, origin, cfg)
    bridge_info = []
    for row, width in bridges:
        deck, state = bridge_deck(shared, row, width, water_modes, [r["local"] for r in water])
        uid = row["stable_id"]
        campus_objects.append(scene_object(uid + "/bridge", row["name"] or "园西湖步桥试显", "Deck_Preview",
                                           deck, "#babfbc", {"osm_id": uid, **state}))
        bridge_info.append({"osm_id": uid, **state})
    missing = pending_markers(issues, origin, shared)
    coverage = campus.area
    leveled = [g for g in ground_grade.values() if g["local_mode"] == "balanced_platform"]
    previews = [{k: v for k, v in r.items() if k not in ("ring", "core")} for r in water_modes]
    stats = {
        "project_scope": cfg["name"], "utm_origin": origin, "vertical_reference": "EGM2008", "active_display_profile": None,
        "scope_area_m2": coverage, "registered_volume_preview_count": len(bodies), "isolated_source_alternatives": len(original_alt),
        "missing_footprints": missing, "mesh_ground_area_m2": projected_mesh_area(skin),
        "display_footprint_overlap_m2": coverage_diff,
        "registered_building_grade_modes": dict(Counter(g["local_mode"] for g in ground_grade.values())),
        "site_grade_reason_counts": dict(Counter(g["grade_reason"] for g in ground_grade.values())),
        "aggregate_site_max_cut_m": max([0.] + [g["max_cut_preview_m"] for g in leveled]),
        "aggregate_site_max_fill_m": max([0.] + [g["max_fill_preview_m"] for g in leveled]),
        "aggregate_site_cut_m3": sum(g["cut_preview_m3"] for g in leveled),
        "aggregate_site_fill_m3": sum(g["fill_preview_m3"] for g in leveled),
        "terrain_interpolation": terrain_stats, "terrain_display_vertex_count": len(skin["vertices"]),
        "terrain_display_triangle_count": len(skin["faces"]), "surface_map": surface_stats,
        "source_road_count": len(road_rows), "road_mode_counts": dict(Counter(r["status"] for r in road_rows)),
        "procedural_path_extensions": 1, "source_open_area_count": len(opens), "water_modes": previews,
        "vegetation_summary": {k: v for k, v in vegetation.items() if k != "trees"} | {"display_tree_proxy_count": len(vegetation["trees"])},
        "height_method_counts": dict(Counter(r["height_display_method"] for r in individuals)),
        "max_analytical_building_contact_error_m": max(b["analytical_contact_max_error_m"] for b in individuals),
        "display_footprint_clipping_decisions": edits,
    }
    layers_output = {
        "terrain_clip_local_xy": mapping(campus),
        "mass_outlines": [{"part_id": b["part_id"], "name": b["name"], "shape": mapping(b["local"])} for b in active],
        "site_platforms": [{"part_id": a["part_id"], "limit": mapping(a["limit"]), "shape": mapping(a["shape"])} for a in pad_positions],
        "roads": [{"osm_id": f["stable_id"], "name": f["name"], "geometry_local": mapping(f["local"])} for f in roads],
        "water": [{"osm_id": r["stable_id"], "name": r["name"], "geometry_local": mapping(r["local"])} for r in water],
        "open_areas": [{"osm_id": r["stable_id"], "name": r["name"], "kind": r["open_kind"], "geometry_local": mapping(r["local"])} for r in opens],
    }
    settings = {"config": cfg, "coordinates": {"crs": "EPSG:32649", "vertical_datum": "EGM2008", "vertical_crs": "EPSG:3855",
                                             "origin_v01": origin, "h0_display_m": 0., "v01_plan_status": "校园体量为独立试显"},
                "native": native, "terrain_mesh": skin, "palette": PALETTE, "objects": campus_objects,
                "trees": vegetation["trees"], "missing": missing, "campus_bounds_local": list(campus.bounds)}
    output.mkdir(parents=True, exist_ok=True)
    (output / "校园场景数据.json.gz").write_bytes(gzip.compress(
        json.dumps(settings, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8"), mtime=0))
    save_json(output / "全校园体量统计.json", stats)
    save_json(output / "体量来源与接地.json", {"parts": individuals, "grade_settings_by_part": ground_grade,
                                                     "preview_overlap_edits": edits, "road_sources": road_rows,
                                                     "bridge_sources": bridge_info, "missing_footprints": missing})
    save_json(output / "校内空间数据.json", layers_output)
    save_json(output / "植被分布与来源.json", vegetation)
    write_building_table(output, individuals, edits, ground_grade)
    require(locked == input_lock(), "项目冻结的原始输入已修改")
    save_json(output / "冻结输入核验.json", {"inputs_unchanged": True, "SHA256": locked})
    print(json.dumps(stats | {"vegetation_summary": stats["vegetation_summary"]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    run(parser.parse_args().output)
