PRAGMA foreign_keys = ON;
PRAGMA user_version = 1;

CREATE TABLE registry_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
) STRICT;

CREATE TABLE source_datasets (
    dataset_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_kind TEXT NOT NULL CHECK (source_kind IN (
        'osm', 'geometry_reference', 'height_model', 'remote_height', 'official_plan',
        'official_document', 'measurement', 'research', 'display_policy'
    )),
    version_label TEXT,
    reference_epoch TEXT,
    local_path TEXT,
    sha256 TEXT CHECK (sha256 IS NULL OR length(sha256) = 64),
    archive_member TEXT,
    member_sha256 TEXT CHECK (member_sha256 IS NULL OR length(member_sha256) = 64),
    source_url TEXT,
    original_crs TEXT,
    license_note TEXT,
    CHECK ((local_path IS NULL) = (sha256 IS NULL)),
    CHECK ((archive_member IS NULL) = (member_sha256 IS NULL)),
    CHECK (archive_member IS NULL OR local_path IS NOT NULL),
    CHECK (local_path IS NOT NULL OR source_url IS NOT NULL)
) STRICT;

CREATE TABLE source_records (
    source_record_id TEXT PRIMARY KEY,
    dataset_id TEXT NOT NULL REFERENCES source_datasets,
    external_key TEXT NOT NULL,
    locator TEXT NOT NULL,
    source_date TEXT,
    properties_json TEXT NOT NULL DEFAULT '{}' CHECK (json_type(properties_json) = 'object'),
    UNIQUE (dataset_id, external_key)
) STRICT;

CREATE TABLE building_entities (
    entity_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    campus_number TEXT,
    identity_state TEXT NOT NULL CHECK (identity_state IN ('source_seeded', 'documented', 'pending_group')),
    notes TEXT NOT NULL DEFAULT ''
) STRICT;

CREATE TABLE building_parts (
    part_id TEXT PRIMARY KEY,
    entity_id TEXT NOT NULL REFERENCES building_entities,
    name TEXT NOT NULL,
    part_role TEXT NOT NULL,
    use_kind TEXT NOT NULL,
    geometry_state TEXT NOT NULL CHECK (geometry_state IN ('available', 'candidate_only', 'missing', 'unresolved')),
    membership_source_record_id TEXT NOT NULL REFERENCES source_records,
    membership_review_status TEXT NOT NULL CHECK (membership_review_status IN ('pending', 'approved', 'rejected')),
    membership_reviewer TEXT,
    level_min INTEGER,
    level_max INTEGER,
    level_reference TEXT,
    level_source_record_id TEXT REFERENCES source_records,
    notes TEXT NOT NULL DEFAULT '',
    CHECK (membership_review_status = 'pending' OR length(trim(coalesce(membership_reviewer, ''))) > 0),
    CHECK (level_min IS NULL OR level_max IS NULL OR level_min <= level_max),
    CHECK (
        (level_min IS NULL AND level_max IS NULL AND level_reference IS NULL AND level_source_record_id IS NULL)
        OR ((level_min IS NOT NULL OR level_max IS NOT NULL) AND level_reference IS NOT NULL AND level_source_record_id IS NOT NULL)
    )
) STRICT;

CREATE TABLE source_links (
    link_id INTEGER PRIMARY KEY,
    source_record_id TEXT NOT NULL REFERENCES source_records,
    entity_id TEXT REFERENCES building_entities,
    part_id TEXT REFERENCES building_parts,
    link_kind TEXT NOT NULL CHECK (link_kind IN (
        'identity', 'outline', 'use_document', 'research_screen',
        'historical_footprint_candidate', 'owner_conflict', 'possible_source_match'
    )),
    review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'approved', 'rejected')),
    reviewer TEXT,
    notes TEXT NOT NULL DEFAULT '',
    CHECK ((entity_id IS NULL) <> (part_id IS NULL)),
    CHECK (review_status = 'pending' OR length(trim(coalesce(reviewer, ''))) > 0)
) STRICT;

CREATE TABLE geometry_revisions (
    geometry_revision_id TEXT PRIMARY KEY,
    part_id TEXT NOT NULL REFERENCES building_parts,
    revision_no INTEGER NOT NULL CHECK (revision_no > 0),
    predecessor_revision_id TEXT,
    source_record_id TEXT NOT NULL REFERENCES source_records,
    revision_role TEXT NOT NULL CHECK (revision_role IN ('baseline', 'candidate', 'survey')),
    horizontal_epsg INTEGER NOT NULL CHECK (horizontal_epsg = 32649),
    geometry_type TEXT NOT NULL CHECK (geometry_type IN ('Polygon', 'MultiPolygon')),
    geometry_wkb BLOB NOT NULL CHECK (length(geometry_wkb) > 0),
    geometry_sha256 TEXT NOT NULL CHECK (length(geometry_sha256) = 64),
    method TEXT NOT NULL,
    review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'approved', 'rejected')),
    reviewer TEXT,
    UNIQUE (part_id, revision_no),
    UNIQUE (part_id, geometry_revision_id),
    FOREIGN KEY (part_id, predecessor_revision_id) REFERENCES geometry_revisions (part_id, geometry_revision_id),
    CHECK ((revision_no = 1) = (predecessor_revision_id IS NULL)),
    CHECK (geometry_revision_id <> predecessor_revision_id),
    CHECK (review_status = 'pending' OR length(trim(coalesce(reviewer, ''))) > 0)
) STRICT;

CREATE TABLE height_evidence (
    evidence_id TEXT PRIMARY KEY,
    entity_id TEXT REFERENCES building_entities,
    part_id TEXT REFERENCES building_parts,
    source_record_id TEXT NOT NULL REFERENCES source_records,
    height_type TEXT NOT NULL CHECK (height_type IN (
        'measured_height', 'official_height', 'planned_height',
        'remote_sensing_height', 'model_estimated_height', 'floor_count'
    )),
    height_value_m REAL CHECK (height_value_m IS NULL OR (height_value_m > 0 AND height_value_m < 1e308)),
    floor_count INTEGER CHECK (floor_count IS NULL OR floor_count > 0),
    evidence_scope TEXT NOT NULL CHECK (evidence_scope IN ('target', 'component', 'comparison', 'neighborhood')),
    component_label TEXT,
    measurement_reference TEXT NOT NULL CHECK (length(trim(measurement_reference)) > 0),
    vertical_datum TEXT,
    observation_date TEXT,
    uncertainty_m REAL CHECK (uncertainty_m IS NULL OR (uncertainty_m >= 0 AND uncertainty_m < 1e308)),
    confidence TEXT NOT NULL CHECK (length(trim(confidence)) > 0),
    geometry_match_iou REAL CHECK (geometry_match_iou BETWEEN 0 AND 1),
    iou_crs TEXT,
    geometry_revision_id TEXT,
    review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'approved', 'rejected')),
    reviewer TEXT,
    notes TEXT NOT NULL DEFAULT '',
    details_json TEXT NOT NULL DEFAULT '{}' CHECK (json_type(details_json) = 'object'),
    UNIQUE (part_id, evidence_id),
    FOREIGN KEY (part_id, geometry_revision_id) REFERENCES geometry_revisions (part_id, geometry_revision_id),
    CHECK ((entity_id IS NULL) <> (part_id IS NULL)),
    CHECK (geometry_revision_id IS NULL OR part_id IS NOT NULL),
    CHECK ((geometry_match_iou IS NULL) = (iou_crs IS NULL)),
    CHECK (geometry_match_iou IS NULL OR part_id IS NULL OR geometry_revision_id IS NOT NULL),
    CHECK (evidence_scope <> 'component' OR length(trim(coalesce(component_label, ''))) > 0),
    CHECK (evidence_scope <> 'neighborhood' OR (
        height_type = 'remote_sensing_height' AND geometry_match_iou IS NULL
    )),
    CHECK ((height_type = 'floor_count' AND floor_count IS NOT NULL AND height_value_m IS NULL)
        OR (height_type <> 'floor_count' AND floor_count IS NULL
            AND (height_value_m IS NOT NULL OR evidence_scope = 'neighborhood'))),
    CHECK (review_status = 'pending' OR length(trim(coalesce(reviewer, ''))) > 0)
) STRICT;

CREATE TABLE part_vertical_extents (
    extent_id TEXT PRIMARY KEY,
    part_id TEXT NOT NULL REFERENCES building_parts,
    lower_m REAL NOT NULL CHECK (lower_m > -1e308 AND lower_m < 1e308),
    upper_m REAL NOT NULL CHECK (upper_m > -1e308 AND upper_m < 1e308),
    reference_kind TEXT NOT NULL CHECK (reference_kind IN ('absolute_datum', 'local_vertical_origin')),
    reference_label TEXT NOT NULL CHECK (length(trim(reference_label)) > 0),
    source_record_id TEXT NOT NULL REFERENCES source_records,
    review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'approved', 'rejected')),
    reviewer TEXT,
    notes TEXT NOT NULL DEFAULT '',
    CHECK (lower_m < upper_m),
    CHECK (review_status = 'pending' OR length(trim(coalesce(reviewer, ''))) > 0)
) STRICT;

CREATE TABLE entity_relationships (
    relationship_id TEXT PRIMARY KEY,
    subject_entity_id TEXT REFERENCES building_entities,
    subject_part_id TEXT REFERENCES building_parts,
    object_entity_id TEXT REFERENCES building_entities,
    object_part_id TEXT REFERENCES building_parts,
    relationship_kind TEXT NOT NULL CHECK (relationship_kind IN (
        'same_entity', 'vertical_stack', 'horizontal_part', 'historical_footprint',
        'undetermined', 'distinct_neighbor'
    )),
    source_record_id TEXT NOT NULL REFERENCES source_records,
    review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'approved', 'rejected')),
    reviewer TEXT,
    notes TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}' CHECK (json_type(details_json) = 'object'),
    CHECK ((subject_entity_id IS NULL) <> (subject_part_id IS NULL)),
    CHECK ((object_entity_id IS NULL) <> (object_part_id IS NULL)),
    CHECK (coalesce(subject_entity_id, subject_part_id) <> coalesce(object_entity_id, object_part_id)),
    CHECK (relationship_kind <> 'vertical_stack' OR (subject_part_id IS NOT NULL AND object_part_id IS NOT NULL)),
    CHECK (review_status = 'pending' OR length(trim(coalesce(reviewer, ''))) > 0)
) STRICT;

CREATE TABLE geometry_issues (
    issue_id TEXT PRIMARY KEY,
    entity_id TEXT REFERENCES building_entities,
    part_id TEXT REFERENCES building_parts,
    issue_kind TEXT NOT NULL CHECK (issue_kind IN (
        'missing_footprint', 'section_required', 'identity_conflict', 'height_disagreement', 'component_outline_needed'
    )),
    issue_status TEXT NOT NULL CHECK (issue_status IN ('open', 'resolved')),
    source_record_id TEXT NOT NULL REFERENCES source_records,
    locator_lon REAL CHECK (locator_lon BETWEEN -180 AND 180),
    locator_lat REAL CHECK (locator_lat BETWEEN -90 AND 90),
    locator_note TEXT,
    notes TEXT NOT NULL,
    resolver TEXT,
    CHECK ((entity_id IS NULL) <> (part_id IS NULL)),
    CHECK ((locator_lon IS NULL) = (locator_lat IS NULL)),
    CHECK (locator_lon IS NULL OR length(trim(coalesce(locator_note, ''))) > 0),
    CHECK (issue_status = 'open' OR length(trim(coalesce(resolver, ''))) > 0)
) STRICT;

CREATE TABLE scene_representations (
    representation_id TEXT PRIMARY KEY,
    part_id TEXT NOT NULL REFERENCES building_parts,
    geometry_revision_id TEXT,
    display_mode TEXT NOT NULL CHECK (display_mode IN ('flat_footprint', 'omitted', 'evidence_height', 'placeholder_height')),
    height_evidence_id TEXT,
    placeholder_height_m REAL CHECK (placeholder_height_m IS NULL OR (placeholder_height_m > 0 AND placeholder_height_m < 1e308)),
    source_record_id TEXT NOT NULL REFERENCES source_records,
    review_status TEXT NOT NULL CHECK (review_status IN ('pending', 'approved', 'rejected')),
    reviewer TEXT,
    notes TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (part_id, geometry_revision_id) REFERENCES geometry_revisions (part_id, geometry_revision_id),
    FOREIGN KEY (part_id, height_evidence_id) REFERENCES height_evidence (part_id, evidence_id),
    CHECK ((display_mode = 'omitted') = (geometry_revision_id IS NULL)),
    CHECK ((display_mode = 'evidence_height') = (height_evidence_id IS NOT NULL)),
    CHECK ((display_mode = 'placeholder_height') = (placeholder_height_m IS NOT NULL)),
    CHECK (review_status = 'pending' OR length(trim(coalesce(reviewer, ''))) > 0)
) STRICT;

CREATE TABLE baseline_matches (
    osm_source_record_id TEXT PRIMARY KEY REFERENCES source_records,
    snapshot_ordinal INTEGER NOT NULL UNIQUE CHECK (snapshot_ordinal > 0),
    part_id TEXT NOT NULL UNIQUE REFERENCES building_parts,
    selected_evidence_id TEXT UNIQUE,
    selection_status TEXT NOT NULL CHECK (selection_status IN (
        'reference_match', 'no_candidate_at_threshold', 'candidate_assigned_to_other_osm_feature'
    )),
    FOREIGN KEY (part_id, selected_evidence_id) REFERENCES height_evidence (part_id, evidence_id),
    CHECK ((selection_status = 'reference_match') = (selected_evidence_id IS NOT NULL))
) STRICT;

CREATE INDEX parts_by_entity ON building_parts (entity_id);
CREATE INDEX source_links_by_part ON source_links (part_id);
CREATE INDEX source_links_by_entity ON source_links (entity_id);
CREATE INDEX evidence_by_part ON height_evidence (part_id);
CREATE INDEX evidence_by_entity ON height_evidence (entity_id);
CREATE INDEX extents_by_part ON part_vertical_extents (part_id);
CREATE INDEX issues_by_kind ON geometry_issues (issue_kind, issue_status);

CREATE VIEW baseline_source_bindings AS
SELECT b.snapshot_ordinal, s.external_key AS osm_source_id, p.entity_id, b.part_id, b.osm_source_record_id,
       b.selected_evidence_id, b.selection_status, g.external_key AS selected_gba_source_id,
       h.height_value_m AS baseline_estimated_height_m
FROM baseline_matches AS b
JOIN source_records AS s ON s.source_record_id = b.osm_source_record_id
JOIN building_parts AS p ON p.part_id = b.part_id
LEFT JOIN height_evidence AS h ON h.evidence_id = b.selected_evidence_id
LEFT JOIN source_records AS g ON g.source_record_id = h.source_record_id;

CREATE VIEW height_records AS
SELECT h.evidence_id, h.entity_id, h.part_id, h.source_record_id, h.height_type, h.height_value_m,
       h.floor_count, h.evidence_scope, h.component_label, h.measurement_reference, h.vertical_datum,
       h.observation_date, s.source_date, h.uncertainty_m, h.confidence, h.geometry_match_iou, h.iou_crs,
       h.geometry_revision_id, h.review_status, h.reviewer, h.notes, h.details_json, 'height_evidence' AS record_layer
FROM height_evidence AS h
JOIN source_records AS s USING (source_record_id)
UNION ALL
SELECT r.representation_id, NULL, r.part_id, r.source_record_id, 'display_height',
       coalesce(r.placeholder_height_m, h.height_value_m), NULL, 'scene', NULL, r.display_mode, NULL,
       NULL, s.source_date, NULL, 'display_only', NULL, NULL, r.geometry_revision_id, r.review_status, r.reviewer, r.notes,
       json_object('basis_evidence_id', r.height_evidence_id, 'geometry_revision_id', r.geometry_revision_id),
       'scene_representations'
FROM scene_representations AS r
JOIN source_records AS s USING (source_record_id)
LEFT JOIN height_evidence AS h ON h.evidence_id = r.height_evidence_id
WHERE r.display_mode IN ('evidence_height', 'placeholder_height');

CREATE VIEW missing_footprints AS
SELECT i.issue_id, e.entity_id, e.name AS entity_name, i.part_id, i.issue_status, i.source_record_id,
       i.locator_lon, i.locator_lat, i.locator_note, i.notes
FROM geometry_issues AS i
LEFT JOIN building_parts AS p USING (part_id)
JOIN building_entities AS e ON e.entity_id = coalesce(i.entity_id, p.entity_id)
WHERE i.issue_kind = 'missing_footprint' AND i.issue_status = 'open';

CREATE TRIGGER check_geometry_revision_insert BEFORE INSERT ON geometry_revisions BEGIN
    SELECT CASE WHEN (SELECT geometry_state FROM building_parts WHERE part_id = NEW.part_id)
        IN ('missing', 'unresolved') THEN RAISE(ABORT, 'part geometry state forbids a polygon') END;
    SELECT CASE WHEN NEW.predecessor_revision_id IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM geometry_revisions WHERE part_id = NEW.part_id
            AND geometry_revision_id = NEW.predecessor_revision_id AND revision_no = NEW.revision_no - 1
    ) THEN RAISE(ABORT, 'geometry revision must point to preceding revision of same part') END;
END;

CREATE TRIGGER check_missing_state_update BEFORE UPDATE OF geometry_state ON building_parts
WHEN NEW.geometry_state IN ('missing', 'unresolved') AND EXISTS (
    SELECT 1 FROM geometry_revisions WHERE part_id = NEW.part_id
) BEGIN
    SELECT RAISE(ABORT, 'part with stored geometry cannot use no-geometry state');
END;

CREATE TRIGGER check_height_source BEFORE INSERT ON height_evidence
WHEN NOT EXISTS (
    SELECT 1 FROM source_records AS s JOIN source_datasets AS d USING (dataset_id)
    WHERE s.source_record_id = NEW.source_record_id AND CASE NEW.height_type
        WHEN 'measured_height' THEN d.source_kind = 'measurement'
        WHEN 'official_height' THEN d.source_kind IN ('official_document', 'measurement')
        WHEN 'planned_height' THEN d.source_kind = 'official_plan'
        WHEN 'remote_sensing_height' THEN d.source_kind = 'remote_height'
        WHEN 'model_estimated_height' THEN d.source_kind = 'height_model'
        WHEN 'floor_count' THEN d.source_kind <> 'display_policy'
    END
) BEGIN
    SELECT RAISE(ABORT, 'height type and source kind are incompatible');
END;

CREATE TRIGGER check_scene_height BEFORE INSERT ON scene_representations
WHEN NOT EXISTS (
    SELECT 1 FROM source_records AS s JOIN source_datasets AS d USING (dataset_id)
    WHERE s.source_record_id = NEW.source_record_id AND d.source_kind = 'display_policy'
) OR (
    NEW.display_mode = 'evidence_height' AND NOT EXISTS (
        SELECT 1 FROM height_evidence AS h WHERE h.evidence_id = NEW.height_evidence_id AND h.part_id = NEW.part_id
            AND h.review_status = 'approved' AND h.evidence_scope = 'target' AND h.height_value_m IS NOT NULL
            AND (h.geometry_revision_id IS NULL OR h.geometry_revision_id = NEW.geometry_revision_id)
    )
) BEGIN
    SELECT RAISE(ABORT, 'scene requires a display policy and approved part-specific target evidence for its revision');
END;

CREATE TRIGGER scene_payload_immutable BEFORE UPDATE OF representation_id, part_id, geometry_revision_id,
    display_mode, height_evidence_id, placeholder_height_m, source_record_id ON scene_representations BEGIN
    SELECT RAISE(ABORT, 'store a new scene representation for geometry or height changes');
END;

CREATE TRIGGER scene_evidence_review_guard BEFORE UPDATE OF review_status ON height_evidence
WHEN NEW.review_status <> 'approved' AND EXISTS (
    SELECT 1 FROM scene_representations WHERE height_evidence_id = OLD.evidence_id
) BEGIN
    SELECT RAISE(ABORT, 'retire scene representations before revoking height evidence');
END;

CREATE TRIGGER entity_id_immutable BEFORE UPDATE OF entity_id ON building_entities BEGIN
    SELECT RAISE(ABORT, 'entity ID is immutable');
END;
CREATE TRIGGER part_id_immutable BEFORE UPDATE OF part_id ON building_parts BEGIN
    SELECT RAISE(ABORT, 'part ID is immutable');
END;

CREATE TRIGGER dataset_no_replace BEFORE INSERT ON source_datasets
WHEN EXISTS (SELECT 1 FROM source_datasets WHERE dataset_id = NEW.dataset_id) BEGIN
    SELECT RAISE(ABORT, 'source dataset already exists');
END;
CREATE TRIGGER record_no_replace BEFORE INSERT ON source_records
WHEN EXISTS (
    SELECT 1 FROM source_records WHERE source_record_id = NEW.source_record_id
        OR (dataset_id = NEW.dataset_id AND external_key = NEW.external_key)
) BEGIN
    SELECT RAISE(ABORT, 'source record already exists');
END;
CREATE TRIGGER baseline_no_replace BEFORE INSERT ON baseline_matches
WHEN EXISTS (
    SELECT 1 FROM baseline_matches WHERE osm_source_record_id = NEW.osm_source_record_id
        OR snapshot_ordinal = NEW.snapshot_ordinal OR part_id = NEW.part_id OR selected_evidence_id = NEW.selected_evidence_id
) BEGIN
    SELECT RAISE(ABORT, 'baseline binding already exists');
END;
CREATE TRIGGER geometry_no_replace BEFORE INSERT ON geometry_revisions
WHEN EXISTS (
    SELECT 1 FROM geometry_revisions WHERE geometry_revision_id = NEW.geometry_revision_id
        OR (part_id = NEW.part_id AND revision_no = NEW.revision_no)
) BEGIN
    SELECT RAISE(ABORT, 'geometry revision already exists');
END;
CREATE TRIGGER evidence_no_replace BEFORE INSERT ON height_evidence
WHEN EXISTS (SELECT 1 FROM height_evidence WHERE evidence_id = NEW.evidence_id) BEGIN
    SELECT RAISE(ABORT, 'height evidence already exists');
END;

CREATE TRIGGER dataset_no_update BEFORE UPDATE ON source_datasets BEGIN SELECT RAISE(ABORT, 'source dataset is immutable'); END;
CREATE TRIGGER dataset_no_delete BEFORE DELETE ON source_datasets BEGIN SELECT RAISE(ABORT, 'source dataset is immutable'); END;
CREATE TRIGGER record_no_update BEFORE UPDATE ON source_records BEGIN SELECT RAISE(ABORT, 'source record is immutable'); END;
CREATE TRIGGER record_no_delete BEFORE DELETE ON source_records BEGIN SELECT RAISE(ABORT, 'source record is immutable'); END;
CREATE TRIGGER baseline_no_update BEFORE UPDATE ON baseline_matches BEGIN SELECT RAISE(ABORT, 'baseline binding is immutable'); END;
CREATE TRIGGER baseline_no_delete BEFORE DELETE ON baseline_matches BEGIN SELECT RAISE(ABORT, 'baseline binding is immutable'); END;

CREATE TRIGGER geometry_payload_immutable BEFORE UPDATE OF geometry_revision_id, part_id, revision_no,
    predecessor_revision_id, source_record_id, revision_role, horizontal_epsg, geometry_type,
    geometry_wkb, geometry_sha256, method ON geometry_revisions BEGIN
    SELECT RAISE(ABORT, 'geometry revision payload is immutable');
END;

CREATE TRIGGER geometry_no_delete BEFORE DELETE ON geometry_revisions BEGIN
    SELECT RAISE(ABORT, 'geometry revision history is immutable');
END;

CREATE TRIGGER evidence_payload_immutable BEFORE UPDATE OF evidence_id, entity_id, part_id, source_record_id,
    height_type, height_value_m, floor_count, evidence_scope, component_label, measurement_reference,
    vertical_datum, observation_date, uncertainty_m, confidence, geometry_match_iou, iou_crs,
    geometry_revision_id, details_json ON height_evidence BEGIN
    SELECT RAISE(ABORT, 'evidence assertion payload is immutable');
END;

CREATE TRIGGER evidence_no_delete BEFORE DELETE ON height_evidence BEGIN
    SELECT RAISE(ABORT, 'height evidence history is immutable');
END;

CREATE TRIGGER extent_payload_immutable BEFORE UPDATE OF extent_id, part_id, lower_m, upper_m,
    reference_kind, reference_label, source_record_id ON part_vertical_extents BEGIN
    SELECT RAISE(ABORT, 'vertical extent payload is immutable');
END;

CREATE TRIGGER extent_check_insert BEFORE INSERT ON part_vertical_extents BEGIN
    SELECT CASE WHEN EXISTS (SELECT 1 FROM part_vertical_extents WHERE extent_id = NEW.extent_id)
        THEN RAISE(ABORT, 'vertical extent already exists') END;
    SELECT CASE WHEN EXISTS (
        SELECT 1 FROM source_records AS s JOIN source_datasets AS d USING (dataset_id)
        WHERE s.source_record_id = NEW.source_record_id AND d.source_kind = 'display_policy'
    ) THEN RAISE(ABORT, 'display policy cannot supply vertical extent evidence') END;
END;

CREATE TRIGGER extent_no_delete BEFORE DELETE ON part_vertical_extents BEGIN
    SELECT RAISE(ABORT, 'vertical extent history is immutable');
END;
