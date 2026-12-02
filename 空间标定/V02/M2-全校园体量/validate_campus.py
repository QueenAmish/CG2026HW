"""Check the released terrain, building contact, render framing and provenance."""

import argparse
import gzip
import json
from pathlib import Path

import numpy as np
import shapely
from PIL import Image
from shapely.geometry import shape
from shapely.ops import unary_union

from campus_inputs import DECISION, HEIGHT_PLAN, HERE, digest, input_lock, read_json, require, save_json, xy_area_batch

BLEND = "中山大学南校园_全校园体量.blend"
FIGURES = ("全校北向总览.png", "全校园三维总览.png", "中轴与园东局部.png")


def check_render(folder, views):
    for label, rec in views.items():
        with Image.open(folder / rec["image"]) as image:
            require(tuple(rec["resolution_px"]) == image.size, "相机图像尺寸与记录不同")
            values = np.asarray(image, dtype=float)[:, :, :3]
        if label in {"top", "oblique"}:
            contrast = np.max(np.abs(values - values[0, 0]), axis=2) > 16
            r, c = np.where(contrast)
            require(len(r) > values.shape[0] * values.shape[1] / 10 and np.ptp(c) > values.shape[1] * .60
                    and np.ptp(r) > values.shape[0] * .30, "全校园渲染有远场裁切或取景异常")
    for name in FIGURES:
        with Image.open(folder / name) as image:
            image.verify()


def validate(output):
    stats = read_json(output / "全校园体量统计.json")
    ref = read_json(output / "冻结输入核验.json")["SHA256"]
    require(input_lock() == ref and read_json(DECISION)["active_display_profile"] is None, "冻结输入或审批状态不同")
    body = read_json(output / "体量来源与接地.json")
    layer = read_json(output / "校内空间数据.json")
    qa = read_json(output / "Blender回读验收.json")
    cfg = read_json(HERE / "体量参数.json")
    with gzip.open(output / "校园场景数据.json.gz", "rt", encoding="utf-8") as stream:
        payload = json.load(stream)
    p = [r["part_id"] for r in body["parts"]]
    targets = {r["part_id"]: r["geometry_revision_id"] for r in read_json(HEIGHT_PLAN)["rows"] if r["geometry_revision_id"] is not None}
    require(len(p) == len(set(p)) == 296 and set(p) == set(targets), "登记部件与渲染体量不一一对应")
    require(all(r["geometry_revision"] == targets[r["part_id"]] and r["true_base_H_m"] is None and r["true_height_m"] is None
                and r["profile_approved"] is False for r in body["parts"]), "来源几何版本或真实高程状态有误")
    require(len(body["road_sources"]) == 171 and len(layer["water"]) == 6 and len(layer["open_areas"]) == 28,
            "基础公共空间漏项")

    campus = shape(layer["terrain_clip_local_xy"])
    mesh = payload["terrain_mesh"]
    vv, ff = np.asarray(mesh["vertices"]), np.asarray(mesh["faces"])
    areal = float(xy_area_batch(vv[ff]).sum())
    require(abs(areal - campus.area) < .02, "校园连续地面覆盖面积有误")
    buildings = [shape(r["shape"]) for r in layer["mass_outlines"]]
    taken = unary_union(buildings)
    require(campus.buffer(.0001).covers(taken) and abs(sum(p.area for p in buildings) - taken.area) < .001,
            "可见的全校体量之间存在平面叠置")
    grade_shapes = [shape(r["limit"]) for r in layer["site_platforms"]]
    require(abs(sum(p.area for p in grade_shapes) - unary_union(grade_shapes).area) < .001, "试显整平范围彼此覆盖")
    require(max(stats[k] for k in ("aggregate_site_max_cut_m", "aggregate_site_max_fill_m")) <= cfg["max_site_delta_m"],
            "建筑试显挖填超过设定幅度")
    require(stats["terrain_interpolation"]["native_centre_error_m"] < 1e-9
            and stats["terrain_interpolation"]["cell_corner_envelope_overshoot_m"] < 1e-9, "原生高程保留或限幅验证失败")
    for w in stats["water_modes"]:
        if w.get("maximum_water_zone_adjustment_m") is not None:
            require(w["maximum_water_zone_adjustment_m"] <= cfg["max_lake_delta_m"], "水平试显水面周边超过幅度上限")
    require(qa["passed"] and qa["no_texture_images_used_by_materials"] and qa["native_nodes"] == 2835
            and len(qa["body_checks"]) == 296 and qa["max_ground_contact_error_m"] < .004, "真实 Blender 回读未通过")
    require(qa["preview_tree_count"] == len(payload["trees"]) and qa["max_procedural_tree_root_error_m"] < .004,
            "树冠代理地面或数量异常")
    tree = np.asarray([r["xyz"] for r in payload["trees"]])
    blocked = taken.union(unary_union([shape(x["geometry_local"]) for x in layer["water"]]))
    require(shapely.contains_xy(campus, tree[:, 0], tree[:, 1]).all()
            and not shapely.intersects_xy(blocked, tree[:, 0], tree[:, 1]).any(), "树木落入建筑水面或越出校园")
    check_render(output, read_json(output / "相机与渲染.json"))
    proof = {"status": "passed_campus_massing_preview", "visible_registered_part_checks": len(p),
             "sampled_bottom_contacts": sum(r["bottom_point_count"] for r in qa["body_checks"]),
             "maximum_contact_difference_in_reopened_blend_m": qa["max_ground_contact_error_m"],
             "frozen_files": len(ref), "render_sheets": len(FIGURES), "native_height_values": qa["native_nodes"],
             "texture_images_used": False, "max_site_delta_m": max(stats[k] for k in ("aggregate_site_max_cut_m", "aggregate_site_max_fill_m")),
             "blend_sha256": digest(output / BLEND)}
    save_json(output / "交付验证.json", proof)
    manifest = "输入输出哈希清单.json"
    require(ref == input_lock(), "上游冻结资料在验收中发生变化")
    save_json(output / manifest, {"algorithm": "SHA-256", "inputs": ref, "outputs": {
        f.relative_to(output).as_posix(): digest(f) for f in sorted(output.rglob("*"))
        if f.is_file() and f.name != manifest and "__pycache__" not in f.parts}})
    print(json.dumps(proof, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    validate(parser.parse_args().output)
