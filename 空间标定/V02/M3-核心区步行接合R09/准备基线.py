"""Stage only the accepted R08 dependencies needed to build and reopen R09."""

from hashlib import file_digest
import json
from pathlib import Path
from shutil import copyfileobj
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
V02 = ROOT.parent
BASE = V02 / "M3.1-全校园地形验收"
SOURCE_NAME = "中山大学南校园_全校园环境R08.blend"
R08_ARCHIVE = V02 / "中山大学南校园_M3.1全图地形接合_R08_交付包.zip"
RECEIPT = ROOT / "R09基线引用.json"
FILES = {
    "blender_axis.py", "blender_entry.py", "blender_m31.py", "render_axis.py", "render_m31.py",
    "基线引用.json", "建筑装配清单.json", "建筑库指纹.json", "冻结空间索引.json", "精修参数.json",
    "精修几何指标.json", "精修场地网格.json.gz", "精修后连续地表.npz", "树冠试配点位与来源.json",
    "全校园机位.json", "中轴精修装配数据.json.gz", "中轴接地与通行记录.json", "入口机位.json",
    "入口装配数据.json.gz", "入口接地与挖填记录.json", "R05场景装配索引.json", "R06场景装配索引.json",
    "R08场景装配索引.json", "R08场地装配.json.gz", "R08补片与控制点.json", "R08机位.json",
}
PINNED_COPIES = {name: "原R08_" + name for name in
                 ("R05场景装配索引.json", "R08补片与控制点.json", "R08场地装配.json.gz", "精修场地网格.json.gz")}
PINNED_COPIES["树冠试配点位与来源.json"] = "R08树冠试配点位与来源.json"


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def prepare():
    receipt = read(BASE / "M3.1交付位置.json")
    scene = BASE / SOURCE_NAME
    if not receipt["unpacked_and_reopened"] or sha(scene) != receipt["scene_sha256"] or sha(R08_ARCHIVE) != receipt["sha256"]:
        raise ValueError("R08 工作文件或归档与交付回读指纹不同")
    with ZipFile(R08_ARCHIVE) as source:
        records = dict(line.split("  ", 1)[::-1]
                       for line in source.read("文件校验清单.sha256").decode("utf-8").splitlines())
        tree = {k for k in records if k.startswith(("共用/", "建筑库/", "装配记录/"))}
        if not FILES.issubset(records) or len([k for k in tree if k.startswith("建筑库/")]) != 98:
            raise ValueError("R08 归档缺少复验输入")
        for name in sorted(FILES | tree):
            target = ROOT / PINNED_COPIES.get(name, name)
            if target.is_file():
                if sha(target) != records[name]:
                    raise ValueError(f"已装载 R08 文件偏移 {name}")
                continue
            target.parent.mkdir(exist_ok=True, parents=True)
            pending = target.with_name(target.name + ".pending")
            try:
                with source.open(name) as archive, pending.open("wb") as out:
                    copyfileobj(archive, out, 2**20)
                if sha(pending) != records[name]:
                    raise ValueError(f"承接文件指纹不符 {name}")
                pending.rename(target)
            finally:
                pending.unlink(missing_ok=True)
    write(RECEIPT, {"edition": "R09", "r08_scene_sha256": receipt["scene_sha256"],
                    "r08_archive_sha256": receipt["sha256"], "r08_terrain_sha256": records["精修后连续地表.npz"],
                    "source": scene.name, "sha256_pinned_files": {name: records[name] for name in sorted(FILES | tree)}})
    print("R08 locked dependencies", len(FILES | tree), flush=True)


if __name__ == "__main__":
    prepare()
