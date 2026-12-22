"""Bundle the final campus project and reopen its relative libraries after extraction."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


ROOT=Path(__file__).resolve().parent
BLEND="中山大学南校园_全校园环境.blend"
AUDIT="全校园环境保存版复核.json"
OUTPUT="中山大学南校园_全校园环境集成_交付包.zip"
CHECKSUMS="文件校验清单.sha256"
FILE_TYPES={".json",".py",".md",".gz",".npz",".blend"}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def data(path):
    return json.loads(path.read_text("utf-8-sig"))


def make_zip(root,target,blender):
    if target.exists():
        raise FileExistsError(target)
    audit=data(root/AUDIT)
    scene_fingerprint=digest(root/BLEND)
    if not audit["passed"] or audit["blend_sha256"]!=scene_fingerprint:
        raise ValueError("归档场景与保存版回读不同")
    project=root.parent.parents[1]
    for row in data(root/"evidence.json")["input_fingerprints"]:
        if digest(project/row["path"])!=row["sha256"]:
            raise ValueError(f"输入锁不同 {row['path']}")
    contents={p.name:p for p in root.iterdir() if p.is_file() and p.suffix in FILE_TYPES}
    for folder in ("建筑库","装配记录"):
        for p in (root/folder).iterdir():
            if p.is_file() and p.suffix in FILE_TYPES:
                contents[f"{folder}/{p.name}"]=p
    for index in ("保存版出图_all.json","总览图指纹.json"):
        source=root/"预览"/index
        record=data(source)
        if record["blend_sha256"]!=scene_fingerprint:
            raise ValueError(f"全校出图和保存场景不匹配 {index}")
        contents[f"预览/{index}"]=source
        for name,value in record["images"].items():
            entry=f"预览/{name}.png"
            if digest(root/entry)!=value["sha256"]:
                raise ValueError(f"出图文件指纹变化 {name}")
            contents[entry]=root/entry
    files={entry:digest(path) for entry,path in sorted(contents.items())}
    lock="".join(f"{hexsum}  {entry}\n" for entry,hexsum in files.items()).encode("utf-8")
    with tempfile.NamedTemporaryFile(prefix="campus-env-",suffix=".part",dir=target.parent,delete=False) as handle:
        pending=Path(handle.name)
    try:
        with ZipFile(pending,"w",ZIP_DEFLATED,compresslevel=5) as out:
            for name,p in contents.items():
                mode=ZIP_STORED if p.suffix in {".blend",".png",".npz",".gz"} else ZIP_DEFLATED
                out.write(p,name,compress_type=mode)
            out.writestr(CHECKSUMS,lock)
        parent=(root/"取证暂存").resolve()
        parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent,prefix="unpacked-world-") as folder:
            extract=Path(folder).resolve()
            if extract.parent!=parent:
                raise ValueError("解包位置不在复核目录")
            expected=set(files)|{CHECKSUMS}
            with ZipFile(pending) as archive:
                found=archive.namelist()
                if len(found)!=len(expected) or set(found)!=expected or archive.testzip() is not None:
                    raise ValueError("归档条目或 CRC 校验失败")
                archive.extractall(extract)
            for name,value in files.items():
                if digest(extract/name)!=value:
                    raise ValueError(f"归档解包文件指纹不符 {name}")
            cmd=[blender,"--background","--factory-startup","--disable-autoexec","--threads","4",
                 "--python-exit-code","1","--python",str(extract/"blender_campus_environment.py"),
                 "--","verify","--root",str(extract)]
            check=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=240)
            if check.returncode:
                raise RuntimeError(check.stdout[-7000:]+check.stderr[-7000:])
            if data(extract/AUDIT)!=audit or digest(extract/BLEND)!=scene_fingerprint:
                raise ValueError("解包重开后，校园环境回读结果不同")
        pending.rename(target)
    finally:
        pending.unlink(missing_ok=True)
    final={"archive":str(target),"bytes":target.stat().st_size,"sha256":digest(target),
           "entries":len(files)+1,"reopened_scene_sha256":scene_fingerprint,
           "reopened_relative_libraries":audit["relative_libraries"]}
    target.with_suffix(".zip.sha256.txt").write_text(f"{final['sha256']}  {target.name}\n","utf-8")
    print(json.dumps(final,ensure_ascii=False),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target",type=Path,default=ROOT.parent/OUTPUT)
    parser.add_argument("--blender",default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    args=parser.parse_args()
    make_zip(ROOT,args.target.resolve(),args.blender)
