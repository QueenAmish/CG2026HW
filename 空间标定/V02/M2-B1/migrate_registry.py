"""Build the B1 draft database from the pinned V01 and M2 research files."""

import argparse
import gzip
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

# Importing the existing V01 geometry code must not create files in its directory.
sys.dont_write_bytecode = True

from shapely import to_wkb
from shapely.geometry import shape
from shapely.ops import transform

from registry import (
    AUDIT_PATH, B1_DATABASE, EARLIER_REPORT_PATH, EVIDENCE_PATH, GBA_MEMBER,
    HERE, INPUT_LOCK, MATCH_PATH, OSM_PATH, OVERTURE_MEMBER, PACK_PATH, PROJECT_ROOT,
    REVIEW_DIR, V01_REFERENCE_PATH, canonical_json, read_json,
    verify_inputs,
)

FOOD = "way/952731576"
DORM_ABOVE_FOOD = "way/301183606"
SCIENCE_1 = "way/1554041545"
TRACK = ("way/301319465", "way/301319479", "way/301319525")
SCIENCE_2_NAME = "生命科学楼 2 号楼"
RESEARCH_SCOPE = "local research extract; remote release file is linked in source_url"
CAMPUS_MAP = "https://www.sysu.edu.cn/images/map-south-2024-10.jpg"
DORM_SITE_PLAN = "https://ghzyj.gz.gov.cn/attachment/6/6891/6891392/7599646.jpg"
SCIENCE_CHECK = "https://ghzyj.gz.gov.cn/attachment/7/7394/7394893/9120050.pdf"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def draft_id(kind, ordinal):
    return f"SYSU-SC-DRAFT-{kind}-{ordinal:06d}"


def insert(db, table, **fields):
    # Table and column identifiers are defined by the calls below.
    columns = ", ".join(fields)
    placeholders = ", ".join("?" for _ in fields)
    db.execute(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", tuple(fields.values()))


def load_archive(root):
    with ZipFile(root / PACK_PATH) as archive:
        require(archive.testzip() is None, "冻结 GIS 包 CRC 校验失败")
        metadata = json.loads(archive.read("sources.json"))["files"]
        layers = {}
        for name, info in metadata.items():
            data = archive.read(name)
            require(hashlib.sha256(data).hexdigest() == info["sha256"], f"包内成员哈希不符 {name}")
            if name in (GBA_MEMBER, OVERTURE_MEMBER):
                layers[name] = json.loads(data)["features"]
    return metadata, layers


def load_baseline(root):
    frozen = read_json(root / MATCH_PATH)
    research = read_json(root / EVIDENCE_PATH)
    records = frozen["records"]
    digest = hashlib.sha256(canonical_json(records).encode("utf-8")).hexdigest()
    require(digest == frozen["canonical_records_sha256"] == read_json(INPUT_LOCK)["baseline_records_sha256"],
            "冻结匹配表规范化记录哈希不符")
    require(len(records) == len({row["osm_source_id"] for row in records}) == 296, "冻结主建筑源 ID 异常")
    selected = [row["selected_gba"] for row in records if row["selected_gba"] is not None]
    require(len(selected) == len({row["gba_source_id"] for row in selected}) == 288, "冻结 GBA 唯一匹配异常")
    unknown = {row["osm_source_id"] for row in records if row["selected_gba"] is None}
    require(unknown == {row["osm_source_id"] for row in research["targets"]} and len(unknown) == 8,
            "缺高调查与冻结基线的目标集合不一致")
    require(all(row["height_measured_m"] is None and not row["approved_for_blockout"] for row in records),
            "冻结快照中出现意外的实测或审批状态")
    require(all(row["height_measured_m"] is None and not row["approved_for_blockout"] for row in research["targets"]),
            "调查文件中出现未预期的实测或审批状态")
    return frozen, research


def osm_buildings(root, rows):
    sys.path.insert(0, str(root / REVIEW_DIR))
    from audit_m2 import osm_polygon, reference_id, v01

    with gzip.open(root / OSM_PATH, "rt", encoding="utf-8") as stream:
        raw = json.load(stream)["elements"]
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in raw if e["type"] == "node"}
    ways = {e["id"]: e for e in raw if e["type"] == "way"}
    wanted = {row["osm_source_id"] for row in rows}
    result = {}
    for index, element in enumerate(raw):
        key = reference_id(element)
        if key not in wanted:
            continue
        outline = transform(v01.FORWARD.transform, osm_polygon(element, nodes, ways))
        require(outline.geom_type in ("Polygon", "MultiPolygon") and outline.is_valid and not outline.is_empty,
                f"冻结 OSM 几何无法登记 {key}")
        result[key] = (index, element, outline)
    require(set(result) == wanted, "冻结 OSM 快照缺少匹配表中引用的要素")
    return result, v01.FORWARD


def inner_ring_count(polygon):
    if polygon.geom_type == "Polygon":
        return len(polygon.interiors)
    return sum(len(part.interiors) for part in polygon.geoms)


class RegistryImport:
    def __init__(self, db, hashes):
        self.db = db
        self.hashes = hashes
        self.source_payloads = {}
        self.evidence_count = 0

    def dataset(self, dataset_id, title, kind, *, path=None, **provenance):
        if path is not None:
            relative = path.as_posix()
            provenance.update(local_path=relative, sha256=self.hashes[relative])
        insert(self.db, "source_datasets", dataset_id=dataset_id, title=title, source_kind=kind, **provenance)

    def source(self, dataset, key, locator, *, date=None, properties=None):
        source_id = f"SRC/{dataset}/{key}"
        payload = canonical_json(properties or {})
        if source_id not in self.source_payloads:
            insert(self.db, "source_records", source_record_id=source_id, dataset_id=dataset, external_key=key,
                   locator=locator, source_date=date, properties_json=payload)
            self.source_payloads[source_id] = (date, payload)
        else:
            require(self.source_payloads[source_id] == (date, payload), f"同版本来源记录属性冲突 {source_id}")
        return source_id

    def link(self, source, kind, *, part=None, entity=None, notes=""):
        insert(self.db, "source_links", source_record_id=source, link_kind=kind, part_id=part, entity_id=entity,
               review_status="pending", notes=notes)

    def height(self, part, source, height_type, reference, *, scope="target", meters=None, floors=None,
               component=None, iou=None, iou_crs=None, revision=None,
               confidence="source_reported", notes="", details=None):
        self.evidence_count += 1
        key = draft_id("HEIGHT", self.evidence_count)
        insert(self.db, "height_evidence", evidence_id=key, part_id=part, source_record_id=source,
               height_type=height_type, measurement_reference=reference, height_value_m=meters, floor_count=floors,
               evidence_scope=scope, component_label=component, geometry_match_iou=iou, iou_crs=iou_crs,
               geometry_revision_id=revision,
               confidence=confidence, review_status="pending", notes=notes, details_json=canonical_json(details or {}))
        return key

    def issue(self, key, part, kind, source, notes, *, position=None):
        insert(self.db, "geometry_issues", issue_id=f"B1/{key}", part_id=part, issue_kind=kind,
               issue_status="open", source_record_id=source, notes=notes,
               locator_lon=position[0] if position else None, locator_lat=position[1] if position else None,
               locator_note="2024 校图粗定位，WGS 84" if position else None)

    def relationship(self, key, kind, source, notes, *, parts=None, entities=None, details=None):
        insert(self.db, "entity_relationships", relationship_id=f"B1/{key}", relationship_kind=kind,
               subject_part_id=parts[0] if parts else None, object_part_id=parts[1] if parts else None,
               subject_entity_id=entities[0] if entities else None, object_entity_id=entities[1] if entities else None,
               source_record_id=source, review_status="pending", notes=notes, details_json=canonical_json(details or {}))

    def outline(self, part, geometry, source):
        key = part.replace("-PART-", "-GEOM-") + "-R001"
        wkb = to_wkb(geometry, byte_order=1, output_dimension=2)
        insert(self.db, "geometry_revisions", geometry_revision_id=key, part_id=part, revision_no=1,
               source_record_id=source, revision_role="baseline", horizontal_epsg=32649,
               geometry_type=geometry.geom_type, geometry_wkb=wkb, geometry_sha256=hashlib.sha256(wkb).hexdigest(),
               method="V01 审查组环和修复后按原投影转入 UTM 绝对坐标", review_status="pending")
        return key


def add_datasets(writer, metadata, reference, research):
    writer.dataset("osm_v01", "南校园 OSM 冻结快照", "osm", path=OSM_PATH, version_label=reference["date"],
                   source_url=reference["input_files"][OSM_PATH.name]["url"], original_crs="OGC:CRS84",
                   license_note=reference["input_files"][OSM_PATH.name]["license"])
    for dataset, member, kind in (("gba_v01", GBA_MEMBER, "height_model"),
                                   ("overture_v01", OVERTURE_MEMBER, "geometry_reference")):
        info = metadata[member]
        writer.dataset(dataset, info["title"], kind, path=PACK_PATH, archive_member=member,
                       member_sha256=info["sha256"], version_label=info.get("release") or "V01 固定提取",
                       original_crs=info["crs"], source_url=info["url"], license_note=info["license"])
    writer.dataset("research_v02", "八栋缺高建筑候选数据复核证据", "research", path=EVIDENCE_PATH,
                   version_label=research["date"])
    writer.dataset("audit_v01", "M2 工程审查几何结果", "research", path=AUDIT_PATH)
    writer.dataset("first_height_review", "8 项未知楼高补查", "research", path=EARLIER_REPORT_PATH)
    writer.dataset("display_b1", "B1 场景显示策略草案", "display_policy",
                   local_path=f"{REVIEW_DIR.parent.as_posix()}/M2-B1/schema.sql",
                   sha256=hashlib.sha256((HERE / "schema.sql").read_bytes()).hexdigest(),
                   version_label="B1-draft-1")
    cmab = research["source_data"]["cmab_guangdong"]
    globfp = research["source_data"]["globfp_2264"]
    cnbh = research["source_data"]["cnbh"]
    writer.dataset("cmab_v7", "CMAB V7 广东分卷", "remote_height", path=EVIDENCE_PATH,
                   version_label="V7", source_url=f"https://doi.org/{cmab['release_v7_doi']}",
                   original_crs="EPSG:3857", license_note=cmab["license"] + "，" + RESEARCH_SCOPE)
    writer.dataset("globfp_2264", "3D-GloBFP 第 2264 格", "remote_height", path=EVIDENCE_PATH,
                   version_label="第 IX 分卷 V4", reference_epoch=str(globfp["height_reference_year"]),
                   source_url=f"https://doi.org/{globfp['release_doi']}", original_crs=globfp["source_crs"],
                   license_note=globfp["license"] + "，" + RESEARCH_SCOPE)
    writer.dataset("cnbh", "CNBH-10m 校园窗口", "remote_height", path=EVIDENCE_PATH,
                   version_label=cnbh["file"], reference_epoch=str(cnbh["height_reference_year"]),
                   source_url=cnbh["publication"], original_crs=cnbh["source_crs"],
                   license_note=cnbh["license"] + "，" + RESEARCH_SCOPE)


def add_official_sources(w, targets, research):
    official = {t["osm_source_id"]: t["building_evidence"] for t in targets}
    dorm_doc = official["way/1415928029"]["source"]
    food_doc = official[FOOD]["source"]
    info = {
        "campus_map": ("中山大学南校园 2024 校园图", "official_document", CAMPUS_MAP),
        "dorm_permit": ("东区学生公寓建设工程规划许可证", "official_plan", dorm_doc),
        "dorm_plan": ("东区学生公寓批后总平", "official_plan", DORM_SITE_PLAN),
        "food_service": ("中山大学总务部学五饭堂介绍", "official_document", food_doc),
        "campus_net": ("中山大学网络与信息中心无线校园网覆盖", "official_document",
                       research["identity_checks"]["dorm_within_109"]["campus_use_source"]),
        "science_check": ("生命科学楼群规划核实总平", "official_document", SCIENCE_CHECK),
        "science_adjust": ("生命科学楼群规划调整批后公布", "official_plan", official[SCIENCE_1]["planned_heights_source"]),
        "science_archive_ref": ("生命科学楼群规划条件核实意见书", "official_document",
                                "https://ghzyj.gz.gov.cn/attachment/7/7365/7365745/9080884.pdf"),
    }
    for key, (title, kind, url) in info.items():
        w.dataset(key, title, kind, source_url=url, license_note="公示资料，登记出处和图示信息")
    return {
        "map": w.source("campus_map", "campus-south", "109 栋、161/162 栋、南门西侧生命科学楼", date="2024-10"),
        "dorm_plan": w.source("dorm_plan", "2020020000034990", "北侧自编号1幢，南侧自编号2幢", date="2020-09-23"),
        "food_service": w.source("food_service", "109", "学五饭堂，园东区109栋，一、二楼餐饮"),
        "campus_net": w.source("campus_net", "109", "广州校区南校园，109栋学五饭堂就餐区、学生宿舍"),
        "science_1_check": w.source("science_check", "science-1", "东侧主体4层，局部1层和2层", date="2023-06-28"),
        "science_2_check": w.source("science_check", "science-2", "1号楼西侧主楼对应的地上11层标记", date="2023-06-28"),
        "archive_ref": w.source("science_archive_ref", "2022复41B052", "2023〔1592〕号意见书第1、2页，测量记录册编号及附件目录",
                                date="2023-06-28", properties={"measurement_pages_in_local_inputs": False}),
    }


def add_reference_inventory(w, layers):
    gba = {}
    for index, feature in enumerate(layers[GBA_MEMBER]):
        props = feature["properties"]
        key = f"{props['footprint_origin']}/{props['gba_id']}"
        require(key not in gba, f"GBA 重复源键 {key}")
        gba[key] = (w.source("gba_v01", key, f"#/features/{index}", properties=props), feature)
    count = 0
    for index, feature in enumerate(layers[OVERTURE_MEMBER]):
        props = feature["properties"]
        if any(src.get("dataset") == "OpenStreetMap" for src in props.get("sources", [])):
            continue
        w.source("overture_v01", feature["id"], f"#/features/{index}", properties=props)
        count += 1
    require(len(gba) == 343 and count == 166, "GBA 或 Overture 参考层数量偏离冻结输入")
    return gba


def register_baseline(w, rows, osm, targets, gba, official):
    ordinals = {row["osm_source_id"]: n for n, row in enumerate(rows, start=1)}
    entity_ids = {key: draft_id("BLDG", ordinals[FOOD if key == DORM_ABOVE_FOOD else key]) for key in ordinals}
    part_ids = {key: draft_id("PART", ordinal) for key, ordinal in ordinals.items()}
    revisions = {}
    for row in rows:
        key = row["osm_source_id"]
        if key == DORM_ABOVE_FOOD:
            continue
        target = targets.get(key)
        tags = osm[key][1]["tags"]
        special_name = "109 栋学五饭堂与宿舍" if key == FOOD else (target or {}).get("label")
        identity = "pending_group" if key == FOOD else "source_seeded"
        if key in (SCIENCE_1, "way/1415928029", "way/1415928030"):
            identity = "documented"
        campus_number = {FOOD: "109", SCIENCE_1: "408（1号楼）",
                         "way/1415928029": "162", "way/1415928030": "161"}.get(key, tags.get("addr:housenumber"))
        insert(w.db, "building_entities", entity_id=entity_ids[key],
               name=special_name or tags.get("name") or f"南校园建筑 {ordinals[key]:03d}",
               campus_number=campus_number, identity_state=identity,
               notes="两个部件的归组及垂直关系待核。" if key == FOOD else "")

    for row in rows:
        key = row["osm_source_id"]
        part = part_ids[key]
        index, element, outline = osm[key]
        tags = element["tags"]
        require(element.get("version") == row["osm_version"], f"OSM 要素版本不符 {key}")
        source = w.source("osm_v01", key, f"#/elements/{index}", date=element.get("timestamp", "")[:10] or None,
                          properties={"tags": tags, "osm_version": element.get("version")})
        linked_group = key in (FOOD, DORM_ABOVE_FOOD)
        role, use_kind = {
            FOOD: ("canteen_candidate", "canteen"), DORM_ABOVE_FOOD: ("dormitory_candidate", "residential"),
            SCIENCE_1: ("mapped_outline", "research_teaching"),
        }.get(key, ("main", "unknown" if tags["building"] == "yes" else tags["building"]))
        part_name = {FOOD: "学五饭堂来源面", DORM_ABOVE_FOOD: "宿舍上部候选来源面",
                     SCIENCE_1: "1号楼现有整体来源面"}.get(key, "主体来源面")
        level = {}
        if key == FOOD:
            level.update(level_min=1, level_max=2, level_reference="campus_canteen_service_floor",
                         level_source_record_id=official["food_service"])
        elif re.fullmatch(r"-?[0-9]+", tags.get("min_level", "")):
            level.update(level_min=int(tags["min_level"]), level_reference="osm_min_level_tag",
                         level_source_record_id=source)
        insert(w.db, "building_parts", part_id=part, entity_id=entity_ids[key], name=part_name,
               part_role=role, use_kind=use_kind, geometry_state="available", membership_review_status="pending",
               membership_source_record_id=official["campus_net"] if linked_group else source, **level)
        w.link(source, "outline", part=part)
        revisions[key] = w.outline(part, outline, source)
        if re.fullmatch(r"[1-9][0-9]*", tags.get("building:levels", "")):
            w.height(part, source, "floor_count", "osm_building_levels_tag", floors=int(tags["building:levels"]),
                     notes="OSM 楼层标签，实际楼层口径待核。")
        selection = row["selected_gba"]
        selected_id = None
        if selection:
            gba_source, gba_feature = gba[selection["gba_source_id"]]
            require(gba_feature["properties"]["estimated_height_m"] == selection["height_estimated_m"]
                    == row["height_estimated_m"], f"冻结高程绑定的原始值不符 {key}")
            selected_id = w.height(part, gba_source, "model_estimated_height", "gba_relative_lod1_height",
                                   meters=selection["height_estimated_m"], iou=selection["iou_crs84"],
                                   iou_crs="OGC:CRS84", revision=revisions[key], confidence="frozen_reference_match",
                                   notes="来源产品的 LoD1 参考估高，保留冻结配对，待人审。")
        insert(w.db, "baseline_matches", osm_source_record_id=source, snapshot_ordinal=ordinals[key], part_id=part,
               selected_evidence_id=selected_id, selection_status=row["selection_status"])
    return entity_ids, part_ids, revisions


def register_study_evidence(w, research, parts, revisions):
    screen_metadata = {
        "cmab_v7_screen": ("cmab_v7", "2025-04-20"),
        "globfp_2264_screen": ("globfp_2264", "2025-11-01"),
    }
    for i, target in enumerate(research["targets"]):
        key = target["osm_source_id"]
        part = parts[key]
        pointer = f"#/targets/{i}"
        source = w.source("research_v02", key, pointer, date=research["date"])
        w.link(source, "research_screen", part=part, notes="保留完整目标条目，包括零命中和低覆盖情况。")
        for field, (dataset, date) in screen_metadata.items():
            for rank, candidate in enumerate(target[field]["top5"]):
                source_record = w.source(dataset, candidate["source_key"], f"{pointer}/{field}/top5/{rank}",
                                         date=date, properties=candidate["other_attributes"])
                eligible = candidate["passing_iou_with_positive_height"]
                w.link(source_record, "possible_source_match", part=part,
                       notes="通过研究筛查，待核归属。" if eligible else "仅供空间对照，保留源面归属。")
                if candidate["height_m"] is not None:
                    details = {k: v for k, v in candidate.items() if k not in (
                        "height_m", "iou", "source_key", "other_attributes"
                    )}
                    w.height(part, source_record, "remote_sensing_height", "source_relative_height_definition_pending",
                             scope="target" if eligible else "comparison", meters=candidate["height_m"],
                             iou=candidate["iou"], iou_crs="EPSG:32649", revision=revisions[key],
                             confidence="geometric_candidate" if eligible else "below_geometry_threshold",
                             notes="当前主体和测高口径待核。" if eligible else "该米数来自对照源面。",
                             details=details)
        register_raster_context(w, part, key, revisions[key], f"{pointer}/cnbh_context", target["cnbh_context"])

    dorm = research["identity_checks"]["dorm_within_109"]
    register_raster_context(w, parts[DORM_ABOVE_FOOD], DORM_ABOVE_FOOD, revisions[DORM_ABOVE_FOOD],
                            "#/identity_checks/dorm_within_109/cnbh_context_for_dorm", dorm["cnbh_context_for_dorm"])


def register_raster_context(w, part, key, revision, pointer, raster):
    source = w.source("cnbh", key, pointer)
    w.height(part, source, "remote_sensing_height", "area_weighted_median_of_positive_cnbh_pixels",
             scope="neighborhood", meters=raster.get("area_weighted_median_m"), confidence="context_only", revision=revision,
             notes="2020 年附近高度背景。有效像元为零时保持空值。",
             details={k: v for k, v in raster.items() if k not in ("osm", "area_weighted_median_m")})


def register_historical_estimates(w, gba, osm, parts, revisions, projection, report_text):
    for key in TRACK:
        gba_key = f"osm/{key.split('/')[1]}"
        source, record = gba[gba_key]
        historical = transform(projection.transform, shape(record["geometry"]))
        current = osm[key][2]
        common = current.intersection(historical).area
        height = record["properties"]["estimated_height_m"]
        require(key in report_text and f"{height:.3f} m" in report_text and common == 0,
                f"历史估高和零交叠条件未能复核 {key}")
        w.link(source, "historical_footprint_candidate", part=parts[key], notes="同源键旧面与当前面零交叠。")
        w.height(parts[key], source, "model_estimated_height", "gba_relative_lod1_height",
                 scope="comparison", meters=height, iou=0, iou_crs="EPSG:32649", revision=revisions[key],
                 confidence="same_source_key_disjoint_geometry", notes="保留历史源面值，当前实体身份待核。",
                 details={"distance_m": current.distance(historical), "intersection_m2": common})


def register_documentary_heights(w, targets, parts, official):
    for key in ("way/1415928029", "way/1415928030"):
        permit = targets[key]["building_evidence"]
        design_number = permit["design_building_number"]
        source = w.source("dorm_permit", f"self-{design_number}", f"建设规模，自编号{design_number}幢",
                          date="2020-09-23")
        w.height(parts[key], source, "floor_count", "permitted_above_ground_storeys",
                 floors=permit["above_ground_storeys"], notes="许可楼层数，待按竣工资料核实。")
        w.link(official["dorm_plan"], "identity", part=parts[key])
        w.link(official["map"], "identity", part=parts[key])

    key = SCIENCE_1
    evidence = targets[key]["building_evidence"]
    w.height(parts[key], official["science_1_check"], "floor_count", "annotated_above_ground_storeys",
             scope="component", floors=evidence["above_ground_storeys"], component="A1、A2 主体")
    for count in evidence["local_storeys"]:
        w.height(parts[key], official["science_1_check"], "floor_count", "annotated_local_storeys",
                 scope="component", floors=count, component=f"核实图局部 {count} 层",
                 notes="局部图示范围待可靠几何配准。")
    for index, item in enumerate(evidence["planned_heights"], 1):
        source = w.source("science_adjust", f"H-{index}", f"2022 年调整公布图，{item['component']}",
                          date="2022-06-30")
        w.height(parts[key], source, "planned_height", "drawing_h_start_and_end_unverified",
                 scope="component", component=item["component"], meters=item["m"],
                 notes="规划图 H 标注。图示高程起算基准和部件竣工边界待核。")
    w.link(official["archive_ref"], "research_screen", part=parts[key], notes="按编号查实测资料，当前只登记索引。")
    w.link(official["map"], "identity", part=parts[key])
    # 楼层范围来自校方用途中列出的一楼、二楼，不从楼层数反算米数。
    food_info = targets[FOOD]["building_evidence"]
    require(food_info["canteen_service_floors"] == [1, 2], "109 栋用途楼层与草案配置不符")


def register_identity_cases(w, research, audit, osm, gba, entities, parts, official):
    food, dorm = parts[FOOD], parts[DORM_ABOVE_FOOD]
    food_review = w.source("research_v02", "109-roof", "#/identity_checks/dorm_within_109", date=research["date"])
    f, d = osm[FOOD][2], osm[DORM_ABOVE_FOOD][2]
    overlap = d.intersection(f).area
    iou = overlap / f.union(d).area
    require(f.covers(d) and abs(overlap - 915.67) < 0.02, "无法复现 109 栋来源面包含关系")
    require(osm[DORM_ABOVE_FOOD][1]["tags"].get("min_level") == "2", "宿舍 min_level 标签异常")
    w.link(official["campus_net"], "use_document", entity=entities[FOOD], notes="记录餐饮和宿舍两个用途。")
    w.link(official["food_service"], "use_document", part=food, notes="一楼和二楼均有餐饮。")
    w.link(gba["osm/301183606"][0], "owner_conflict", part=food,
           notes="冻结表中该估高配给宿舍，不在饭堂登记为高度证据。")
    w.relationship("109/same-entity", "same_entity", official["campus_net"],
                   "同一校内栋号包含餐饮和宿舍。两个 OSM 来源面的实体归属仍需竣工图确认。", parts=(food, dorm))
    w.relationship("109/possible-stack", "vertical_stack", food_review,
                   "假设宿舍在上、餐饮在下。实际楼层界面和竖向范围需剖面核实。", parts=(food, dorm),
                   details={"intersection_m2": overlap, "iou": iou, "dorm_fully_within_canteen": True})
    w.issue("109/section", food, "section_required", food_review, "待区分饭堂裙部、宿舍塔楼和两者的竖向范围。")

    position = research["identity_checks"]["science_life_building_2"]["position_lonlat"]
    science_review = w.source("research_v02", "science-2-gap", "#/identity_checks/science_life_building_2",
                              date=research["date"], properties={"locator_is_geometry": False})
    science_entity = draft_id("BLDG", len(parts) + 1)
    science_part = draft_id("PART", len(parts) + 1)
    insert(w.db, "building_entities", entity_id=science_entity, name=SCIENCE_2_NAME, identity_state="documented",
           notes="校图及核实图支持独立名称和位置，项目轮廓待补。")
    insert(w.db, "building_parts", part_id=science_part, entity_id=science_entity, name="2号楼主体待补轮廓",
           part_role="main", use_kind="research_teaching", geometry_state="missing",
           membership_review_status="pending", membership_source_record_id=official["map"])
    w.link(official["map"], "identity", entity=science_entity)
    w.link(official["science_2_check"], "identity", part=science_part)
    w.link(science_review, "research_screen", part=science_part)
    w.height(science_part, official["science_2_check"], "floor_count", "annotated_above_ground_storeys",
             scope="component", component="2号楼西邻主楼", floors=11, notes="做主体楼层来源记录，建筑总高待核。")
    w.issue("science-2/missing-footprint", science_part, "missing_footprint", science_review,
            "按学校或经批准的 GIS 独立轮廓补录。图面定位点仅供检索。", position=position)
    w.relationship("science-1-2/neighbor", "distinct_neighbor", official["map"],
                   "校图指示两个编号楼体独立，2号楼在1号楼西侧。", entities=(entities[SCIENCE_1], science_entity))
    w.issue("science-1/low-component", parts[SCIENCE_1], "component_outline_needed", official["science_1_check"],
            "待提取 A1、A2 和局部低层的可靠轮廓。规划 19.95 米和 8.90 米登记为分部图示值。")

    for index, item in enumerate(audit["geometry"]["osm"]["building_overlaps_at_least_one_m2"]):
        a, b = item["a"], item["b"]
        if {a, b} == {FOOD, DORM_ABOVE_FOOD}:
            continue
        source = w.source("audit_v01", f"overlap-{index}", f"#/geometry/osm/building_overlaps_at_least_one_m2/{index}")
        w.relationship(f"baseline/overlap-{index}", "undetermined", source, "当前只有平面相交证据。",
                       parts=(parts[a], parts[b]), details={"intersection_m2": item["area_m2"], "iou": item["iou"]})
    for key in TRACK:
        source = w.source("first_height_review", key, f"逐项结果，{key}")
        w.issue(f"track/{key}", parts[key], "height_disagreement", source,
                "先复核构筑物本体及源轮廓时代，再核对屋面或看台顶部高差。")
    return science_part


def register_display_examples(w, parts, revisions, missing_part):
    policy = w.source("display_b1", "preview", "schema.sql 的 scene_representations 策略",
                      properties={"purpose": "显示数据契约示例，无三维资产"})
    insert(w.db, "scene_representations", representation_id="B1/preview/huaishi-footprint",
           part_id=parts["way/301319540"], geometry_revision_id=revisions["way/301319540"],
           display_mode="flat_footprint", source_record_id=policy, review_status="pending")
    insert(w.db, "scene_representations", representation_id="B1/preview/science-2-omitted",
           part_id=missing_part, display_mode="omitted", source_record_id=policy, review_status="pending")


def populate(db, root, hashes):
    frozen, research = load_baseline(root)
    reference = read_json(root / V01_REFERENCE_PATH)
    require(reference["projected_crs"] == "EPSG:32649", "V01 坐标系不符")
    require(research["frozen_baseline"]["file_sha256"] == hashes[MATCH_PATH.as_posix()],
            "调查文件所指向的冻结匹配表哈希不符")
    audit = read_json(root / AUDIT_PATH)
    rows = frozen["records"]
    osm, projection = osm_buildings(root, rows)
    require(Counter(item[2].geom_type for item in osm.values()) == audit["geometry"]["osm"]["building_geometry_types"],
            "当前重建几何类型与 V01 审查不符")
    require(sum(bool(inner_ring_count(item[2])) for item in osm.values()) == 11, "V01 内环数量不符")
    metadata, layers = load_archive(root)
    targets = {row["osm_source_id"]: row for row in research["targets"]}
    w = RegistryImport(db, hashes)
    for key, value in {
        "state": "draft_pending_human_review", "schema": "b1-draft-1", "horizontal_crs": reference["projected_crs"],
        "v01_origin": canonical_json(reference["origin"]),
        "baseline_records_sha256": frozen["canonical_records_sha256"],
    }.items():
        insert(db, "registry_meta", key=key, value=value)
    add_datasets(w, metadata, reference, research)
    official = add_official_sources(w, research["targets"], research)
    gba = add_reference_inventory(w, layers)
    entities, parts, revisions = register_baseline(w, rows, osm, targets, gba, official)
    register_study_evidence(w, research, parts, revisions)
    register_historical_estimates(w, gba, osm, parts, revisions, projection,
                                  (root / EARLIER_REPORT_PATH).read_text(encoding="utf-8"))
    register_documentary_heights(w, targets, parts, official)
    missing_part = register_identity_cases(w, research, audit, osm, gba, entities, parts, official)
    register_display_examples(w, parts, revisions, missing_part)


def migrate(output=B1_DATABASE, project_root=PROJECT_ROOT):
    root = Path(project_root).resolve()
    output = Path(output).resolve()
    v02 = root / "空间标定" / "V02"
    if not output.is_relative_to(v02):
        raise ValueError(f"登记数据库输出须位于独立 V02 目录 {v02}")
    if output.exists():
        raise FileExistsError(f"输出已存在，请为重放选择新文件名 {output}")
    hashes = verify_inputs(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".registry-build-", dir=output.parent) as staging:
        new = Path(staging) / "registry.sqlite"
        db = sqlite3.connect(new)
        try:
            db.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
            with db:
                populate(db, root, hashes)
                require(not db.execute("PRAGMA foreign_key_check").fetchall(), "迁移产生了无效外键")
                require(db.execute("PRAGMA integrity_check").fetchone() == ("ok",), "SQLite 完整性错误")
        finally:
            db.close()
        verify_inputs(root)
        # Same-directory staging keeps publish atomic and refuses concurrent overwrite.
        os.link(new, output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--output", type=Path, default=B1_DATABASE)
    args = parser.parse_args()
    print(migrate(args.output, args.project_root))


if __name__ == "__main__":
    main()
