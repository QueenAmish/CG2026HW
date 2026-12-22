"""Rebuild and reopen each specimen without reading saved model data as an input."""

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
BUILDINGS={"124":"000026_南校园建筑 026","125":"000027_南校园建筑 027"}
INPUTS=("campus_input.json","terrain_input.json.gz","evidence.json","design.json","build.py")
SUPPORT=("124-125宿舍","批八构件基准","既验独卫参考")
QA_NAME="床位阳台和电梯专项自检.json"


def parse(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def rebuild(blender,out,selected):
    parent=Path(tempfile.gettempdir()).resolve()
    blender_command=[str(blender),"--background","--factory-startup","--disable-autoexec","--threads",
                     "3","--python-exit-code","1","--python"]
    checker=BATCH.parent/"共享"/"check_model.py"
    results=[]
    with tempfile.TemporaryDirectory(prefix="sysu-b10-gallery-") as sandbox:
        root=Path(sandbox).resolve()
        if root.parent!=parent:
            raise ValueError("复建目录不在系统临时目录")
        sources=root/"分片共享"
        for name in SUPPORT:
            dest=sources/name
            dest.mkdir(parents=True)
            for f in (HERE.parent/name).glob("*.py"):
                shutil.copyfile(f,dest/f.name)
        copied_checker=root/"check_model.py"
        shutil.copyfile(checker,copied_checker)
        own=sources/HERE.name
        for key in selected:
            start=time.perf_counter()
            name=BUILDINGS[key]
            final=BATCH/name
            work=root/name
            work.mkdir()
            for f in INPUTS:
                shutil.copyfile(final/f,work/f)
            subprocess.run([sys.executable,"-B","-X","utf8",str(own/"prepare_plate.py"),str(work)],check=True)
            subprocess.run([*blender_command,str(work/"build.py")],check=True)
            verify=work/"reopened.json"
            subprocess.run([*blender_command,str(copied_checker),"--",str(work),"--skip-images","--output",str(verify)],check=True)
            expected=parse(final/"自检回读.json")
            expected["required_views_verified"]=None
            if parse(verify)!=expected:
                raise ValueError("复建保存件通行与控制点回读不一致 "+key)
            detail=work/QA_NAME
            subprocess.run([*blender_command,str(own/"verify_gallery.py"),"--",str(work),"--output",str(detail)],check=True)
            if parse(detail)!=parse(final/QA_NAME):
                raise ValueError("复建家具、独卫、阳台或电梯回读不一致 "+key)
            fingerprints={f:sha(work/f) for f in ("site_display.json.gz","model.json")}
            if any(sha(final/f)!=value for f,value in fingerprints.items()):
                raise ValueError("复建的场地或模型清单哈希不一致 "+key)
            results.append({"building":key,"manifest_and_site_sha256":fingerprints,
                            "independent_reopened_mesh_validation_match":True,
                            "independent_fixture_and_shafts_match":True,
                            "seconds":round(time.perf_counter()-start,3)})
    report={"passed":True,"scope":"isolated_rebuild_from_source_only","buildings":results}
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",
                   encoding="utf-8",newline="\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender",type=Path,default=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"))
    parser.add_argument("--output",type=Path,default=HERE/"独立目录复建结果.json")
    parser.add_argument("--only",choices=tuple(BUILDINGS))
    opt=parser.parse_args()
    rebuild(opt.blender,opt.output,[opt.only] if opt.only else list(BUILDINGS))
