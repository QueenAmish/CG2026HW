"""Bind the frozen data, saved Blender file and required checks to a portable hash manifest."""

import hashlib
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
FILE=HERE/"工件校验.sha256.json"
PRIVATE={"取证暂存","__pycache__"}
V02=HERE.parents[2]
FROZEN={
    HERE/"campus_input.json":"17009ce8fd1ea119417878ca32c6db698bc6cf01250b9f24736ae25726ba479b",
    HERE/"terrain_input.json.gz":"242eb952b4a302e3db6993ed08bb28dac4bf7fb7fcc69724a60681137ab1cdf4",
    V02/"M2-B1/building_registry_b1_1_draft.sqlite":"6f995f546840affc4418d0faef3d54d9fb704fcd388469d01e07a129e083e49b",
    V02/"M2审查/osm_gba_matches_v01.json":"9c77822053899f3626dbf9c296481c9081318f50645e2cea5320f3c1212df354",
}


def read(path):
    return json.loads((HERE/path).read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def all_files():
    for p in sorted(HERE.rglob("*")):
        relative=p.relative_to(HERE)
        if p.is_file() and p!=FILE and not (set(relative.parts)&PRIVATE) and p.suffix not in {".blend1",".pyc",".zip"}:
            yield p,relative.as_posix()


def main():
    case=read("model.json")
    technical=read("几何与通行专项回读.json")
    common=read("自检.json")
    overlap=read("场地接合检查.json")
    geometry=sha(HERE/"model.blend")
    for path,before in FROZEN.items():
        if sha(path)!=before:
            raise ValueError("Frozen input changed "+path.name)
    if not technical["passed"] or not common["passed"] or common["required_views_verified"]!=11:
        raise ValueError("Saved model did not complete both validation suites")
    if technical["blend_sha256"]!=geometry or overlap["certified_blend_sha256"]!=geometry:
        raise ValueError("Saved model and reports refer to different revisions")
    if technical["manifest_sha256"]!=sha(HERE/"model.json"):
        raise ValueError("Current placement manifest differs from Blender audit's input")
    if case['true_base_H_m'] is not None or case['true_height_m'] is not None or case['profile_approved']:
        raise ValueError("White-model display values were written as approved facts")
    if len(technical["verified_images"])!=32:
        raise ValueError("Incomplete visual review set")
    for name,record in technical["verified_images"].items():
        if sha(HERE/"visual"/name)!=record["sha256"]:
            raise ValueError("Visual altered after actual reopen check "+name)
    artifacts={rel:{"sha256":sha(path),"bytes":path.stat().st_size} for path,rel in all_files()}
    digest=dict(part_id=case["part_id"],geometry_revision=case["geometry_revision"],model_sha256=geometry,
                frozen_inputs_verified={p.name:h for p,h in FROZEN.items()},main_visual_count=common["required_views_verified"],
                official_visual_count=len(technical["verified_images"]),artifacts=artifacts,
                source_archive_policy="Original documents and private research photos remain under 取证暂存.")
    FILE.write_text(json.dumps(digest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Liang sealed",len(artifacts),"files;",len(technical["verified_images"]),"images; SHA-256",geometry)


if __name__=="__main__":
    main()
