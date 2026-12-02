"""Materialize a display-only plan after a person supplies an explicit review."""

import argparse
import json
from datetime import date
from pathlib import Path

from registry_input import REGISTRY_SHA256, read_json, require, sha256_file


def approve(plan_path, review_path):
    plan = read_json(plan_path)
    review = read_json(review_path)
    require(plan["state"] == "isolated_unapproved_preview", "需要原始隔离预览计划")
    require(review.get("approval_id", "").strip() and review.get("reviewer", "").strip(), "需要人工填写审核人和批准编号")
    date.fromisoformat(review.get("reviewed_at", ""))
    require(review["reviewed_plan_sha256"] == sha256_file(plan_path), "审核对应的预览计划指纹不符")
    require(review["reviewed_policy_sha256"] == plan["input_sha256"]["policy"], "审核对应的规则指纹不符")
    require(review["registry_sha256"] == plan["input_sha256"]["registry"] == REGISTRY_SHA256, "登记库指纹不符")
    grades = set(review["approve_regular_gba_grades"])
    require(grades <= {"A", "B"}, "批量等级只接受 A 或 B，其他条目须逐部件审批")
    explicit = set(review["approve_part_ids"])
    exclusions = set(review["exclude_part_ids"])
    rows_by_id = {p["part_id"]: p for p in plan["rows"]}
    require((explicit | exclusions) <= set(rows_by_id) and not explicit.intersection(exclusions), "批准或排除名单有无效部件")
    bulk = {p["part_id"] for p in plan["rows"] if p["gba_grade"] in grades and not p["review_by_part_required"]
            and p["display_height_method"] == "gba_candidate"}
    include = (bulk | explicit) - exclusions
    require(bool(include), "审批文件未提供可采用部件")
    selected = []
    for key in sorted(include):
        row = rows_by_id[key]
        require(row["display_height_m"] is not None and row["geometry_revision_id"], f"无法批准缺轮廓或显示高度的部件 {key}")
        selected.append({**row, "display_height_status": "human_approved_display_only",
                         "display_approval_id": review["approval_id"]})
    return {"state": "human_approved_display_plan", "approval": review, "policy_id": plan["policy_id"],
            "input_sha256": plan["input_sha256"], "origin": plan["origin"], "rows": selected,
            "approved_display_parts": len(selected), "usable_footprints": plan["coverage"]["usable_footprints"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = approve(args.plan, args.review)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"approved_display_parts": result["approved_display_parts"], "output": str(args.output)}, ensure_ascii=False))
