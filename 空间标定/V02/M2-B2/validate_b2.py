"""Run B2 policy checks and optional independent Blender readback fixtures."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from shapely.geometry import MultiPolygon, Polygon, box

from build_scene import DEFAULT_BLENDER, PARAMETERS, PLAN, RESULTS, build, mesh_payload, run_blender
from display_approval import approve
from geometry_mesh import build_mesh
from registry_input import (DEFAULT_DATABASE, HERE, REGISTRY_SHA256, canonical_json, read_json, read_registry,
                            require, sha256_file, verify_inputs, write_json)


def rejected(call, message):
    try:
        call()
    except ValueError:
        return
    raise ValueError(message)


def verify_height_plan(plan, parts, cfg, results):
    rows = {row["part_id"]: row for row in plan["rows"]}
    require(len(plan["rows"]) == len(rows) == 297, "重复或缺少部件")
    valid = [r for r in rows.values() if r["geometry_revision_id"]]
    require(len(valid) == 296 and all(r["display_height_m"] > 0 for r in valid), "有效轮廓需要明确正值预览策略")
    require(all(r["display_height_status"] == "preview_pending_review" and r["display_approval_id"] is None
                for r in valid), "预览被写成正式采用")
    require(all(r["display_height_range_m"][0] <= r["display_height_m"] <= r["display_height_range_m"][1] for r in valid),
            "预览值不在配置区间内")
    require(all(not (f["height_type"] in ("measured_height", "official_height") and f["height_value_m"] is not None)
                for r in rows.values() for f in r["fact_evidence"]), "预览值写入了未有来源的事实高度")
    audit = read_json(results / "height_audit.json")
    require(len(audit["records"]) == 288 and sum(audit["statistics"]["grades"].values()) == 288, "缺少冻结 GBA 审核条目")
    require(all(r["blocking"] or r["needs_review"] for r in audit["records"] if r["grade"] in ("C", "D")), "受限候选理由缺失")
    require(len({p.baseline["selected_gba_source_id"] for p in parts if p.baseline and p.baseline["selected_evidence_id"]}) == 288,
            "冻结匹配数量或唯一性有变化")
    pairs = {r["osm_source_id"]: r for r in rows.values()}
    require(pairs["way/952731576"]["use_class"] == "dining"
            and pairs["way/952731576"]["display_height_method"] == "floor_inference"
            and pairs["way/301183606"]["display_height_m"] == 20.473, "109 栋用途或高度归属错误")
    require(all(pairs[x]["display_basis"]["floors"] == 13 and pairs[x]["display_height_m"] != 51.3
                for x in ("way/1415928029", "way/1415928030")), "公寓许可层数未正确使用")
    science = pairs["way/1554041545"]
    require(science["display_basis"]["whole_footprint_scope_proxy"] and science["display_height_method"] == "floor_inference"
            and {h["height_value_m"] for h in science["fact_evidence"] if h["height_type"] == "planned_height"} == {19.95, 8.90},
            "408 栋部件规划证据或整体代理异常")
    model = read_json(results / "floor_calibration.json")
    require(model["training_count"] == len(model["out_of_fold"]) and model["mae_m"] > 0
            and model["residual_half_width_m"] >= cfg["floor_model"]["minimum_half_width_m"], "楼层模型验证记录缺失")
    return rows, pairs


def multipart_fixture(origin, cfg):
    e, n = origin["easting_m"], origin["northing_m"]
    a = box(e, n, e + 30, n + 25)
    hole = box(e + 5, n + 5, e + 12, n + 12)
    a = Polygon(a.exterior.coords, [hole.exterior.coords])
    b = box(e + 48, n, e + 65, n + 11)
    multipolygon = MultiPolygon([a, b])
    closed = build_mesh(multipolygon, origin, 8.0, 2.5, cfg["checks"])
    wire = build_mesh(multipolygon, origin, None, -0.5, cfg["checks"])
    require(closed["qa"]["polygon_components"] == closed["qa"]["mesh_connected_components"] == 2
            and closed["qa"]["holes"] == 1 and closed["qa"]["courtyard_filled_m2"] == 0
            and not closed["qa"]["nonmanifold_edges"], "MultiPolygon 或内环闭合试验失败")
    require(not wire["faces"] and wire["qa"]["mesh_connected_components"] == 3, "二维多环模式失败")
    require(closed == build_mesh(multipolygon, origin, 8.0, 2.5, cfg["checks"]), "合成几何重建不同")
    return closed


def verify_and_replay(blender, results, replay):
    results = Path(results)
    plan_path = results / "display_preview.json"
    plan = read_json(plan_path)
    parts, origin, _, _ = read_registry(DEFAULT_DATABASE)
    protected_hashes = verify_inputs()
    policy = read_json(HERE / "height_policy.json")
    cfg = read_json(PARAMETERS)
    rows, source_rows = verify_height_plan(plan, parts, policy, results)
    initial_payload = read_json(results / "scene" / "mesh_payload.json")
    require(initial_payload["source_plan_sha256"] == sha256_file(plan_path), "交付场景指向旧版显示计划")
    receipt = read_json(results / "scene" / "blender_readback.json")
    require(receipt["status"] == "passed" and len(receipt["objects"]) == 9
            and receipt["max_axis_error_m"] < cfg["checks"]["blender_world_tolerance_m"], "交付场景检查记录异常")
    objects = {r["osm_source_id"]: r for r in receipt["objects"]}
    require(objects["relation/4003088"]["qa"]["holes"] == 1 and objects["relation/4003088"]["qa"]["courtyard_filled_m2"] == 0,
            "真实庭院屋顶封盖不符")
    require(objects["way/301183606"]["entity_id"] == objects["way/952731576"]["entity_id"]
            and objects["way/301183606"]["part_id"] != objects["way/952731576"]["part_id"]
            and objects["way/301183606"]["separate_preview"], "109 的 Mesh 部件或独立展示异常")
    require(all(r["qa"]["nonmanifold_edges"] == r["qa"]["normal_errors"] == r["qa"]["duplicate_faces"] == 0
                for r in receipt["objects"]), "样本几何质量错误")
    synth = multipart_fixture(origin, cfg)
    template = results / "human_review_template.json"
    rejected(lambda: approve(plan_path, template), "空白审批表被采用")
    with tempfile.TemporaryDirectory(prefix="sysu-b2-validation-") as directory:
        stage = Path(directory)
        reviewer = read_json(template)
        reviewer.update(reviewer="automated fixture only", approval_id="fixture-only", reviewed_at="2026-12-01",
                        approve_regular_gba_grades=["A"])
        review = stage / "fixture-review.json"
        write_json(review, reviewer)
        allowed = approve(plan_path, review)
        expected = {r["part_id"] for r in plan["rows"] if r["gba_grade"] == "A" and not r["review_by_part_required"]
                    and r["display_height_method"] == "gba_candidate"}
        require({r["part_id"] for r in allowed["rows"]} == expected, "批量审批纳入特殊案例或待审等级不符")
        allowed_part = allowed["rows"][0]["part_id"]
        approved_mesh = mesh_payload(plan_path, review, included=[allowed_part])
        require(approved_mesh["objects"][0]["display_approval_id"] == "fixture-only", "审批未进入显示层")
        wrong = {**reviewer, "reviewed_plan_sha256": "0" * 64}
        write_json(stage / "invalid-review.json", wrong)
        rejected(lambda: approve(plan_path, stage / "invalid-review.json"), "过期审批仍被接受")
        modified = read_json(PARAMETERS)
        middle, small, west = (source_rows[k] for k in ("way/301319525", "way/1554041547", "way/301319465"))
        missing = next(p for p in parts if p.geometry is None)
        modified["alternate_evidence_by_part_id"][middle["part_id"]] = middle["alternate_preview_candidates"][0]["evidence_id"]
        modified["mode_by_part_id"][small["part_id"]] = "footprint"
        modified["display_base_by_part_id"][west["part_id"]] = 3.0
        params = stage / "fixture-parameters.json"
        write_json(params, modified)
        variants = mesh_payload(plan_path, parameters=params,
                                included=[middle["part_id"], small["part_id"], west["part_id"], missing.part_id])
        modes = {row["display_height_method"]: row for row in variants["objects"]}
        require(set(modes) == {"alternate_candidate", "flat_footprint", "placeholder"}
                and round(modes["alternate_candidate"]["display_height_m"], 2) == 16.34
                and modes["flat_footprint"]["display_height_m"] is None
                and modes["placeholder"]["display_base_m"] == 3
                and [p["part_id"] for p in variants["skipped"]] == [missing.part_id], "高度模式或缺失轮廓处理异常")
        playback = None
        if replay:
            second = build(stage / "replay", blender, plan=plan_path, render=False)
            require(second["mesh_payload_sha256"] == receipt["mesh_payload_sha256"]
                    and second["readback_geometry_sha256"] == receipt["readback_geometry_sha256"], "两次生成的几何不同")
            test_path = stage / "variants"
            test_path.mkdir()
            test_object = {**variants["objects"][0], **synth, "part_id": "fixture-multipolygon",
                           "entity_id": "fixture-multipolygon", "name": "Synthetic MultiPolygon", "osm_source_id": "fixture",
                           "geometry_revision": "fixture", "display_height_m": 8.0, "display_base_m": 2.5,
                           "source_record_ids": [], "height_evidence_ids": []}
            variants["objects"].extend([approved_mesh["objects"][0], test_object])
            path = test_path / "mesh_payload.json"
            variants["mesh_payload_sha256"] = hashlib.sha256(canonical_json(variants["objects"]).encode("utf-8")).hexdigest()
            write_json(path, variants)
            runner = HERE / "blender_backend.py"
            run_blender(blender, runner, "build", path, test_path, "no_render")
            run_blender(blender, runner, "verify", path, test_path, "no_render")
            checked = read_json(test_path / "blender_readback.json")
            require(checked["status"] == "passed" and len(checked["objects"]) == 5, "Blender 显示模式持久化试验失败")
            playback = {
                "scene_geometry_sha256": second["readback_geometry_sha256"],
                "case_replay_objects": len(second["objects"]),
                "mode_fixture_objects": len(checked["objects"]),
                "mode_fixture_geometry_sha256": checked["readback_geometry_sha256"],
            }
    require(verify_inputs() == protected_hashes and sha256_file(DEFAULT_DATABASE) == REGISTRY_SHA256,
            "冻结文件或登记库发生变化")
    return {"status": "passed", "protected_files_verified": len(protected_hashes), "all_height_rows": len(rows),
            "validated_scene_objects": len(receipt["objects"]), "blender_max_axis_error_m": receipt["max_axis_error_m"],
            "replay": playback, "synthetic_multipolygon": synth["qa"],
            "checks": ["事实与显示分离", "288 条 GBA 审核", "296 个非零预览策略", "四个专项案例",
                       "九个 Blender Mesh 回读", "MultiPolygon、庭院、平面和世界坐标", "空白／过期审批拒绝与精确的 A 批量授权",
                       "占位、待审替代候选、平面、指定显示基底及已批准试验", "缺失轮廓保留空几何", "冻结文件未变"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=RESULTS)
    parser.add_argument("--blender", type=Path, default=DEFAULT_BLENDER)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    info = verify_and_replay(args.blender, args.results, args.replay)
    write_json(args.results / "validation_report.json", info)
    print(json.dumps(info, ensure_ascii=False, indent=2))
