"""Rebuild the single-room dormitories in an isolated directory from source files."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter


HERE=Path(__file__).resolve().parent
BATCH=HERE.parents[1]
BUILDINGS={"118":"000063_南校园建筑 063","119":"000029_南校园建筑 029"}
SUPPORT=("118-119宿舍","批八构件基准","124-125宿舍","既验独卫参考")
INPUTS=("campus_input.json","terrain_input.json.gz","design.json","evidence.json","build.py")
DETAIL="单人间与通行专项自检.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def rebuild(blender, selected):
    command=[str(blender),"--background","--factory-startup","--disable-autoexec","--threads","2",
             "--python-exit-code","1","--python"]
    outputs=[]
    with TemporaryDirectory(prefix="campus-b11-single-") as folder:
        root=Path(folder)
        shared=root/"分片共享"
        for name in SUPPORT:
            dest=shared/name
            dest.mkdir(parents=True)
            for source in (HERE.parent/name).glob("*.py"):
                shutil.copy2(source,dest/source.name)
        checker=root/"check_model.py"
        shutil.copy2(BATCH.parent/"共享"/checker.name,checker)
        for number in selected:
            start=perf_counter()
            final=BATCH/BUILDINGS[number]
            work=root/final.name
            work.mkdir()
            for path in INPUTS:
                shutil.copy2(final/path,work/path)
            site=shared/"124-125宿舍"/"prepare_plate.py" if number=="118" else shared/HERE.name/"prepare_single_site.py"
            subprocess.run([sys.executable,"-B","-X","utf8",str(site),str(work)],check=True)
            subprocess.run([*command,str(work/"build.py")],check=True)
            recovered=work/"reopened.json"
            subprocess.run([*command,str(checker),"--",str(work),"--skip-images","--output",str(recovered)],check=True)
            expected=read(final/"自检回读.json")
            expected["required_views_verified"]=None
            if expected != read(recovered):
                raise ValueError("隔离复建保存版的回读结果与交付件不同 "+number)
            subprocess.run([*command,str(shared/HERE.name/"verify_single.py"),"--",str(work)],check=True)
            if read(work/DETAIL) != read(final/DETAIL):
                raise ValueError("隔离复建家具和通行专项回读与交付件不同 "+number)
            fingerprints={name:digest(work/name) for name in ("site_display.json.gz","model.json")}
            if any(value != digest(final/name) for name,value in fingerprints.items()):
                raise ValueError("隔离复建的清单或显示地形哈希与交付件不同 "+number)
            outputs.append({"building":number,"manifest_and_site_sha256":fingerprints,
                            "independent_reopened_mesh_validation_match":True,
                            "independent_fixture_and_route_validation_match":True,
                            "elapsed_seconds":round(perf_counter()-start,3)})
    return {"passed":True,"scope":"isolated_rebuild_from_source_only","buildings":outputs}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender",type=Path,default=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"))
    parser.add_argument("--only",choices=tuple(BUILDINGS))
    parser.add_argument("--output",type=Path,default=HERE/"独立目录复建结果.json")
    args=parser.parse_args()
    result=rebuild(args.blender,[args.only] if args.only else list(BUILDINGS))
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
