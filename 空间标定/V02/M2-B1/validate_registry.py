"""Validate the draft database, frozen inputs and case-specific acceptance rules."""

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path

sys.dont_write_bytecode = True

from shapely import from_wkb, to_wkb
from shapely.geometry import MultiPolygon, box

from migrate_registry import (
    DORM_ABOVE_FOOD, FOOD, SCIENCE_1, SCIENCE_2_NAME, TRACK,
    insert, inner_ring_count, load_baseline, migrate, osm_buildings, require,
)
from migrate_b1_1 import B1_SHA256, DORM_DATASET, DORM_REVIEW, UPGRADE_SQL, compare_preserved, upgrade
from registry import (
    B1_DATABASE, DEFAULT_DATABASE, HERE, MATCH_PATH, PROJECT_ROOT, Registry, open_readonly, read_json, sha256_file, verify_inputs,
)


def scalar(db, sql, params=()):
    return db.execute(sql, params).fetchone()[0]


def rows(db, sql, params=()):
    return [dict(row) for row in db.execute(sql, params)]


def test_ids_and_sources(db):
    require(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "SQLite 完整性校验失败")
    require(not db.execute("PRAGMA foreign_key_check").fetchall(), "发现无效外键")
    for table, key, kind in (("building_entities", "entity_id", "BLDG"), ("building_parts", "part_id", "PART")):
        ids = [row[0] for row in db.execute(f"SELECT {key} FROM {table}")]
        require(len(ids) == len(set(ids)), f"{key} 重复")
        require(all(re.fullmatch(rf"SYSU-SC-DRAFT-{kind}-[0-9]{{6}}", x) for x in ids), f"{key} 非草案内部 ID")
    require(not scalar(db, "SELECT count(*) FROM height_evidence WHERE trim(confidence) = ''"),
            "高度证据缺少可信度字段")
    for dataset, expected in (("osm_v01", 296), ("gba_v01", 343), ("overture_v01", 166)):
        require(scalar(db, "SELECT count(*) FROM source_records WHERE dataset_id = ?", (dataset,)) == expected,
                f"{dataset} 来源登记不完整")
    require(not scalar(db, """
        SELECT count(*) FROM source_links AS l JOIN source_records AS s USING (source_record_id)
        WHERE s.dataset_id = 'overture_v01'
    """), "Overture 补充记录出现未经审核的实体绑定")


def test_baseline(db, baseline):
    source_rows = baseline["records"]
    migrated = rows(db, "SELECT * FROM baseline_source_bindings ORDER BY snapshot_ordinal")
    require(len(migrated) == len(source_rows) == 296, "冻结匹配行数不一致")
    hashes = scalar(db, "SELECT value FROM registry_meta WHERE key = 'baseline_records_sha256'")
    require(hashes == baseline["canonical_records_sha256"], "规范化匹配哈希未登记")
    bindings = {}
    for expected, actual in zip(source_rows, migrated, strict=True):
        key = expected["osm_source_id"]
        matching = expected["selected_gba"]
        require(actual["osm_source_id"] == key and actual["selection_status"] == expected["selection_status"]
                and actual["baseline_estimated_height_m"] == expected["height_estimated_m"],
                f"冻结匹配行内容发生变化 {key}")
        require(actual["selected_gba_source_id"] == (matching["gba_source_id"] if matching else None),
                f"冻结 GBA 源发生变化 {key}")
        if matching:
            item = db.execute("SELECT * FROM height_evidence WHERE evidence_id = ?", (actual["selected_evidence_id"],)).fetchone()
            revision = scalar(db, "SELECT geometry_revision_id FROM geometry_revisions WHERE part_id = ? AND revision_no = 1",
                              (actual["part_id"],))
            require(item["height_type"] == "model_estimated_height" and item["part_id"] == actual["part_id"]
                    and item["review_status"] == "pending" and item["evidence_scope"] == "target"
                    and item["geometry_match_iou"] == matching["iou_crs84"] and item["iou_crs"] == "OGC:CRS84"
                    and item["geometry_revision_id"] == revision,
                    f"冻结估高类型、归属、IoU 或审核状态变化 {key}")
        bindings[key] = actual
    require(sum(x["selected_evidence_id"] is None for x in migrated) == 8, "冻结未知数异常")
    return bindings


def test_geometry(db, project_root, baseline, bindings):
    osm, _ = osm_buildings(project_root, baseline["records"])
    geometries = {}
    for row in db.execute("SELECT * FROM geometry_revisions"):
        geometry = from_wkb(row["geometry_wkb"])
        require(geometry.is_valid and not geometry.is_empty and not geometry.has_z
                and geometry.geom_type == row["geometry_type"] and row["horizontal_epsg"] == 32649,
                f"无效几何、维度或 CRS {row['geometry_revision_id']}")
        require(hashlib.sha256(row["geometry_wkb"]).hexdigest() == row["geometry_sha256"],
                f"几何内容哈希不符 {row['geometry_revision_id']}")
        if row["revision_role"] == "baseline":
            geometries[row["part_id"]] = (geometry, row["source_record_id"])
    require(len(geometries) == 296, "已登记的冻结几何数量不符")
    holes = 0
    for source_id, binding in bindings.items():
        geometry, source = geometries[binding["part_id"]]
        original = osm[source_id][2]
        require(source == binding["osm_source_record_id"] and geometry.equals_exact(original, tolerance=1e-8),
                f"V01 轮廓坐标或来源不一致 {source_id}")
        holes += bool(inner_ring_count(geometry))
    require(holes == 11, "V01 带内环的几何数量不同")
    contradictions = scalar(db, """
        SELECT count(*) FROM building_parts AS p
        WHERE (p.geometry_state IN ('available', 'candidate_only')) <> EXISTS (
            SELECT 1 FROM geometry_revisions AS g WHERE g.part_id = p.part_id
        )
    """)
    require(not contradictions, "部件几何状态与已存几何版本矛盾")
    return geometries


def test_latest_evidence(db, research, bindings):
    require(not scalar(db, "SELECT count(*) FROM height_evidence WHERE height_type = 'measured_height'"),
            "B1 草案出现未经输入支持的实测高度")
    require(not scalar(db, "SELECT count(*) FROM height_records WHERE height_type = 'display_height'"),
            "B1 草案出现意外数值显示高度")
    require(not scalar(db, "SELECT count(*) FROM height_evidence WHERE review_status <> 'pending'"),
            "B1 草案出现未经人审的高度审批")
    candidate_count = 0
    for i, target in enumerate(research["targets"]):
        key = target["osm_source_id"]
        part = bindings[key]["part_id"]
        registered = rows(db, """
            SELECT h.*, s.dataset_id, s.external_key FROM height_records AS h
            JOIN source_records AS s USING (source_record_id) WHERE h.part_id = ?
        """, (part,))
        revision = scalar(db, "SELECT geometry_revision_id FROM geometry_revisions WHERE part_id = ? AND revision_no = 1", (part,))
        require(scalar(db, """
            SELECT count(*) FROM source_links AS l JOIN source_records AS s USING (source_record_id)
            WHERE l.part_id = ? AND s.dataset_id = 'research_v02' AND s.locator = ?
        """, (part, f"#/targets/{i}")) == 1, f"缺少调查条目来源 {key}")
        raster = [r for r in registered if r["dataset_id"] == "cnbh"]
        require(len(raster) == 1 and raster[0]["evidence_scope"] == "neighborhood"
                and raster[0]["height_value_m"] == target["cnbh_context"].get("area_weighted_median_m")
                and raster[0]["geometry_revision_id"] == revision
                and json.loads(raster[0]["details_json"])["positive_cells"] == target["cnbh_context"]["positive_cells"],
                f"CNBH 背景值或无值记录丢失 {key}")
        for field, dataset in (("cmab_v7_screen", "cmab_v7"), ("globfp_2264_screen", "globfp_2264")):
            expected = []
            for hit in target[field]["top5"]:
                if hit["height_m"] is not None:
                    eligible = hit["passing_iou_with_positive_height"]
                    candidate_count += eligible
                    expected.append((hit["source_key"], hit["height_m"], hit["iou"], "target" if eligible else "comparison", revision))
            actual = [(r["external_key"], r["height_value_m"], r["geometry_match_iou"], r["evidence_scope"], r["geometry_revision_id"])
                      for r in registered if r["dataset_id"] == dataset]
            require(Counter(expected) == Counter(actual), f"遥感候选或适用范围不一致 {key} {dataset}")
    require(candidate_count == 1, "八个目标的几何筛查数不一致")
    for key in TRACK:
        part = bindings[key]["part_id"]
        require(scalar(db, """
            SELECT count(*) FROM height_evidence AS h JOIN source_records AS s USING (source_record_id)
            WHERE h.part_id = ? AND s.dataset_id = 'gba_v01' AND h.evidence_scope = 'comparison' AND h.geometry_match_iou = 0
        """, (part,)) == 1, f"历史源面估高缺失 {key}")
    mid = bindings[TRACK[-1]]["part_id"]
    estimates = rows(db, """
        SELECT height_value_m, geometry_match_iou, evidence_scope FROM height_evidence
        WHERE part_id = ? AND height_type = 'remote_sensing_height' AND evidence_scope IN ('target', 'comparison')
    """, (mid,))
    require(any(round(r["height_value_m"], 2) == 16.34 and round(r["geometry_match_iou"], 4) == 0.6529
                and r["evidence_scope"] == "target" for r in estimates), "田径场 CMAB 候选丢失")
    require(any(round(r["height_value_m"], 2) == 8.60 and round(r["geometry_match_iou"], 4) == 0.4149
                and r["evidence_scope"] == "comparison" for r in estimates), "田径场 3D-GloBFP 差异证据丢失")
    for key in ("way/1415928029", "way/1415928030"):
        part = bindings[key]["part_id"]
        require(scalar(db, """
            SELECT count(*) FROM height_evidence WHERE part_id = ? AND height_type = 'floor_count'
                AND floor_count = 13 AND measurement_reference = 'permitted_above_ground_storeys'
        """, (part,)) == 1, f"官方 13 层证据缺失 {key}")
        require(not scalar(db, """
            SELECT count(*) FROM height_evidence WHERE part_id = ? AND evidence_scope = 'target' AND height_value_m IS NOT NULL
        """, (part,)), f"未知单栋高度已被填入 {key}")


def test_cases(db, registry, bindings, geometries):
    ordinary = bindings["way/301319540"]
    require(len(registry.entity(ordinary["entity_id"])["parts"]) == 1, "普通建筑的实体部件绑定异常")
    food, dorm = (bindings[k] for k in (FOOD, DORM_ABOVE_FOOD))
    group = registry.entity(food["entity_id"])
    require(food["entity_id"] == dorm["entity_id"] and group["identity_state"] == "pending_group"
            and len(group["parts"]) == 2 and {p["use_kind"] for p in group["parts"]} == {"canteen", "residential"},
            "109 栋缺少两部件待核模型")
    require(all(p["membership_review_status"] == "pending" for p in group["parts"])
            and registry.part(dorm["part_id"])["level_min"] == 2, "109 栋成员或 min_level 状态异常")
    require(not registry.vertical_extents(food["part_id"]) and not registry.vertical_extents(dorm["part_id"]),
            "109 栋未经剖面核实便得到米制竖向区间")
    f, d = (geometries[x["part_id"]][0] for x in (food, dorm))
    require(f.covers(d) and abs(f.intersection(d).area - 915.67) < 0.02, "两部件 XY 几何的包含和交叠未复现")
    kinds = {(r["relationship_kind"], r["review_status"]) for r in registry.relationships(group["entity_id"])}
    require({("same_entity", "pending"), ("vertical_stack", "pending")}.issubset(kinds), "109 栋待核关系缺失")
    require(dorm["baseline_estimated_height_m"] == 20.473 and food["baseline_estimated_height_m"] is None,
            "109 栋冻结高度归属错误")
    require(not scalar(db, """
        SELECT count(*) FROM height_evidence AS h JOIN source_records AS s USING (source_record_id)
        WHERE (h.part_id = ? OR h.entity_id = ?) AND s.dataset_id = 'gba_v01' AND s.external_key = 'osm/301183606'
    """, (food["part_id"], food["entity_id"])), "宿舍估高转移至饭堂或整个 109 栋")
    require(len(registry.heights(group["entity_id"])) > len(registry.heights(food["part_id"])),
            "实体查询未保留部件各自的高度证据")

    science = bindings[SCIENCE_1]
    plans = rows(db, """
        SELECT height_value_m, evidence_scope FROM height_evidence WHERE part_id = ? AND height_type = 'planned_height'
    """, (science["part_id"],))
    require({(x["height_value_m"], x["evidence_scope"]) for x in plans} == {(19.95, "component"), (8.90, "component")}
            and len(registry.entity(science["entity_id"])["parts"]) == 1, "1 号楼规划值或部件缺口处理不符")
    missing = registry.missing_footprints()
    require(len(missing) == 1 and missing[0]["entity_name"] == SCIENCE_2_NAME, "2 号楼缺失轮廓无法检索")
    missing_part = missing[0]["part_id"]
    require(registry.part(missing_part)["geometry_state"] == "missing"
            and not registry.geometry_revisions(missing_part), "2 号楼缺失部件带有伪造几何")
    require(not scalar(db, "SELECT count(*) FROM entity_relationships WHERE review_status <> 'pending'"),
            "B1 草案出现未经人审的建筑关系")
    return science["part_id"], food["part_id"], dorm, missing_part


def rejected(db, sql, params=(), *, because):
    try:
        db.execute(sql, params)
    except sqlite3.IntegrityError as error:
        require(because in str(error), f"SQL 失败原因不符 {error}")
    else:
        raise ValueError(f"SQL 违规操作未被拦截 {sql.strip()}")


def test_constraints(readonly, science_part, food_part, dorm, missing_part):
    # Constraint probes use a separate on-disk copy. Integration tests also reopen committed data.
    with tempfile.TemporaryDirectory(prefix="sysu-registry-constraints-") as scratch, closing(
        sqlite3.connect(Path(scratch) / "constraints.sqlite")
    ) as db:
        readonly.backup(db)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        rejected(db, "INSERT INTO building_entities SELECT * FROM building_entities LIMIT 1", because="UNIQUE")
        rejected(db, "INSERT INTO building_parts SELECT * FROM building_parts LIMIT 1", because="UNIQUE")
        rejected(db, "UPDATE building_parts SET entity_id = 'absent' WHERE part_id = ?", (food_part,), because="FOREIGN KEY")
        rejected(db, "INSERT OR REPLACE INTO baseline_matches SELECT * FROM baseline_matches LIMIT 1",
                 because="baseline binding already exists")
        rejected(db, "INSERT OR REPLACE INTO source_records SELECT * FROM source_records LIMIT 1",
                 because="source record already exists")
        plan = db.execute("SELECT * FROM height_evidence WHERE part_id = ? AND height_type = 'planned_height' LIMIT 1",
                          (science_part,)).fetchone()
        rejected(db, "UPDATE height_evidence SET height_type = 'measured_height' WHERE evidence_id = ?",
                 (plan["evidence_id"],), because="immutable")
        fake = dict(plan)
        fake.update(evidence_id="test/measured-from-plan", height_type="measured_height")
        try:
            insert(db, "height_evidence", **fake)
        except sqlite3.IntegrityError as error:
            require("source kind" in str(error), f"规划源实测插入被意外规则拦下 {error}")
        else:
            raise ValueError("规划来源可以新增实测证据")
        rejected(db, "UPDATE entity_relationships SET review_status = 'approved' WHERE relationship_id = 'B1/109/possible-stack'",
                 because="CHECK constraint")

        geometry = dict(db.execute("SELECT * FROM geometry_revisions WHERE part_id = ?", (food_part,)).fetchone())
        copy_fields = tuple(geometry)
        geometry.update(geometry_revision_id="test/invalid-copy", part_id=missing_part)
        placeholders = ", ".join("?" for _ in copy_fields)
        rejected(db, f"INSERT INTO geometry_revisions ({', '.join(copy_fields)}) VALUES ({placeholders})",
                 tuple(geometry.values()), because="state forbids a polygon")

        first = dict(db.execute("SELECT * FROM geometry_revisions WHERE part_id = ?", (food_part,)).fetchone())
        sample = MultiPolygon([box(730000, 2560000, 730004, 2560004), box(730010, 2560010, 730014, 2560014)])
        sample_wkb = to_wkb(sample)
        second = {**first, "geometry_revision_id": "test/multi-part-revision", "revision_no": 2,
                  "predecessor_revision_id": first["geometry_revision_id"], "revision_role": "candidate",
                  "geometry_type": "MultiPolygon", "geometry_wkb": sample_wkb,
                  "geometry_sha256": hashlib.sha256(sample_wkb).hexdigest()}
        insert(db, "geometry_revisions", **second)
        require(from_wkb(db.execute("SELECT geometry_wkb FROM geometry_revisions WHERE geometry_revision_id = ?",
                                   (second["geometry_revision_id"],)).fetchone()[0]).equals(sample)
                and scalar(db, "SELECT count(*) FROM geometry_revisions WHERE part_id = ?", (food_part,)) == 2,
                "MultiPolygon 或几何版本链样本未通过")
        source = scalar(db, "SELECT source_record_id FROM scene_representations LIMIT 1")
        extent_source = scalar(db, "SELECT source_record_id FROM source_records WHERE dataset_id = 'science_check' LIMIT 1")
        for i, (part_id, lower, upper) in enumerate(((food_part, 0.0, 6.0), (dorm["part_id"], 6.0, 30.0)), 1):
            insert(db, "part_vertical_extents", extent_id=f"test/extent/{i}", part_id=part_id, lower_m=lower, upper_m=upper,
                   reference_kind="local_vertical_origin", reference_label="validator-fixture", source_record_id=extent_source,
                   review_status="pending", notes="仅验证区间模型的内存样本。")
        require(scalar(db, "SELECT count(*) FROM part_vertical_extents WHERE reference_label = 'validator-fixture'") == 2,
                "同一图层的两个部件无法保存不同竖向区间")
        rejected(db, "UPDATE part_vertical_extents SET lower_m = 7 WHERE extent_id = 'test/extent/1'", because="immutable")
        competing = dict(db.execute("""
            SELECT h.* FROM height_evidence AS h JOIN baseline_source_bindings AS b USING (part_id)
            WHERE b.osm_source_id = ? AND h.height_type = 'remote_sensing_height' AND h.evidence_scope = 'target'
        """, (TRACK[-1],)).fetchone())
        alias = {**competing, "evidence_id": "test/conflicting-target", "height_value_m": 15.9,
                 "notes": "仅验证多个候选共存的内存样本。"}
        insert(db, "height_evidence", **alias)
        require(scalar(db, """
            SELECT count(*) FROM height_evidence WHERE part_id = ? AND evidence_scope = 'target'
                AND review_status = 'pending' AND height_type = 'remote_sensing_height'
        """, (competing["part_id"],)) == 2, "同一部件的竞争高度未能并存")
        insert(db, "scene_representations", representation_id="test/placeholder", part_id=food_part,
               geometry_revision_id=first["geometry_revision_id"], display_mode="placeholder_height",
               placeholder_height_m=5.0, source_record_id=source, review_status="pending")
        require(scalar(db, "SELECT height_value_m FROM height_records WHERE evidence_id = 'test/placeholder'") == 5.0
                and not scalar(db, "SELECT count(*) FROM height_evidence WHERE evidence_id = 'test/placeholder'"),
                "显示占位值和高度证据未有效隔离")
        db.execute("UPDATE height_evidence SET review_status = 'approved', reviewer = 'validator-fixture' WHERE evidence_id = ?",
                   (dorm["selected_evidence_id"],))
        rejected(db, """
            INSERT INTO scene_representations (representation_id, part_id, geometry_revision_id, display_mode,
              height_evidence_id, source_record_id, review_status) VALUES ('test/transfer', ?, ?, 'evidence_height', ?, ?, 'pending')
        """, (food_part, first["geometry_revision_id"], dorm["selected_evidence_id"], source),
                 because="approved part-specific target evidence")
        local_height = {**competing, "evidence_id": "test/old-geometry-height", "part_id": food_part,
                        "geometry_revision_id": first["geometry_revision_id"], "review_status": "approved",
                        "reviewer": "validator-fixture", "notes": "仅验证旧轮廓证据的内存样本。"}
        insert(db, "height_evidence", **local_height)
        rejected(db, """
            INSERT INTO scene_representations (representation_id, part_id, geometry_revision_id, display_mode,
              height_evidence_id, source_record_id, review_status) VALUES ('test/outdated', ?, ?, 'evidence_height', ?, ?, 'pending')
        """, (food_part, second["geometry_revision_id"], local_height["evidence_id"], source),
                 because="approved part-specific target evidence for its revision")
        require(not db.execute("PRAGMA foreign_key_check").fetchall(), "临时约束样本外键不一致")


def test_revision_b1_1(db, registry, root, bindings):
    require(sha256_file(B1_DATABASE) == B1_SHA256, "B1 原始交付库哈希不符")
    with closing(open_readonly(B1_DATABASE)) as original:
        compare_preserved(original, db)
    metadata = dict(db.execute("SELECT key, value FROM registry_meta"))
    require(metadata["b1_1_schema_sha256"] == sha256_file(UPGRADE_SQL)
            and metadata["b1_source_database_sha256"] == B1_SHA256, "修订架构或源库指纹不符")
    expected = {
        ("floor_count", "floor_information"): 34,
        ("model_estimated_height", "current_candidate"): 288,
        ("model_estimated_height", "historical_reference"): 3,
        ("planned_height", "planned_reference"): 2,
        ("remote_sensing_height", "current_candidate"): 1,
        ("remote_sensing_height", "geometry_match_failed"): 35,
        ("remote_sensing_height", "neighborhood_context"): 9,
    }
    breakdown = registry.height_breakdown()
    require({(row["height_type"], row["evidence_class"]): row["count"] for row in breakdown} == expected,
            "B1.1 高度证据分类或计数不一致")
    require(not scalar(db, "SELECT count(*) FROM eligible_generation_heights")
            and not scalar(db, "SELECT count(*) FROM eligible_generation_representations"),
            "B1.1 草案包含可直接生成的高度或场景记录")
    food_id = bindings[FOOD]["entity_id"]
    require(registry.entity(food_id)["grouping_status"] == "provisional" and not registry.confirmed_parts(food_id)
            and not scalar(db, "SELECT count(*) FROM membership_changes"), "交付库存在已确认的 109 栋分组或草案拆合历史")
    for key in (FOOD, DORM_ABOVE_FOOD):
        require(registry.baseline(key)["membership_confirmed"] == 0 and registry.baseline(key)["grouping_status"] == "provisional",
                "临时归组的来源绑定没有明确状态")
    require(scalar(db, "SELECT sha256 FROM source_datasets WHERE dataset_id = ?", (DORM_DATASET,)) == sha256_file(root / DORM_REVIEW),
            "宿舍楼号核对文件哈希不符")
    dorm_checks = read_json(root / DORM_REVIEW)
    for mapping in dorm_checks["mappings"]:
        part_id = bindings[mapping["osm_source_id"]]["part_id"]
        records = [r for r in registry.source_links(part_id) if r["dataset_id"] == DORM_DATASET]
        require(len(records) == 1 and records[0]["external_key"] == mapping["campus_number"]
                and records[0]["review_status"] == "pending", "图纸对应证据缺失或直接转为人审结论")
        props = json.loads(registry.source(records[0]["source_record_id"])["properties_json"])
        require(props["plan_building_number"] == mapping["plan_building_number"] and props["position"] == mapping["position"]
                and props["support"] == dorm_checks["result"], "161、162 栋图纸北南对应不符")
    science_part = bindings[SCIENCE_1]["part_id"]
    planned = [r for r in registry.heights(science_part) if r["evidence_class"] == "planned_reference"]
    require({(r["height_value_m"], r["component_label"], r["evidence_scope"], r["geometry_revision_id"]) for r in planned}
            == {(19.95, "A1、A2四层主体", "component", None), (8.90, "中部二层屋面", "component", None)},
            "408 栋分部图示值丢失、混用或被绑定到未经确认的局部几何")
    return breakdown


def validate(database=DEFAULT_DATABASE, project_root=PROJECT_ROOT, *, replay=False, integration=False):
    root = Path(project_root).resolve()
    hashes_before = verify_inputs(root)
    baseline, research = load_baseline(root)
    schema_hash = sha256_file(HERE / "schema.sql")
    with Registry(database) as registry, closing(open_readonly(database)) as db:
        version = registry.schema_version
        test_ids_and_sources(db)
        require(scalar(db, "SELECT sha256 FROM source_datasets WHERE dataset_id = 'display_b1'") == schema_hash,
                "登记库和发布的 SQL Schema 版本不一致")
        bindings = test_baseline(db, baseline)
        geometries = test_geometry(db, root, baseline, bindings)
        test_latest_evidence(db, research, bindings)
        cases = test_cases(db, registry, bindings, geometries)
        test_constraints(db, *cases)
        summary = registry.summary()
        breakdown = test_revision_b1_1(db, registry, root, bindings) if version == 2 else None
    replay_sha = None
    if replay:
        with tempfile.TemporaryDirectory(prefix=".registry-replay-", dir=root / "空间标定" / "V02") as scratch:
            path = Path(scratch)
            first, second = path / "first.sqlite", path / "second.sqlite"
            for output in (first, second):
                if version == 1:
                    migrate(output, root)
                else:
                    upgrade(B1_DATABASE, output, root)
            replay_sha = sha256_file(first)
            require(replay_sha == sha256_file(second) == sha256_file(database), "交付库与两次冻结输入重放不同")
    disk_test = None
    if integration:
        from test_registry_integration import run_integration

        disk_test = run_integration(database)
    require(verify_inputs(root) == hashes_before, "冻结文件哈希在校验期间发生变化")
    return {"status": "passed", "schema_version": version, "frozen_inputs_verified": len(hashes_before),
            "baseline_match_sha256": hashes_before[MATCH_PATH.as_posix()], "replay_sha256": replay_sha,
            "checks": [
                "entity_id 和 part_id 唯一，均使用独立草案编号", "SQLite 完整性与全部外键",
                "296 个冻结几何逐面回读与 11 个带内环的面", "所有部件的几何状态及缺失轮廓问题",
                "高度来源、类型、度量口径和审核状态", "规划数据与实测字段隔离",
                "八项未知和历史对照证据可追溯，候选保留差异", "109 栋部件关系、楼层线索及 20.473 米归属",
                "生命科学楼 2 号楼缺失问题可查询，几何为空",
                "临时磁盘库的 MultiPolygon、版本链、竞争估高、竖向区间和显示占位约束",
                "冻结原始数据和原匹配基线未改动",
            ], "summary": summary, "height_breakdown_b1_1": breakdown, "persistent_integration": disk_test}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--project-root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--replay", action="store_true", help="按相应版本复迁两次并比对二进制哈希")
    parser.add_argument("--integration", action="store_true", help="在独立磁盘 SQLite 库测试持久化案例，需要 B1.1")
    args = parser.parse_args()
    print(json.dumps(validate(args.database, args.project_root, replay=args.replay, integration=args.integration),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
