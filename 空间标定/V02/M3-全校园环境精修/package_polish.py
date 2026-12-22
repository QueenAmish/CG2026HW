"""Bundle the updated saved scene, verify each payload and reopen after extraction."""

from hashlib import file_digest
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED


ROOT=Path(__file__).resolve().parent
NAME="中山大学南校园_全校园环境R04.blend"
CHECK="全校园R04保存版复核.json"
TARGET="中山大学南校园_全校园环境精修R04_交付包.zip"
SUMS="文件校验清单.sha256"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def data(path):
    return json.loads(path.read_text("utf-8-sig"))


def make_zip(root,target,blender):
    if target.exists():
        raise FileExistsError(target)
    rec=data(root/CHECK)
    sha=digest(root/NAME)
    if not rec["passed"] or rec["blend_sha256"]!=sha:
        raise ValueError("R04 保存场景与回读指纹不同")
    workspace=root.parents[2]
    for item in data(root/"evidence.json")["inputs"]:
        if digest(workspace/item["path"])!=item["sha256"]:
            raise ValueError(f"冻结源文件意外变化 {item['path']}")
    types={".blend",".md",".py",".json",".npz",".gz"}
    entries={p.name:p for p in root.iterdir() if p.is_file() and p.suffix in types}
    for kind in ("共用","建筑库","装配记录"):
        for item in (root/kind).iterdir():
            if item.is_file() and item.suffix in types:
                entries[f"{kind}/{item.name}"]=item
    for filename in ("R04预览_all.json","总览与对照图索引.json"):
        p=root/"预览"/filename
        ledger=data(p)
        if ledger["blend_sha256"]!=sha:
            raise ValueError("渲染图来源与保存版不符")
        entries[f"预览/{filename}"]=p
        for key,value in ledger["images"].items():
            name=f"预览/{key}.png"
            image=root/name
            if digest(image)!=value["sha256"]:
                raise ValueError(f"预览图文件指纹不同 {key}")
            entries[name]=image
    locked={k:digest(p) for k,p in sorted(entries.items())}
    manifest="".join(f"{h}  {n}\n" for n,h in locked.items()).encode("utf-8")
    with tempfile.NamedTemporaryFile(dir=target.parent,prefix="campus-r04-",suffix=".part",delete=False) as stage:
        path=Path(stage.name)
    try:
        with ZipFile(path,"w",ZIP_DEFLATED,compresslevel=5) as out:
            for name,p in entries.items():
                method=ZIP_STORED if p.suffix in {".blend",".png",".npz",".gz"} else ZIP_DEFLATED
                out.write(p,name,compress_type=method)
            out.writestr(SUMS,manifest)
        parent=(root/"取证暂存").resolve()
        parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="pack-r04-",dir=parent) as folder:
            extract=Path(folder).resolve()
            if extract.parent!=parent:
                raise ValueError("解包复验路径偏离预定工程目录")
            expected=set(entries)|{SUMS}
            with ZipFile(path) as z:
                if len(z.namelist())!=len(expected) or set(z.namelist())!=expected or z.testzip() is not None:
                    raise ValueError("CRC 或 ZIP 文件清单检查失败")
                z.extractall(extract)
            for n,h in locked.items():
                if digest(extract/n)!=h:
                    raise ValueError(f"解包文件指纹不同 {n}")
            command=[blender,"--background","--factory-startup","--disable-autoexec","--threads","4",
                     "--python-exit-code","1","--python",str(extract/"blender_polish.py"),
                     "--","verify","--root",str(extract)]
            out=subprocess.run(command,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=340)
            if out.returncode:
                raise RuntimeError(out.stdout[-4200:]+out.stderr[-4200:])
            if data(extract/CHECK)!=rec:
                raise ValueError("独立解包后实际回读结果发生变化")
        path.rename(target)
    finally:
        path.unlink(missing_ok=True)
    result={"archive":str(target),"size_bytes":target.stat().st_size,"sha256":digest(target),
            "entries":len(entries)+1,"reopened_scene_sha256":sha,"reopened_libraries":rec["reopened_relative_libraries"]}
    target.with_suffix(".zip.sha256.txt").write_text(f"{result['sha256']}  {target.name}\n","utf-8")
    print(json.dumps(result,ensure_ascii=False),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive",type=Path,default=ROOT.parent/TARGET)
    cli.add_argument("--blender",default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    args=cli.parse_args()
    make_zip(ROOT,args.archive.resolve(),args.blender)
