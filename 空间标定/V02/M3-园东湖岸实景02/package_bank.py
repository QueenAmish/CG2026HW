"""Archive the R02 review scene, then reopen the extracted blend and compare its audit."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED


ROOT=Path(__file__).resolve().parent
BLEND="园东湖东岸_岸弯与场地接续02.blend"
OUT="中山大学南校园_园东湖岸实景精修02_交付包.zip"
AUDIT="保存版回读.json"
CHECKSUMS="文件校验清单.sha256"


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def load(path):
    return json.loads(path.read_text("utf-8-sig"))


def package(root, target, blender):
    if target.exists():
        raise FileExistsError(target)
    verification=load(root/AUDIT)
    blend_sha=sha(root/BLEND)
    if not verification["passed"] or verification["file_sha256"]!=blend_sha:
        raise ValueError("需要从最终 Blender 保存版重新回读")
    freeze=load(root/"evidence.json")["frozen_inputs"]
    for item in freeze:
        if sha(root.parent/item["path"])!=item["sha256"]:
            raise ValueError(f"锁定输入发生变化 {item['path']}")
    files={p.name:p for p in root.iterdir()
           if p.is_file() and p.suffix in {".blend",".py",".json",".gz",".md"}}
    for filename in ("预览图回读.json","诊断图回读.json"):
        images=load(root/filename)
        if images["file_sha256"]!=blend_sha or not images["views"]:
            raise ValueError(f"视图与当前保存版不同 {filename}")
        for name,item in images["views"].items():
            key=f"预览/{name}.png"
            p=root/key
            if sha(p)!=item["sha256"]:
                raise ValueError(f"视图内容不同 {name}")
            files[key]=p
    index={name:sha(path) for name,path in sorted(files.items())}
    inventory="".join(f"{digest}  {name}\n" for name,digest in index.items())
    with tempfile.NamedTemporaryFile(prefix="eastbank-r02-",suffix=".part",dir=target.parent,delete=False) as pending:
        temporary=Path(pending.name)
    try:
        with ZipFile(temporary,"w",ZIP_DEFLATED,compresslevel=5) as out:
            for name,path in files.items():
                method=ZIP_STORED if path.suffix in {".blend",".png",".gz"} else ZIP_DEFLATED
                out.write(path,name,compress_type=method)
            out.writestr(CHECKSUMS,inventory.encode("utf-8"))
        scratch=(root/"取证暂存").resolve()
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="reopen-r02-",dir=scratch) as check:
            folder=Path(check).resolve()
            if folder.parent!=scratch:
                raise RuntimeError("解包复核目标不在工作目录")
            with ZipFile(temporary) as arc:
                expected=set(index)|{CHECKSUMS}
                if len(arc.namelist())!=len(expected) or set(arc.namelist())!=expected or arc.testzip() is not None:
                    raise ValueError("压缩包条目或 CRC 校验失败")
                arc.extractall(folder)
            for name,value in index.items():
                if sha(folder/name)!=value:
                    raise ValueError(f"解包后的文件指纹不同 {name}")
            proc=subprocess.run([blender,"--background","--factory-startup","--disable-autoexec","--threads","3",
                "--python-exit-code","1","--python",str(folder/"blender_bank.py"),"--","verify","--root",str(folder)],
                capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=90)
            if proc.returncode:
                raise RuntimeError(proc.stdout+proc.stderr)
            if load(folder/AUDIT)!=verification or sha(folder/BLEND)!=blend_sha:
                raise ValueError("归档保存版的回读结果发生变化")
        temporary.rename(target)
    finally:
        temporary.unlink(missing_ok=True)
    result={"archive":str(target),"bytes":target.stat().st_size,"sha256":sha(target),
            "reopened_blend_sha256":blend_sha,"files":len(files)+1}
    target.with_suffix(".zip.sha256.txt").write_text(f"{result['sha256']}  {target.name}\n","utf-8")
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--blender",default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    args.add_argument("--target",type=Path,default=ROOT.parent/OUT)
    opts=args.parse_args()
    package(ROOT,opts.target.resolve(),opts.blender)
