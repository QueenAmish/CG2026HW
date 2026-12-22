"""Package and validate the two R15 stages in an isolated local folder."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from project_r15 import BASE, BASE_SHA, FINAL, REVIEW, ROOT, V02, WHITE, digest, read, write


ZIP=V02/"中山大学南校园_松园湖至北门滨江R15_白模与精修交付.zip"
REGISTER=ROOT/"R15交付文件指纹.json"
REPORT=ROOT/"R15交付位置.json"
ASSET_TYPES={".blend",".geojson",".gz",".json",".jpeg",".jpg",".md",".npz",".osm",".png",".py",".webp"}
SKIP={"工作","取证暂存","__pycache__",".git","市政材质复核"}


def members():
    payload={}
    for f in sorted(ROOT.rglob("*")):
        rel=f.relative_to(ROOT)
        if (not f.is_file() or f.is_symlink() or f in (REGISTER,REPORT)
                or SKIP.intersection(rel.parts) or f.suffix not in ASSET_TYPES):
            continue
        if f.suffix==".blend" and f not in (WHITE,FINAL):
            continue
        assert f.resolve().is_relative_to(ROOT.resolve()),f
        payload[(Path(ROOT.name)/rel).as_posix()]=f
    return payload


def archive(packed,items):
    with ZipFile(packed,"w",ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        for name,file in items.items():
            method=ZIP_STORED if file.suffix in {".blend",".gz",".npz",".jpg",".jpeg",".png",".webp"} else ZIP_DEFLATED
            z.write(file,name,compress_type=method)
        z.write(REGISTER,(Path(ROOT.name)/REGISTER.name).as_posix())


def check(packed,root,ledger,blender):
    root.mkdir()
    index=(Path(ROOT.name)/REGISTER.name).as_posix()
    with ZipFile(packed) as z:
        assert set(z.namelist())==set(ledger)|{index} and len(z.namelist())==len(ledger)+1
        assert z.read(index)==REGISTER.read_bytes()
        for member,sha in ledger.items():
            target=root/member
            assert target.resolve().is_relative_to(root.resolve())
            target.parent.mkdir(exist_ok=True,parents=True)
            with z.open(member) as scanned,target.open("wb") as staged:
                shutil.copyfileobj(scanned,staged)
            assert digest(target)==sha,member
    folder=root/ROOT.name
    for option,blend in [([],FINAL),(["--white"],WHITE)]:
        args=[str(blender),"--background","--factory-startup","--disable-autoexec","--threads","4",
              "--python-exit-code","1","--python",str(folder/"open_r15.py"),"--",*option]
        proc=subprocess.run(args,cwd=folder,encoding="utf-8",errors="replace",capture_output=True,timeout=155)
        assert proc.returncode==0 and "R15 PORTABLE "+digest(blend) in proc.stdout,(proc.stdout,proc.stderr)


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--blender",type=Path,required=True)
    opt=cli.parse_args()
    white,finish=digest(WHITE),digest(FINAL)
    assert digest(BASE)==BASE_SHA
    report=read(REVIEW/"精修保存件验收.json")
    assert report["passed"] and report["scene_sha256"]==finish and report["white_sha256"]==white
    assert read(REVIEW/"室内地表保护终验.json")["candidate_sha256"]==white
    assert read(ROOT/"预览/白模/保存件出图记录.json")["source"]==white
    assert read(ROOT/"预览/精修/保存件出图记录.json")["source"]==finish
    items=members()
    ledger={name:digest(f) for name,f in items.items()}
    write(REGISTER,{"entries":ledger,"white_sha256":white,"finish_sha256":finish,"R14_source":BASE_SHA})
    with tempfile.TemporaryDirectory(dir=V02,prefix="R15-独立验包-") as tmp:
        folder=Path(tmp).resolve()
        assert folder.parent==V02.resolve()
        draft=folder/ZIP.name
        archive(draft,items)
        check(draft,folder/"复读",ledger,opt.blender)
        draft.replace(ZIP)
    sha=digest(ZIP)
    ZIP.with_suffix(".zip.sha256.txt").write_text(f"{sha}  {ZIP.name}\n",encoding="utf-8")
    value={"zip":str(ZIP),"bytes":ZIP.stat().st_size,"sha256":sha,"verified_payload_files":len(ledger),
           "white_and_finish_reopened":True,"white_sha256":white,"finish_sha256":finish}
    write(REPORT,value)
    print(json.dumps(value,ensure_ascii=True),flush=True)


if __name__=="__main__":
    main()
