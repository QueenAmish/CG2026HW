"""Check native masks, categorical results, signed contact, outputs and hashes."""

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from zipfile import ZipFile

import numpy as np
import rasterio
import shapely
from PIL import Image
from rasterio.io import MemoryFile
from shapely.geometry import shape
from shapely.ops import unary_union

sys.dont_write_bytecode = True
from review_sampling import (DECISION, DEM, FOCUS_PARTS, HERE, PACK, classify, inputs, read_json, require,
                             run, sha256_file, to_utm, write_json)
from mask_sampling import AREA_LIMIT_M2, BITS, OVERTURE_MEMBER, native_cells
from terrain_contact import positive_integrals

RENDERED = ("000128_保守基底方案对照.png", "代表性建筑接地剖面.png", "37部件最终基底状态图.png")
REPLAYABLE = (
    "Confirmed_Building_Mask.geojson", "Potential_Building_Mask_Overture.geojson",
    "逐像元排除原因.json", "修订采样与最终状态.json", "候选部件完整接地诊断.json",
    "候选部件插值敏感性.json", "37部件采样修订前后对照.csv", "37部件最终基底状态.csv",
    "候选部件接地分类.csv", "候选部件插值敏感性.csv", "000128隔离试验几何.json.gz",
)


def check_native_masks(folder):
    masks = read_json(folder / "逐像元排除原因.json")
    rows = masks["cells"]
    expected_shape = tuple(masks["native_grid_shape"])
    require(expected_shape == (45, 63) and len(rows) == 2835 and masks["flag_bits"] == BITS, "逐像元标记数量错误")
    with ZipFile(PACK) as package:
        bytes_dem = package.read(DEM)
        features = read_json(folder / "Potential_Building_Mask_Overture.geojson")["features"]
        frozen = {
            f["id"]: f["geometry"] for f in json.loads(package.read(OVERTURE_MEMBER))["features"]
            if all(s.get("dataset") != "OpenStreetMap" for s in f["properties"]["sources"])
        }
    require(len(features) == len(frozen) == 166 and {f["id"]: f["geometry"] for f in features} == frozen,
            "补充排除层改变了冻结源轮廓")
    require(len(read_json(folder / "Confirmed_Building_Mask.geojson")["features"]) == 296, "主轮廓与补充轮廓须分开")
    centers = shapely.points(np.asarray([r["center_EPSG32649_m"] for r in rows]))
    cells, affine, crs, original_shape = native_cells(bytes_dem, np.asarray([[r["row"], r["col"]] for r in rows]))
    mask = unary_union([to_utm(shape(f["geometry"])) for f in features])
    independent_area = shapely.area(shapely.intersection(cells, mask))
    intersection_flags = independent_area > AREA_LIMIT_M2
    known_flags = np.asarray([r["excluded_flags"]["potential_building"] for r in rows])
    require(np.array_equal(intersection_flags, known_flags), "以完整像元面积重算的潜在建筑标签不同")
    native_codes = np.asarray([sum(bit for key, bit in BITS.items() if r["excluded_flags"][key]) for r in rows])
    require(all(r["bit_code"] == c for r, c in zip(rows, native_codes, strict=True)), "多排除原因位标记错误")
    with rasterio.open(folder / "FABDEM_原生像元排除掩膜.tif") as actual:
        require((actual.height, actual.width) == expected_shape == original_shape and actual.crs == crs and actual.transform == affine
                and np.array_equal(actual.read(1).ravel(), native_codes), "排除掩膜在导出时发生重采样或错位")
    with MemoryFile(bytes_dem) as memory, memory.open() as original:
        original_data = original.read(1, masked=True)
        require(all(original_data[r["row"], r["col"]] == r["H_EGM2008_m"] for r in rows
                    if not r["excluded_flags"]["invalid"]), "源 DEM 像元数值改变")
    missed_center = int(np.sum(intersection_flags & ~shapely.covers(mask, centers)))
    require(missed_center > 0, "未保留仅与边缘相交的潜在污染像元")
    return masks, missed_center


def recheck_classification(folder):
    out = read_json(folder / "修订采样与最终状态.json")
    contacts = {c["part_id"]: c for c in read_json(folder / "候选部件完整接地诊断.json")["parts"]}
    interpolation = read_json(folder / "候选部件插值敏感性.json")
    by_id = interpolation["parts"]
    require(interpolation["same_unaltered_native_node_count"] == 315
            and interpolation["max_bilinear_difference_at_native_node_centres_m"] < 1e-5, "三种方法的源节点不一致")
    source = {r["part_id"]: r for r in out["sampling_records"]}
    old_passed, new_passed = set(), set()
    for key, row in source.items():
        if row["original"]["passing_radius_m"]:
            old_passed.add(key[-6:])
        if row["conservative"]["passing_radius_m"]:
            new_passed.add(key[-6:])
        for ring in ("inner", "outer"):
            old = set(map(tuple, row["original"][ring]["valid_indices_row_col_0_based"]))
            new = set(map(tuple, row["conservative"][ring]["valid_indices_row_col_0_based"]))
            removed = {(r["row"], r["col"]) for r in row["changes"][ring]["removed_previously_valid_native_pixels"]}
            require(new <= old and removed == old - new, "添加掩膜前后样本差异不可追溯")
    require(old_passed == set(FOCUS_PARTS) and new_passed <= {k[-6:] for k in contacts},
            "旧候选或新过筛对象未逐项复核")

    # Analytic reference: a triangle of area 0.5 with signed vertices [1, -1, -1].
    area, volume = positive_integrals(np.asarray([.5]), np.asarray([[1., -1., -1.]]))
    require(math.isclose(area, .125) and math.isclose(volume, 1 / 24), "正间隙的解析积分回归错误")
    limit = out["summary"]["trial_large_gap_threshold_m"]
    convergence = 0.0
    for key, record in contacts.items():
        d = by_id[key]
        for method in d["by_method"].values():
            coverage = method["positive_gap_area_m2"] + method["negative_gap_area_m2"] + method["zero_gap_area_m2"]
            require(abs(coverage - record["footprint_area_m2"]) < 1e-6
                    and method["positive_gap_integral_preview_fill_m3"] >= 0, "整面正负面积或积分不守恒")
        delta = d["by_method"]["native_bilinear"]["last_refinement_absolute_differences"]["negative_gap_area_m2"]
        convergence = max(convergence, delta)
        require(record["geometry_revision"] == d["geometry_revision"] == source[key]["geometry_revision"],
                "候选使用了其他部件的几何版本")
        code, _ = classify(source[key]["conservative_candidate_H_m"] is not None, d, record["adjacent_plan_checks"], limit)
        require(code == record["grounding_class"], "接地分类与形状诊断不一致")
    require(convergence < .01, "双线性负间隙面积细分结果尚未收敛到本轮数值容差")
    with (folder / "37部件最终基底状态.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
        require(len(rows) == 37 and {r["part_id"] for r in rows} == set(source), "最终状态 CSV 成员不一致")
        require(all(not r["true_base_H_m"] and not r["active_display_base_H_m"] for r in rows), "正式基底字段应保持空")
    require(all(r["true_base_H_m"] is None and r["active_display_base_H_m"] is None and not r["can_enter_normal_3d_assembly"]
                for r in out["final_status"]), "误批准了某个试显基底")
    specimen = next(v for key, v in by_id.items() if key.endswith("000128"))
    require(specimen["triangle_diagonal_changes_contact_sign"]
            and specimen["by_method"]["opposite_NE_SW"]["negative_gap_area_m2"] > 0, "000128 插值变号未保留")
    return sorted(new_passed), len(contacts), convergence


def check_replay(folder):
    temp_base = Path(gettempdir()).resolve(strict=True)
    with TemporaryDirectory(prefix="sysu-b3b12-replay-", dir=temp_base) as path:
        destination = Path(path).resolve(strict=True)
        require(destination.parent == temp_base and destination.name.startswith("sysu-b3b12-replay-"), "复现工作路径不正确")
        run(destination)
        for name in REPLAYABLE:
            require(sha256_file(destination / name) == sha256_file(folder / name), f"重算后文件不同 {name}")
    return len(REPLAYABLE)


def validate(folder, replay):
    before = read_json(folder / "输入核对记录.json")["input_files_sha256"]
    require(before == inputs(), "冻结输入超出上一轮核对范围")
    require(read_json(DECISION)["active_display_profile"] is None, "当前显示配置仍待人类批准")
    masks, outside_centers = check_native_masks(folder)
    passed, contacts, convergence = recheck_classification(folder)
    readback = read_json(folder / "000128隔离试验回读.json")
    require(readback["passed"] and len(readback["scenes"]) == 4 and readback["reference_native_nodes"] == 315
            and readback["scenes"]["OLD_A"]["preview_base_z_m"] == 14.32
            and readback["scenes"]["NEW_A"]["preview_base_z_m"] == 14.31, "冻结与复核的 000128 试体未一同保留")
    cameras = read_json(folder / "000128对照相机与原图.json")
    for view in cameras.values():
        require(view["camera_matrix"] == cameras["OLD_REF"]["camera_matrix"]
                and view["orthographic_scale_m"] == cameras["OLD_REF"]["orthographic_scale_m"], "新旧视图相机不一致")
        with Image.open(folder / view["image"]) as image:
            require(list(image.size) == view["image_wh"], "渲染尺寸与记录不一致")
            image.verify()
    for name in RENDERED:
        with Image.open(folder / name) as image:
            image.verify()
    count = check_replay(folder) if replay else None
    after = inputs()
    require(before == after, "读取或试验期间旧资产有改动")
    write_json(folder / "自动化验证结果.json", {
        "status": "passed_numerical_validation_without_profile_approval",
        "native_grid_cells": len(masks["cells"]), "overture_flags_with_center_outside": outside_centers,
        "perimeter_screen_survivors": passed, "diagnosed_contact_parts": contacts,
        "maximum_bilinear_negative_area_change_last_refinement_m2": convergence,
        "protected_input_count": len(after), "reports_rendered": len(RENDERED), "repeatable_numeric_files": count,
        "blender_file_sha256": sha256_file(folder / "000128_保守基底接地隔离诊断.blend"),
    })
    hash_file = "输入和输出哈希清单.json"
    digest_list = {p.relative_to(folder).as_posix(): sha256_file(p) for p in sorted(folder.rglob("*"))
                   if p.is_file() and p.name != hash_file and "__pycache__" not in p.parts}
    write_json(folder / hash_file, {"algorithm": "SHA-256", "inputs": after, "outputs": digest_list,
                                    "hash_manifest_excludes_itself": True})
    print(f"{len(after)} input and {len(digest_list)} output hashes; {outside_centers} potential cells have centers outside the shapes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    validate(args.output, args.replay)
