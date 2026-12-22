"""Bundle the portable campus map and prove that relative Blender links survive extraction."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED


HERE = Path(__file__).resolve().parent
BLEND = "中山大学南校园_校园地图.blend"
MANIFEST = "文件校验清单.sha256"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def package(root, archive, blender):
    initial = json.loads((root / "地图独立回读.json").read_text("utf-8"))
    if not initial["passed"] or not initial["pilot_passed"] or initial["map_sha256"] != digest(root / BLEND):
        raise ValueError("待打包地图与已复核保存件不一致")
    if archive.exists():
        raise FileExistsError(archive)
    paths = {p.relative_to(root).as_posix(): p for p in root.iterdir() if p.is_file()
             and p.suffix in {".md", ".py", ".blend", ".json", ".gz"}}
    for name in ("建筑库", "装配记录", "预览"):
        for item in (root / name).iterdir():
            if item.is_file() and item.suffix in {".blend", ".json", ".gz", ".png"}:
                paths[item.relative_to(root).as_posix()] = item
    hashes = {name: digest(path) for name, path in paths.items()}
    lines = "".join(f"{value}  {name}\n" for name, value in sorted(hashes.items()))

    with tempfile.NamedTemporaryFile(dir=archive.parent, prefix="campus-map-", suffix=".part", delete=False) as raw:
        pending = Path(raw.name)
    try:
        with ZipFile(pending, "w", ZIP_DEFLATED, compresslevel=4) as zipout:
            for name, path in sorted(paths.items()):
                method = ZIP_STORED if path.suffix in {".blend", ".png", ".gz"} else ZIP_DEFLATED
                zipout.write(path, name, compress_type=method)
            zipout.writestr(MANIFEST, lines.encode("utf-8"))
        parent = root / "取证暂存"
        parent.mkdir(exist_ok=True)
        parent = parent.resolve()
        with tempfile.TemporaryDirectory(dir=parent, prefix="unpack-") as folder:
            extracted = Path(folder).resolve()
            if extracted.parent != parent:
                raise ValueError("解包检查目录偏离工作区")
            with ZipFile(pending) as zipin:
                if set(zipin.namelist()) != set(paths) | {MANIFEST} or len(zipin.namelist()) != len(paths) + 1:
                    raise ValueError("归档条目与清单不同")
                if zipin.testzip():
                    raise ValueError("归档 CRC 校验失败")
                zipin.extractall(extracted)
            if any(digest(extracted / name) != expected for name, expected in hashes.items()):
                raise ValueError("解包文件指纹不同")
            check = subprocess.run([blender, "--background", "--factory-startup", "--disable-autoexec", "--threads", "2",
                                    "--python-exit-code", "1", "--python", str(extracted / "blender_map.py"),
                                    "--", "verify", "--root", str(extracted)], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace")
            if check.returncode:
                raise RuntimeError(check.stdout + check.stderr)
            readback = json.loads((extracted / "地图独立回读.json").read_text("utf-8"))
            if readback != initial:
                raise ValueError("归档解包后的地图和路线回读不同")
        pending.rename(archive)
    finally:
        pending.unlink(missing_ok=True)
    checksum = digest(archive)
    archive.with_suffix(".zip.sha256.txt").write_text(f"{checksum}  {archive.name}\n", "utf-8")
    print(json.dumps({"archive": str(archive), "hash_manifest_sha256": sha256(lines.encode()).hexdigest(),
                      "files": len(hashes) + 1, "bytes": archive.stat().st_size, "sha256": checksum,
                      "reopened_libraries": initial["library_paths_verified"]}, ensure_ascii=False))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--root", type=Path, default=HERE)
    cli.add_argument("--blender", default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    args = cli.parse_args()
    package(args.root.resolve(), args.archive.resolve(), args.blender)
