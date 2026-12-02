"""Verify frozen inputs and record the deliverable hashes after read-back and visual QA."""

import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
END=HERE/"工件校验.sha256.json"
IMMUTABLE={
    HERE/"campus_input.json":"ada422e14a9db0e0d01e480bb2d74134c0a68cf155c18c80e4808c38138546ea",
    HERE/"terrain_input.json.gz":"db9cb823cd3bbf8a4aa6157d71bb3117da490d253b5947c08f53b8b29f6f2194",
    V02/"M2-B1/building_registry_b1_1_draft.sqlite":"6f995f546840affc4418d0faef3d54d9fb704fcd388469d01e07a129e083e49b",
    V02/"M2审查/osm_gba_matches_v01.json":"9c77822053899f3626dbf9c296481c9081318f50645e2cea5320f3c1212df354",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def check(path,expected):
    actual=sha(path)
    if actual!=expected:
        raise ValueError("文件指纹变化 "+str(path))
    return actual


def main():
    inputs={}
    for file,initial in IMMUTABLE.items():
        inputs[file.relative_to(V02).as_posix()]=check(file,initial)
    original=HERE/"开放原图"
    photos=load(original/"许可与哈希.json")
    for p in photos["records"]:
        check(original/p["file"],p["sha256"])
    readback=load(HERE/"专项复核.json")
    contract=load(HERE/"自检.json")
    if readback.get("status")!="pass" or contract.get("passed") is not True:
        raise ValueError("模型回读没有通过")
    if not readback["view_checks"] or not all(row["fresh"] for row in readback["view_checks"]):
        raise ValueError("有过期机位输出")
    report=load(HERE/"model.json")
    for name,initial in report["sources_sha256"].items():
        check(HERE/name,initial)
    files={
        file.relative_to(HERE).as_posix():{"byte_count":file.stat().st_size,"sha256":sha(file)}
        for file in sorted(HERE.rglob("*"))
        if file.is_file() and file!=END
        and file.relative_to(HERE).parts[0] not in {"tmp","__pycache__"}
    }
    END.write_text(json.dumps({"part_id":report["part_id"],"verified_frozen_sha256":inputs,
         "licensed_sources_verified":len(photos["records"]),"child_files":files},indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(len(files),"files",files["model.blend"]["sha256"],"model.blend")


if __name__=="__main__":
    main()
