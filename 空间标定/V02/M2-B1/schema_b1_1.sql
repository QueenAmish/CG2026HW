-- Apply to schema.sql user_version 1 in an upgrade transaction.
ALTER TABLE building_entities ADD COLUMN grouping_status TEXT NOT NULL DEFAULT 'individual'
    CHECK (grouping_status IN ('individual', 'provisional', 'confirmed'));
ALTER TABLE building_entities ADD COLUMN lifecycle_status TEXT NOT NULL DEFAULT 'active'
    CHECK (lifecycle_status IN ('active', 'retired'));
ALTER TABLE building_entities ADD COLUMN superseded_by_entity_id TEXT REFERENCES building_entities(entity_id);

UPDATE building_entities SET grouping_status = 'provisional' WHERE identity_state = 'pending_group';

CREATE TABLE membership_changes (
    operation_id TEXT NOT NULL CHECK (length(trim(operation_id)) > 0),
    part_id TEXT NOT NULL REFERENCES building_parts,
    action TEXT NOT NULL CHECK (action IN ('split', 'merge', 'move')),
    previous_entity_id TEXT NOT NULL REFERENCES building_entities,
    new_entity_id TEXT NOT NULL REFERENCES building_entities,
    previous_membership_source_record_id TEXT NOT NULL REFERENCES source_records,
    source_record_id TEXT NOT NULL REFERENCES source_records,
    actor TEXT NOT NULL CHECK (length(trim(actor)) > 0),
    reason TEXT NOT NULL CHECK (length(trim(reason)) > 0),
    occurred_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (operation_id, part_id),
    CHECK (previous_entity_id <> new_entity_id)
) STRICT;

CREATE INDEX membership_changes_part ON membership_changes(part_id);

CREATE VIEW part_memberships AS
SELECT p.*, e.grouping_status, e.lifecycle_status,
       (p.membership_review_status = 'approved' AND e.grouping_status <> 'provisional'
        AND e.lifecycle_status = 'active') AS membership_confirmed
FROM building_parts AS p
JOIN building_entities AS e USING (entity_id);

CREATE VIEW confirmed_part_memberships AS
SELECT * FROM part_memberships WHERE membership_confirmed = 1;

CREATE VIEW current_geometry_revisions AS
SELECT g.* FROM geometry_revisions AS g
WHERE g.geometry_revision_id = (
    SELECT c.geometry_revision_id FROM geometry_revisions AS c
    WHERE c.part_id = g.part_id AND (c.review_status = 'approved'
                                  OR (c.revision_role = 'baseline' AND c.review_status = 'pending'))
    ORDER BY (c.review_status = 'approved') DESC, c.revision_no DESC
    LIMIT 1
);

CREATE VIEW height_records_classified AS
WITH scoped AS (
    SELECT h.*, g.geometry_revision_id AS current_geometry_revision_id,
           g.review_status AS current_geometry_review_status,
           m.grouping_status, coalesce(m.membership_confirmed, 0) AS membership_confirmed,
           CASE
               WHEN h.geometry_revision_id IS NULL THEN 'not_bound'
               WHEN h.geometry_revision_id = g.geometry_revision_id THEN 'current'
               ELSE 'not_current'
           END AS geometry_applicability
    FROM height_records AS h
    LEFT JOIN current_geometry_revisions AS g ON g.part_id = h.part_id
    LEFT JOIN part_memberships AS m ON m.part_id = h.part_id
), classified AS (
    SELECT scoped.*,
           CASE
               WHEN height_type = 'display_height' THEN 'display_only'
               WHEN height_type = 'floor_count' THEN 'floor_information'
               WHEN height_type = 'planned_height' THEN 'planned_reference'
               WHEN evidence_scope = 'neighborhood' THEN 'neighborhood_context'
               WHEN evidence_scope = 'comparison' AND confidence = 'same_source_key_disjoint_geometry'
                    THEN 'historical_reference'
               WHEN evidence_scope = 'comparison' AND confidence = 'below_geometry_threshold'
                    THEN 'geometry_match_failed'
               WHEN evidence_scope = 'comparison' THEN 'comparison_reference'
               WHEN evidence_scope = 'component' THEN 'component_reference'
               WHEN geometry_applicability = 'not_current' THEN 'requires_geometry_rematch'
               ELSE 'current_candidate'
           END AS evidence_class
    FROM scoped
)
SELECT classified.*,
       CASE
           WHEN evidence_class = 'requires_geometry_rematch' THEN 'needs_geometry_rematch'
           WHEN evidence_class <> 'current_candidate' THEN 'reference_only'
           WHEN review_status = 'rejected' THEN 'rejected'
           WHEN review_status <> 'approved' THEN 'pending_height_review'
           WHEN membership_confirmed = 0 THEN 'pending_identity_review'
           WHEN current_geometry_review_status IS NOT 'approved' THEN 'pending_geometry_review'
           ELSE 'ready'
       END AS generation_state
FROM classified;

CREATE VIEW eligible_generation_heights AS
SELECT * FROM height_records_classified WHERE generation_state = 'ready' AND height_value_m IS NOT NULL;

CREATE VIEW eligible_generation_representations AS
SELECT r.* FROM scene_representations AS r
JOIN eligible_generation_heights AS h
    ON h.evidence_id = r.height_evidence_id AND h.part_id = r.part_id
    AND h.current_geometry_revision_id = r.geometry_revision_id
WHERE r.display_mode = 'evidence_height' AND r.review_status = 'approved';

CREATE TRIGGER b11_insert_entity_group BEFORE INSERT ON building_entities
WHEN (NEW.identity_state = 'pending_group' AND NEW.grouping_status <> 'provisional')
    OR NEW.lifecycle_status <> 'active' OR NEW.superseded_by_entity_id IS NOT NULL BEGIN
    SELECT RAISE(ABORT, 'new draft entity must be active and label pending groups provisional');
END;

CREATE TRIGGER b11_update_entity_group BEFORE UPDATE OF grouping_status, identity_state, lifecycle_status,
    superseded_by_entity_id ON building_entities BEGIN
    SELECT CASE WHEN NEW.identity_state = 'pending_group' AND NEW.grouping_status <> 'provisional'
        THEN RAISE(ABORT, 'pending group must be marked provisional') END;
    SELECT CASE WHEN NEW.grouping_status = 'provisional' AND EXISTS (
        SELECT 1 FROM building_parts WHERE entity_id = OLD.entity_id AND membership_review_status = 'approved'
    ) THEN RAISE(ABORT, 'provisional group cannot have approved memberships') END;
    SELECT CASE WHEN OLD.lifecycle_status = 'retired'
        AND (NEW.lifecycle_status <> OLD.lifecycle_status OR NEW.superseded_by_entity_id IS NOT OLD.superseded_by_entity_id)
        THEN RAISE(ABORT, 'retired entity pointer is immutable') END;
    SELECT CASE WHEN NEW.lifecycle_status = 'active' AND NEW.superseded_by_entity_id IS NOT NULL
        THEN RAISE(ABORT, 'active entity cannot have a successor') END;
    SELECT CASE WHEN OLD.lifecycle_status = 'active' AND NEW.lifecycle_status = 'retired' AND (
        NEW.superseded_by_entity_id IS NULL OR NEW.superseded_by_entity_id = OLD.entity_id
        OR EXISTS (SELECT 1 FROM building_parts WHERE entity_id = OLD.entity_id)
        OR NOT EXISTS (SELECT 1 FROM building_entities
                       WHERE entity_id = NEW.superseded_by_entity_id AND lifecycle_status = 'active')
    ) THEN RAISE(ABORT, 'retirement requires an empty entity and an active successor') END;
END;

CREATE TRIGGER b11_inspect_new_part_membership BEFORE INSERT ON building_parts
WHEN EXISTS (
    SELECT 1 FROM building_entities AS e WHERE e.entity_id = NEW.entity_id
        AND (e.lifecycle_status <> 'active' OR (e.grouping_status = 'provisional' AND NEW.membership_review_status = 'approved'))
) BEGIN
    SELECT RAISE(ABORT, 'membership requires an active entity and provisional groups cannot be approved');
END;

CREATE TRIGGER b11_inspect_changed_membership BEFORE UPDATE OF entity_id, membership_review_status ON building_parts
WHEN EXISTS (
    SELECT 1 FROM building_entities AS e WHERE e.entity_id = NEW.entity_id
        AND (e.lifecycle_status <> 'active' OR (e.grouping_status = 'provisional' AND NEW.membership_review_status = 'approved'))
) BEGIN
    SELECT RAISE(ABORT, 'membership requires an active entity and provisional groups cannot be approved');
END;

CREATE TRIGGER b11_height_scene_gate BEFORE INSERT ON scene_representations
WHEN NEW.display_mode = 'evidence_height' AND NOT EXISTS (
    SELECT 1 FROM eligible_generation_heights AS h
    WHERE h.evidence_id = NEW.height_evidence_id AND h.part_id = NEW.part_id
        AND h.current_geometry_revision_id = NEW.geometry_revision_id
) BEGIN
    SELECT RAISE(ABORT, 'scene requires approved part-specific target evidence for its revision and confirmed membership');
END;

CREATE TRIGGER membership_change_no_replace BEFORE INSERT ON membership_changes
WHEN EXISTS (
    SELECT 1 FROM membership_changes WHERE operation_id = NEW.operation_id AND part_id = NEW.part_id
) BEGIN
    SELECT RAISE(ABORT, 'draft membership change already exists');
END;

CREATE TRIGGER membership_change_no_update BEFORE UPDATE ON membership_changes BEGIN
    SELECT RAISE(ABORT, 'draft membership history is immutable');
END;

CREATE TRIGGER membership_change_no_delete BEFORE DELETE ON membership_changes BEGIN
    SELECT RAISE(ABORT, 'draft membership history is immutable');
END;

PRAGMA user_version = 2;
