"""Seal the revision's verified files and keep photograph references separate."""

import hashlib
import json
import struct
from pathlib import Path

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/"批次03"/HERE.name
CHECKS=("portrait","portrait_context","floor_L1","section")


def read(file):
    return json.loads(file.read_text(encoding="utf-8"))


def sha(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def main():
    old=read(HERE/"原版回读.json")
    revision=read(HERE/"修订回读.json")
    common=read(HERE/"自检.json")
    source=read(HERE/"Tripo原始/生成记录.json")
    meta=read(HERE/"model.json")
    old_digest=sha(OLD/"model.blend")
    model=HERE/"model.blend"
    new_digest=sha(model)
    if old_digest!=old["sha256"] or new_digest!=revision["revised_blend_sha256"]:
        raise ValueError("A Blender file fingerprint differs from the actual QA")
    if revision["passed"] is not True or common["passed"] is not True:
        raise ValueError("The geometry audit did not pass")
    if sha(HERE/"Tripo原始"/source["glb_filename"])!=source["glb_sha256"]:
        raise ValueError("The source GLB fingerprint differs")
    candidate=read(HERE/"候选诊断/候选网格.json")
    if any(candidate[key]!=meta["sculpture_revision"][key] for key in
           ("source_sha256","normalized_bounds_m","yaw_deg","trim_bottom_ratio","additional_width_scale","triangles","vertices")):
        raise ValueError("The aligned candidate and installed sculpture differ")
    visual={}
    for name in CHECKS:
        file=HERE/"visual"/(name+".png")
        with file.open("rb") as f:
            head=f.read(24)
        if head[:8]!=b"\x89PNG\r\n\x1a\n":
            raise ValueError("Invalid PNG "+name)
        size=struct.unpack(">II",head[16:24])
        if size[0]<700 or size[1]<480 or file.stat().st_mtime<model.stat().st_mtime:
            raise ValueError("A final view is stale or undersized "+name)
        visual[name]=list(size)
    output=HERE/"修订工件.sha256.json"
    artifacts={
        file.relative_to(HERE).as_posix():{"bytes":file.stat().st_size,"sha256":sha(file)}
        for file in sorted(HERE.rglob("*"))
        if file.is_file() and file!=output and file.relative_to(HERE).parts[0]!="私有取证"
    }
    report={"part_id":meta["part_id"],"original_blend_sha256":old_digest,"revised_blend_sha256":new_digest,
            "updated_views_px":visual,"previous_visuals_scope":"Unlisted building views refer to the accepted batch 03 version",
            "private_photo_inputs":"Private photo folder excluded; public bibliographic records retained",
            "artifacts":artifacts}
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"{len(artifacts)} files; revision SHA-256 {new_digest}")


if __name__=="__main__":
    main()
