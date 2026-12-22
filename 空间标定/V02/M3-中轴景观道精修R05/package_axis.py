"""Bundle the full R05 campus with assets, visual checks and portable verification."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


ROOT = Path(__file__).resolve().parent
BLEND = "中山大学南校园_全校园环境R05.blend"
AUDIT = "全校园R05保存版复核.json"
ZIP = "中山大学南校园_全校园环境精修R05_交付包.zip"
CHECKSUMS = "文件校验清单.sha256"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def data(path):
    return json.loads(path.read_text(encoding="utf-8"))


def files(root, result):
    for item in data(root / "evidence.json")["inputs"]:
        current = root.parents[2] / item["path"]
        if digest(current) != item["sha256"]:
            raise ValueError(f"精修输入指纹变化 {current}")
    if not result["passed"] or digest(root / BLEND) != result["blend_sha256"]:
        raise ValueError("保存版与重开验证的场景指纹不同")
    entries = {p.name: p for p in root.iterdir()
               if p.is_file() and p.suffix in {".blend", ".md", ".py", ".json", ".gz", ".npz"}}
    for folder in ("共用", "装配记录", "建筑库"):
        for p in (root / folder).iterdir():
            if p.is_file() and p.suffix in {".py", ".json", ".blend"}:
                entries[f"{folder}/{p.name}"] = p
    picture_lists = ("R04对照机位出图.json", "R05预览_all.json", "图组索引.json")
    for name in picture_lists:
        manifest = root / "预览" / name
        content = data(manifest)
        scene = result["source_scene_sha256"] if name.startswith("R04") else result["blend_sha256"]
        if content["blend_sha256"] != scene:
            raise ValueError(f"图面来自不同的保存版 {name}")
        entries[f"预览/{name}"] = manifest
        for image_name, row in content["images"].items():
            key = f"预览/{image_name}.png"
            pic = root / key
            if digest(pic) != row["sha256"]:
                raise ValueError(f"保存版预览指纹异常 {key}")
            entries[key] = pic
    for library, sha in data(root / "建筑库指纹.json").items():
        if digest(entries[library]) != sha:
            raise ValueError(f"楼栋库与 R04 冻结版不一致 {library}")
    return entries


def open_extracted(path, expected, locked, blender, temp_dir):
    with tempfile.TemporaryDirectory(prefix="cg2026-r05-review-", dir=temp_dir) as directory:
        location = Path(directory).resolve()
        if location.parent != temp_dir.resolve():
            raise ValueError("解包复核目录越出指定位置")
        with ZipFile(path) as archive:
            names = set(archive.namelist())
            if len(archive.namelist()) != len(names) or names != {*locked, CHECKSUMS} or archive.testzip() is not None:
                raise ValueError("压缩包清单或 CRC 验证失败")
            archive.extractall(location)
        for name, sha in locked.items():
            if digest(location / name) != sha:
                raise ValueError(f"解包后文件指纹异常 {name}")
        command = [
            blender, "--background", "--factory-startup", "--disable-autoexec", "--threads", "4",
            "--python-exit-code", "1", "--python", str(location / "blender_axis.py"),
            "--", "verify", "--root", str(location),
        ]
        reopened = subprocess.run(command, encoding="utf-8", errors="replace", capture_output=True, timeout=440)
        if reopened.returncode:
            raise RuntimeError(reopened.stdout[-5500:] + reopened.stderr[-5500:])
        if data(location / AUDIT) != expected:
            raise ValueError("解包重开的 R05 网格结果与发布复核不同")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT.parent / ZIP)
    parser.add_argument("--blender", default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    parser.add_argument("--temp-dir", type=Path, default=Path(tempfile.gettempdir()))
    args = parser.parse_args()
    target = args.archive.resolve()
    if target.exists():
        raise FileExistsError(target)
    result = data(ROOT / AUDIT)
    entries = files(ROOT, result)
    locked = {k: digest(p) for k, p in sorted(entries.items())}
    manifest = "".join(f"{h}  {name}\n" for name, h in locked.items())
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix="cg2026-r05-", suffix=".part", delete=False) as stream:
        pending = Path(stream.name)
    try:
        with ZipFile(pending, "w", ZIP_DEFLATED, compresslevel=5) as out:
            for name, p in entries.items():
                method = ZIP_STORED if p.suffix in {".blend", ".png", ".gz", ".npz"} else ZIP_DEFLATED
                out.write(p, name, compress_type=method)
            out.writestr(CHECKSUMS, manifest)
        print("R05 payload zipped, checking extracted Blender scene", flush=True)
        open_extracted(pending, result, locked, args.blender, args.temp_dir)
        pending.rename(target)
    finally:
        pending.unlink(missing_ok=True)
    sha = digest(target)
    target.with_suffix(".zip.sha256.txt").write_text(f"{sha}  {target.name}\n", encoding="utf-8")
    print(json.dumps({
        "zip": str(target), "size_bytes": target.stat().st_size, "sha256": sha, "entries": len(entries) + 1,
        "reopened_libraries": result["reopened_relative_libraries"], "scene_sha256": result["blend_sha256"],
    }, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
