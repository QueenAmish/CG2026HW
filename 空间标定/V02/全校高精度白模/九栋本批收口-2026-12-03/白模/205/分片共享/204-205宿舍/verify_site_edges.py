"""Compare both saved display surfaces to the original campus terrain at their exact boundaries."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BATCH=HERE.parents[1]


def verify(blender,shared):
    sys.path.insert(0,str(shared))
    from review_slice import read,slice_terrain
    config=BATCH/"片区联审配置.json"
    with TemporaryDirectory(prefix="campus-eastgate-site-") as temp:
        mesh=Path(temp)/"sites.json"
        subprocess.run([str(blender),"-b","-t","2","--disable-autoexec","--python-exit-code","1",
                        "--python",str(shared/"review_slice.py"),"--","sites",str(config),"eastgate",str(mesh)],check=True)
        result=slice_terrain(read(config)["eastgate"],read(mesh),BATCH)
    return {"passed":True,"sites":result["seams"],"overlap_m2":result["site_overlap_m2"],
            "surveyed_road_ids":[road["osm_id"] for road in result["roads"]]}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--blender",type=Path,default=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"))
    cli.add_argument("--shared",type=Path,default=HERE.parents[2]/"共享")
    args=cli.parse_args()
    report=json.dumps(verify(args.blender,args.shared),ensure_ascii=False,indent=2)+"\n"
    (HERE/"两栋显示场地接边.json").write_text(report,encoding="utf-8")
    print(report)
