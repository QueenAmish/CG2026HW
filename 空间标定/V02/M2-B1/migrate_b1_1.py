"""Copy the delivered B1 draft and apply the additive B1.1 migration."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

sys.dont_write_bytecode = True

from shapely import from_wkb

from migrate_registry import RegistryImport, insert, require
from registry import (
    B1_DATABASE, DEFAULT_DATABASE, HERE, MATCH_PATH, PROJECT_ROOT, Registry,
    canonical_json, open_readonly, read_json, sha256_file, verify_inputs,
)

B1_SHA256 = "41ccafb8250e2c187c02caa58b22c75bb2c71595482e8ffdf39011d838d25db1"
UPGRADE_SQL = HERE / "schema_b1_1.sql"
DORM_REVIEW = Path("空间标定/V02/M2-B1/dorm_number_crosscheck.json")
DORM_DATASET = "dorm_crosscheck_b1_1"
PRESERVED_TABLES = (
    "baseline_matches", "building_entities", "building_parts", "geometry_revisions",
    "height_evidence", "entity_relationships", "geometry_issues", "part_vertical_extents",
    "scene_representations", "source_datasets", "source_records", "source_links",
)


def new_output(path, root):
    destination = Path(path).resolve()
    require(destination.is_relative_to(root / "空间标定" / "V02"), f"输出须位于 V02 {destination}")
    if destination.exists():
        raise FileExistsError(f"输出已存在 {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    return destination


def register_dorm_crosscheck(db, root):
    path = root / DORM_REVIEW
    evidence = read_json(path)
    require(evidence["result"] == "supported_by_plan_map_and_frozen_outline_order", "东区公寓映射核对状态不明")
    source_ids = {}
    for kind in ("plan", "campus_map"):
        citation = evidence["public_sources"][kind]
        key = citation["source_record_id"]
        source = db.execute("""
            SELECT d.source_url FROM source_records AS s JOIN source_datasets AS d USING (dataset_id)
            WHERE source_record_id = ?
        """, (key,)).fetchone()
        require(source is not None and source["source_url"] == citation["url"], f"图纸引用不一致 {key}")
        source_ids[kind] = key

    w = RegistryImport(db, {DORM_REVIEW.as_posix(): sha256_file(path)})
    w.dataset(DORM_DATASET, "B1.1 东区公寓自编号与校园栋号核对", "research",
              path=DORM_REVIEW, version_label=evidence["checked_on"])
    northings = {}
    require(len(evidence["mappings"]) == 2, "东区宿舍核对需两栋")
    for index, mapping in enumerate(evidence["mappings"]):
        key = mapping["osm_source_id"]
        part = db.execute("""
            SELECT b.part_id, e.campus_number, g.geometry_wkb
            FROM baseline_source_bindings AS b JOIN building_entities AS e USING (entity_id)
            JOIN geometry_revisions AS g ON g.part_id = b.part_id AND g.revision_role = 'baseline'
            WHERE b.osm_source_id = ?
        """, (key,)).fetchone()
        require(part is not None and part["campus_number"] == mapping["campus_number"], f"校园栋号不一致 {key}")
        permit = db.execute("""
            SELECT floor_count FROM height_evidence
            WHERE part_id = ? AND source_record_id = ? AND height_type = 'floor_count'
                AND measurement_reference = 'permitted_above_ground_storeys'
        """, (part["part_id"], mapping["permit_source_record_id"])).fetchone()
        require(permit is not None and permit["floor_count"] == mapping["above_ground_storeys"] == 13,
                f"许可层数或自编号出处不一致 {key}")
        northing = from_wkb(part["geometry_wkb"]).centroid.y
        northings[mapping["position"]] = northing
        source = w.source(DORM_DATASET, mapping["campus_number"], f"#/mappings/{index}",
                          date=evidence["checked_on"],
                          properties={**mapping, "support": evidence["result"], "northing_m": northing,
                                      "plan_source_record_id": source_ids["plan"],
                                      "campus_map_source_record_id": source_ids["campus_map"]})
        w.link(source, "identity", part=part["part_id"], notes="公示总平、校图与 V01 北南顺序一致，登记人审仍待完成。")
    delta = northings["north"] - northings["south"]
    require(delta > 0 and abs(delta - evidence["north_minus_south_centroid_m"]) < 1e-6,
            "冻结轮廓的北南顺序与图纸核对结果不符")


def fingerprint_rows(db, table, columns, predicate="", parameters=()):
    query = f"SELECT {', '.join(columns)} FROM {table} {predicate} ORDER BY rowid"
    records = [
        [value.hex() if isinstance(value, bytes) else value for value in row]
        for row in db.execute(query, parameters)
    ]
    return hashlib.sha256(canonical_json(records).encode("utf-8")).hexdigest()


def compare_preserved(before, after):
    fingerprints = {}
    for table in PRESERVED_TABLES:
        columns = [row["name"] for row in before.execute(f"PRAGMA table_info({table})")]
        predicate = ""
        parameters = ()
        if table in ("source_records", "source_datasets"):
            predicate, parameters = "WHERE dataset_id <> ?", (DORM_DATASET,)
        elif table == "source_links":
            predicate = "WHERE source_record_id NOT IN (SELECT source_record_id FROM source_records WHERE dataset_id = ?)"
            parameters = (DORM_DATASET,)
        old = fingerprint_rows(before, table, columns)
        migrated = fingerprint_rows(after, table, columns, predicate, parameters)
        require(old == migrated, f"B1 原表记录在迁移后发生变化 {table}")
        fingerprints[table] = old
    return fingerprints


def upgrade(source=B1_DATABASE, output=DEFAULT_DATABASE, project_root=PROJECT_ROOT):
    root = Path(project_root).resolve()
    source = Path(source).resolve(strict=True)
    source_hash = sha256_file(source)
    require(source_hash == B1_SHA256, "B1 输入库哈希与交付基线不符")
    hashes = verify_inputs(root)
    output = new_output(output, root)
    schema_hash = sha256_file(UPGRADE_SQL)
    payload = UPGRADE_SQL.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix=".registry-b1-1-", dir=output.parent) as staging:
        candidate = Path(staging) / "registry.sqlite"
        with closing(open_readonly(source)) as before, closing(sqlite3.connect(candidate)) as after:
            require(before.execute("PRAGMA user_version").fetchone()[0] == 1, "待迁移库须为 B1")
            before.backup(after)
            after.row_factory = sqlite3.Row
            after.execute("PRAGMA foreign_keys = ON")
            with after:
                after.executescript("BEGIN IMMEDIATE;\n" + payload)
                after.execute("UPDATE registry_meta SET value = 'b1.1-draft-1' WHERE key = 'schema'")
                insert(after, "registry_meta", key="b1_1_schema_sha256", value=schema_hash)
                insert(after, "registry_meta", key="b1_source_database_sha256", value=source_hash)
                register_dorm_crosscheck(after, root)
                require(not after.execute("PRAGMA foreign_key_check").fetchall(), "B1.1 外键检查失败")
                require(after.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "B1.1 库完整性检查失败")
                fingerprints = compare_preserved(before, after)
        with Registry(source) as before_registry, Registry(candidate) as after_registry:
            report = {
                "status": "b1_1_draft_pending_human_review",
                "b1_database_sha256_before": source_hash,
                "b1_database_sha256_after": sha256_file(source),
                "b1_1_database_sha256": sha256_file(candidate),
                "b1_1_schema_sha256": schema_hash,
                "dorm_crosscheck_sha256": sha256_file(root / DORM_REVIEW),
                "frozen_source_files_verified": len(hashes),
                "frozen_match_file_sha256": hashes[MATCH_PATH.as_posix()],
                "before": before_registry.summary(),
                "after": after_registry.summary(),
                "height_classes_after": after_registry.height_breakdown(),
                "provisional_entities_after": after_registry.connection.execute(
                    "SELECT count(*) FROM building_entities WHERE grouping_status = 'provisional'"
                ).fetchone()[0],
                "generation_ready_heights_after": after_registry.connection.execute(
                    "SELECT count(*) FROM eligible_generation_heights"
                ).fetchone()[0],
                "original_table_row_sha256": fingerprints,
            }
        require(sha256_file(source) == source_hash and verify_inputs(root) == hashes, "迁移期间 B1 或冻结输入发生变化")
        os.link(candidate, output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=B1_DATABASE)
    parser.add_argument("--output", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--project-root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    audit = new_output(args.audit, args.project_root.resolve()) if args.audit else None
    if audit is not None:
        require(audit != args.output.resolve(), "审计 JSON 和数据库须使用不同输出路径")
    result = upgrade(args.source, args.output, args.project_root)
    formatted = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if audit is not None:
        with audit.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(formatted)
    print(formatted, end="")


if __name__ == "__main__":
    main()
