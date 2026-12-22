"""Register the existing campus building parts and extract immutable per-building inputs."""

import argparse
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import box, shape


HERE = Path(__file__).resolve().parent
PROGRAM = HERE.parent
V02 = PROGRAM.parent
PROJECT = V02.parents[1]
CAMPUS = V02 / "M2-全校园体量"
sys.path.insert(0, str(V02 / "M2-B3-B1"))
from terrain_surface import HeightField, mesh_on_ground


FIRST_BATCH = {
    "000129": ("怀士堂", "huai"),
    "000004": ("马丁堂", "martin"),
    "000091": ("黑石屋", "blackstone"),
    "000010": ("伍舜德图书馆", "root"),
}


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def hash_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def lock_inputs():
    report = read(CAMPUS / "输入输出哈希清单.json")
    filenames = ("校内空间数据.json", "体量来源与接地.json", "校园场景数据.json.gz")
    paths = [CAMPUS / name for name in filenames]
    observed = {path.relative_to(PROJECT).as_posix(): hash_file(path) for path in paths}
    for path in paths:
        if observed[path.relative_to(PROJECT).as_posix()] != report["outputs"][path.name]:
            raise ValueError(f"上轮校园体量冻结数据发生变化 {path.name}")
    for path in (CAMPUS/"输入输出哈希清单.json", V02/"M2-B3-B1/terrain_surface.py",
                 V02/"M2-B1/building_registry_b1_1_draft.sqlite"):
        observed[path.relative_to(PROJECT).as_posix()] = hash_file(path)
    return observed


def crop_terrain(geometry, terrain):
    context = geometry.buffer(28).envelope
    x0, y0, x1, y1 = context.bounds
    vertices = np.asarray(terrain["vertices"], dtype=float)
    faces = np.asarray(terrain["faces"], dtype=int)
    xy = vertices[faces, :2]
    selected = faces[(xy[:,:,0].max(axis=1) >= x0) & (xy[:,:,0].min(axis=1) <= x1) &
                     (xy[:,:,1].max(axis=1) >= y0) & (xy[:,:,1].min(axis=1) <= y1)]
    indices = np.unique(selected)
    field = HeightField(vertices[indices], [], np.searchsorted(indices, selected), {})
    support = mesh_on_ground(field, [context])
    return {"vertices": support["vertices"], "faces": support["faces"], "bounds_xy_m": list(context.bounds),
            "kind": "frozen_campus_display_terrain_context"}


def load_campus():
    registered = read(CAMPUS/"校内空间数据.json")
    parts = read(CAMPUS/"体量来源与接地.json")
    index = {record["part_id"]: record for record in parts["parts"]}
    with gzip.open(CAMPUS/"校园场景数据.json.gz", "rt", encoding="utf-8") as stream:
        campus = json.load(stream)
    rows = registered["mass_outlines"]
    shapes = {record["part_id"]: shape(record["shape"]) for record in rows}
    if len(index) != len(shapes) or index.keys() != shapes.keys():
        raise ValueError("冻结建筑台账与体量平面不一致")
    return registered, parts, index, campus, rows, shapes


def extract_building(local_dir, row, metadata, context_data, title):
    registered, _, _, campus, rows, shapes = context_data
    part_id = row["part_id"]
    geom = shapes[part_id]
    close_by = [{"part_id": other["part_id"], "name": other["name"], "shape": other["shape"]}
                for other in rows if other["part_id"] != part_id and geom.distance(shapes[other["part_id"]]) <= 28]
    roads = [other for other in registered["roads"] if geom.distance(shape(other["geometry_local"])) <= 30]
    context = crop_terrain(geom, campus["terrain_mesh"])
    inputs = {
        **metadata, "name": title, "coordinates": campus["coordinates"],
        "frozen_plan": row["shape"], "frozen_plan_area_m2": geom.area,
        "frozen_source_ids": [*metadata["source_record_ids"], metadata["geometry_revision"], "V01/校园显示地形"],
        "context_terrain": "terrain_input.json.gz", "nearby_buildings": close_by, "nearby_roads": roads,
    }
    text = json.dumps(inputs, ensure_ascii=False, allow_nan=False, indent=2) + "\n"
    payload = gzip.compress(json.dumps(context, separators=(",", ":"), ensure_ascii=False,
                                      allow_nan=False).encode("utf-8"), mtime=0)
    local_dir.mkdir(parents=True, exist_ok=True)
    source_file = local_dir / "campus_input.json"
    terrain_file = local_dir / "terrain_input.json.gz"
    if source_file.exists() and source_file.read_text(encoding="utf-8") != text:
        raise ValueError(f"已有楼栋输入与冻结截取不同 {source_file}")
    if terrain_file.exists() and terrain_file.read_bytes() != payload:
        raise ValueError(f"已有楼栋地形与冻结截取不同 {terrain_file}")
    for path, raw in ((source_file, text.encode("utf-8")), (terrain_file, payload)):
        if not path.exists():
            pending = path.with_suffix(".pending")
            pending.write_bytes(raw)
            pending.replace(path)


def prepare():
    hashes = lock_inputs()
    context_data = load_campus()
    _, parts, index, _, rows, _ = context_data
    queue = []
    for row in rows:
        part_id = row["part_id"]
        suffix = part_id.rsplit("-", 1)[-1]
        metadata = index[part_id]
        entry = {key: metadata[key] for key in ("entity_id", "geometry_revision", "osm_id")}
        entry.update(part_id=part_id, name=row["name"], baseline="frozen_massing")
        if suffix in FIRST_BATCH:
            title, owner = FIRST_BATCH[suffix]
            if title != row["name"]:
                raise ValueError(f"楼栋身份不符 {row['name']}")
            local_dir = PROGRAM / "批次01" / (suffix + "_" + title)
            extract_building(local_dir, row, metadata, context_data, title)
            entry.update(state="research", batch="01", owner=owner, directory=local_dir.relative_to(PROGRAM).as_posix())
        elif suffix == "000003":
            entry.update(state="existing_white_model", directory="../格兰堂立面接地与船模复核")
        elif row["name"].startswith("南校园建筑 "):
            entry["state"] = "identity_to_check"
        else:
            entry["state"] = "queued"
        queue.append(entry)
    output = PROGRAM/"全校建筑推进台账.json"
    if output.exists():
        previous = {entry["part_id"]: entry for entry in read(output)["parts"]}
        if previous.keys() != {entry["part_id"] for entry in queue}:
            raise ValueError("推进台账已有不同的建筑基线，请核对版本后再重建")
        for entry in queue:
            for key in ("state", "batch", "owner", "work_slice", "directory", "review_status", "review_file",
                        "active_model_directory", "active_asset_review"):
                if key in previous[entry["part_id"]]:
                    entry[key] = previous[entry["part_id"]][key]
    save(output, {"part_count": len(queue), "missing_footprints": parts["missing_footprints"],
                  "frozen_inputs_sha256": hashes, "parts": queue})
    if hashes != lock_inputs():
        raise ValueError("读取期间冻结输入发生变化")
    print(f"registered {len(queue)} building parts, extracted {len(FIRST_BATCH)} world-coordinate inputs")


def assign_building(batch, part_id, owner):
    assign_buildings(batch, [part_id], owner)


def assign_buildings(batch, part_ids, owner, work_slice=None):
    if not re.fullmatch(r"[0-9]{2}", batch) or int(batch) == 0:
        raise ValueError("批次编号使用两位正整数字符")
    owner = owner.strip()
    if not owner:
        raise ValueError("填写任务的单一负责人")
    if len(part_ids) != len(set(part_ids)):
        raise ValueError("任务包含重复的部件 ID")
    if work_slice is not None:
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", work_slice) or len(part_ids) < 2:
            raise ValueError("分片使用数字、小写字母和连字符，至少包含两栋")
    elif len(part_ids) != 1:
        raise ValueError("单栋任务只接受一个部件 ID")
    ledger = PROGRAM / "全校建筑推进台账.json"
    data = read(ledger)
    if lock_inputs() != data["frozen_inputs_sha256"]:
        raise ValueError("冻结数据与现有台账不一致")
    if work_slice is not None and any(
        row.get("batch") == batch and row.get("work_slice") == work_slice for row in data["parts"]
    ):
        raise ValueError(f"该批已有分片 {work_slice}")
    records = {row["part_id"]: row for row in data["parts"]}
    for part_id in part_ids:
        row = records.get(part_id)
        if row is None or row["state"] not in {"queued", "identity_to_check"}:
            raise ValueError(f"该建筑当前不可分配 {part_id}")
    active = [record for record in data["parts"] if record["state"] in {"research", "modeling", "revision_required"}]
    if any(record["owner"] == owner for record in active):
        raise ValueError(f"负责人还有一个活动任务 {owner}")
    tasks = {(row["batch"], row.get("work_slice", row["part_id"])) for row in active}
    if len(tasks) >= 4:
        raise ValueError("四个制作席位均已占用")
    context_data = load_campus()
    _, _, index, _, rows, _ = context_data
    sources = {row["part_id"]: row for row in rows}
    directories = []
    for part_id in part_ids:
        source = sources[part_id]
        suffix = part_id.rsplit("-", 1)[-1]
        safe_name = re.sub(r'[<>:"/\\|?*]', "_", source["name"]).strip(". ")
        local_dir = PROGRAM / ("批次" + batch) / (suffix + "_" + safe_name)
        extract_building(local_dir, source, index[part_id], context_data, source["name"])
        row = records[part_id]
        row.update(state="research", batch=batch, owner=owner, directory=local_dir.relative_to(PROGRAM).as_posix())
        if work_slice is not None:
            row["work_slice"] = work_slice
        directories.append(local_dir)
    pending = ledger.with_suffix(".json.pending")
    save(pending, data)
    pending.replace(ledger)
    for directory in directories:
        print(directory)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--assign", nargs=3, metavar=("BATCH", "PART_ID", "OWNER"))
    mode.add_argument("--assign-slice", nargs="+", metavar="VALUE",
                      help="BATCH SLICE_ID OWNER PART_ID PART_ID [PART_ID ...]")
    args = parser.parse_args()
    if args.assign:
        assign_building(*args.assign)
    elif args.assign_slice:
        if len(args.assign_slice) < 5:
            parser.error("--assign-slice 需要批次、分片 ID、负责人和至少两个部件 ID")
        batch, work_slice, owner, *part_ids = args.assign_slice
        assign_buildings(batch, part_ids, owner, work_slice)
    else:
        prepare()
