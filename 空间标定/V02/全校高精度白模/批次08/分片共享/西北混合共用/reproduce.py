"""Rebuild and independently reopen both models in one isolated directory."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


HERE=Path(__file__).resolve().parent
BATCH=HERE.parents[1]
SHARED_CHECK=BATCH.parent/"共享"/"check_model.py"
BUILDINGS=("000075_532","000076_533")
INPUTS=("campus_input.json","terrain_input.json.gz","design.json","evidence.json","build.py")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data,"sha256").hexdigest()


def run(blender, report):
    base=[str(blender),"--background","--factory-startup","--disable-autoexec",
          "--threads","3","--python-exit-code","1","--python"]
    results=[]
    temp_path=Path(tempfile.gettempdir()).resolve()
    with tempfile.TemporaryDirectory(prefix="sysu-west-model-reproduction-") as temp:
        root=Path(temp).resolve()
        if root.parent!=temp_path:
            raise ValueError("隔离目录不在系统临时目录")
        lib=root/"分片共享"/HERE.name
        lib.mkdir(parents=True)
        for item in sorted(HERE.glob("*.py")):
            shutil.copyfile(item,lib/item.name)
        for name in BUILDINGS:
            start=time.perf_counter()
            original=BATCH/name
            build=root/name
            build.mkdir()
            for file in INPUTS:
                shutil.copyfile(original/file, build/file)
            subprocess.run([sys.executable,"-X","utf8","-B",str(lib/"prepare_site.py"),str(build)],check=True)
            subprocess.run([*base,str(build/"build.py")],check=True)
            check=build/"geom_reopened.json"
            subprocess.run([*base,str(SHARED_CHECK),"--",str(build),"--skip-images","--output",str(check)],check=True)
            subprocess.run([*base,str(lib/"audit_saved.py"),"--",str(build)],check=True)
            reference=read(original/"自检回读.json")
            geometry=read(check)
            reference["required_views_verified"]=None
            if geometry!=reference:
                raise ValueError(f"隔离复建后几何复核不一致 {name}")
            specialty="陈设及商铺通行专项复核.json"
            if read(build/specialty)!=read(original/specialty):
                raise ValueError(f"隔离复建后商铺和支承复核不一致 {name}")
            hashes={file:digest(build/file) for file in ("model.json","site_display.json.gz")}
            if any(digest(original/file)!=sha for file,sha in hashes.items()):
                raise ValueError(f"隔离复建后场地或模型清单不一致 {name}")
            results.append({"building":name,"site_and_model_manifest_sha256":hashes,
                            "geometry_recheck_match":True,"fixture_and_shop_recheck_match":True,
                            "elapsed_seconds":round(time.perf_counter()-start,3),"reopened_geometry":geometry})
    report.write_text(json.dumps({"passed":True,"scope":"temporary_source_only_rebuild","buildings":results},
                                 ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blender",type=Path,default=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"))
    p.add_argument("--out",type=Path,default=HERE/"独立目录复建结果.json")
    opts=p.parse_args()
    run(opts.blender,opts.out)
