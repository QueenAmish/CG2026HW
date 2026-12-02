"""Maintain the campus part queue from the independently reviewed batch records."""

import argparse
import hashlib
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
PROGRAM=HERE.parent
PROJECT=PROGRAM.parents[2]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def current_fingerprints(program):
    queue=read(program/"全校建筑推进台账.json")
    baseline=program.parent/"M2-全校园体量/输入输出哈希清单.json"
    baseline=read(baseline)
    scope=queue["frozen_inputs_sha256"] | {
        name:value for name,value in baseline["inputs"].items() if name.startswith("空间标定/V01/") or
        name.endswith(("osm_gba_matches_v01.json","building_registry_b1_1_draft.sqlite","南校园_OSM快照_2026-11-30.json.gz"))}
    actual={name:digest(PROJECT/name) for name in scope}
    if actual!=scope:
        raise ValueError(f"冻结输入发生变化 {[key for key in scope if scope[key]!=actual[key]]}")
    return actual


def update(part,status,report):
    path=PROGRAM/"全校建筑推进台账.json"
    data=read(path)
    row=next(item for item in data["parts"] if item["part_id"]==part)
    if status=="accepted_white_model":
        if not report:
            raise ValueError("接受白模需要独立验收记录")
        machine=PROGRAM/row["directory"]/"主审回读.json"
        if not read(machine)["passed"] or read(machine)["required_views_verified"] is None:
            raise ValueError("正式交付的主审回读尚未通过")
    row["state"]=status
    if report:
        file=Path(report).resolve()
        if not file.is_relative_to(PROGRAM) or not file.is_file():
            raise ValueError("验收记录应位于本项目制作阶段")
        row["review_file"]=file.relative_to(PROGRAM).as_posix()
    temp=path.with_suffix(".json.pending")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temp.replace(path)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--part-id")
    p.add_argument("--state",choices=("research","modeling","revision_required","accepted_white_model"))
    p.add_argument("--report",type=Path)
    p.add_argument("--verify-frozen",action="store_true")
    a=p.parse_args()
    if a.verify_frozen:
        print(json.dumps(current_fingerprints(PROGRAM),ensure_ascii=False,indent=2))
    if a.part_id:
        if not a.state:
            p.error("必须提供 --state")
        update(a.part_id,a.state,a.report)
