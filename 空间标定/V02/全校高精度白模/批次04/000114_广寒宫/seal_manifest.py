"""Check the frozen inputs, the single ornament update and the final visual archive."""

import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
END=HERE/"工件校验.sha256.json"


def read(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def main():
    survey=read("取证计算.json")
    sources={r.name:r for r in (
        HERE/"campus_input.json",HERE/"terrain_input.json.gz",
        V02/"M2-B1/building_registry_b1_1_draft.sqlite",V02/"M2审查/osm_gba_matches_v01.json"
    )}
    frozen={name:sha(path) for name,path in sources.items()}
    if frozen!=survey["input_sha256"]:
        raise ValueError("Frozen V01 or building registration sources changed")
    lic=read("开放原图/许可与哈希.json")
    for row in lic["records"]:
        if sha(HERE/"开放原图"/row["file"])!=row["sha256"]:
            raise ValueError("Historic photo does not match the licensed original")
    data=read("model.json")
    structure=read("专项复核.json")
    common=read("自检.json")
    scene=sha(HERE/"model.blend")
    place=read("脊兽安装记录.json")
    release=read("Tripo原始/生成记录.json")
    if scene!=place["saved_scene_sha256"] or place["slot"]!=data["ornament_slots"][0]:
        raise ValueError("The scene and ornament support manifest differ")
    if sha(HERE/"Tripo原始"/place["slot"]["source"]["source_glb"])!=release["glb_sha256"]:
        raise ValueError("The delivered candidate differs from the received GLB")
    if common["passed"] is not True or structure["status"]!="pass" or common["required_views_verified"]!=13:
        raise ValueError("The preserved Blender file has not passed final validation")
    if not structure["visuals"] or not all(v["same_saved_geometry"] for v in structure["visuals"]):
        raise ValueError("Final views are incomplete")
    if any(data[k] is not None for k in ("true_base_H_m","true_height_m")) or data["profile_approved"]:
        raise ValueError("An estimated display height or foundation was promoted to fact")
    for key,value in data["sources_sha256"].items():
        if sha(HERE/key)!=value:
            raise ValueError("Input changed after scene generation "+key)

    archive={}
    for file in sorted(HERE.rglob("*")):
        relative=file.relative_to(HERE)
        if relative.parts[0] in {"私有取证","取证暂存","__pycache__"} or not file.is_file() or file==END:
            continue
        archive[relative.as_posix()]={"bytes":file.stat().st_size,"sha256":sha(file)}
    out={"part_id":data["part_id"],"model_sha256":scene,"frozen_inputs_verified":frozen,
         "source_root":"R001 and B1.1 unchanged","tripo_source_sha256":release["glb_sha256"],
         "official_visual_count":len(structure["visuals"]),"artifacts":archive}
    END.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Guanghan sealed",len(archive),"files;",len(structure["visuals"]),"images; SHA-256",scene)


if __name__=="__main__":
    main()
