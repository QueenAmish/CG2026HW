"""Save an independent R15 campus material copy, reopen it, and verify ownership."""

from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from read_r15 import WORK, digest, key, load, take, write
from finish_roads_r15 import OWNED, WHITE_SHA, apply, review_final


BEFORE=WORK/("道路材质准备只读取证_"+WHITE_SHA[:12]+".blend")
AFTER=WORK/"R15校园道路PBR独立复件.blend"
REPORT=HERE/"校园道路PBR保存复验.json"


def other_objects(scene):
    out={}
    for o in scene.objects:
        if key(o) in OWNED or o.type!="MESH" or not len(o.data.polygons):
            continue
        data=o.data
        slots=[(s.material.name if s.material else "",s.link) for s in o.material_slots]
        n=sha256(json.dumps(slots,ensure_ascii=False,separators=(",",":")).encode("utf-8"))
        n.update(take(data.polygons,"material_index",len(data.polygons),np.int32).astype("<i4").tobytes())
        out[o.name]=n.hexdigest()
    return out


def reopen_only():
    saved=json.loads(REPORT.read_text(encoding="utf-8"))
    if digest(BEFORE)!=WHITE_SHA or digest(AFTER)!=saved["independent_material_copy_sha256"]:
        raise ValueError("保存复验的输入或独立材质复件不是原登记版本。")
    s=load(AFTER)
    saved["saved_review"]=review_final(s)
    write(REPORT,saved)
    print("R15 CAMPUS ROAD FINISH ONLY REOPEN",saved["saved_review"]["geometry_stable_count"],flush=True)


def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if args==["--reopen-only"]:
        reopen_only()
        return
    if args:
        raise ValueError("仅接受 --reopen-only 或无需参数。")
    if digest(BEFORE)!=WHITE_SHA:
        raise ValueError("R15 道路 PBR 独立试装的白模指纹不符。")
    s=load(BEFORE)
    prior=other_objects(s)
    applied=apply(s)
    if applied!=apply(s):
        raise ValueError("道路材质模块重复执行前后的回执不同。")
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(AFTER),relative_remap=False,compress=True)
    s=load(AFTER)
    if prior!=other_objects(s):
        raise ValueError("独立试装的非校园 R15 道路对象中有材质被更改。")
    reopened=review_final(s)
    out={"accepted_white_source_sha256":WHITE_SHA,"independent_material_copy_sha256":digest(AFTER),
         "exact_other_mesh_material_assignments":len(prior),"applied":applied,"saved_review":reopened}
    write(REPORT,out)
    print("R15 CAMPUS ROAD FINISH SAVED",reopened["geometry_stable_count"],reopened["native_route_review_unchanged"],
          len(reopened["packed_CC0_library_maps"]),len(prior),flush=True)


if __name__=="__main__":
    main()
