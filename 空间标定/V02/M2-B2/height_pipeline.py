"""Read-only audit, floor calibration and an isolated non-zero display plan."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
from shapely.strtree import STRtree

from floor_model import calibrate, predict, summary
from registry_input import (DEFAULT_DATABASE, HERE, REFERENCE_CLIP, REGISTRY_SHA256, load_comparisons,
                            load_gba, read_json, read_registry, require, sha256_file, verify_inputs, write_json)

POLICY = HERE / "height_policy.json"
RESULTS = HERE / "results"


def use_class(part):
    if part.use_kind == "canteen":
        return "dining"
    if part.use_kind in ("dormitory", "residential") or "宿舍" in part.name:
        return "dormitory"
    if any(word in part.name for word in ("餐厅", "食堂", "饭堂", "咖啡")):
        return "dining"
    if part.use_kind == "research_teaching" or any(word in part.name for word in ("教学楼", "科学楼", "数学楼", "实验楼", "地环")):
        return "teaching_research"
    if any(word in part.name for word in ("体育馆", "图书馆", "活动中心", "文化艺术")):
        return "public"
    return {"commercial": "commercial", "university": "campus_unspecified"}.get(part.use_kind, "unknown")


def measure_overlap(a, b):
    common = a.intersection(b).area
    return common, common / (a.area + b.area - common), common / a.area, common / b.area


def compare_sources(parts, sources, rules):
    records = {p.part_id: [] for p in parts}
    for dataset, keyed in sources.items():
        ordered = [keyed[k] for k in sorted(keyed)]
        index = STRtree([item["geometry"] for item in ordered])
        best_owner = {}
        hits = []
        for part in parts:
            if part.geometry is None:
                continue
            for i in sorted(index.query(part.geometry, predicate="intersects")):
                item = ordered[i]
                a, iou, cover, source_cover = measure_overlap(part.geometry, item["geometry"])
                if a <= 1e-8 or item["height_m"] is None or item["height_m"] <= 0:
                    continue
                key = item["key"]
                hit = {"dataset": dataset, "source_key": key, "height_m": item["height_m"], "iou": iou,
                       "target_cover": cover, "source_cover": source_cover, "overlap_m2": a}
                hits.append((part.part_id, hit))
                best_owner[key] = max(best_owner.get(key, (0.0, "")), (iou, part.part_id))
        for part_id, hit in hits:
            hit["owner_part_id"] = best_owner[hit["source_key"]][1]
            hit["comparable"] = (hit["owner_part_id"] == part_id and hit["iou"] >= rules["comparison_iou"]
                                 and min(hit["target_cover"], hit["source_cover"]) >= rules["comparison_cover"])
            records[part_id].append(hit)
    for values in records.values():
        values.sort(key=lambda row: (not row["comparable"], -row["iou"], row["dataset"], row["source_key"]))
    return records


def first_floor(part, reference=None):
    acceptable = ("permitted_above_ground_storeys", "osm_building_levels_tag")
    for ref in (reference,) if reference else acceptable:
        rows = [h for h in part.heights if h["height_type"] == "floor_count"
                and h["measurement_reference"] == ref and h["review_status"] != "rejected"]
        if rows and len({h["floor_count"] for h in rows}) == 1:
            return rows[0]
    return None


def robust_size_height(pairs):
    x = np.log([geom.area for geom, _ in pairs])
    y = np.log([height for _, height in pairs])
    slopes = [(y[j] - y[i]) / (x[j] - x[i]) for i in range(len(x)) for j in range(i + 1, len(x))
              if abs(x[j] - x[i]) > 1e-8]
    slope = float(np.median(slopes))
    intercept = float(np.median(y - slope * x))
    deviations = y - (intercept + slope * x)
    scale = float(1.4826 * np.median(np.abs(deviations - np.median(deviations))))
    require(scale > 0, "面积－高度异常分数不可计算")
    return {"log_area_slope": slope, "intercept": intercept, "mad_scale": scale}


def audit_gba(parts, gba, comparisons, overlap_parts, rules):
    seeded = [p for p in parts if p.baseline and p.baseline["selected_evidence_id"]]
    require(len(seeded) == 288, "GBA 基线数量不为 288")
    raw = [gba[p.baseline["selected_gba_source_id"]] for p in seeded]
    area_fit = robust_size_height([(p.geometry, r["height_m"]) for p, r in zip(seeded, raw, strict=True)])
    heights = np.array([r["height_m"] for r in raw])
    variances = np.array([r["variance"] for r in raw if r["variance"] is not None and math.isfinite(r["variance"])])
    hi = float(np.quantile(heights, rules["height_upper_review_quantile"]))
    lo = float(np.quantile(heights, rules["height_lower_warning_quantile"]))
    variance_warn = float(np.quantile(variances, rules["variance_warning_quantile"]))
    variance_hold = float(np.quantile(variances, rules["variance_review_quantile"]))
    rows = {}
    for p, source in zip(seeded, raw, strict=True):
        binding = p.baseline
        h = next(x for x in p.heights if x["evidence_id"] == binding["selected_evidence_id"])
        height = source["height_m"]
        variance = source["variance"]
        require(height == h["height_value_m"] == binding["baseline_estimated_height_m"], f"GBA 值与冻结记录不符 {p.part_id}")
        _, iou_m, cover, source_cover = measure_overlap(p.geometry, source["geometry"])
        frozen_iou = h["geometry_match_iou"]
        predicted_log = area_fit["intercept"] + area_fit["log_area_slope"] * math.log(p.geometry.area)
        z = (math.log(height) - predicted_log) / area_fit["mad_scale"]
        floor = first_floor(p)
        ratio = height / floor["floor_count"] if floor else None
        blockers, review, warn = [], [], []
        if (h["evidence_class"] != "current_candidate" or h["geometry_revision_id"] != p.revision["geometry_revision_id"]
                or h["review_status"] == "rejected"):
            blockers.append("证据版本或审核状态不适用")
        if min(frozen_iou, iou_m) < rules["minimum_iou"]:
            blockers.append("当前轮廓 IoU 未达到建议底线")
        if not rules["minimum_height_m"] <= height <= rules["maximum_height_m"]:
            blockers.append("高度超出校园预览筛查范围")
        if min(frozen_iou, iou_m) < rules["strong_iou"]:
            warn.append("轮廓重叠低于强匹配门槛")
        if height > hi:
            review.append("高度位于校园样本上尾")
        if height < lo:
            warn.append("高度位于校园样本下尾")
        if p.geometry.area < rules["small_area_m2"]:
            warn.append("小轮廓受取高范围影响")
        if variance is None or not math.isfinite(variance):
            warn.append("原模型方差缺失")
        elif variance > variance_hold:
            review.append("原模型方差位于高尾")
        elif variance > variance_warn:
            warn.append("原模型方差偏高")
        if abs(z) > rules["area_height_review_z"]:
            review.append("面积－高度残差异常")
        elif abs(z) > rules["area_height_warning_z"]:
            warn.append("面积－高度残差偏大")
        if ratio is not None:
            if not rules["floor_ratio_review_m"][0] <= ratio <= rules["floor_ratio_review_m"][1]:
                review.append("层数与估高差别大，口径待核")
            elif not rules["floor_ratio_warning_m"][0] <= ratio <= rules["floor_ratio_warning_m"][1]:
                warn.append("每层折算值偏离常见区间")
        if p.grouping_status == "provisional" or p.part_id in overlap_parts:
            review.append("部件重叠或实体归属待审")
        comparisons_here = []
        for hit in comparisons[p.part_id]:
            other = {**hit, "delta_m": hit["height_m"] - height}
            if hit["comparable"]:
                difference = abs(other["delta_m"])
                rel = difference / height
                if difference >= rules["difference_review_m"] and rel >= rules["difference_review_ratio"]:
                    review.append(f"{hit['dataset']} 高度差达到复核门槛")
                elif difference >= rules["difference_warning_m"] and rel >= rules["difference_warning_ratio"]:
                    warn.append(f"{hit['dataset']} 高度差偏大")
            comparisons_here.append(other)
        grade = "D" if blockers else "C" if review else "B" if warn else "A"
        rows[p.part_id] = {
            "part_id": p.part_id, "entity_id": p.entity_id, "name": p.name, "osm_source_id": p.osm_source_id,
            "geometry_revision_id": p.revision["geometry_revision_id"], "evidence_id": h["evidence_id"],
            "source_record_id": h["source_record_id"], "gba_key": binding["selected_gba_source_id"],
            "height_m": height, "iou_crs84": frozen_iou, "iou_epsg32649": iou_m, "target_cover": cover,
            "source_cover": source_cover, "area_m2": p.geometry.area, "area_height_robust_z": z, "model_variance": variance,
            "floor_count": floor["floor_count"] if floor else None, "floor_ratio_m": ratio, "use_class": use_class(p),
            "grade": grade, "blocking": sorted(set(blockers)), "needs_review": sorted(set(review)), "warnings": sorted(set(warn)),
            "usable_source_dates": {"observation_date": h["observation_date"], "source_date": h["source_date"]},
            "comparison_candidates": comparisons_here,
        }
    return rows, {"area_height_fit": area_fit, "variance_warn": variance_warn, "variance_review": variance_hold,
                  "height_review_high_m": hi, "height_warning_low_m": lo,
                  "variance_count": len(variances), "height_distribution_m": summary(heights),
                  "variance_distribution": summary(variances),
                  "iou_distribution_crs84": summary([r["iou_crs84"] for r in rows.values()]),
                  "iou_distribution_epsg32649": summary([r["iou_epsg32649"] for r in rows.values()]),
                  "grades": dict(Counter(r["grade"] for r in rows.values()))}


def floor_training(parts, reviews, policy):
    training, excluded = [], []
    for p in parts:
        reviewed = reviews.get(p.part_id)
        tagged = first_floor(p, "osm_building_levels_tag")
        if reviewed is None or tagged is None:
            continue
        raw = {"part_id": p.part_id, "entity_id": p.entity_id, "name": p.name,
               "osm_source_id": p.osm_source_id, "floors": tagged["floor_count"],
               "height_m": reviewed["height_m"], "use_class": use_class(p),
               "gba_evidence_id": reviewed["evidence_id"], "floor_evidence_id": tagged["evidence_id"]}
        if reviewed["grade"] not in ("A", "B"):
            excluded.append({**raw, "grade": reviewed["grade"], "reasons": reviewed["blocking"] + reviewed["needs_review"]})
        else:
            training.append(raw)
    model = calibrate(training, policy["floor_model"], policy["type_prior"]["known_use_classes"])
    model.update(pair_count_before_screening=len(training) + len(excluded), excluded_pairs=excluded,
                 training_part_ids=[r["part_id"] for r in training])
    return model


def priors(reviews, cfg):
    types = {"pooled": []}
    rows = [r for r in reviews.values() if r["grade"] in ("A", "B")]
    for row in rows:
        types["pooled"].append(row["height_m"])
        if row["use_class"] in cfg["known_use_classes"]:
            types.setdefault(row["use_class"], []).append(row["height_m"])
    qlo, qhi = cfg["bounds_quantiles"]
    by_type = {
        kind: {"n": len(heights), "value_m": float(np.median(heights)),
               "interval_m": [float(np.quantile(heights, qlo)), float(np.quantile(heights, qhi))],
               "usable": kind == "pooled" or len(heights) >= cfg["minimum_type_pairs"]}
        for kind, heights in types.items()
    }
    q1, q2 = [float(n) for n in np.quantile([r["area_m2"] for r in rows], cfg["footprint_band_cut_quantiles"])]
    buckets = [[r["height_m"] for r in rows if r["area_m2"] <= q1],
               [r["height_m"] for r in rows if q1 < r["area_m2"] <= q2],
               [r["height_m"] for r in rows if r["area_m2"] > q2]]
    by_type["footprint_bands"] = [
        {"upper_area_m2": upper, "n": len(group), "value_m": float(np.median(group)),
         "interval_m": [float(np.quantile(group, qlo)), float(np.quantile(group, qhi))]}
        for upper, group in zip((q1, q2, None), buckets, strict=True)
    ]
    return by_type


def concise_evidence(row):
    return {k: row[k] for k in ("evidence_id", "source_record_id", "height_type", "height_value_m", "floor_count",
                                "evidence_class", "geometry_match_iou", "evidence_scope", "component_label", "review_status")}


def build_display(parts, reviews, model, bands, policy):
    output = []
    for p in parts:
        special = policy["special_cases"].get(p.osm_source_id, {})
        review = reviews.get(p.part_id)
        used = []
        method, value, interval, basis = "no_outline", None, None, {"reason": "缺少可信建筑轮廓"}
        class_key = use_class(p)
        if p.geometry is not None:
            ready = [h for h in p.heights if h["generation_state"] == "ready"
                     and h["height_type"] in ("measured_height", "official_height")]
            planned = [h for h in p.heights if h["height_type"] == "planned_height" and h["evidence_scope"] == "target"
                       and h["review_status"] == "approved" and h["membership_confirmed"]
                       and h["current_geometry_review_status"] == "approved"
                       and h["geometry_applicability"] in ("current", "not_bound")]
            preferred = [h for h in ready if h["height_type"] == "measured_height"] or ready or planned
            floor = first_floor(p, special.get("floor_reference"))
            if len(preferred) == 1:
                h = preferred[0]
                value, method, used = h["height_value_m"], h["height_type"], [h]
                margin = h["uncertainty_m"]
                interval = [max(0, value - margin), value + margin] if margin is not None else None
                basis = {"reason": "登记库中适用的唯一已审目标证据"}
            elif special.get("mode") == "placeholder":
                method, value, interval = "placeholder", special["value_m"], special["range_m"]
                basis = {"reason": special["reason"]}
            elif (review and review["grade"] in ("A", "B")) or special.get("mode") == "separate_gba_preview":
                require(review is not None and review["grade"] != "D", "独立 GBA 预览缺有效依据")
                h = next(h for h in p.heights if h["evidence_id"] == review["evidence_id"])
                value, method, used = review["height_m"], "gba_candidate", [h]
                width = max(a * value if i else a for i, a in enumerate(policy["gba_review"][
                    "preview_half_width_a" if review["grade"] == "A" else "preview_half_width_b"]))
                interval = [max(1.0, value - width), value + width]
                basis = {"reason": special.get("reason", "采用分级筛查后待审的同部件 GBA 候选"),
                         "interval_definition": "预览敏感性区间，按配置绝对和比例下限计算"}
            elif floor is not None:
                estimate = predict(model, floor["floor_count"], class_key, policy["floor_model"],
                                   proxy=special.get("mode") == "floor_proxy")
                method, value, interval, used = "floor_inference", estimate["value_m"], estimate["interval_m"], [floor]
                basis = {"reason": special.get("reason", "楼层证据作为 GBA 校准模型的预览输入"), **estimate}
            elif p.geometry.area < policy["gba_review"]["small_area_m2"] or p.grouping_status == "provisional":
                method, value, interval = "placeholder", policy["generic_placeholder_m"], policy["generic_placeholder_range_m"]
                basis = {"reason": "小轮廓或待核归属，使用配置占位"}
            else:
                key = class_key if bands.get(class_key, {}).get("usable") else "pooled"
                prior = bands[key] if key != "pooled" else next(
                    b for b in bands["footprint_bands"] if b["upper_area_m2"] is None or p.geometry.area <= b["upper_area_m2"])
                method = "type_prior" if key != "pooled" else "campus_prior"
                value, interval = prior["value_m"], prior["interval_m"]
                basis = {"reason": "A/B 待审 GBA 参考样本的中位数先验",
                         "sample_scope": key if key != "pooled" else "campus_footprint_band",
                         "sample_n": prior["n"], "upper_area_m2": prior.get("upper_area_m2")}
        facts = [concise_evidence(h) for h in p.heights if h["record_layer"] == "height_evidence"]
        alternates = [concise_evidence(h) for h in p.heights if h["evidence_class"] == "current_candidate"
                      and h["height_type"] == "remote_sensing_height" and h["height_value_m"] is not None]
        sources = ({p.revision["source_record_id"]} if p.revision else set()) | {h["source_record_id"] for h in used}
        sources.update(special.get("context_source_record_ids", []))
        output.append({
            "part_id": p.part_id, "entity_id": p.entity_id, "name": p.name, "osm_source_id": p.osm_source_id,
            "geometry_revision_id": p.revision["geometry_revision_id"] if p.revision else None,
            "grouping_status": p.grouping_status, "use_class": class_key, "geometry_state": p.geometry_state,
            "gba_grade": review["grade"] if review else None, "special_case": special.get("role"),
            "review_by_part_required": bool(special) or p.grouping_status == "provisional" or method != "gba_candidate",
            "display_height_m": round(value, 6) if value is not None else None,
            "display_height_range_m": [round(v, 6) for v in interval] if interval is not None else None,
            "display_height_method": method, "display_height_status": "preview_pending_review" if value else "no_outline",
            "display_approval_id": None, "display_basis": basis, "height_evidence_ids": [h["evidence_id"] for h in used],
            "source_record_ids": sorted(sources), "fact_evidence": facts, "alternate_preview_candidates": alternates,
        })
    return output


def write_csv(path, rows, keys):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=keys, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, ensure_ascii=False, separators=(",", ":")) if isinstance(v, (list, dict)) else v
                             for k, v in row.items()})


def run(output=RESULTS, database=DEFAULT_DATABASE, policy_path=POLICY, reference=REFERENCE_CLIP):
    before = verify_inputs()
    p = read_json(policy_path)
    parts, origin, ids, overlaps = read_registry(database)
    sources, provenance = load_comparisons(reference)
    comparisons = compare_sources(parts, sources, p["gba_review"])
    gba = load_gba()
    reviews, audit = audit_gba(parts, gba, comparisons, overlaps, p["gba_review"])
    model = floor_training(parts, reviews, p)
    bands = priors(reviews, p["type_prior"])
    rows = build_display(parts, reviews, model, bands, p)
    require(all(set(r["source_record_ids"]).issubset(ids) for r in rows), "试显记录引用了未登记来源")
    valid = [r for r in rows if r["geometry_revision_id"] is not None]
    preview = [r for r in valid if r["display_height_m"] is not None and r["display_height_m"] > 0]
    counters = Counter(r["display_height_method"] for r in preview)
    fact_coverage = {kind: sum(any(h["height_type"] == kind and h["height_value_m"] is not None
                                  for h in r["fact_evidence"]) for r in valid)
                     for kind in ("measured_height", "official_height", "planned_height")}
    require(len(preview) > 0 and len({r["part_id"] for r in valid}) == 296, "预览覆盖基数错误")
    input_hashes = {"registry": REGISTRY_SHA256, "policy": sha256_file(policy_path),
                    "comparison_extract": sha256_file(reference)}
    status = {
        "usable_footprints": len(valid), "parts_total": len(rows), "without_outline": len(rows) - len(valid),
        "preview_positive_heights": len(preview), "preview_by_method": dict(counters),
        "unresolved_valid_footprints": len(valid) - len(preview), "formal_approved_display_heights": 0,
        "fact_evidence_parts_by_type": fact_coverage,
        "parts_with_comparable_external_estimates": sum(any(h["comparable"] for h in hits) for hits in comparisons.values()),
        "batch_review_candidate_parts": sum(r["gba_grade"] in ("A", "B") and not r["review_by_part_required"] for r in preview),
    }
    plan = {"state": "isolated_unapproved_preview", "policy_id": p["policy_id"], "input_sha256": input_hashes,
            "origin": origin, "coverage": status, "rows": rows}
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "display_preview.json", plan)
    write_json(output / "height_coverage.json", status)
    write_json(output / "floor_calibration.json", model)
    write_json(output / "height_audit.json", {"statistics": audit, "records": list(reviews.values()),
                                            "comparison_provenance": provenance, "type_priors": bands})
    write_json(output / "human_review_template.json", {
        "approval_id": "", "reviewer": "", "reviewed_at": "", "reviewed_plan_sha256": sha256_file(output / "display_preview.json"),
        "registry_sha256": REGISTRY_SHA256, "reviewed_policy_sha256": input_hashes["policy"],
        "approve_regular_gba_grades": [], "approve_part_ids": [], "exclude_part_ids": [],
    })
    display = {row["part_id"]: row for row in rows}
    joined = [{**r, "display_height_m": display[r["part_id"]]["display_height_m"],
               "display_height_method": display[r["part_id"]]["display_height_method"]} for r in reviews.values()]
    write_csv(output / "gba_review_checklist.csv", joined, [
        "part_id", "entity_id", "name", "osm_source_id", "geometry_revision_id", "evidence_id", "gba_key", "grade",
        "height_m", "iou_crs84", "iou_epsg32649", "area_m2", "area_height_robust_z", "model_variance", "floor_count",
        "floor_ratio_m", "blocking", "needs_review", "warnings", "display_height_m", "display_height_method",
    ])
    write_csv(output / "display_height_coverage.csv", rows, [
        "part_id", "entity_id", "name", "osm_source_id", "geometry_revision_id", "grouping_status", "gba_grade",
        "special_case", "display_height_m", "display_height_range_m", "display_height_method", "display_height_status",
        "display_approval_id", "height_evidence_ids", "source_record_ids", "review_by_part_required",
    ])
    write_csv(output / "candidate_disagreements.csv",
              ({**hit, "part_id": key, "gba_height_m": row["height_m"]}
               for key, row in reviews.items() for hit in row["comparison_candidates"] if hit["comparable"]),
              ["part_id", "dataset", "source_key", "height_m", "gba_height_m", "delta_m", "iou",
               "target_cover", "source_cover", "comparable"])
    write_json(output / "unknown_evidence_review.json", [
        {**r, "external_intersections": comparisons[r["part_id"]]}
        for r in rows if r["osm_source_id"] in p["special_cases"] and r["osm_source_id"] != "way/301183606"
    ])
    require(before == verify_inputs() and sha256_file(database) == REGISTRY_SHA256, "冻结输入或登记库发生变化")
    return {"coverage": status, "grades": audit["grades"], "floor_validation": {
        k: model[k] for k in ("pair_count_before_screening", "training_count", "mae_m", "rmse_m", "pooled_m_per_floor")
    }}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=RESULTS)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--policy", type=Path, default=POLICY)
    parser.add_argument("--reference", type=Path, default=REFERENCE_CLIP)
    args = parser.parse_args()
    print(json.dumps(run(args.output, args.database, args.policy, args.reference), ensure_ascii=False, indent=2))
