"""将人工逐栋控制表与 R09 母件、单栋资料及 R16.2 来源对应。"""

import csv
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
WORKSPACE = V02.parents[1]
R09 = V02 / "M3-核心区步行接合R09"
LEDGER = V02 / "全校高精度白模" / "全校建筑推进台账.json"
R162 = V02 / "M3-R16.2连片景观精修" / "建筑年代" / "逐栋"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_controls():
    with (HERE / "逐栋材质与维护.tsv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    data = {row["部件尾号"]: row for row in rows}
    if len(data) != len(rows) or any(not all(row.values()) for row in rows):
        raise ValueError("逐栋资料表存在重复编号或空字段")
    return data


def index():
    source_data = read_json(R09 / "建筑装配清单.json")["detailed"]
    fingerprints = read_json(R09 / "建筑库指纹.json")
    house_ledger = {entry["part_id"]: entry for entry in read_json(LEDGER)["parts"]}
    local_overrides = read_json(R09 / "R09场景装配索引.json")["local_exterior_overrides"]
    table = read_controls()
    keys = {row["part_id"][-6:] for row in source_data}
    if keys != table.keys() or len(keys) != len(fingerprints) or len(keys) != len(source_data):
        raise ValueError(f"逐栋控制表与 R09 编号不符。缺少 {keys - table.keys()}，额外 {table.keys() - keys}")

    def relative(path):
        return path.relative_to(WORKSPACE).as_posix()

    result = []
    for asset in source_data:
        full_id = asset["part_id"]
        short_id = full_id[-6:]
        entry = house_ledger[full_id]
        if entry["state"] != asset["state"]:
            raise ValueError(f"R09 建筑状态与台账不同 {full_id}")
        data_dir = (WORKSPACE / asset["source"]).parent
        ledger_dir = (LEDGER.parent / entry["directory"]).resolve()
        primary_evidence = data_dir / "evidence.json"
        report_options = [data_dir / "资料与建模依据.md", ledger_dir / "资料与建模依据.md"]
        if short_id == "000003":
            primary_evidence = data_dir / "立面和船型依据.json"
            report_options = [data_dir / "四向立面、接地与船模修订报告.md"]
        report = next((file for file in report_options if file.is_file()), None)
        if not primary_evidence.is_file() or report is None:
            raise ValueError(f"缺少逐栋取证或说明 {full_id}")
        out = {
            **{k: asset[k] for k in ("part_id", "entity_id", "geometry_revision", "name", "state", "source", "manifest")},
            "building_collection_names": [f"Exterior_{short_id}", f"Interior_{short_id}"],
            "r09_asset": relative(R09 / asset["asset"]),
            "r09_asset_sha256": fingerprints[asset["asset"]],
            "r09_local_site_override": local_overrides.get(short_id),
            "evidence": relative(primary_evidence),
            "evidence_report": relative(report),
            "finish_controls": table[short_id],
        }
        if asset["asset_override"]:
            out["source_revision_description"] = asset["asset_override"]
        reference = R162 / short_id / "资料与建模依据.md"
        if reference.is_file():
            out["r162_maintenance_report"] = relative(reference)
        result.append(out)
    return result


if __name__ == "__main__":
    buildings = index()
    registry = {"format": "R17.1", "source_count": len(buildings), "parts": buildings}
    path = HERE / "逐栋资料与母件.json"
    path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(buildings)} 栋 | {hashlib.sha256(path.read_bytes()).hexdigest()}")
