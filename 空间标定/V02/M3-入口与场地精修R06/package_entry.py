"""Package and independently reopen the portable full-campus R06 scene."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile, TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED


ROOT = Path(__file__).resolve().parent
BLEND = "中山大学南校园_全校园环境R06.blend"
AUDIT = "全校园R06保存版复核.json"
ZIP = "中山大学南校园_全校园环境精修R06_交付包.zip"
SUMS = "文件校验清单.sha256"


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def data(path):
    return json.loads(path.read_text("utf-8"))


def payload(root, repo):
    verified = data(root/AUDIT)
    if not verified["passed"] or verified["blend_sha256"] != sha(root/BLEND):
        raise ValueError("发布场景和独立回读指纹不符")
    evidence = data(root/"evidence.json")
    for item in evidence["inputs"]:
        if sha(repo/item["path"]) != item["sha256"]:
            raise ValueError(f"冻结文件发生变化 {item['path']}")
    kinds = {".py",".npz",".md",".json",".gz",".blend"}
    entries = {p.name:p for p in root.iterdir() if p.is_file() and p.suffix in kinds}
    for folder in ("共用","建筑库","装配记录"):
        for item in (root/folder).iterdir():
            if item.is_file() and item.suffix in kinds:
                entries[f"{folder}/{item.name}"] = item
    expected = data(root/"建筑库指纹.json")
    if len(expected)!=98:
        raise ValueError("建筑库清单与源工程不符")
    for name, digest in expected.items():
        if sha(entries[name]) != digest:
            raise ValueError(f"楼栋库指纹变化 {name}")
    for file in ("R05入口基线渲染.json","R06预览_all.json","R06图组索引.json"):
        index = data(root/"预览"/file)
        required = verified["source_sha256"] if file.startswith("R05") else verified["blend_sha256"]
        if index["blend_sha256"] != required:
            raise ValueError(f"图面与保存版版本不符 {file}")
        entries[f"预览/{file}"] = root/"预览"/file
        for image, item in index["images"].items():
            key = f"预览/{image}.png"
            p = root/key
            if sha(p) != item["sha256"]:
                raise ValueError(f"验收图文件指纹变化 {key}")
            entries[key] = p
    return entries, verified


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workspace",type=Path,required=True)
    cli.add_argument("--zip",type=Path,default=ROOT.parent/ZIP)
    cli.add_argument("--blender",default="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
    args = cli.parse_args()
    target = args.zip.resolve()
    if target.exists():
        raise FileExistsError(target)
    files, verified = payload(ROOT, args.workspace.resolve())
    manifest = {k:sha(p) for k,p in sorted(files.items())}
    sums = "".join(f"{h}  {k}\n" for k,h in manifest.items())
    with NamedTemporaryFile(prefix="r06-full-",suffix=".part",dir=target.parent,delete=False) as staging:
        partial = Path(staging.name)
    try:
        with ZipFile(partial,"w",ZIP_DEFLATED,compresslevel=5) as out:
            for key,path in files.items():
                method = ZIP_STORED if path.suffix in {".blend",".npz",".gz",".png"} else ZIP_DEFLATED
                out.write(path,key,compress_type=method)
            out.writestr(SUMS,sums)
        print("R06 archive created, reopening verified payload",flush=True)
        with TemporaryDirectory(prefix="r06-portable-reopen-",dir=target.parent) as tmp:
            extracted = Path(tmp).resolve()
            if extracted.parent!=target.parent:
                raise ValueError("解包验证目录偏离交付目录")
            with ZipFile(partial) as z:
                names = set(z.namelist())
                if len(names)!=len(z.namelist()) or names!={SUMS,*files} or z.testzip() is not None:
                    raise ValueError("归档 CRC 或文件清单复核失败")
                z.extractall(extracted)
            if any(sha(extracted/k)!=d for k,d in manifest.items()):
                raise ValueError("解包后指纹校验失败")
            process = subprocess.run([
                args.blender,"--background","--factory-startup","--disable-autoexec","--threads","4",
                "--python-exit-code","1","--python",str(extracted/"blender_entry.py"),
                "--","verify","--root",str(extracted)
            ],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=440)
            if process.returncode:
                raise RuntimeError(process.stdout[-5700:]+process.stderr[-5700:])
            if data(extracted/AUDIT)!=verified:
                raise ValueError("解包重开与工程原验收的结果不同")
        partial.rename(target)
    finally:
        partial.unlink(missing_ok=True)
    checksum = sha(target)
    target.with_suffix(".zip.sha256.txt").write_text(f"{checksum}  {target.name}\n","utf-8")
    print(json.dumps({"zip":str(target),"size_bytes":target.stat().st_size,"sha256":checksum,
                      "entries":len(files)+1,"reopened_libraries":verified["reopened_libraries"],
                      "scene_sha256":verified["blend_sha256"]},ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
