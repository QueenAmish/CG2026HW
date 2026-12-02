"""Seal exactly the verified editable 474 building files without redistributing research originals."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
OUT=HERE/"工件校验.sha256.json"
FROZEN={
    HERE/"campus_input.json":"ada160e553f28cffcd74bae7cd6841b0ffab50af366c8c36b04577add5e7f5c8",
    HERE/"terrain_input.json.gz":"c6052c287b64a117e2860a16bf0171d6e1c1539e03f43b56839b844559894943",
    V02/"M2-B1/building_registry_b1_1_draft.sqlite":"6f995f546840affc4418d0faef3d54d9fb704fcd388469d01e07a129e083e49b",
    V02/"M2审查/osm_gba_matches_v01.json":"9c77822053899f3626dbf9c296481c9081318f50645e2cea5320f3c1212df354",
}
DEPENDENCIES=(
    "格兰堂白模试制/model_geometry.py",
    "格兰堂高精度白模/model_mesh.py",
    "M2-B3-B1/terrain_surface.py",
    "全校高精度白模/批次03/000051_荣光堂/build_model.py",
    "全校高精度白模/批次05/000135_梁銶琚堂/lq_common.py",
    "全校高精度白模/批次05/000135_梁銶琚堂/build_model.py",
    "全校高精度白模/批次05/000135_梁銶琚堂/验收中性灯.sl",
    "全校高精度白模/共享/check_model.py",
)


def read(filename):
    return json.loads((HERE/filename).read_text("utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def main():
    for file,before in FROZEN.items():
        if sha(file)!=before:
            raise ValueError(f"Frozen input has changed {file.name}")
    audit=read("几何与通行专项回读.json")
    common=read("自检.json")
    model=read("model.json")
    site=read("场地接合检查.json")
    current=sha(HERE/"model.blend")
    if not audit["passed"] or not common["passed"] or common["required_views_verified"]!=15:
        raise ValueError("Actual geometry and complete common review must have passed")
    if current!=audit["model_sha256"] or current!=site["reopened_model_sha256"]:
        raise ValueError("Saved scene and derived reports are from different revisions")
    if model["true_height_m"] is not None or model["true_base_H_m"] is not None or model["active_display_profile"] is not None:
        raise ValueError("White model display was written as known fact")
    if len(audit["image_checks"])!=30:
        raise ValueError("Expected the seven floor plans and 23 scene views")
    for note in audit["image_checks"]:
        image=HERE/"visual"/(note["id"]+".png")
        if sha(image)!=note["sha256"]:
            raise ValueError(f"Image changed after validation {image.name}")
    artifacts={}
    for p in sorted(HERE.rglob("*")):
        rel=p.relative_to(HERE)
        if p==OUT or not p.is_file() or set(rel.parts)&{"取证暂存","__pycache__"} or p.suffix in {".blend1",".pyc",".zip"}:
            continue
        artifacts[rel.as_posix()]={"sha256":sha(p),"bytes":p.stat().st_size}
    output=dict(part_id=model["part_id"],geometry_revision=model["geometry_revision"],building_number=474,model_sha256=current,
                frozen_inputs_verified={p.name:v for p,v in FROZEN.items()},
                dependencies_relative_to_V02={p:sha(V02/p) for p in DEPENDENCIES},
                number_of_review_images=len(audit["image_checks"]),artifacts=artifacts,
                distribution_scope="Evidence metadata, citations and original parametric work included. Research image originals are not distributed.")
    OUT.write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("474 verified",len(artifacts),"files; Blender SHA-256",current,flush=True)


if __name__=="__main__":
    main()
