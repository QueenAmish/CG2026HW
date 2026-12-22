"""Populate the portable release folder from the archived R05 campus assets."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
R05 = ROOT.parent / "M3-中轴景观道精修R05"
ZIP05 = ROOT.parent / "中山大学南校园_全校园环境精修R05_交付包.zip"
CARRIED = {
    "中轴精修装配数据.json.gz", "中轴接地与通行记录.json", "中轴参数.json", "全校园机位.json",
    "精修参数.json", "精修几何指标.json", "精修场地网格.json.gz", "树冠试配点位与来源.json",
    "建筑装配清单.json", "建筑库指纹.json", "冻结空间索引.json", "R05场景装配索引.json",
    "blender_axis.py", "render_axis.py", "全校园R05保存版复核.json",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def sync_assets(publish):
    publish.mkdir(parents=True, exist_ok=True)
    with ZipFile(ZIP05) as archive:
        locked = dict(tuple(item.split("  ", 1)[::-1])
                      for item in archive.read("文件校验清单.sha256").decode("utf-8").splitlines())
    selected = {item for item in locked if item in CARRIED or item.startswith(("共用/", "建筑库/", "装配记录/"))}
    if not CARRIED.issubset(selected):
        raise ValueError(f"R05 归档缺少继承记录 {sorted(CARRIED - selected)}")
    for name in sorted(selected):
        piece = R05 / name
        target = publish / name
        if target.is_file():
            if digest(target) != locked[name] and name != "树冠试配点位与来源.json":
                raise ValueError(f"已复制的 R05 文件发生变化 {name}")
            continue
        if digest(piece) != locked[name]:
            raise ValueError(f"R05 归档指纹变化 {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        pending = target.with_name(target.name + ".pending")
        shutil.copyfile(piece, pending)
        if digest(pending) != locked[name]:
            pending.unlink()
            raise ValueError(f"复制失败 {name}")
        pending.rename(target)
    sum_libs = sum(name.startswith("建筑库/") for name in selected)
    if sum_libs != 98:
        raise ValueError(f"建筑库读取身份数量有变化 {sum_libs}")
    print("R06 inherited read-only inputs", len(selected), "including libraries", sum_libs, flush=True)


def sync_revision(publish):
    for item in ROOT.iterdir():
        if item.is_file() and item.suffix in {".py", ".json", ".gz", ".npz", ".md"}:
            shutil.copyfile(item, publish / item.name)
    preview = publish / "预览"
    preview.mkdir(exist_ok=True)
    for item in (ROOT / "预览").glob("R05*"):
        if item.suffix in {".png", ".json"}:
            shutil.copyfile(item, preview / item.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("assets", "revision"))
    parser.add_argument("--publish", required=True, type=Path)
    args = parser.parse_args()
    (sync_assets if args.action == "assets" else sync_revision)(args.publish.resolve())


if __name__ == "__main__":
    main()
