"""Rebuild each final dorm from the distributed inputs in an isolated directory."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


HERE=Path(__file__).resolve().parent
BATCH=HERE.parents[1]
BASE="批八构件基准"
BUILDINGS=("000023_南校园建筑 023","000022_南校园建筑 022")
INPUTS=("campus_input.json","terrain_input.json.gz","evidence.json","design.json","build.py")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data,"sha256").hexdigest()


def rebuild(blender,out):
    candidates=[]
    parent=Path(tempfile.gettempdir()).resolve()
    prefix=[str(blender),"--background","--factory-startup","--disable-autoexec","--threads","3","--python-exit-code","1","--python"]
    public=BATCH.parent/"共享"/"check_model.py"
    with tempfile.TemporaryDirectory(prefix="sysu-b09-south-repro-") as temp:
        root=Path(temp).resolve()
        if root.parent != parent:
            raise ValueError("复建目录必须位于系统临时目录")
        for src in (HERE,HERE.parent/BASE):
            direct=root/"分片共享"/src.name
            direct.mkdir(parents=True)
            for file in sorted(src.glob("*.py")):
                shutil.copyfile(file,direct/file.name)
        for name in BUILDINGS:
            original=BATCH/name
            folder=root/name
            folder.mkdir()
            for file in INPUTS:
                shutil.copyfile(original/file,folder/file)
            start=time.perf_counter()
            source=root/"分片共享"
            subprocess.run([sys.executable,"-X","utf8","-B",str(source/BASE/"prepare_site.py"),str(folder)],check=True)
            subprocess.run([*prefix,str(folder/"build.py")],check=True)
            check=folder/"新目录回读.json"
            subprocess.run([*prefix,str(public),"--",str(folder),"--skip-images","--output",str(check)],check=True)
            expected=read(original/"自检回读.json")
            expected["required_views_verified"]=None
            if read(check)!=expected:
                raise ValueError("几何报告与存档不一致 "+name)
            details=folder/"床位与卫浴专项自检.json"
            subprocess.run([*prefix,str(source/HERE.name/"verify_south.py"),"--",str(folder),"--output",str(details)],check=True)
            if read(details)!=read(original/details.name):
                raise ValueError("实际床位、楼板或卫浴专项回读不一致 "+name)
            generated={file:sha(folder/file) for file in ("model.json","site_display.json.gz")}
            if any(sha(original/file)!=fingerprint for file,fingerprint in generated.items()):
                raise ValueError("模型清单或场地裁片不一致 "+name)
            candidates.append({"building_directory":name,"manifest_sha256":generated,"geometry_report_match":True,
                               "bed_wet_space_report_match":True,"elapsed_seconds":round(time.perf_counter()-start,3)})
    out.write_text(json.dumps({"passed":True,"scope":"source_only_temporary_rebuild","buildings":candidates},
                              ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8",newline="\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blender",type=Path,default=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"))
    p.add_argument("--out",type=Path,default=HERE/"独立目录复建结果.json")
    opts=p.parse_args()
    rebuild(opts.blender,opts.out)
