"""Save and independently reopen small East Lake shore trials."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from east_common import HERE, PBR, TARGET_GROUP, WHITE, WORK, read, sha, write
from east_lake17 import apply, apply_geometry, identity, review, review_geometry, stamp


PLACED=WORK/"接合前原对象见证.json"


def preserved(scene):
    obj=scene.collection.children.get(TARGET_GROUP)
    new_ids=set(o.name for o in obj.all_objects) if obj else set()
    return {o.name:{"component_id":identity(o),"geometry_sha256":stamp(o),"slots":[s.material.name if s.material else None for s in o.material_slots]}
            for o in scene.objects if o.type=="MESH" and o.name not in new_ids}


def initial(scene,stage):
    if stage=="white":
        source=preserved(scene)
        write(PLACED,source)
        installation=apply_geometry(scene)
        if not apply_geometry(scene)["previously_loaded"]:
            raise ValueError("园东湖白模入口重复追加了已有面")
    else:
        saved=read(HERE/"园东湖白模独立重开.json")
        if not saved["passed"] or saved["sha256"]!=sha(WHITE):
            raise ValueError("园东湖实作着色需从已经独立通过的保存白模开始")
        source=read(PLACED)
        installation=apply(scene)
        if apply(scene)["local_material_bindings"]:
            raise ValueError("园东湖材质入口二次调用仍改写材质")
    if preserved(scene)!=source:
        raise ValueError("园东湖局部接合碰到了 R03/原地表的保存网格或材质")
    result=WHITE if stage=="white" else PBR
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(result),compress=True)
    print("East phase saved",stage,result.stat().st_size,sha(result),installation,flush=True)


def verify(scene,stage):
    result=review_geometry(scene) if stage=="white" else review(scene)
    source=preserved(scene)==read(PLACED)
    base=WHITE if stage=="white" else PBR
    result.update({"protected_original_mesh_and_slot_records":len(read(PLACED)),"protected_originals_unchanged":source,
                   "saved_size_bytes":base.stat().st_size,"sha256":sha(base),"external_libraries":len(bpy.data.libraries)})
    result["passed"]=result["passed"] and source and result["low_verge_footing"]["passed"] and not bpy.data.libraries
    if stage=="pbr":
        white=read(HERE/"园东湖白模独立重开.json")
        result["white_geometry_unchanged"]=all(rec["stance_world_sha256"]==white["pieces"][key]["stance_world_sha256"] for key,rec in result["pieces"].items())
        result["passed"]=result["passed"] and result["white_geometry_unchanged"]
    write(HERE/("园东湖白模独立重开.json" if stage=="white" else "园东湖材质独立重开.json"),result)
    print("East geometry pass",stage,result,flush=True)
    if not result["passed"]:
        raise ValueError("园东湖岸脚或原材料边界独立回读有误")


if __name__=="__main__":
    mode,stage=sys.argv[-1].split("-",1)
    {"build":initial,"verify":verify}[mode](bpy.context.scene,stage)
