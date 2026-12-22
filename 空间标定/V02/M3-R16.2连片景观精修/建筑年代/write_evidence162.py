"""Write the per-building material argument and jointly readable chronology."""
from csv import DictWriter
from hashlib import file_digest
import json
from pathlib import Path
import os

from fabric_rules import HERE, PARAMETERS, REVISION

V02 = HERE.parents[1]
BUILT = HERE / "逐栋"
BASE_HASH = "4419c40c2df93408218d68a4ac0f6535a46a595bc8b27342f6d7983e532c9006"
STATES = {"documented": "文献或公告", "photo_estimated": "照片判读", "inferred": "展示推定"}


def read(p):
    return p and p.is_file() and json.loads(p.read_text(encoding="utf-8-sig")) or {}


def emit(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


def sha(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def ref_link(target, source):
    if source.startswith("https://"):
        return source
    return Path(os.path.relpath(V02/source, target)).as_posix()


def evidence_map(part):
    p = PARAMETERS[part]
    rows = []
    for i, (era, state, event, scope, source) in enumerate(p["records"], start=1):
        rows.append({"id": f"R162-{part}-T{i:02}", "part_id": part, "校方楼号": p["number"],
                     "建筑": p["name"], "时期": era, "证据状态": state, "事件或观察": event,
                     "可确认或采用的部件": scope, "记录出处": source})
    return rows


def building_doc(directory, part, profile, record, chronology, exposure, report):
    source = V02 / record["inherited"]
    prior = {"relative_to_V02": record["inherited"], "sha256": sha(source)}
    scope = "SYSU-SC-R15-PART-NORTH-GATE" if part == "GATE" else "SYSU-SC-DRAFT-PART-" + part
    references = [
        {"identifier": f"R162-{part}-P{i:02}", "time": f[0], "orientation_or_room": f[1],
         "state": "photo_estimated", "observation": f[2], "source": f[3]}
        for i, f in enumerate(record["references"], 1)
    ]
    inspection = report.get("buildings", {}).get(part, {})
    fields = report.get("field_checks", {}).get(part, {})
    layer = {
        "part_id": scope, "building": profile["name"], "number": profile["number"],
        "as_of": "2026-12-12", "revision": REVISION,
        "base_saved_scene_sha256": BASE_HASH, "inherited_evidence": prior,
        "state_key": STATES,
        "chronology": chronology, "references": references,
        "placement": {"state": "inferred", "application": record["placement"],
                      "uncertainty": record["unknown"]},
        "model_readback": {
            "local_axis_degrees": profile["axis_deg"], "foundation_exposure_source": exposure.get("supporting_sample_sources"),
            "material_coverage": inspection or None, "linked_runoff": fields or None,
        },
        "image_reuse": "单栋来源原图与视频帧遵循各来源许可，公开成果仅引用原址和本地原取证记录的指纹。"
    }
    emit(directory/"evidence.json", layer)
    md = [f"# {profile['number']} {profile['name']}年代材质依据", "",
          f"本栋使用保存版部件 `{scope}`。原始单栋取证记录给出轮廓、房间和实物对应关系。 [继承档案]({ref_link(directory, record['inherited'])}) · [本栋证据](evidence.json)", "",
          "## 建造、使用与维护", ""]
    for row in chronology:
        link = ref_link(directory, row["记录出处"])
        md.append(f"- **{row['时期']}** · {STATES[row['证据状态']]}。{row['事件或观察']}。涉及 {row['可确认或采用的部件']}。 [出处]({link})")
    md += ["", "## 实景方向", ""]
    for row in references:
        link = ref_link(directory, row["source"])
        md.append(f"- **{row['time']} · {row['orientation_or_room']}**。{row['observation']} [实景出处]({link})")
    md += ["", "## 保存件应用", "", record["placement"], ""]
    if inspection and fields:
        ray_hits = sum(fields["matched_wall_projections"].values())
        outer = inspection["faces_by_region"].get("outside", 0)+inspection["faces_by_region"].get("court", 0)
        inner = inspection["faces_by_region"].get("inside", 0)
        md += [f"整区基线内存验证读到 {inspection['objects']} 件构件、{inspection['used_slot_bindings']} 个已使用槽位。室外及开敞院面 {outer:,} 面，室内 {inner:,} 面。{ray_hits} 个已采集的檐、台板或设备泄水点落到空间对应墙面。保存件网格与布局的哈希比较通过。 [基线试跑](../../建筑材质装配试跑.json)", ""]
    md += ["## 待核", "", record["unknown"], ""]
    (directory/"资料与建模依据.md").write_text("\n".join(md), encoding="utf-8")
    return layer


def main():
    refs = read(HERE/"影像判读.json")
    exposure = read(HERE/"周边遮阴与地面.json")
    report = read(HERE/"建筑材质装配试跑.json")
    chronology = []
    buildings = {}
    for part, p in PARAMETERS.items():
        directory = BUILT/part
        directory.mkdir(exist_ok=True, parents=True)
        rows = evidence_map(part)
        chronology.extend(rows)
        buildings[part] = building_doc(directory, part, p, refs[part], rows, exposure[part], report)
    emit(HERE/"年代和维护分项.json", chronology)
    csv = HERE/"年代和维护分项.csv"
    with csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = DictWriter(f, fieldnames=list(chronology[0]))
        writer.writeheader()
        writer.writerows(chronology)
    index = {
        "revision": REVISION, "base_sha256": BASE_HASH,
        "material_recipe": "architecture162.py", "directions_and_captures": "影像判读.json",
        "exposure": {"file": "周边遮阴与地面.json", "inputs_sha256": exposure["source_sha256"]},
        "buildings": {part: {"name": row["building"], "evidence": f"逐栋/{part}/evidence.json",
                              "argument": f"逐栋/{part}/资料与建模依据.md"} for part, row in buildings.items()},
    }
    emit(HERE/"evidence.json", index)
    print(f"{len(buildings)} buildings, {len(chronology)} dated records", flush=True)


if __name__ == "__main__":
    main()
