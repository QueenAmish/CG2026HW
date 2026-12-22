"""Copy the read-only R04 inputs used by the portable R05 scene."""

from hashlib import file_digest
import json
from pathlib import Path
import shutil
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
R04 = ROOT.parent / "M3-全校园环境精修"
ZIP = ROOT.parent / "中山大学南校园_全校园环境精修R04_交付包.zip"


def digest(file):
    with file.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def copy_locked(source, destination, expected):
    if destination.is_file():
        if digest(destination) != expected:
            raise ValueError(f"已有输入副本指纹不同 {destination}")
        return
    if digest(source) != expected:
        raise ValueError(f"R04 输入与已验收包不同 {source}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending = destination.with_name(destination.name + ".pending")
    shutil.copyfile(source, pending)
    if digest(pending) != expected:
        pending.unlink()
        raise ValueError(f"复制后的输入指纹不同 {destination}")
    pending.rename(destination)


def main():
    with ZipFile(ZIP) as archive:
        list_ = dict(tuple(x.split("  ", maxsplit=1)[::-1])
                     for x in archive.read("文件校验清单.sha256").decode("utf-8").splitlines())
    selected = [
        k for k in list_
        if k.startswith(("建筑库/", "装配记录/", "共用/"))
        or k in {
            "建筑装配清单.json", "全校园机位.json", "冻结空间索引.json", "精修参数.json",
            "精修几何指标.json", "blender_polish.py", "canopy_forms.py",
        }
    ]
    count = 0
    for item in selected:
        target = "共用/" + item if item in {"blender_polish.py", "canopy_forms.py"} else item
        copy_locked(R04 / item, ROOT / target, list_[item])
        count += item.startswith("建筑库/")
    if count != 98:
        raise ValueError(f"R04 原交付包建筑库数量不符 {count}")
    (ROOT / "建筑库指纹.json").write_text(json.dumps(
        {k: list_[k] for k in selected if k.startswith("建筑库/")},
        ensure_ascii=False, indent=2
    ) + "\n", encoding="utf-8")
    print(f"R04 locked Blender libraries {count}, source records {len(selected)}", flush=True)


if __name__ == "__main__":
    main()
