"""Roll up corroboration candidates from actual signed-library material assignments."""

from collections import Counter, defaultdict
from pathlib import Path
import json


HERE = Path(__file__).resolve().parent
SCAN = HERE / "逐栋扫描"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rollup():
    source = read(HERE.parent / "逐栋资料与母件.json")
    if "parts" in source:
        source = {item["part_id"][-6:]: item for item in source["parts"]}
    files = sorted(SCAN.glob("*.json"))
    summary, fields = Counter(), defaultdict(list)
    for path in files:
        report = read(path)
        code = report["code"]
        named = source.get(code, {}) if isinstance(source, dict) else {}
        name = named.get("建筑") or named.get("名称") or named.get("name") or code
        categories = defaultdict(lambda: defaultdict(lambda: {"faces": 0, "area_m2": 0., "components": 0, "examples": []}))
        for row in report["flagged"]:
            if row["group"] != "exterior":
                continue
            for item in row["suspicions"]:
                rec = categories[item][row["name"]]
                rec["faces"] += row["faces"]
                rec["area_m2"] += row["area_m2"]
                rec["components"] += 1
                if len(rec["examples"]) < 8:
                    rec["examples"].append([row["cid"], row["role"]])
        triage = []
        for issue, mats in sorted(categories.items()):
            candidates = [{"material": tag, "pbr": report["materials"][tag]["pbr"], **rec} for tag, rec in mats.items()]
            candidates.sort(key=lambda item: -item["area_m2"])
            area = sum(item["area_m2"] for item in candidates)
            fields[issue].append((round(area, 2), code, name, [m["material"] for m in candidates[:4]]))
            triage.append({"check": issue, "flagged_mesh_face_area_m2": round(area, 3), "slots": candidates})
        if triage:
            summary["libraries_with_candidates"] += 1
        summary["signed_libraries"] += 1
        summary["mesh_objects"] += report["mesh_objects"]
        summary["used_material_banks"] += len(report["materials"])
        yield summary, fields, code, name, triage


if __name__ == "__main__":
    details = []
    for summary, fields, code, name, flags in rollup():
        details.append({"code": code, "name": name, "candidate_slots": flags})
    counts = {key: len(items) for key, items in fields.items()}
    result = {"totals": dict(summary), "libraries_by_category": counts,
              "scope_note": "每项均为实网格用面；面积包含构件正、反和藏入缝内的面，非立面展示面积。候选须和同址实物比对后才调整。",
              "libraries": details}
    (HERE / "全校饰面实槽回读.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(dict(summary), counts)
    for key, rows in fields.items():
        print(key, sorted(rows, reverse=True)[:22])
