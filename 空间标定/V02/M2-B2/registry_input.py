"""Read B1.1 and frozen geometries without making any registry writes."""

import gzip
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from pyproj import Transformer
from shapely import from_wkb, make_valid
from shapely.geometry import shape
from shapely.ops import transform

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
B1 = HERE.parent / "M2-B1"
sys.dont_write_bytecode = True
sys.path.insert(0, str(B1))
from registry import (DEFAULT_DATABASE, EVIDENCE_PATH, GBA_MEMBER, MATCH_PATH, PACK_PATH, Registry,
                      canonical_json, read_json, sha256_file, verify_inputs)

REGISTRY_SHA256 = "6f995f546840affc4418d0faef3d54d9fb704fcd388469d01e07a129e083e49b"
REFERENCE_CLIP = HERE / "references" / "campus_vector_comparisons.json.gz"
XY_TRANSFORM = Transformer.from_crs("EPSG:4326", "EPSG:32649", always_xy=True)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


@dataclass(frozen=True)
class Part:
    part_id: str
    entity_id: str
    name: str
    use_kind: str
    grouping_status: str
    geometry_state: str
    osm_source_id: str | None
    revision: dict | None
    geometry: object
    heights: list
    baseline: dict | None


def read_registry(database=DEFAULT_DATABASE):
    path = Path(database)
    require(sha256_file(path) == REGISTRY_SHA256, "B2 使用已锁定的 B1.1 草案库")
    with Registry(path) as registry:
        connection = registry.connection
        require(registry.schema_version == 2, "B2 需要 B1.1 分类视图")
        origin = json.loads(connection.execute("SELECT value FROM registry_meta WHERE key='v01_origin'").fetchone()[0])
        heights = {}
        for row in connection.execute("SELECT * FROM height_records_classified WHERE part_id IS NOT NULL ORDER BY evidence_id"):
            heights.setdefault(row["part_id"], []).append(dict(row))
        bindings = {row["part_id"]: dict(row) for row in connection.execute("SELECT * FROM baseline_source_bindings")}
        geometry = {row["part_id"]: dict(row) for row in connection.execute("SELECT * FROM current_geometry_revisions")}
        parts = []
        for row in connection.execute("""
            SELECT p.part_id, p.entity_id, e.name, p.use_kind, p.grouping_status, p.geometry_state
            FROM part_memberships AS p JOIN building_entities AS e USING (entity_id)
            WHERE p.lifecycle_status = 'active' ORDER BY p.part_id
        """):
            part_id = row["part_id"]
            binding = bindings.get(part_id)
            revision = geometry.get(part_id)
            if revision is not None:
                require(revision["horizontal_epsg"] == 32649, f"不支持的轮廓 CRS {part_id}")
            parts.append(Part(**dict(row), osm_source_id=binding["osm_source_id"] if binding else None,
                              revision=revision, geometry=from_wkb(revision["geometry_wkb"]) if revision else None,
                              heights=heights.get(part_id, []), baseline=binding))
        source_ids = {row[0] for row in connection.execute("SELECT source_record_id FROM source_records")}
        pending_overlap_parts = {
            part_id for row in connection.execute("""
                SELECT subject_part_id, object_part_id FROM entity_relationships
                WHERE review_status = 'pending' AND relationship_kind IN ('vertical_stack', 'undetermined')
            """) for part_id in row if part_id is not None
        }
    require(len(parts) == 297 and sum(p.geometry is not None for p in parts) == 296, "有效轮廓基数变化")
    return parts, origin, source_ids, pending_overlap_parts


def source_polygon(geojson):
    result = transform(XY_TRANSFORM.transform, shape(geojson))
    if not result.is_valid:
        result = make_valid(result)
    require(not result.is_empty and result.geom_type in ("Polygon", "MultiPolygon"), "参考来源中存在不可用的轮廓")
    return result


def load_gba():
    with ZipFile(ROOT / PACK_PATH) as archive:
        data = json.loads(archive.read(GBA_MEMBER))
    records = {}
    for feature in data["features"]:
        p = feature["properties"]
        key = f"{p['footprint_origin']}/{p['gba_id']}"
        records[key] = {"geometry": source_polygon(feature["geometry"]), "height_m": p["estimated_height_m"],
                        "variance": p.get("model_variance"), "source_record_id": f"SRC/gba_v01/{key}"}
    return records


def load_comparisons(path=REFERENCE_CLIP):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        data = json.load(stream)
    require(data["crs"] == "OGC:CRS84", "对照裁切坐标异常")
    return {
        dataset: {row["key"]: {**row, "geometry": source_polygon(row["geometry"])} for row in rows}
        for dataset, rows in data["records"].items()
    }, data["provenance"]
