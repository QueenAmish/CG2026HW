"""Small-sample floor models trained and evaluated against GBA estimates."""

from collections import defaultdict

import numpy as np

from registry_input import require


def summary(values):
    array = np.asarray(values, dtype=float)
    return {label: float(np.quantile(array, q)) for label, q in
            (("min", 0), ("p10", .1), ("p50", .5), ("p90", .9), ("max", 1))}


def fit_coefficients(rows, cfg, known_types):
    by_type = defaultdict(list)
    for row in rows:
        by_type[row["use_class"]].append(row)
    pooled = float(np.median([row["height_m"] / row["floors"] for row in rows]))
    fit = {}
    for use, group in sorted(by_type.items()):
        levels = [row["floors"] for row in group]
        enough = (use in known_types and len(group) >= cfg["minimum_type_pairs"]
                  and len(set(levels)) >= cfg["minimum_distinct_levels"])
        fit[use] = {
            "n": len(group),
            "distinct_levels": len(set(levels)),
            "floor_range": [min(levels), max(levels)],
            "observed_m_per_floor": summary([r["height_m"] / r["floors"] for r in group]),
            "supported_separate_slope": enough,
        }
    return pooled, fit


def calibrate(rows, cfg, known_types):
    require(len(rows) >= cfg["minimum_training_pairs"], "楼层估高训练样本不足")
    pooled, groups = fit_coefficients(rows, cfg, known_types)
    rows_out = []
    for row in rows:
        # Hold out the whole entity, including any future additional parts.
        train = [r for r in rows if r["entity_id"] != row["entity_id"]]
        require(bool(train), "组间交叉验证缺训练数据")
        fold_pool, fold_groups = fit_coefficients(train, cfg, known_types)
        group = fold_groups.get(row["use_class"])
        used_type = bool(group and group["supported_separate_slope"])
        coefficient = group["observed_m_per_floor"]["p50"] if used_type else fold_pool
        predicted = coefficient * row["floors"]
        rows_out.append({**row, "prediction_m": predicted, "residual_m": row["height_m"] - predicted,
                         "pooled_prediction_m": fold_pool * row["floors"], "used_separate_slope": used_type})
    errors = np.array([r["residual_m"] for r in rows_out])
    pooled_errors = np.array([r["height_m"] - r["pooled_prediction_m"] for r in rows_out])
    residual_width = max(cfg["minimum_half_width_m"], float(np.quantile(np.abs(errors), cfg["residual_quantile"])))
    return {
        "study_target": "GBA 相对估高参考，非实测",
        "equation": "height = floors * median(training GBA height / floor count)",
        "cross_validation": "leave-one-entity-out; fit coefficients afresh in every fold",
        "training_count": len(rows),
        "pooled_m_per_floor": pooled,
        "pooled_floor_range": [min(r["floors"] for r in rows), max(r["floors"] for r in rows)],
        "groups": groups,
        "mae_m": float(np.mean(np.abs(errors))),
        "rmse_m": float(np.sqrt(np.mean(errors ** 2))),
        "pooled_mae_m": float(np.mean(np.abs(pooled_errors))),
        "residual_quantile": cfg["residual_quantile"],
        "residual_half_width_m": residual_width,
        "out_of_fold": rows_out,
    }


def predict(model, floors, use_class, cfg, *, proxy=False):
    group = model["groups"].get(use_class)
    use_specific = bool(group and group["supported_separate_slope"])
    coefficient = group["observed_m_per_floor"]["p50"] if use_specific else model["pooled_m_per_floor"]
    value = floors * coefficient
    # Small corroborating strata inform the display range, not a standalone fitted slope.
    floor_range = group["floor_range"] if group and group["n"] >= 2 else model["pooled_floor_range"]
    distance = max(floor_range[0] - floors, floors - floor_range[1], 0)
    width = (model["residual_half_width_m"] + distance * cfg["extrapolation_extra_per_floor_m"]
             + (cfg["scope_proxy_extra_m"] if proxy else 0))
    lo, hi = max(1.0, value - width), value + width
    if group and group["n"] >= 2 and not use_specific:
        ratios = group["observed_m_per_floor"]
        lo = min(lo, max(1.0, floors * ratios["min"]))
        hi = max(hi, floors * ratios["max"])
    return {
        "value_m": value, "interval_m": [lo, hi], "floors": floors, "use_class": use_class,
        "coefficient_m_per_floor": coefficient, "fit": "type_supported" if use_specific else "pooled",
        "type_sample_n": group["n"] if group else 0, "applicable_floor_range": floor_range,
        "extrapolation_stories": distance, "whole_footprint_scope_proxy": proxy,
        "interval_definition": "折外绝对残差经验分位加外推／范围修正；小用途组仅扩充试显范围。",
    }
