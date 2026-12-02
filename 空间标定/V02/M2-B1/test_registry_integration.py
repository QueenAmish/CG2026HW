"""Write, commit, close and reopen all B1.1 cases on a separate SQLite file."""

import argparse
import hashlib
import json
import sqlite3
import sys
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path

sys.dont_write_bytecode = True

from shapely import from_wkb, to_wkb
from shapely.affinity import translate
from shapely.geometry import MultiPolygon, Polygon, box

from draft_membership import change_draft_membership
from migrate_registry import DORM_ABOVE_FOOD, FOOD, insert, require
from registry import DEFAULT_DATABASE, Registry, open_readonly, sha256_file

EDITOR = "b1.1-integration-test"
FIXTURE_SOURCE = "test/shape-and-identity"
HEIGHT_SOURCE = "test/remote-height"


@contextmanager
def writer(path):
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=rw", uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        yield db


def must_reject(call, expected, error_type=sqlite3.IntegrityError):
    try:
        call()
    except error_type as error:
        require(expected in str(error), f"错误原因不符 {error}")
    else:
        raise ValueError(f"预期被拒绝 {expected}")


def add_fixture_sources(db):
    path = Path(__file__).resolve()
    for key, kind, record in (
        ("test_shapes", "research", FIXTURE_SOURCE), ("test_heights", "remote_height", HEIGHT_SOURCE),
    ):
        insert(db, "source_datasets", dataset_id=key, title=key, source_kind=kind, local_path=str(path),
               sha256=sha256_file(path))
        insert(db, "source_records", source_record_id=record, dataset_id=key, external_key=key,
               locator="persistent integration fixture")


def add_draft_entity(db, entity_id, name):
    insert(db, "building_entities", entity_id=entity_id, name=name,
           identity_state="pending_group", grouping_status="provisional")


def add_geometry(db, part_id, geometry, revision_id, *, revision_no=1, predecessor=None):
    wkb = to_wkb(geometry, byte_order=1, output_dimension=2)
    insert(db, "geometry_revisions", geometry_revision_id=revision_id, part_id=part_id, revision_no=revision_no,
           predecessor_revision_id=predecessor, source_record_id=FIXTURE_SOURCE, revision_role="candidate",
           horizontal_epsg=32649, geometry_type=geometry.geom_type, geometry_wkb=wkb,
           geometry_sha256=hashlib.sha256(wkb).hexdigest(), method="integration fixture", review_status="pending")


def add_fixture_height(db, part_id, revision_id, height_id, meters, *, approved=False):
    insert(db, "height_evidence", evidence_id=height_id, part_id=part_id, geometry_revision_id=revision_id,
           source_record_id=HEIGHT_SOURCE, height_type="remote_sensing_height", height_value_m=meters,
           evidence_scope="target", measurement_reference="integration fixture", geometry_match_iou=0.8,
           iou_crs="EPSG:32649", confidence="geometric_candidate",
           review_status="approved" if approved else "pending", reviewer=EDITOR if approved else None)


def test_geometries_and_competing_heights(path):
    multi = MultiPolygon([box(735001, 2556701, 735011, 2556711), box(735031, 2556731, 735041, 2556741)])
    exterior = box(735101, 2556701, 735151, 2556751)
    hole = box(735121, 2556721, 735131, 2556731)
    courtyard = Polygon(exterior.exterior.coords, [hole.exterior.coords])
    with writer(path) as db:
        add_fixture_sources(db)
        add_draft_entity(db, "test/geometry-group", "仅测试两部件")
        for part_id, geometry, revision_id in (
            ("test/multi", multi, "test/multi-R1"), ("test/courtyard", courtyard, "test/courtyard-R1"),
        ):
            insert(db, "building_parts", part_id=part_id, entity_id="test/geometry-group", name=part_id,
                   part_role="test", use_kind="unknown", geometry_state="candidate_only",
                   membership_source_record_id=FIXTURE_SOURCE, membership_review_status="pending")
            add_geometry(db, part_id, geometry, revision_id)
        db.execute("UPDATE geometry_revisions SET review_status = 'approved', reviewer = ? WHERE geometry_revision_id = 'test/multi-R1'",
                   (EDITOR,))
        add_fixture_height(db, "test/multi", "test/multi-R1", "test/height-a", 14.0)
        add_fixture_height(db, "test/multi", "test/multi-R1", "test/height-b", 16.5)

    with Registry(path) as registry:
        stored_multi = from_wkb(registry.geometry_revisions("test/multi")[0]["geometry_wkb"])
        require(stored_multi.geom_type == "MultiPolygon" and len(stored_multi.geoms) == 2 and stored_multi.equals(multi),
                "MultiPolygon 写入后回读不一致")
        stored_courtyard = from_wkb(registry.geometry_revisions("test/courtyard")[0]["geometry_wkb"])
        require(len(stored_courtyard.interiors) == 1 and stored_courtyard.equals(courtyard),
                "庭院内环写入后回读不一致")
        original_court = registry.baseline("relation/4003088")
        require(len(from_wkb(registry.geometry_revisions(original_court["part_id"])[0]["geometry_wkb"]).interiors) >= 1,
                "冻结庭院内环丢失")
        group = registry.entity("test/geometry-group")
        require({p["part_id"] for p in group["parts"]} == {"test/multi", "test/courtyard"},
                "同一实体的两个部件未同时读回")
        candidates = registry.heights("test/multi")
        require({r["height_value_m"] for r in candidates} == {14.0, 16.5}
                and all((r["evidence_class"], r["generation_state"]) == ("current_candidate", "pending_height_review")
                        for r in candidates)
                and not registry.generation_heights("test/multi"), "竞争高度丢失或被自动采用")


def test_provisional_and_missing(path):
    with Registry(path) as registry:
        food, dorm = (registry.baseline(k) for k in (FOOD, DORM_ABOVE_FOOD))
        group = registry.entity(food["entity_id"])
        require(group["grouping_status"] == "provisional" and len(group["parts"]) == 2,
                "109 栋临时多部件分组异常")
        statuses = {(r["relationship_kind"], r["review_status"]) for r in registry.relationships(group["entity_id"])}
        require({("same_entity", "pending"), ("vertical_stack", "pending")} <= statuses
                and not registry.confirmed_parts(group["entity_id"]), "待核叠置进入了已确认关系")
        missing = registry.missing_footprints()
        require(len(missing) == 1 and missing[0]["entity_name"] == "生命科学楼 2 号楼", "缺失问题不可查询")
        missing_part = missing[0]["part_id"]
        require(not registry.geometry_revisions(missing_part) and registry.current_geometry(missing_part) is None,
                "缺失轮廓出现几何")
    with writer(path) as db:
        must_reject(lambda: db.execute("""
            UPDATE building_parts SET membership_review_status = 'approved', membership_reviewer = ? WHERE part_id = ?
        """, (EDITOR, dorm["part_id"])), "provisional groups cannot be approved")
        must_reject(lambda: add_geometry(db, missing_part, box(735001, 2556701, 735011, 2556711), "test/forbidden-outline"),
                    "state forbids a polygon")
    with Registry(path) as registry:
        require(not registry.geometry_revisions(missing_part) and not registry.confirmed_parts(group["entity_id"])
                and not registry.generation_heights(dorm["part_id"]), "拒绝测试后的读回状态不一致")


def test_revision_validity(path):
    with Registry(path) as registry:
        ordinary = registry.baseline("way/301319540")
        part_id = ordinary["part_id"]
        original_evidence = ordinary["selected_evidence_id"]
        original_revision = registry.geometry_revisions(part_id)[0]
        revision_id = original_revision["geometry_revision_id"]
        second = "test/huaishi-R2"
        scene_source = registry.scene_representations(part_id)[0]["source_record_id"]
    with writer(path) as db:
        db.execute("UPDATE building_parts SET membership_review_status = 'approved', membership_reviewer = ? WHERE part_id = ?",
                   (EDITOR, part_id))
        db.execute("UPDATE height_evidence SET review_status = 'approved', reviewer = ? WHERE evidence_id = ?",
                   (EDITOR, original_evidence))
        db.execute("UPDATE geometry_revisions SET review_status = 'approved', reviewer = ? WHERE geometry_revision_id = ?",
                   (EDITOR, revision_id))
        insert(db, "scene_representations", representation_id="test/old-preview", part_id=part_id,
               geometry_revision_id=revision_id, display_mode="evidence_height", height_evidence_id=original_evidence,
               source_record_id=scene_source, review_status="approved", reviewer=EDITOR)
        add_geometry(db, part_id, translate(from_wkb(original_revision["geometry_wkb"]), xoff=0.25), second,
                     revision_no=2, predecessor=revision_id)
    with Registry(path) as registry:
        require(registry.current_geometry(part_id)["geometry_revision_id"] == revision_id
                and registry.generation_heights(part_id)[0]["evidence_id"] == original_evidence
                and len(registry.generation_representations(part_id)) == 1, "待审新版提前替换已审版")
    with writer(path) as db:
        db.execute("UPDATE geometry_revisions SET review_status = 'approved', reviewer = ? WHERE geometry_revision_id = ?",
                   (EDITOR, second))
        must_reject(lambda: insert(db, "scene_representations", representation_id="test/stale",
                    part_id=part_id, geometry_revision_id=revision_id, display_mode="evidence_height",
                    height_evidence_id=original_evidence, source_record_id=scene_source, review_status="pending"),
                    "approved part-specific target evidence")
    with Registry(path) as registry:
        old = next(row for row in registry.heights(part_id) if row["evidence_id"] == original_evidence)
        require(old["height_value_m"] == ordinary["baseline_estimated_height_m"]
                and old["evidence_class"] == "requires_geometry_rematch" and old["geometry_revision_id"] == revision_id
                and registry.current_geometry(part_id)["geometry_revision_id"] == second
                and not registry.generation_heights(part_id) and not registry.generation_representations(part_id),
                "新版审批后旧证据适用性状态错误")
    with writer(path) as db:
        add_fixture_height(db, part_id, second, "test/new-evidence", 8.0, approved=True)
    with Registry(path) as registry:
        eligible = registry.generation_heights(part_id)
        require(len(eligible) == 1 and eligible[0]["geometry_revision_id"] == second
                and eligible[0]["evidence_id"] == "test/new-evidence", "显式复配到新版的证据未恢复可用性")


def test_draft_split_merge(path):
    with Registry(path) as registry:
        food, dorm = (registry.baseline(k) for k in (FOOD, DORM_ABOVE_FOOD))
        entity_id, dorm_id = food["entity_id"], dorm["part_id"]
        before_geometry = registry.geometry_revisions(dorm_id)
        before_height = dorm["selected_evidence_id"]
    separate = "test/separate-dorm"
    with writer(path) as db:
        add_draft_entity(db, separate, "仅测试拆分")
    common = {"part_ids": (dorm_id,), "source_record_id": FIXTURE_SOURCE, "actor": EDITOR, "reason": "integration fixture"}
    must_reject(
        lambda: change_draft_membership(path, operation_id="test/partial-merge", action="merge",
                                        previous_entity_id=entity_id, new_entity_id=separate, **common),
        "全部部件", ValueError,
    )
    require(change_draft_membership(path, operation_id="test/split", action="split",
                                    previous_entity_id=entity_id, new_entity_id=separate, **common) == 1, "拆分未执行")
    with Registry(path) as registry:
        require([p["part_id"] for p in registry.entity(entity_id)["parts"]] == [food["part_id"]]
                and registry.part(dorm_id)["entity_id"] == separate and len(registry.membership_history(dorm_id)) == 1,
                "拆分未持久化")
        require(registry.baseline(DORM_ABOVE_FOOD)["selected_evidence_id"] == before_height,
                "拆分改变了部件估高绑定")
    merge = {"operation_id": "test/merge", "action": "merge", "previous_entity_id": separate,
             "new_entity_id": entity_id, **common}
    require(change_draft_membership(path, **merge) == 1 and change_draft_membership(path, **merge) == 0,
            "草案合并或重试幂等性异常")
    with Registry(path) as registry:
        retired = registry.entity(separate)
        history = registry.membership_history(dorm_id)
        require(retired["lifecycle_status"] == "retired" and retired["superseded_by_entity_id"] == entity_id
                and not retired["parts"] and {r["action"] for r in history} == {"split", "merge"} and len(history) == 2,
                "合并的退休别名或修改历史未读回")
        require(registry.part(dorm_id)["entity_id"] == entity_id and not registry.confirmed_parts(entity_id)
                and registry.geometry_revisions(dorm_id) == before_geometry
                and registry.baseline(DORM_ABOVE_FOOD)["baseline_estimated_height_m"] == 20.473
                and registry.baseline(DORM_ABOVE_FOOD)["selected_evidence_id"] == before_height,
                "合并改变了归属审核、部件 ID、几何版本或原高度")
        require(all(r["review_status"] == "pending" for r in registry.relationships(entity_id)),
                "草案拆合自动确认了旧关系")


def run_integration(database=DEFAULT_DATABASE):
    database = Path(database).resolve(strict=True)
    checksum = sha256_file(database)
    with tempfile.TemporaryDirectory(prefix="sysu-b11-persistent-sqlite-") as directory:
        path = Path(directory) / "integration.sqlite"
        with closing(open_readonly(database)) as source, closing(sqlite3.connect(path)) as destination:
            require(source.execute("PRAGMA user_version").fetchone()[0] == 2, "持久化集成测试需要 B1.1")
            source.backup(destination)
        require(path.is_file() and path.stat().st_size > 0, "磁盘测试数据库未创建")
        test_geometries_and_competing_heights(path)
        test_provisional_and_missing(path)
        test_revision_validity(path)
        test_draft_split_merge(path)
        with Registry(path) as registry:
            require(registry.connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
                    and not registry.connection.execute("PRAGMA foreign_key_check").fetchall(), "测试库完整性错误")
    require(sha256_file(database) == checksum, "集成测试更改了交付库")
    return {
        "status": "passed",
        "database_kind": "independent_on_disk_sqlite_with_commit_close_reopen",
        "reviewed_database_sha256": checksum,
        "cases": [
            "MultiPolygon", "带庭院的 Polygon", "同一实体多部件", "待核垂直叠置",
            "竞争高度", "缺失轮廓", "几何版本与证据适用性", "草案实体拆分与合并",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    args = parser.parse_args()
    print(json.dumps(run_integration(args.database), ensure_ascii=False, indent=2))
