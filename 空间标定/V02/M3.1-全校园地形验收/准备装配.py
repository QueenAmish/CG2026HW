"""Copy and lock the R06 inputs for the independent M3.1 scene."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
V02 = ROOT.parent
R06 = V02 / "M3-入口与场地精修R06"
REFERENCE = ROOT / "取证暂存" / "R06承接原件"

INHERITED = {
    "全校园机位.json", "建筑装配清单.json", "建筑库指纹.json", "冻结空间索引.json",
    "精修参数.json", "精修几何指标.json", "精修场地网格.json.gz", "树冠试配点位与来源.json",
    "中轴精修装配数据.json.gz", "中轴接地与通行记录.json", "中轴参数.json",
    "入口装配数据.json.gz", "入口接地与挖填记录.json", "入口机位.json",
    "R05场景装配索引.json", "R06场景装配索引.json", "全校园R06保存版复核.json",
    "blender_axis.py", "blender_entry.py", "render_axis.py",
}
DERIVED = {
    "精修场地网格.json.gz", "中轴精修装配数据.json.gz", "中轴接地与通行记录.json",
    "树冠试配点位与来源.json", "入口装配数据.json.gz", "入口接地与挖填记录.json",
    "R05场景装配索引.json",
}


def sha(path):
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")


def restore_locked(archive, source, name, target, expected):
    if target.is_file():
        if sha(target) != expected:
            raise ValueError(f"本地已存在的承接原件指纹不同 {target}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    pending = target.with_name(target.name + ".pending")
    try:
        if source.is_file():
            with source.open("rb") as src, pending.open("wb") as out:
                shutil.copyfileobj(src, out, 2**20)
        else:
            with archive.open(name) as src, pending.open("wb") as out:
                shutil.copyfileobj(src, out, 2**20)
        if sha(pending) != expected:
            raise ValueError(f"R06 承接原件指纹不符 {name}")
        pending.rename(target)
    finally:
        pending.unlink(missing_ok=True)


def prepare():
    location = read(R06 / "交付位置.json")
    archive_path = Path(location["zip"])
    source = Path(location["scene"])
    authorization = {
        "revision": "M3.1-R08",
        "source_scene": source.as_posix(),
        "source_scene_sha256": location["scene_sha256"],
        "source_archive_sha256": location["zip_sha256"],
        "crs": "EPSG:32649",
        "vertical_display": "EGM2008",
        "library_count": 98,
    }
    if sha(archive_path) != location["zip_sha256"] or sha(source) != location["scene_sha256"]:
        raise ValueError("用于接合的 R06 与已验收指纹不同")
    REFERENCE.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive_path) as archive:
        hashes = dict(tuple(line.split("  ", 1)[::-1])
                      for line in archive.read("文件校验清单.sha256").decode("utf-8").splitlines())
        required = {
            k for k in hashes
            if k in INHERITED or k.startswith(("建筑库/", "装配记录/", "共用/"))
        }
        if not INHERITED.issubset(required) or sum(k.startswith("建筑库/") for k in required) != 98:
            raise ValueError("R06 归档缺少必要的白模链接或验收资料")
        for name in sorted(required):
            parent = REFERENCE if name in DERIVED else ROOT
            restore_locked(archive, source.parent / name, name, parent / name, hashes[name])
        terrain = R06 / "精修后连续地表.npz"
        expected_terrain = hashes[terrain.name]
        if sha(terrain) != expected_terrain:
            raise ValueError("V02 的 R06 连续地表与已验收归档不一致")
        authorization["source_terrain_sha256"] = expected_terrain

    workspace = ROOT.parents[2]
    protected = [
        workspace / "空间标定/V01/坐标基准与校验_V01.json",
        workspace / "资料/南校园_OSM快照_2026-11-30.json.gz",
        R06 / "入口装配数据.json.gz",
        R06 / "精修后连续地表.npz",
        V02 / "M3-中轴景观道精修R05/冻结空间索引.json",
        V02 / "M3-北门广场精修R07/R06场地保存网格.json.gz",
    ]
    authorization["frozen_inputs"] = [
        {"path": path.relative_to(workspace).as_posix(), "sha256": sha(path)}
        for path in protected
    ]
    write(ROOT / "基线引用.json", authorization)
    print("R06 locked assets", 98, "inherited records", len(required), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    prepare()
