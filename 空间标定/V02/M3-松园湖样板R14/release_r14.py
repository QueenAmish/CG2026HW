"""Create and verify the R14 standalone review package inside the V02 workspace."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from project_r14 import BASE, FINAL, R13_HASH, REPORTS, ROOT, V02, digest, read, write


ZIP=V02/"中山大学南校园_松园湖R14_样板与验收.zip"
MANIFEST=ROOT/"交付文件指纹.json"
EXCLUDED={"工作","取证暂存","__pycache__"}
TYPES={".blend",".geojson",".gz",".jpg",".json",".md",".png",".py"}
STORED={".blend",".gz",".jpg",".png"}


def payloads():
    items={}
    for path in sorted(ROOT.rglob("*")):
        relative=path.relative_to(ROOT)
        if not path.is_file() or path.is_symlink() or EXCLUDED.intersection(relative.parts):
            continue
        if path.suffix not in TYPES or path in (MANIFEST,ROOT/"R14交付位置.json"):
            continue
        if not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError(path)
        items[(Path(ROOT.name)/relative).as_posix()]=path
    return items


def verify_zip(archive, expected, isolated, blender):
    with ZipFile(archive) as z:
        expected_member=(Path(ROOT.name)/MANIFEST.name).as_posix()
        assert len(z.namelist())==len(expected)+1
        assert set(z.namelist())==set(expected)|{expected_member}
        assert z.read(expected_member)==MANIFEST.read_bytes()
        for member,stamp in expected.items():
            dest=isolated/Path(member)
            assert dest.resolve().is_relative_to(isolated.resolve())
            dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(member) as source,dest.open("wb") as unpacked:
                shutil.copyfileobj(source,unpacked)
            with dest.open("rb") as saved:
                assert file_digest(saved,"sha256").hexdigest()==stamp,member
    folder=isolated/ROOT.name
    args=[str(blender),"--background","--factory-startup","--disable-autoexec",
          "--threads","4","--python-exit-code","1","--python",str(folder/"open_sample.py")]
    result=subprocess.run(args,cwd=folder,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          text=True,encoding="utf-8",errors="replace")
    assert "PORTABLE R14 VERIFIED " + digest(FINAL) in result.stdout,result.stdout
    return len(expected)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--blender",required=True,type=Path)
    args=p.parse_args()
    ready=read(REPORTS/"样板保存件交叉验收.json")
    stamp=digest(FINAL)
    assert ready["passed"] and ready["scene"]==stamp and digest(BASE)==R13_HASH
    assert ready["north_corridor"]["center_hard_surface_controls"]==544
    assert ready["gym_north_apron"]
    assert read(ROOT/"预览/图册来源.json")["scene"]==stamp
    assert read(REPORTS/"植被分级实际回读.json")["scene"]==stamp
    assert read(REPORTS/"道路登记与外部接口.json")["final_scene_sha256"]==stamp
    expected={}
    items=payloads()
    for member,file in items.items():
        expected[member]=digest(file)
    write(MANIFEST,{"model_sha256":stamp,"input_r13_sha256":R13_HASH,"entries":expected})
    with tempfile.TemporaryDirectory(prefix="R14-解包复验-",dir=V02) as folder:
        temp=Path(folder).resolve()
        assert temp.parent==V02.resolve()
        draft=temp/ZIP.name
        with ZipFile(draft,"w",ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
            for member,path in items.items():
                z.write(path,member,compress_type=ZIP_STORED if path.suffix in STORED else ZIP_DEFLATED)
            z.write(MANIFEST,(Path(ROOT.name)/MANIFEST.name).as_posix())
        count=verify_zip(draft,expected,temp/"独立解包",args.blender)
        draft.replace(ZIP)
    fingerprint=digest(ZIP)
    ZIP.with_suffix(".zip.sha256.txt").write_text(f"{fingerprint}  {ZIP.name}\n",encoding="utf-8")
    result={"zip":str(ZIP),"bytes":ZIP.stat().st_size,"sha256":fingerprint,
            "files_in_zip":count+1,"verified_payload_entries":count,"reopened_from_zip":True,
            "portable_model_sha256":stamp,"frozen_input_sha256":R13_HASH}
    write(ROOT/"R14交付位置.json",result)
    print(json.dumps(result,ensure_ascii=True),flush=True)


if __name__=="__main__":
    main()
