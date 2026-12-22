"""White-model, verified appending, and save/reopen entrypoints for the road detail kit."""

import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from road_detail_data import DETAIL, FINISH, HERE, SMALL, WHITE, sha, write
import road_detail171 as roads


def open_small(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    return bpy.context.scene


def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


def main(stage):
    if stage=="white":
        scene=open_small(SMALL)
        roads.combine(scene)
        save(WHITE)
        scene=open_small(WHITE)
        check=roads.review_geometry(scene)
        check["sha256"]=sha(WHITE)
        write(HERE/"白模独立回读.json",check)
        print("ROAD_DETAIL_WHITE",check,flush=True)
        if not check["passed"]:
            raise ValueError("校道补件白模没有通过复验")
    elif stage=="pbr":
        from road_finish171 import material
        scene=open_small(WHITE)
        white=roads.review_geometry(scene)
        if not white["passed"]:
            raise ValueError("校道补件白模没有通过复验")
        group=roads.layer(scene)
        for obj in group.objects:
            selections=json.loads(obj["r171_slot_specs"])
            for slot,(style,variant) in zip(obj.material_slots,selections,strict=True):
                slot.material=material(style,variant)
        drain=material("drain_cast_iron",0)
        bpy.data.libraries.write(str(DETAIL),{group,drain},fake_user=True,compress=True)
        scene=open_small(SMALL)
        first=roads.apply(scene)
        again=roads.apply(scene)
        if again["applied"] or again["drain_slot_changed"] or not roads.review(scene)["passed"]:
            raise ValueError("校道追加复验失败")
        restore=roads.rollback(scene)
        repeat=roads.apply(scene)
        if not repeat["applied"] or not repeat["drain_slot_changed"] or not roads.review(scene)["passed"]:
            raise ValueError("校道撤回、再接回复验失败")
        save(FINISH)
        check=roads.review(open_small(FINISH))
        check.update({"installed":first,"repeat":again,"rollback":restore,
                      "reinstalled":repeat,"sha256":sha(FINISH),"asset_sha256":sha(DETAIL)})
        write(HERE/"材质独立回读.json",check)
        print("ROAD_DETAIL_PBR",check,flush=True)
        if not check["passed"]:
            raise ValueError("校道材质保存后复验失败")
    else:
        raise ValueError(stage)


if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1])
