"""Revise perimeter sampling and classify grounding without activating a profile."""

import argparse
import csv
import gzip
import json
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import mapping

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
V02 = HERE.parent
PRIOR = V02 / "M2-B3-B1.1"
sys.path.insert(0, str(PRIOR))
from analyze_grounding import (B3A, B3B1, DECISION, DEM, PROJECT, freeze_check, gis_seed, load_project,
                               local_xy, opposite_diagonal, read_json, require, sha256_file, source_vectors,
                               to_utm, variant_object, write_json)
from contact_geometry import closed_solid
from prepare_calibration import PACK
from terrain_surface import HeightField, mesh_on_ground

from mask_sampling import ExclusionAudit, read_potential
from terrain_contact import BilinearNative, cross_section, edge_slopes, ground_diagnostics

BASELINE = PRIOR / "37个部件基底分析.json"
OLD_GEOMETRY = PRIOR / "实验几何与来源.json.gz"
OLD_BLEND = PRIOR / "000128_建筑接地策略对照.blend"
OLD_PROTOTYPE_GEOMETRY = B3B1 / "数据" / "场景几何与映射.json.gz"
FOCUS_PARTS = ("000001", "000059", "000107", "000118", "000128", "000295")
SECTION_PARTS = ("000059", "000107", "000118", "000128")
CLASSES = {
    "A": "小且符号稳定的正间隙，候选方案 A",
    "B": "大正间隙，需查台基、平台和场地高差",
    "C": "正负混合，停止自动填隙",
    "D": "整体埋入，复核基底和地形",
    "E": "采样不足或插值符号不稳定，待定",
}


def inputs():
    old_package = V02 / "M2-B3-B1.1_建筑基底与接地策略_交付包.zip"
    extras = (DECISION, BASELINE, OLD_GEOMETRY, OLD_BLEND, PRIOR / "原型复核与策略比较.json",
              PRIOR / "研究交付校验.json", OLD_PROTOTYPE_GEOMETRY, old_package,
              PRIOR / "Blender对照原图" / "A.png", HERE / "复核配置.json",
              PRIOR / "analyze_grounding.py", B3B1 / "terrain_surface.py")
    values = {p.relative_to(PROJECT).as_posix(): sha256_file(p) for p in extras}
    require(values[OLD_BLEND.relative_to(PROJECT).as_posix()] == read_json(PRIOR / "研究交付校验.json")["blend_sha256"],
            "上轮策略场景与已核对的版本不同")
    return freeze_check() | values


def inflate(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def chosen_height(trial):
    radius = trial["passing_radius_m"]
    if radius is None:
        return None
    return next(r["sample_egm2008_m"]["median"] for r in (trial["inner"], trial["outer"]) if r["radius_m"] == radius)


def baseline_check(now, frozen):
    for name in ("inner", "outer"):
        audited = now[name]
        original = frozen[name]
        for key in ("valid_native_pixels", "valid_indices_row_col_0_based", "quadrants", "failed_checks", "sample_egm2008_m"):
            require(audited[key] == original[key], "复原采样与 B3-B1.1 记录不一致")
    require(now["passing_radius_m"] == frozen["passing_radius_m"] and now["cross_radius_blockers"] == frozen["cross_radius_blockers"],
            "原选取门槛与上轮不一致")


def neighborhoods(footprint, features, search):
    nearby, nearest = {}, {}
    for role, layer in features.items():
        distances = sorted([(r["geometry"].distance(footprint), r["stable_id"], r) for r in layer],
                           key=lambda t: (t[0], t[1]))
        records = []
        for distance, object_id, record in distances:
            if distance > search:
                break
            overlap = footprint.intersection(record["geometry"])
            intersection_measure = overlap.length if role == "road_centerline" else overlap.area
            record = {
                "id": object_id, "name": record.get("name"), "distance_from_footprint_m": distance,
                "intersection_measure": intersection_measure, "measure_unit": "m" if role == "road_centerline" else "m2",
                "land_use": record.get("open_kind"),
            }
            if role == "open_space":
                record["treatment"] = "plan_overlap_check_only"
            records.append(record)
        nearest[role] = ({"id": distances[0][1], "distance_m": distances[0][0]} if distances else None)
        nearby[role] = records
    collisions = {
        "road_centerline_positive_length_overlap": [r["id"] for r in nearby["road_centerline"] if r["intersection_measure"] > 1e-6],
        "water_positive_area_overlap": [r["id"] for r in nearby["water"] if r["intersection_measure"] > 1e-6],
        "open_space_positive_area_overlap_review": [r["id"] for r in nearby["open_space"] if r["intersection_measure"] > 1e-6],
    }
    return {"search_distance_m": search, "nearest_by_type": nearest, "nearby_by_type": nearby,
            "plan_overlap_flags": collisions, "assessed_surface_scope": "building_footprint_at_full_source_extent",
            "unknown_road_widths_and_site_levels": True}


def classify(sampling_valid, methods, neighborhood, threshold):
    if not sampling_valid:
        return "E", ["sampling_screen_failed"]
    frozen = methods["by_method"]["frozen_NW_SE"]
    sign = frozen["contact_sign"]
    if sign == "mixed":
        return "C", ["positive_and_negative_clearance_on_frozen_terrain"]
    if sign == "fully_negative":
        return "D", ["entire_foundation_plane_below_frozen_terrain"]
    if methods["any_interpolation_changes_contact_sign"] or sign != "fully_positive":
        return "E", ["contact_sign_is_not_stable_across_interpolations"]
    if max(m["maximum_clearance_m"] for m in methods["by_method"].values()) > threshold:
        return "B", ["positive_gap_exceeds_research_triage_threshold"]
    if any(neighborhood["plan_overlap_flags"].values()):
        return "E", ["plan_overlap_requires_manual_resolution"]
    return "A", ["positive_small_stable_clearance_for_review"]


def trial_records(parts, site, sampling, old_inventory, policy):
    rows = []
    footprints = {}
    for part in parts:
        key = part["part_id"]
        match = site.get(("building", key))
        if not match:
            continue
        polygon = part["geometry"]
        old, revised, diff = sampling.measure(polygon, policy)
        baseline_check(old, old_inventory[key]["sampling"])
        rows.append({
            "part_id": key, "entity_id": part["entity_id"], "name": part["name"],
            "geometry_revision": part["geometry_revision"], "source_id": part["source_id"],
            "crosses_scope_boundary": match["crosses_region_edge"], "known_risk_flags": part["risk_flags"],
            "original": old, "conservative": revised, "changes": diff,
            "original_candidate_H_m": chosen_height(old), "conservative_candidate_H_m": chosen_height(revised),
            "true_base_H_m": None, "active_display_base_H_m": None,
        })
        footprints[key] = polygon
    require(len(rows) == 37 and set(footprints) == set(old_inventory), "样板区成员发生变化")
    return sorted(rows, key=lambda row: row["part_id"]), footprints


def attachment_payload(records, native, original, context_mesh, nw_se_mesh, output, cfg):
    row = next(r for r in records if r["part_id"].endswith("000128"))
    trial = row["conservative_candidate_H_m"]
    if trial is None:
        return False
    prior_a = original["variants"]["A"]
    floor = next(r for r in prior_a if r["layer"] == "Building_Body")
    prior_fill = next(r for r in prior_a if r["layer"] == "Foundation_Display")
    label = "unmeasured_terrain_contact_preview"
    attrs = {"display_role": label, "profile_approval": "unapproved",
             "native_surface": "frozen_NW_SE", "geometry_revision": row["geometry_revision"],
             "part_id": row["part_id"], "compatible_with_other_ground_surfaces": False}
    name = "接地填隙显示体"
    fill_old = prior_fill | {"name": name + " · 旧 14.32", "provenance": prior_fill["provenance"] | attrs}
    old_plane = floor["mesh"]["location"][2]
    height_new = round(trial - cfg["h0_display_m"], 2)
    body_new = floor | {
        "stable_id": floor["stable_id"] + "/conservative",
        "name": "000128 · 保守基底试显",
        "mesh": floor["mesh"] | {"location": [*floor["mesh"]["location"][:2], height_new]},
        "provenance": floor["provenance"] | {"display_base_z_m": height_new, "profile_approval": "unapproved"},
    }
    require(all(p[2] < height_new for p in nw_se_mesh["vertices"]), "000128 在冻结方向有埋入，不能封闭全轮廓填隙体")
    fill_new = variant_object(
        prior_fill["stable_id"] + "/conservative", name + " · 保守 14.31", "Terrain_Contact_Preview", prior_fill["color"],
        closed_solid(nw_se_mesh, height_new), prior_fill["provenance"] | attrs | {"display_base_z_m": height_new},
    )
    variants = {"OLD_REF": [context_mesh, floor], "OLD_A": [context_mesh, floor, fill_old],
                "NEW_REF": [context_mesh, body_new], "NEW_A": [context_mesh, body_new, fill_new]}
    payload = {
        "variants": variants, "terrain_reference": native, "origin_v01": original["origin_v01"],
        "scope_view_bounds": original["review_extent_local_m"], "old_preview_base_z_m": old_plane,
        "new_preview_base_z_m": height_new, "raw_candidate_H_m": trial,
        "display_h_m": floor["provenance"]["relative_height_preview_m"], "config": cfg,
    }
    (output / "000128隔离试验几何.json.gz").write_bytes(gzip.compress(
        json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8"), mtime=0
    ))
    return True


def write_table(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def export_tables(output, records, status, contacts, sensitivity):
    stat_keys = ("min", "q1", "median", "q3", "max", "iqr", "range")
    headings = ["part_id", "geometry_revision", "建筑"]
    for name in ("原始", "保守"):
        for radius in (35, 60):
            headings.extend([f"{name}{radius}m有效数", f"{name}{radius}m象限",
                             *(f"{name}{radius}m_{k}_m" for k in stat_keys), f"{name}{radius}m未过原因"])
        headings.extend([f"{name}两环中位差m", f"{name}两环未过原因", f"{name}过筛半径m", f"{name}候选H_m"])
    headings.extend(["35m减少数", "60m减少数", "35m中位变化m", "60m中位变化m"])
    data = []
    for row in records:
        columns = [row["part_id"], row["geometry_revision"], row["name"]]
        for mode in ("original", "conservative"):
            record = row[mode]
            for ring in (record["inner"], record["outer"]):
                values = ring["sample_egm2008_m"] or {}
                columns.extend([ring["valid_native_pixels"], "|".join(ring["quadrants"]), *(values.get(k) for k in stat_keys),
                                "|".join(ring["failed_checks"])])
            columns.extend([record["absolute_median_difference_m"], "|".join(record["cross_radius_blockers"]),
                            record["passing_radius_m"], row[mode + "_candidate_H_m"]])
        columns.extend([-row["changes"][mode]["valid_count_after_minus_before"] for mode in ("inner", "outer")])
        columns.extend([row["changes"][mode]["median_after_minus_before_m"] for mode in ("inner", "outer")])
        data.append(columns)
    write_table(output / "37部件采样修订前后对照.csv", headings, data)
    status_columns = list(status[0])
    write_table(output / "37部件最终基底状态.csv", status_columns,
                [[row[k] if k != "reasons" else "|".join(row[k]) for k in status_columns] for row in status])
    head = ["part_id", "geometry_revision", "建筑", "候选H_m", "方案分类", "完整轮廓接地通过", "冻结接触符号",
            "相对基底最小间隙m", "相对基底最大间隙m", "正间隙面积m2", "负间隙面积m2", "填隙积分m3", "换对角线变号"]
    candidate = {r["part_id"]: r for r in status}
    data = []
    for r in contacts:
        m = r["frozen_NW_SE"]
        state = candidate[r["part_id"]]
        data.append([r["part_id"], r["geometry_revision"], r["name"], r["diagnostic_base_z_m"],
                     state["grounding_class"], state["full_footprint_contact_gate_passed"], m["contact_sign"], *m["gap_min_max_m"],
                     m["positive_gap_area_m2"], m["negative_gap_area_m2"], m["positive_gap_integral_preview_fill_m3"],
                     sensitivity[r["part_id"]]["triangle_diagonal_changes_contact_sign"]])
    write_table(output / "候选部件接地分类.csv", head, data)
    data = []
    for r in contacts:
        for k, m in sensitivity[r["part_id"]]["by_method"].items():
            max_err = m.get("exact_maximum_abs_difference_from_frozen_m", m.get("maximum_sampled_abs_difference_from_frozen_m", 0))
            data.append([r["part_id"], r["geometry_revision"], k, *m["terrain_min_max_z_m"], *m["gap_min_max_m"],
                         m["positive_gap_area_m2"], m["negative_gap_area_m2"], m["positive_area_change_from_frozen_m2"],
                         m["negative_area_change_from_frozen_m2"], m["contact_sign"], max_err, m["estimation_method"]])
    write_table(output / "候选部件插值敏感性.csv", ["part_id", "geometry_revision", "方法", "最低Z_m", "最高Z_m", "最小gap_m",
                                                       "最大gap_m", "正间隙面积m2", "负间隙面积m2", "正面积变化m2",
                                                       "负面积变化m2", "接触符号", "相对冻结面最大差m", "计算口径"], data)


def run(output):
    before = inputs()
    cfg = read_json(HERE / "复核配置.json")
    policy = read_json(B3A / "显示集成参数草案.json")["base_sampling"]
    decision = read_json(DECISION)
    require(decision["selected_region_id"] == cfg["region_id"] and decision["active_display_profile"] is None,
            "人类选区或显示配置状态出现变化")
    source, registered, elements, campus_geo, matrices, _, _, _ = load_project()
    origin = source["origin"]
    site = gis_seed(origin)
    scope = site["analysis_scope", cfg["region_id"]]["geometry"]
    roads, water, open_areas, _ = source_vectors(elements, campus_geo)
    surroundings = {"road_centerline": [r for r in roads if r["route_role"] == "centerline"], "water": water, "open_space": open_areas}
    features, geoms, metadata = read_potential(PACK)
    audit = ExclusionAudit(matrices[DEM], to_utm(campus_geo), registered, features, geoms, water)
    old_inventory = {p["part_id"]: p for p in read_json(BASELINE)["parts"]}
    records, footprints = trial_records(registered, site, audit, old_inventory, policy)
    expected = {r["part_id"] for r in records if r["part_id"][-6:] in FOCUS_PARTS}
    require(expected == {r["part_id"] for r in records if r["original_candidate_H_m"] is not None},
            "六个重点对象与上轮通过对象不一致")
    study_keys = expected | {r["part_id"] for r in records if r["conservative_candidate_H_m"] is not None}
    old_data = inflate(OLD_GEOMETRY)
    native = next(r for r in inflate(OLD_PROTOTYPE_GEOMETRY)["objects"] if r["stable_id"] == "DEM/FABDEM/native")
    require(native == old_data["terrain_reference"], "冻结地形与上轮研究中的复制参考不符")
    primary = HeightField(np.asarray(native["vertices"]), np.asarray(native["native_rows_cols_H"]),
                          native["faces"], native["native_grid"])
    alternate = opposite_diagonal(primary)
    bilinear = BilinearNative(matrices[DEM], origin, cfg["h0_display_m"])
    center_error = float(np.max(np.abs(bilinear.get(primary.nodes[:, :2]) - primary.nodes[:, 2])))
    require(center_error < 1e-5 and np.array_equal(primary.nodes, alternate.nodes), "原生高程节点发生改变")
    contacts, sensitivity, sections, states = [], {}, {}, []
    support = None
    for row in records:
        part_id = row["part_id"]
        base = row["conservative_candidate_H_m"]
        probed = part_id in study_keys
        nonpenetrating = None
        if probed:
            polygon = footprints[part_id]
            footprint = local_xy(polygon, origin)
            old_only = base is None
            use_h = row["original_candidate_H_m"] if old_only else base
            use_z = use_h - cfg["h0_display_m"]
            shape, details = ground_diagnostics(footprint, primary, alternate, bilinear, use_z,
                                                cfg["minimum_bilinear_refinement_levels"])
            sensitivity[part_id] = {"geometry_revision": row["geometry_revision"], "base_status": (
                "legacy_comparison_only" if old_only else "unapproved_conservative_preview"), **details}
            neighbors = neighborhoods(polygon, surroundings, cfg["adjacency_search_m"])
            classification, reasons = classify(not old_only, details, neighbors, cfg["trial_large_gap_threshold_m"])
            nonpenetrating = details["by_method"]["frozen_NW_SE"]["negative_gap_area_m2"] == 0
            contact = {
                "part_id": part_id, "name": row["name"], "geometry_revision": row["geometry_revision"], "source_id": row["source_id"],
                "diagnostic_base_z_m": use_z, "conservative_candidate_H_m": base,
                "true_base_H_m": None, "active_display_base_H_m": None,
                "base_status": sensitivity[part_id]["base_status"],
                "footprint_area_m2": polygon.area, "footprint_clipped_to_sample_boundary": False,
                "frozen_NW_SE": details["by_method"]["frozen_NW_SE"],
                "perimeter_slope_indicator": edge_slopes(footprint, primary, cfg["surrounding_grade_band_m"]),
                "adjacent_plan_checks": neighbors, "grounding_class": classification, "reasons": reasons,
            }
            contacts.append(contact)
            if part_id[-6:] in SECTION_PARTS:
                reversed_axis = part_id.endswith("000128")
                axis_mesh = mesh_on_ground(alternate, [footprint]) if reversed_axis else shape
                sections[part_id] = cross_section(footprint, axis_mesh, primary, alternate, bilinear, use_z,
                                                  "opposite_NE_SW" if reversed_axis else "frozen_NW_SE")
            if part_id.endswith("000128"):
                support = shape
        else:
            classification, reasons = "E", ["sampling_screen_failed", "no_contact_mesh_diagnosis"]
        states.append({
            "part_id": part_id, "geometry_revision": row["geometry_revision"], "name": row["name"],
            "original_perimeter_sample_passed": row["original_candidate_H_m"] is not None,
            "conservative_perimeter_sample_passed": base is not None, "full_footprint_diagnosis_completed": probed,
            "frozen_NW_SE_nonpenetrating": nonpenetrating,
            "full_footprint_contact_gate_passed": classification == "A", "suitable_for_strategy_A": classification == "A",
            "suitable_for_strategy_B_diagnostic": probed and classification in {"C", "D", "E"},
            "requires_site_evidence_before_strategy_C": classification in {"B", "C", "D"},
            "needs_field_verification": True, "can_enter_normal_3d_assembly": False,
            "isolated_NW_SE_A_000128_only": part_id.endswith("000128") and base is not None and support is not None,
            "grounding_class": classification, "conservative_candidate_H_m": base, "true_base_H_m": None,
            "active_display_base_H_m": None, "reasons": reasons,
        })
    output.mkdir(parents=True, exist_ok=True)
    audit.export(output, metadata, write_json)
    context = next(o for o in old_data["variants"]["A"] if o["layer"] == "Terrain_Display")
    require(support is not None, "缺少 000128 原轮廓接触实测算")
    attachment = attachment_payload(records, native, old_data, context, support, output, cfg)
    summary = {
        "candidate_region": cfg["region_id"], "active_display_profile": None,
        "counts": {
            "parts": len(records), "original_perimeter_pass": sum(s["original_perimeter_sample_passed"] for s in states),
            "conservative_perimeter_pass": sum(s["conservative_perimeter_sample_passed"] for s in states),
            "diagnosed_full_footprint": len(contacts), "approved_normal_3d_assembly": 0,
            "strategy_A_screen_passed": sum(s["suitable_for_strategy_A"] for s in states),
            "conservative_parts_with_any_samples_removed": sum(r["changes"]["outer"]["valid_count_after_minus_before"] < 0 for r in records),
        },
        "native_mask": audit.summarize(), "thresholds_perimeter_unchanged": policy, "classes": CLASSES,
        "trial_large_gap_threshold_m": cfg["trial_large_gap_threshold_m"], "isolated_000128_diagnostic": attachment,
    }
    write_json(output / "修订采样与最终状态.json", {"summary": summary, "sampling_records": records, "final_status": states})
    write_json(output / "候选部件完整接地诊断.json", {"summary": summary, "parts": contacts})
    write_json(output / "候选部件插值敏感性.json", {
        "method_origin": native["native_grid"], "same_unaltered_native_node_count": len(primary.nodes),
        "max_bilinear_difference_at_native_node_centres_m": center_error, "parts": sensitivity,
    })
    write_json(output / "代表性剖面数据.json", sections)
    mapdata = {
        "scope": mapping(scope), "campus": mapping(site["campus_boundary", "way/300917756"]["geometry"]),
        "buildings": [{"id": k, "shape": mapping(local_xy(g, origin))} for k, g in footprints.items()],
        "roads": [mapping(f["geometry"]) for (kind, key), f in site.items() if kind == "road" and f["route_role"] == "centerline"],
        "water": [mapping(f["geometry"]) for (kind, _), f in site.items() if kind == "water"],
        "open_space": [mapping(f["geometry"]) for (kind, _), f in site.items() if kind == "open_space"],
    }
    write_json(output / "最终基底状态图数据.json", mapdata)
    export_tables(output, records, states, contacts, sensitivity)
    require(before == inputs(), "输入或选区冻结指纹在复核中发生变化")
    write_json(output / "输入核对记录.json", {"checked_before_and_after": True, "input_files_sha256": before})
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    run(parser.parse_args().output)
