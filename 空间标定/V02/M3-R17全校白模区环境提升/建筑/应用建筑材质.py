"""按分区白模放行清单，逐栋生成和独立重开 R17 建筑材质库。"""

import argparse
from functools import lru_cache
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fabric17 import RELEASE, apply, controls, review
from pieces17 import BUILDERS, review_white
from r16217 import CALIBRATION, PARTS as NORTH_LAKE_PARTS


OUTPUT = HERE / "材质库"


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def load_library(path, layer_names):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(path), link=False) as (available, selected):
        if not set(layer_names).issubset(available.collections):
            raise ValueError(f"建筑库缺室内外集合 {path}")
        selected.collections = ["Campus_Model"] if "Campus_Model" in available.collections else list(layer_names)
    for collection in selected.collections:
        scene.collection.children.link(collection)
    bpy.context.view_layer.update()
    return scene


def reopen_current_library(path, layer_names):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    if len(bpy.data.libraries):
        raise ValueError(f"单栋衍生工作库存在外链 {path}")
    if any(name not in bpy.data.collections for name in layer_names):
        raise ValueError(f"建筑库缺室内外集合 {path}")
    bpy.context.preferences.edit.use_global_undo = False
    bpy.context.view_layer.update()
    return bpy.context.scene


def configuration(code):
    key = sha256(json.dumps(controls()[code], ensure_ascii=False, sort_keys=True).encode())
    for item in source_snapshot():
        key.update(item)
    if code in NORTH_LAKE_PARTS:
        key.update((HERE / "r16217.py").read_bytes())
        key.update(CALIBRATION.read_bytes())
    return key.hexdigest()


@lru_cache(maxsize=1)
def source_snapshot():
    return tuple((HERE / file).read_bytes() for file in ("fabric17.py", "shader17.py", "应用建筑材质.py"))


def packed_texture_status():
    files = [image for image in bpy.data.images if image.users and image.source in {"FILE", "TILED"}]
    loose = [image.name for image in files
             if len(image.packed_files) < (len(image.tiles) if image.source == "TILED" else 1)]
    loose.extend(image.name for image in bpy.data.images
                 if image.users and image.source in {"SEQUENCE", "MOVIE"})
    return {"external_libraries": len(bpy.data.libraries), "loose_texture_dependencies": sorted(loose),
            "packed_texture_count": len(files) - sum(image.name in loose for image in files)}


def build(code, white_dir, force=False):
    old = white_dir / f"{code}.blend"
    dst = OUTPUT / f"{code}.blend"
    log = OUTPUT / "回读" / f"{code}.json"
    base = digest(old)
    settings = configuration(code)
    if not force and dst.is_file() and log.is_file():
        previous = json.loads(log.read_text(encoding="utf-8-sig"))
        if (previous.get("passed") and previous.get("white_source_sha256") == base and
                previous.get("fabric_config_sha256") == settings and previous.get("library_sha256") == digest(dst)):
            return previous

    names = controls()[code]["building_collection_names"]
    print(f"{code} 读取白模", flush=True)
    scene = reopen_current_library(old, names)
    local_revision = scene.get("r17_local_white_revision")
    if local_revision:
        record = json.loads((old.parent / f"{code}回读.json").read_text(encoding="utf-8-sig"))
        if (code != "000136" or not record["passed"] or record["library_sha256"] != base or
                record["white_parent_sha256"] != scene.get("r17_local_white_parent_sha256")):
            raise ValueError(f"局部修订白模尚缺独立回读或待核指纹 {code}")
    if code in BUILDERS and not review_white(scene, code)["passed"]:
        raise ValueError(f"衍生白模缺少独立通过的已核构造 {code}")
    print(f"{code} 应用材质", flush=True)
    assigned = apply(scene, code)
    if not assigned["passed"]:
        raise ValueError(f"着色未通过 {code} {assigned.get('reason', '')}")
    for image in bpy.data.images:
        packed = len(image.packed_files)
        if image.users and (image.source == "FILE" and not packed or image.source == "TILED" and packed < len(image.tiles)):
            image.pack()
    tmp = OUTPUT / f"{code}.candidate.blend"
    scene.name = f"R17 · {code} · {controls()[code]['name']}"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene["r17_part_id"] = controls()[code]["part_id"]
    scene["r17_white_source_sha256"] = base
    bpy.context.preferences.filepaths.save_version = 0
    print(f"{code} 保存候选库", flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp), compress=True, relative_remap=False)
    print(f"{code} 重新打开并核对绑定", flush=True)
    scene = reopen_current_library(tmp, names)
    audited = review(scene, code)
    verified_white = review_white(scene, code)
    portability = packed_texture_status()
    if not audited["passed"] or not verified_white["passed"] or digest(old) != base or portability["loose_texture_dependencies"]:
        raise ValueError(f"保存重开时构造或材质回读失败 {code}")
    value = {**audited, "white_source": str(old), "white_source_sha256": base,
             "fabric_config_sha256": settings, "library_sha256": digest(tmp), **portability,
             "white_pieces_reopened": {k: verified_white[k] for k in ("passed", "collection", "components")}}
    if local_revision:
        value["local_white_revision"] = local_revision
        value["local_white_original_sha256"] = record["white_parent_sha256"]
    tmp.replace(dst)
    log.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return value


def audit_portability(code):
    log = OUTPUT / "回读" / f"{code}.json"
    saved = OUTPUT / f"{code}.blend"
    record = json.loads(log.read_text(encoding="utf-8-sig"))
    if not record["passed"] or record["library_sha256"] != digest(saved):
        raise ValueError(f"待核库与保存指纹不一致 {code}")
    if "packed_texture_count" in record:
        return record
    reopen_current_library(saved, controls()[code]["building_collection_names"])
    status = packed_texture_status()
    if status["loose_texture_dependencies"]:
        raise ValueError(f"保存库依赖外部贴图 {code} {status['loose_texture_dependencies']}")
    record.update(status)
    log.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--white-library", type=Path, help="R17 预审通过的白模库目录")
    parser.add_argument("--code", nargs="+", choices=tuple(controls()), help="指定本批要生成的已放行栋号")
    parser.add_argument("--force", action="store_true", help="按当前材料方案重新生成所列已放行栋号")
    parser.add_argument("--audit-portability", action="store_true", help="独立打开现有材质库并记录内置贴图和外链")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.white_library is None and not args.audit_portability:
        parser.error("生成模式需要 --white-library")
    gate = json.loads(RELEASE.read_text(encoding="utf-8-sig"))
    allowed = {str(code)[-6:] for code in gate.get("eligible_parts", ())}
    selected = set(args.code) if args.code else allowed
    if selected - allowed:
        parser.error(f"这些楼栋尚未放行 {sorted(selected - allowed)}")
    if not selected:
        print("当前无放行楼栋。", flush=True)
        return
    if selected - controls().keys():
        parser.error(f"放行楼栋在母件表中缺失 {sorted(selected - controls().keys())}")

    if not args.audit_portability:
        white_dir = args.white_library.resolve(strict=True)
        if OUTPUT.resolve() == white_dir:
            parser.error("白模输入目录和材质输出目录需独立")
    (OUTPUT / "回读").mkdir(parents=True, exist_ok=True)
    source_snapshot()
    results = []
    for code in sorted(selected):
        try:
            report = audit_portability(code) if args.audit_portability else build(code, white_dir, force=args.force)
        except (ValueError, OSError, RuntimeError) as problem:
            results.append({"code": code, "passed": False, "issue": str(problem)})
            print(f"{code} 未完成 {problem}", flush=True)
        else:
            results.append({k: report[k] for k in ("code", "passed", "exterior_slots", "interior_slots", "library_sha256")})
            print(f"{code} 已重开 | 室外 {report['exterior_slots']} 室内 {report['interior_slots']} | 打包贴图 "
                  f"{report.get('packed_texture_count', '另核')}", flush=True)

    summary = {"passed": all(row["passed"] for row in results), "eligible_count": len(allowed), "parts": results}
    summary_name = "便携性回读.json" if args.audit_portability else "本批保存回读.json"
    (OUTPUT / summary_name).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not summary["passed"]:
        raise RuntimeError("部分建筑材质生成未通过，见本批回读")


if __name__ == "__main__":
    main()
