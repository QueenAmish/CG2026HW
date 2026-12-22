"""Verify R03, archive the authored files, then reopen the extracted scene."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED


ROOT=Path(__file__).resolve().parent
BLEND="园东湖东岸_岸边与步道精修03.blend"
TARGET="中山大学南校园_园东湖岸实景精修03_交付包.zip"
AUDIT="保存版终审.json"
INVENTORY="文件校验清单.sha256"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def data(path):
    return json.loads(path.read_text("utf-8-sig"))


def archive(root, target, blender):
    if target.exists():
        raise FileExistsError(target)
    saved=data(root/AUDIT)
    sha=digest(root/BLEND)
    if not saved["passed"] or saved["blend_sha256"]!=sha:
        raise ValueError("保存版终审结果与当前场景不同")
    for item in data(root/"evidence.json")["locked_inputs"]:
        if digest(root.parent/item["path"])!=item["sha256"]:
            raise ValueError(f"输入源文件已变化 {item['path']}")
    files={p.name:p for p in root.iterdir() if p.is_file() and p.suffix in {".blend",".json",".py",".md",".gz"}}
    for listing in ("预览图索引.json","复核图索引.json"):
        pictures=data(root/listing)
        if pictures["blend_sha256"]!=sha:
            raise ValueError(f"图片索引与保存版不符 {listing}")
        for key,item in pictures["images"].items():
            entry=f"预览/{key}.png"
            p=root/entry
            if digest(p)!=item["sha256"]:
                raise ValueError(f"审核图指纹不符 {key}")
            files[entry]=p
    references={name:digest(path) for name,path in sorted(files.items())}
    index="".join(f"{value}  {name}\n" for name,value in references.items()).encode("utf-8")
    with tempfile.NamedTemporaryFile(dir=target.parent,prefix="eastbank-r03-",suffix=".part",delete=False) as pending:
        temporary=Path(pending.name)
    try:
        with ZipFile(temporary,"w",ZIP_DEFLATED,compresslevel=5) as output:
            for k,p in files.items():
                mode=ZIP_STORED if p.suffix in {".blend",".png",".gz"} else ZIP_DEFLATED
                output.write(p,k,compress_type=mode)
            output.writestr(INVENTORY,index)
        review=(root/"取证暂存").resolve()
        review.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=review,prefix="extract-r03-") as path:
            folder=Path(path).resolve()
            if folder.parent!=review:
                raise ValueError("解包位置超出复核目录")
            with ZipFile(temporary) as source:
                expect=set(files)|{INVENTORY}
                if set(source.namelist())!=expect or len(source.namelist())!=len(expect) or source.testzip() is not None:
                    raise ValueError("归档条目或 CRC 核对失败")
                source.extractall(folder)
            for entry,value in references.items():
                if digest(folder/entry)!=value:
                    raise ValueError(f"解包后的文件指纹不同 {entry}")
            run=subprocess.run([blender,"--background","--factory-startup","--disable-autoexec","--threads","3",
                "--python-exit-code","1","--python",str(folder/"blender_polish.py"),"--","verify","--root",str(folder)],
                capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=100)
            if run.returncode:
                raise RuntimeError(run.stdout+run.stderr)
            if data(folder/AUDIT)!=saved or digest(folder/BLEND)!=sha:
                raise ValueError("解包重开后的终审结果发生变化")
        temporary.rename(target)
    finally:
        temporary.unlink(missing_ok=True)
    result={"zip":str(target),"bytes":target.stat().st_size,"sha256":digest(target),
            "entries":len(files)+1,"reopened_blend_sha256":sha}
    target.with_suffix(".zip.sha256.txt").write_text(f"{result['sha256']}  {target.name}\n","utf-8")
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--blender",default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    args.add_argument("--target",type=Path,default=ROOT.parent/TARGET)
    options=args.parse_args()
    archive(ROOT,options.target.resolve(),options.blender)
