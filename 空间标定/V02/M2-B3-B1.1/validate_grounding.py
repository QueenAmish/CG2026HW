"""Check the independent study outputs, prior input hashes, and comparison panels."""

import argparse
import csv
import gzip
import json
import sys
from itertools import combinations
from pathlib import Path

from PIL import Image
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

sys.dont_write_bytecode = True
from analyze_grounding import DECISION, HERE, freeze_check, read_json, require, sha256_file, write_json
from contact_geometry import footprint_projection

BLEND_FILE = "000128_建筑接地策略对照.blend"
FIGURES = ("000128_方案对照.png", "000128_接地剖面对照.png", "000128_原生像元对照.png")


def validate(directory):
    audit = read_json(directory / "原型复核与策略比较.json")
    blend = read_json(directory / "Blender重开校验.json")
    views = read_json(directory / "共同相机与渲染.json")
    require(freeze_check() == audit["input_fingerprints_before_and_after"], "冻结输入或原型哈希改动")
    require(blend["status"] == "passed" and blend["shared_camera"] and set(blend["scenes"]) == {"REF", "A", "B", "C"},
            "独立场景或相机回读缺失")
    selection = read_json(DECISION)
    require(selection["selected_region_id"] == "B3A-01" and selection["decision_status"] == "human_confirmed"
            and selection["active_display_profile"] is None, "选区与显示审批应各自独立")
    with gzip.open(directory / "实验几何与来源.json.gz", "rt", encoding="utf-8") as archive:
        data = json.load(archive)
    outline = Polygon(data["outline_local_xy"])
    geometry = {
        case: {r["layer"]: r["mesh"] for r in rows}
        for case, rows in data["variants"].items()
    }
    require(geometry["A"]["Building_Body"] == geometry["C"]["Building_Body"] == geometry["REF"]["Building_Body"],
            "水平试体在 A 或 C 中被改写")
    outline_deltas = {
        "A_foundation": outline.symmetric_difference(footprint_projection(geometry["A"]["Foundation_Display"])).area,
        "B_body": outline.symmetric_difference(footprint_projection(geometry["B"]["Building_Diagnostic"])).area,
    }
    require(max(outline_deltas.values()) < 1e-5, "独立基础或诊断体改变了原 XY 轮廓")

    pieces = [footprint_projection(geometry["C"][name])
              for name in ("Terrain_Display", "Site_Platform_Display", "Site_Transition_Display")]
    extent = box(*data["review_extent_local_m"])
    mismatch = unary_union(pieces).symmetric_difference(extent).area
    overlapped = max(a.intersection(b).area for a, b in combinations(pieces, 2))
    require(mismatch < .001 and overlapped < .001 and pieces[1].buffer(1e-7).covers(outline),
            "C 的独立显示地形存在孔隙、重叠或覆盖不足")

    inventory = read_json(directory / "37个部件基底分析.json")
    with (directory / "37个部件基底分析.csv").open(encoding="utf-8-sig", newline="") as stream:
        flat = list(csv.DictReader(stream))
    keys = {row["part_id"] for row in inventory["parts"]}
    require(len(keys) == len(inventory["parts"]) == len(flat) == 37
            and keys == {row["part_id"] for row in flat}, "37 个部件应逐个进入两个可读分析表")
    for row in inventory["parts"]:
        require(row["geometry_revision"] and row["true_base_H_m"] is None and row["active_display_base_H_m"] is None,
                "分析值被提升为真实或生效版显示基底")
        for ring in (row["sampling"]["inner"], row["sampling"]["outer"]):
            require(ring["valid_native_pixels"] == len(ring["valid_source_pixels"])
                    and ring["quadrants_occupied"] == len(ring["quadrants"]), "逐部件的原生样本或象限数不一致")

    names = set()
    for row in views.values():
        require(row["matrix_world"] == views["REF"]["matrix_world"]
                and row["orthographic_scale_m"] == views["REF"]["orthographic_scale_m"]
                and row["resolution_px"] == views["REF"]["resolution_px"], "四案渲染的相机参数不同")
        image = directory / row["image"]
        with Image.open(image) as picture:
            require(list(picture.size) == row["resolution_px"], "实际 Blender 原图分辨率不符")
            picture.verify()
        names.add(sha256_file(image))
    require(len(names) == 4, "四个方案渲染结果不应重复")
    for name in FIGURES:
        with Image.open(directory / name) as picture:
            picture.verify()
    write_json(directory / "研究交付校验.json", {
        "status": "passed_numeric_checks_research_pending_human_review",
        "selected_region_id": selection["selected_region_id"], "active_display_profile": None,
        "verified_registry_parts": len(keys), "protected_input_count": len(audit["input_fingerprints_before_and_after"]),
        "native_reference_nodes_retained": blend["original_reference_nodes_in_blend"],
        "common_camera_views": len(names), "blend_sha256": sha256_file(directory / BLEND_FILE),
        "A_B_outline_differences_m2": outline_deltas,
        "C_surface_coverage_difference_m2": mismatch, "C_surface_max_pair_overlap_m2": overlapped,
    })
    print("verified 37 parts, archived input hashes, four render variants, and three comparison sheets")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    validate(parser.parse_args().output)
