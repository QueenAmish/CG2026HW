"""Explicit, transactional part movement in a B1.1 draft database."""

import sqlite3
from contextlib import closing
from pathlib import Path


def change_draft_membership(
    database, *, operation_id, action, previous_entity_id, new_entity_id,
    part_ids, source_record_id, actor, reason,
):
    """Move existing part IDs. A split's empty destination must already be registered."""
    parts = tuple(part_ids)
    if action not in {"split", "merge", "move"} or not parts or len(set(parts)) != len(parts):
        raise ValueError("草案关系修改需要有效操作和一组不重复的部件")
    if previous_entity_id == new_entity_id:
        raise ValueError("草案关系修改须包含不同的原实体与目标实体")
    request = (action, previous_entity_id, new_entity_id, source_record_id, actor, reason)
    path = Path(database).resolve(strict=True)
    with closing(sqlite3.connect(f"{path.as_uri()}?mode=rw", uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        if db.execute("PRAGMA user_version").fetchone()[0] != 2:
            raise ValueError("草案部件迁移需要 B1.1")
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("""
            SELECT part_id, action, previous_entity_id, new_entity_id, source_record_id, actor, reason
            FROM membership_changes WHERE operation_id = ?
        """, (operation_id,)).fetchall()
        if previous:
            attempted = {(part, *request) for part in parts}
            if {tuple(row) for row in previous} != attempted:
                raise ValueError(f"操作 ID 已用于另一条草案修改 {operation_id}")
            return 0

        groups = {
            row["entity_id"]: row for row in db.execute("""
                SELECT entity_id, grouping_status, lifecycle_status FROM building_entities
                WHERE entity_id IN (?, ?)
            """, (previous_entity_id, new_entity_id))
        }
        if len(groups) != 2 or any(
            row["lifecycle_status"] != "active" or row["grouping_status"] == "confirmed" for row in groups.values()
        ):
            raise ValueError("草案操作需要两个活动且尚未确认归组的实体")
        members = db.execute("""
            SELECT entity_id, part_id, membership_review_status, membership_source_record_id
            FROM building_parts WHERE entity_id IN (?, ?)
        """, (previous_entity_id, new_entity_id)).fetchall()
        if any(row["membership_review_status"] == "approved" for row in members):
            raise ValueError("已确认部件归属需要另行审核")
        origin = {row["part_id"]: row for row in members if row["entity_id"] == previous_entity_id}
        selected = set(parts)
        if not selected.issubset(origin):
            raise ValueError("部分部件不属于所指定的原实体")
        if action == "split" and (selected == set(origin) or len(origin) != len(members)):
            raise ValueError("拆分须向空的草案实体转移原实体的部分部件")
        if action == "merge" and selected != set(origin):
            raise ValueError("合并须迁移原实体的全部部件")

        db.execute("UPDATE building_entities SET grouping_status = 'provisional' WHERE entity_id = ?", (new_entity_id,))
        db.executemany("""
            INSERT INTO membership_changes (operation_id, part_id, action, previous_entity_id, new_entity_id,
                previous_membership_source_record_id, source_record_id, actor, reason)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [(operation_id, part, action, previous_entity_id, new_entity_id,
               origin[part]["membership_source_record_id"], source_record_id, actor, reason)
              for part in sorted(parts)])
        db.executemany("""
            UPDATE building_parts
            SET entity_id = ?, membership_source_record_id = ?, membership_review_status = 'pending',
                membership_reviewer = NULL
            WHERE part_id = ?
        """, [(new_entity_id, source_record_id, part) for part in sorted(parts)])
        if action == "merge":
            db.execute("""
                UPDATE building_entities SET lifecycle_status = 'retired', superseded_by_entity_id = ?
                WHERE entity_id = ?
            """, (new_entity_id, previous_entity_id))
    return len(parts)
