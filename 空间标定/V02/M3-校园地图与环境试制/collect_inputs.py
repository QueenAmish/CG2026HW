"""Resolve the current campus assets from the reviewed ledger and frozen massing."""

import argparse
import gzip
from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
V02 = "空间标定/V02"
PROGRAM = f"{V02}/全校高精度白模"
MASSING = f"{V02}/M2-全校园体量"
LEGACY_GRANT = f"{V02}/格兰堂立面接地与船模复核"
GRANT_ID = "SYSU-SC-DRAFT-PART-000003"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def project_file(project, relative):
    result = (project / relative).resolve(strict=True)
    if not result.is_relative_to(project) or not result.is_file():
        raise ValueError(f"输入超出项目目录或缺失 {relative}")
    return result


def source_assets(project, destination):
    ledger_path = project_file(project, f"{PROGRAM}/全校建筑推进台账.json")
    ledger = read(ledger_path)
    scene_data_path = project_file(project, f"{MASSING}/校园场景数据.json.gz")
    with gzip.open(scene_data_path, "rt", encoding="utf-8") as stream:
        massing = json.load(stream)
    ids = {row["part_id"] for row in ledger["parts"]}
    body_ids = {row["provenance"]["part_id"] for row in massing["objects"] if row["layer"] == "Building_Massing"}
    if len(ids) != len(ledger["parts"]) or body_ids != ids:
        raise ValueError("体量与台账 part_id 不一致")
    model_rows = []
    for row in ledger["parts"]:
        if row["state"] == "accepted_white_model":
            directory = f"{PROGRAM}/{row.get('active_model_directory') or row['directory']}"
            source = f"{directory}/model.blend"
            manifest = f"{directory}/model.json"
            metadata = read(project_file(project, manifest))
            for key in ("part_id", "entity_id", "geometry_revision"):
                if row[key] != metadata[key]:
                    raise ValueError(f"当前模型身份与台账不同 {source} {key}")
            integrity = read(project_file(project, f"{directory}/主审回读.json"))
            if not integrity["passed"]:
                raise ValueError(f"主审回读尚未通过 {source}")
            closure = row.get("closure_model_sha256") if not row.get("active_model_directory") else None
            collection = metadata["collection"]
            scene = metadata["scene"]
        elif row["state"] == "existing_white_model" and row["part_id"] == GRANT_ID:
            source = f"{LEGACY_GRANT}/格兰堂333栋_立面接地与船模修订.blend"
            manifest = None
            integrity = read(project_file(project, f"{LEGACY_GRANT}/交付验证.json"))
            if not integrity["passed"]:
                raise ValueError("格兰堂原工程复验尚未通过")
            closure = collection = scene = None
        elif row["state"] == "existing_white_model":
            raise ValueError(f"需核实独立白模入口 {row['part_id']}")
        else:
            continue
        blend = project_file(project, source)
        sha = digest(blend)
        if closure and sha != closure:
            raise ValueError(f"登记指纹与在用白模不同 {source}")
        model_rows.append({key: row[key] for key in ("part_id", "entity_id", "geometry_revision", "name", "state")} | {
            "source": source, "manifest": manifest, "source_collection": collection,
            "source_scene": scene, "source_sha256": sha, "source_bytes": blend.stat().st_size,
            "closure_hash_matched": bool(closure),
            "asset_override": row.get("active_model_directory"),
            "asset": f"建筑库/{row['part_id'][-6:]}.blend",
        })

    root = project_file(project, f"{MASSING}/中山大学南校园_全校园体量.blend")
    workstation_hash = digest(root)
    release = read(project_file(project, f"{MASSING}/交付验证.json"))
    expected_sha = release["blend_sha256"]
    baseline = root.relative_to(project).as_posix()
    if workstation_hash != expected_sha:
        archive = project_file(project, f"{V02}/中山大学南校园_全校园体量_交付包.zip")
        with ZipFile(archive) as source:
            content = source.read(baseline)
        root = destination / "底图输入.blend"
        root.write_bytes(content)
        if digest(root) != expected_sha:
            raise ValueError("交付包内的全校体量与冻结版本不同")
        baseline = root.relative_to(project).as_posix()
    return {"ledger_sha256": digest(ledger_path), "massing_scene": baseline,
            "massing_sha256": expected_sha, "workstation_massing_sha256": workstation_hash,
            "scene_data_sha256": digest(scene_data_path),
            "coordinates": massing["coordinates"], "mass_part_count": len(ids),
            "detailed": model_rows,
            "massing_only_ids": sorted(ids - {row["part_id"] for row in model_rows})}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=PROJECT)
    parser.add_argument("--out", type=Path, default=HERE / "地图输入清单.json")
    args = parser.parse_args()
    data = source_assets(args.project.resolve(), args.out.resolve().parent)
    write(args.out, data)
    print(json.dumps({"detailed": len(data["detailed"]), "massing_only": len(data["massing_only_ids"]),
                      "source_bytes": sum(r["source_bytes"] for r in data["detailed"])}, ensure_ascii=False))
