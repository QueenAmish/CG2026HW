"""Copy verified source libraries and the new R07 display data to the release folder."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
from zipfile import ZipFile


ROOT=Path(__file__).resolve().parent
R06=ROOT.parent/"M3-入口与场地精修R06"
INHERIT={
    "中轴精修装配数据.json.gz","中轴接地与通行记录.json","中轴参数.json","全校园机位.json",
    "精修参数.json","精修几何指标.json","精修场地网格.json.gz","树冠试配点位与来源.json",
    "建筑装配清单.json","建筑库指纹.json","冻结空间索引.json","R05场景装配索引.json",
    "blender_axis.py","render_axis.py","R06场景装配索引.json","入口接地与挖填记录.json",
    "入口装配数据.json.gz","blender_entry.py","全校园R06保存版复核.json",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def sources(target):
    index=json.loads((R06/"交付位置.json").read_text("utf-8"))
    original=Path(index["scene"]).parent
    target.mkdir(parents=True,exist_ok=True)
    with ZipFile(index["zip"]) as reach:
        locked=dict(tuple(v.split("  ",1)[::-1]) for v in reach.read("文件校验清单.sha256").decode("utf-8").splitlines())
    items={v for v in locked if v in INHERIT or v.startswith(("建筑库/","共用/","装配记录/"))}
    if not INHERIT.issubset(items) or sum(n.startswith("建筑库/") for n in items)!=98:
        raise ValueError("R06 继承记录或建筑库不完整")
    for name in sorted(items):
        src,p=original/name,target/name
        if p.is_file():
            if digest(p)!=locked[name]:
                raise ValueError(f"已复制的基线文件指纹变化 {name}")
            continue
        if digest(src)!=locked[name]:
            raise ValueError(f"上轮归档源文件指纹变化 {name}")
        p.parent.mkdir(parents=True,exist_ok=True)
        pending=p.with_name(p.name+".pending")
        shutil.copyfile(src,pending)
        if digest(pending)!=locked[name]:
            pending.unlink()
            raise ValueError(f"复制后指纹不同 {name}")
        pending.rename(p)
    print("R07 source libraries locked",98,"entries",len(items),flush=True)


def current(target):
    for p in ROOT.iterdir():
        if p.is_file() and p.suffix in {".py",".npz",".json",".md",".gz"}:
            shutil.copyfile(p,target/p.name)
    (target/"预览").mkdir(exist_ok=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("sources","current"))
    parser.add_argument("--publish",type=Path,required=True)
    args=parser.parse_args()
    (sources if args.action=="sources" else current)(args.publish.resolve())
