"""Build the portable ZIP and reopen it from a separate extracted directory."""

import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from 准备装配 import read, sha, write


ROOT = Path(__file__).resolve().parent
BLEND = "中山大学南校园_全校园环境R08.blend"
AUDIT = "全校园R08保存版复核.json"
ZIP = "中山大学南校园_M3.1全图地形接合_R08_交付包.zip"
SUMS = "文件校验清单.sha256"
KINDS = {".py", ".npz", ".md", ".json", ".gz", ".blend", ".png"}
COMPRESSED = {".blend", ".npz", ".gz", ".png"}


def check_fingerprints(root, workspace, audit):
    baseline = read(root / "基线引用.json")
    source = Path(baseline["source_scene"])
    r06_zip = Path(read(workspace / "空间标定/V02/M3-入口与场地精修R06/交付位置.json")["zip"])
    if sha(source) != baseline["source_scene_sha256"] or sha(r06_zip) != baseline["source_archive_sha256"]:
        raise ValueError("R06 场景或发布归档指纹偏移")
    if baseline["source_scene_sha256"] != audit["baseline_sha256"]:
        raise ValueError("最终场景和目标基线不一致")
    for item in baseline["frozen_inputs"]:
        if sha(workspace / item["path"]) != item["sha256"]:
            raise ValueError(f"冻结输入指纹偏移 {item['path']}")
    patches = read(root / "R08补片与控制点.json")
    for item in patches["input_fingerprints"]:
        if sha(root / item["file"]) != item["sha256"]:
            raise ValueError(f"装配补片输入指纹偏移 {item['file']}")
    expected = read(root / "建筑库指纹.json")
    if len(expected) != audit["relative_library_count"] or {p.name for p in (root / "建筑库").glob("*.blend")} != {
        Path(name).name for name in expected
    }:
        raise ValueError("可移植白模库与装配清单不同")
    for name, digest in expected.items():
        if sha(root / name) != digest:
            raise ValueError(f"白模库指纹偏移 {name}")
    return baseline


def payload(root, workspace):
    audit = read(root / AUDIT)
    if not audit["passed"] or audit["blend_sha256"] != sha(root / BLEND):
        raise ValueError("场景与重开验收指纹不一致")
    baseline = check_fingerprints(root, workspace, audit)
    if not (root / "M3.1技术与验收报告.md").is_file():
        raise ValueError("缺少本轮中文技术报告")
    selected = [p for p in root.iterdir() if p.is_file() and p.suffix in KINDS]
    for name in ("建筑库", "装配记录", "共用", "图书馆", "道路水岸", "场地叠层", "取证暂存/R06承接原件"):
        selected.extend(p for p in (root / name).iterdir() if p.is_file() and p.suffix in KINDS)
    vision = root / "预览"
    recorded = set()
    for file in ("R06预览_compare.json", "R08预览_all.json", "R08预览_regression.json", "R08图组索引.json"):
        record = read(vision / file)
        if "blend_sha256" in record:
            expected = baseline["source_scene_sha256"] if file.startswith("R06") else audit["blend_sha256"]
            if expected != record["blend_sha256"]:
                raise ValueError(f"图组和场景版本不符合 {file}")
        for name, image in record["images"].items():
            filename = vision / f"{name}.png"
            if sha(filename) != image["sha256"] or set(image.get("inputs", [])) - recorded:
                raise ValueError(f"图组输入或渲染指纹不符合 {name}")
            recorded.add(name)
            selected.append(filename)
        selected.append(vision / file)
    return {file.relative_to(root).as_posix(): file for file in selected}, audit


def save_archive(target, blender, files, audit):
    manifest = {name: sha(path) for name, path in sorted(files.items())}
    sums = "".join(f"{checksum}  {name}\n" for name, checksum in manifest.items())
    with NamedTemporaryFile(prefix="m31-r08-", suffix=".part", dir=target.parent, delete=False) as handle:
        staging = Path(handle.name)
    try:
        with ZipFile(staging, "w", ZIP_DEFLATED, compresslevel=5) as out:
            for name, path in sorted(files.items()):
                out.write(path, name, compress_type=ZIP_STORED if path.suffix in COMPRESSED else ZIP_DEFLATED)
            out.writestr(SUMS, sums)
        print("R08 archive written, verifying extracted copies and saved geometry", flush=True)
        with TemporaryDirectory(prefix="m31-r08-extracted-", dir=target.parent) as tmp:
            extracted = Path(tmp).resolve()
            if extracted.parent != target.parent:
                raise ValueError("独立验证目录超出归档父目录")
            with ZipFile(staging) as package:
                names = package.namelist()
                if len(names) != len(set(names)) or set(names) != {SUMS, *files}:
                    raise ValueError("归档目录与白名单不同")
                package.extractall(extracted)
            if any(sha(extracted / name) != expected for name, expected in manifest.items()):
                raise ValueError("解包后逐文件指纹不同")
            process = subprocess.run([
                str(blender), "--background", "--factory-startup", "--disable-autoexec", "--threads", "4",
                "--python-exit-code", "1", "--python", str(extracted / "blender_m31.py"), "--", "verify",
                "--root", str(extracted),
            ], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=450,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            if process.returncode or "R08 VERIFIED" not in process.stdout:
                raise RuntimeError(process.stdout[-6500:] + process.stderr[-6500:])
            if read(extracted / AUDIT) != audit:
                raise ValueError("解包后的保存版回读与初始回读不一致")
        staging.rename(target)
    finally:
        staging.unlink(missing_ok=True)
    checksum = sha(target)
    target.with_suffix(".zip.sha256.txt").write_text(f"{checksum}  {target.name}\n", "utf-8")
    return {"zip": str(target), "bytes": target.stat().st_size, "sha256": checksum, "entries": len(files) + 1,
            "scene_sha256": audit["blend_sha256"], "reopened_libraries": audit["relative_library_count"],
            "reopened_new_control_points": audit["new_probes"], "unpacked_and_reopened": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, default=ROOT.parent / ZIP)
    parser.add_argument("--workspace", type=Path, default=ROOT.parents[2])
    parser.add_argument("--blender", type=Path,
                        default=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"))
    args = parser.parse_args()
    target = args.zip.resolve()
    if target.exists():
        raise FileExistsError(target)
    files, audit = payload(ROOT, args.workspace.resolve())
    delivery = save_archive(target, args.blender, files, audit)
    write(ROOT / "M3.1交付位置.json", delivery)
    print(json.dumps(delivery, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
