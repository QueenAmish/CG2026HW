"""Package the small shore workspace without redistributing its photo originals."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED


HERE=Path(__file__).resolve().parent
BLEND="园东湖东岸_石栏与铺面_试配01.blend"
REPORT="保存版接地回读.json"
CHECKSUMS="文件校验清单.sha256"


def digest(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def build_archive(target, blender):
    audit=json.loads((HERE/REPORT).read_text("utf-8"))
    if not audit["passed"] or audit["file_sha256"] != digest(HERE/BLEND):
        raise ValueError("试配场景需要重新独立回读")
    verification=json.loads((HERE/"预览图回读.json").read_text("utf-8"))
    if verification["model_sha256"] != audit["file_sha256"]:
        raise ValueError("岸段视图与保存版指纹不同")
    files={}
    for p in HERE.iterdir():
        if p.is_file() and p.suffix in {".blend",".py",".json",".gz",".md"}:
            files[p.name]=p
    for name,info in verification["images"].items():
        p=HERE/"预览"/(name+".png")
        if digest(p)!=info["sha256"]:
            raise ValueError(f"视图指纹不同 {name}")
    for p in (HERE/"预览").glob("*.png"):
        files[f"预览/{p.name}"]=p
    index={name:digest(path) for name,path in files.items()}
    checksum_text="".join(f"{sha}  {name}\n" for name,sha in sorted(index.items())).encode("utf-8")
    if target.exists():
        raise FileExistsError(target)
    stage = (HERE/"取证暂存").resolve()
    stage.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix="yuandong-",suffix=".part",dir=target.parent,delete=False) as src:
        pending=Path(src.name)
    try:
        with ZipFile(pending,"w",ZIP_DEFLATED,compresslevel=5) as output:
            for name,path in sorted(files.items()):
                method=ZIP_STORED if path.suffix in {".blend",".png",".gz"} else ZIP_DEFLATED
                output.write(path,name,compress_type=method)
            output.writestr(CHECKSUMS,checksum_text)
        with tempfile.TemporaryDirectory(prefix="shore-unpack-",dir=stage) as folder:
            directory=Path(folder).resolve()
            if directory.parent!=stage:
                raise ValueError("解包复核目录安全检查失败")
            with ZipFile(pending) as arc:
                if len(arc.namelist()) != len(files)+1 or set(arc.namelist())!=set(files)|{CHECKSUMS} or arc.testzip():
                    raise ValueError("压缩文件条目或 CRC 校验失败")
                arc.extractall(directory)
            for name,value in index.items():
                if digest(directory/name)!=value:
                    raise ValueError(f"解包文件指纹不同 {name}")
            run=subprocess.run([blender,"--background","--factory-startup","--disable-autoexec","--threads","2",
                "--python-exit-code","1","--python",str(directory/"blender_shore.py"),"--","verify","--root",str(directory)],
                capture_output=True,text=True,encoding="utf-8",errors="replace")
            if run.returncode:
                raise RuntimeError(run.stdout+run.stderr)
            if json.loads((directory/REPORT).read_text("utf-8")) != audit:
                raise ValueError("解包工程的回读结果不同")
        pending.rename(target)
    finally:
        pending.unlink(missing_ok=True)
    sha=digest(target)
    target.with_suffix(".zip.sha256.txt").write_text(f"{sha}  {target.name}\n","utf-8")
    print(json.dumps({"archive":str(target),"files":len(files)+1,"bytes":target.stat().st_size,
                      "sha256":sha,"reopened_model_sha256":audit["file_sha256"]},ensure_ascii=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target",type=Path)
    parser.add_argument("--blender",default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    opt=parser.parse_args()
    build_archive(opt.target.resolve(),opt.blender)
