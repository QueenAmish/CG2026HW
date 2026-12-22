"""Verify paving after the downstream saved shoreline and lighting stages."""

from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_paving import DEFAULT, HERE, OLD, ROOT, WORK, digest, triangles, xyz
from verify_finish import apply, fingerprints, grass_readback, verify


def run(scene, root, stage):
    source=ROOT/root/(stage+".py")
    identity=digest(source)
    sys.path.insert(0,str(source.parent))
    actual=importlib.import_module(stage).apply(scene)
    return {"module":stage,"script_sha256":identity,"receipt_keys":list(actual)}


def paving_fingerprints(scene):
    data={}
    for item in scene.objects:
        key=item.get("component_id","")
        if not key.startswith("R11/PAVING/"):
            continue
        co=xyz(item).astype("<f4")
        face,_,colors=triangles(item)
        block=sha256(co.tobytes())
        block.update(face.astype("<i4").tobytes())
        block.update(colors.astype("<i4").tobytes())
        data[key]=block.hexdigest()
    return data


def main():
    baseline=digest(DEFAULT)
    bpy.ops.wm.open_mainfile(filepath=str(DEFAULT),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    steps=[run(scene,"树草","planting"),run(scene,"道路复核","street_detail")]
    original={key:value for key,value in fingerprints(scene).items() if key in OLD}
    body=apply(scene)
    prior=paving_fingerprints(scene)
    steps.append({"module":"paving_finish","script_sha256":digest(HERE/"paving_finish.py")})
    steps.extend([run(scene,"湖岸","shore_refine"),run(scene,"灯光","lighting_control")])
    print("PAVING FULL STACK",[x["module"] for x in steps],flush=True)
    target=WORK/"铺石跨模块独立复件.blend"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    retained=fingerprints(scene)
    if prior!=paving_fingerprints(scene) or any(retained.get(key)!=value for key,value in original.items()):
        raise ValueError("湖岸或灯光装配改变了新旧铺石网格。")
    checks=verify(scene,body,retained)
    residual=grass_readback(scene)
    if residual:
        raise ValueError(f"完整装配后草叶重新穿入实体铺装 {residual[:2]}")
    if digest(DEFAULT)!=baseline:
        raise ValueError("完整装配复验中原始 R11 白模发生变化。")
    doc={"source_sha256":baseline,"full_stack_copy_sha256":digest(target),"subsequent_steps":steps,
         "existing_stone_fingerprints":original,"new_stone_fingerprints":prior,
         "closed_units":sum(r["closed_stone_units"] for r in checks),"roots_in_paving":len(residual),
         "position_error_m":max(r["max_position_error_m"] for r in checks),
         "surface_reveal_range_m":[min(r["top_for_all_units_range_m"][0] for r in checks),
                                   max(r["top_for_all_units_range_m"][1] for r in checks)],
         "lighting_default":scene["照明 · 00 时段"]}
    (HERE/"铺石跨模块复验.json").write_text(json.dumps(doc,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print("PAVING FULL STACK VERIFIED",doc["closed_units"],doc["position_error_m"],doc["lighting_default"],flush=True)


if __name__=="__main__":
    main()
