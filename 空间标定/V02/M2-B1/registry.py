"""Read-only Building Registry API and frozen-input verification."""

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parents[2]
B1_DATABASE = HERE / "building_registry_draft.sqlite"
DEFAULT_DATABASE = HERE / "building_registry_b1_1_draft.sqlite"
INPUT_LOCK = HERE / "inputs.lock.json"
CALIBRATION_DIR = Path("空间标定")
REVIEW_DIR = CALIBRATION_DIR / "V02" / "M2审查"
V01_DIR = CALIBRATION_DIR / "V01"
OSM_PATH = Path("资料/南校园_OSM快照_2026-11-30.json.gz")
PACK_PATH = Path("资料/南校园_空间标定补充数据.zip")
MATCH_PATH = REVIEW_DIR / "osm_gba_matches_v01.json"
EVIDENCE_PATH = REVIEW_DIR / "m2_building_height_evidence_v02.json"
AUDIT_PATH = REVIEW_DIR / "m2_v01_input_audit.json"
EARLIER_REPORT_PATH = REVIEW_DIR / "8项未知楼高补查.md"
V01_REFERENCE_PATH = V01_DIR / "坐标基准与校验_V01.json"
GBA_MEMBER = "south-campus-gba-lod1-height-estimates.geojson"
OVERTURE_MEMBER = "south-campus-overture-buildings.geojson"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_file(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_inputs(project_root=PROJECT_ROOT):
    root = Path(project_root).resolve()
    expected = read_json(INPUT_LOCK)["files_sha256"]
    for relative, sha256 in sorted(expected.items()):
        source = (root / relative).resolve()
        if not source.is_relative_to(root) or not source.is_file():
            raise FileNotFoundError(f"缺少冻结输入 {relative}")
        actual = sha256_file(source)
        if actual != sha256:
            raise ValueError(f"冻结输入哈希不匹配 {relative}\n期望 {sha256}\n实际 {actual}")
    return expected


def open_readonly(database=DEFAULT_DATABASE):
    path = Path(database).resolve(strict=True)
    connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA query_only = ON")
    return connection


class Registry:
    """Query draft identities, exact source bindings and unselected evidence."""

    def __init__(self, database=DEFAULT_DATABASE):
        self.connection = open_readonly(database)
        self.schema_version = self.connection.execute("PRAGMA user_version").fetchone()[0]
        if self.schema_version not in (1, 2):
            self.connection.close()
            raise ValueError(f"不支持的建筑登记库版本 {self.schema_version}")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.connection.close()

    def _rows(self, sql, params=()):
        return [dict(row) for row in self.connection.execute(sql, params)]

    def _row(self, sql, params=()):
        row = self.connection.execute(sql, params).fetchone()
        return dict(row) if row is not None else None

    def summary(self):
        return self._row("""
            SELECT (SELECT count(*) FROM building_entities) AS entities,
                   (SELECT count(*) FROM building_parts) AS parts,
                   (SELECT count(*) FROM geometry_revisions) AS geometry_revisions,
                   (SELECT count(*) FROM source_datasets) AS source_datasets,
                   (SELECT count(*) FROM source_records) AS source_records,
                   (SELECT count(*) FROM height_evidence) AS height_evidence,
                   (SELECT count(*) FROM height_evidence WHERE height_type = 'measured_height') AS measured_heights,
                   (SELECT count(*) FROM part_vertical_extents) AS vertical_extents,
                   (SELECT count(*) FROM baseline_matches) AS baseline_total,
                   (SELECT count(selected_evidence_id) FROM baseline_matches) AS baseline_matched,
                   (SELECT count(*) FROM baseline_matches WHERE selected_evidence_id IS NULL) AS baseline_unknown,
                   (SELECT count(*) FROM entity_relationships WHERE review_status = 'pending') AS pending_relationships,
                   (SELECT count(*) FROM missing_footprints) AS missing_footprints,
                   (SELECT count(*) FROM scene_representations) AS scene_records
        """)

    def baseline(self, osm_source_id):
        if self.schema_version == 2:
            return self._row("""
                SELECT b.*, p.grouping_status, p.membership_confirmed
                FROM baseline_source_bindings AS b JOIN part_memberships AS p USING (part_id)
                WHERE b.osm_source_id = ?
            """, (osm_source_id,))
        return self._row("SELECT * FROM baseline_source_bindings WHERE osm_source_id = ?", (osm_source_id,))

    def baseline_unknown(self):
        if self.schema_version == 2:
            return self._rows("""
                SELECT b.*, p.grouping_status, p.membership_confirmed
                FROM baseline_source_bindings AS b JOIN part_memberships AS p USING (part_id)
                WHERE b.selected_evidence_id IS NULL ORDER BY b.snapshot_ordinal
            """)
        return self._rows("""
            SELECT * FROM baseline_source_bindings WHERE selected_evidence_id IS NULL ORDER BY snapshot_ordinal
        """)

    def entity(self, entity_id):
        entity = self._row("SELECT * FROM building_entities WHERE entity_id = ?", (entity_id,))
        if entity is not None:
            table = "part_memberships" if self.schema_version == 2 else "building_parts"
            entity["parts"] = self._rows(f"SELECT * FROM {table} WHERE entity_id = ? ORDER BY part_id", (entity_id,))
        return entity

    def part(self, part_id):
        table = "part_memberships" if self.schema_version == 2 else "building_parts"
        return self._row(f"SELECT * FROM {table} WHERE part_id = ?", (part_id,))

    def geometry_revisions(self, part_id):
        return self._rows("""
            SELECT * FROM geometry_revisions WHERE part_id = ? ORDER BY revision_no
        """, (part_id,))

    def heights(self, subject_id):
        view = "height_records_classified" if self.schema_version == 2 else "height_records"
        return self._rows(f"""
            SELECT * FROM {view}
            WHERE part_id = ? OR entity_id = ? OR part_id IN (SELECT part_id FROM building_parts WHERE entity_id = ?)
            ORDER BY record_layer, evidence_id
        """, (subject_id,) * 3)

    def _require_b1_1(self):
        if self.schema_version != 2:
            raise ValueError("此查询需要 B1.1 版建筑登记库")

    def height_breakdown(self):
        self._require_b1_1()
        return self._rows("""
            SELECT height_type, evidence_class, generation_state, count(*) AS count
            FROM height_records_classified GROUP BY height_type, evidence_class, generation_state ORDER BY 1, 2, 3
        """)

    def confirmed_parts(self, entity_id):
        self._require_b1_1()
        return self._rows("""
            SELECT * FROM confirmed_part_memberships WHERE entity_id = ? ORDER BY part_id
        """, (entity_id,))

    def current_geometry(self, part_id):
        self._require_b1_1()
        return self._row("SELECT * FROM current_geometry_revisions WHERE part_id = ?", (part_id,))

    def generation_heights(self, part_id):
        self._require_b1_1()
        return self._rows("""
            SELECT * FROM eligible_generation_heights WHERE part_id = ? ORDER BY evidence_id
        """, (part_id,))

    def generation_representations(self, part_id):
        self._require_b1_1()
        return self._rows("""
            SELECT * FROM eligible_generation_representations WHERE part_id = ? ORDER BY representation_id
        """, (part_id,))

    def membership_history(self, subject_id):
        self._require_b1_1()
        return self._rows("""
            SELECT * FROM membership_changes
            WHERE part_id = ? OR previous_entity_id = ? OR new_entity_id = ?
            ORDER BY occurred_at, operation_id, part_id
        """, (subject_id,) * 3)

    def relationships(self, subject_id):
        return self._rows("""
            SELECT r.* FROM entity_relationships AS r
            LEFT JOIN building_parts AS a ON a.part_id = r.subject_part_id
            LEFT JOIN building_parts AS b ON b.part_id = r.object_part_id
            WHERE r.subject_entity_id = ? OR r.subject_part_id = ? OR r.object_entity_id = ?
                OR r.object_part_id = ? OR a.entity_id = ? OR b.entity_id = ?
            ORDER BY r.relationship_id
        """, (subject_id,) * 6)

    def source(self, source_record_id):
        return self._row("""
            SELECT s.*, d.title, d.source_kind, d.version_label, d.reference_epoch, d.local_path, d.sha256,
                   d.archive_member, d.member_sha256, d.source_url, d.original_crs, d.license_note
            FROM source_records AS s JOIN source_datasets AS d USING (dataset_id)
            WHERE s.source_record_id = ?
        """, (source_record_id,))

    def source_links(self, subject_id):
        return self._rows("""
            SELECT l.*, s.external_key, s.dataset_id FROM source_links AS l
            JOIN source_records AS s USING (source_record_id)
            WHERE l.part_id = ? OR l.entity_id = ? ORDER BY l.link_id
        """, (subject_id, subject_id))

    def issues(self, subject_id):
        return self._rows("""
            SELECT i.* FROM geometry_issues AS i
            LEFT JOIN building_parts AS p USING (part_id)
            WHERE i.entity_id = ? OR i.part_id = ? OR p.entity_id = ? ORDER BY i.issue_id
        """, (subject_id,) * 3)

    def missing_footprints(self):
        return self._rows("SELECT * FROM missing_footprints ORDER BY entity_id, part_id")

    def scene_representations(self, part_id):
        return self._rows("""
            SELECT * FROM scene_representations WHERE part_id = ? ORDER BY representation_id
        """, (part_id,))

    def vertical_extents(self, part_id):
        return self._rows("SELECT * FROM part_vertical_extents WHERE part_id = ? ORDER BY extent_id", (part_id,))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd in ("summary", "baseline_unknown", "missing_footprints", "height_breakdown"):
        commands.add_parser(cmd)
    for cmd in ("baseline", "entity", "part", "geometry_revisions", "heights", "relationships",
                "source", "source_links", "issues", "scene_representations", "vertical_extents",
                "confirmed_parts", "current_geometry", "generation_heights", "generation_representations", "membership_history"):
        commands.add_parser(cmd).add_argument("identifier")
    args = parser.parse_args()
    with Registry(args.database) as registry:
        method = getattr(registry, args.command)
        value = method() if not hasattr(args, "identifier") else method(args.identifier)
        print(json.dumps(value, ensure_ascii=False, indent=2, default=lambda blob: blob.hex()))


if __name__ == "__main__":
    main()
