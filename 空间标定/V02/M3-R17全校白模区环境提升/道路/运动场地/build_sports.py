"""Build and independently reopen the focused sports delivery with three CPU threads."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import sports17
from sports_common import HERE, PATCH, PBR, SMALL, WHITE, put, sha


def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


def start(file):
    bpy.ops.wm.open_mainfile(filepath=str(file))
    return bpy.context.scene


def main(command):
    if command=="white":
        scene=start(SMALL)
        if sports17.root_group(scene) is not None:
            raise ValueError("白模母底图含入已研判的体育新增件")
        source,records=sports17.populations(scene)
        sports17.check_original(source,records)
        sports17.geometry_build(scene,source)
        save(WHITE)
        white_review()
    elif command=="pbr":
        from sports_pbr17 import detail_material,ground_material
        scene=start(WHITE)
        if not sports17.review_geometry(scene)["passed"]:
            raise ValueError("未独立通过白模检验")
        source,records=sports17.populations(scene)
        ground=ground_material()
        group=sports17.root_group(scene)
        for obj in group.objects:
            for slot in obj.material_slots:
                finish=slot.material.name.split(" · ",1)[1]
                slot.material=detail_material(finish)
        sports17.apply_floor_material(source,records,ground)
        bpy.data.libraries.write(str(PATCH),{group,ground},fake_user=True,compress=True)
        pbr_review(save_appended=True)
    elif command=="white-review":
        white_review()
    elif command=="pbr-review":
        pbr_review()
    else:
        raise ValueError(command)


def white_review():
    fresh=start(WHITE)
    result=sports17.review_geometry(fresh)
    result["sha256"]=sha(WHITE)
    put(HERE/"白模独立重开.json",result)
    print("SPORTS_WHITE_REVIEW",result["passed"],result.get("checked"),result.get("line_clearance_m"),
          result.get("errors")[:5],flush=True)
    if not result["passed"]:
        raise ValueError("运动场白模独立回读未通过")


def pbr_review(save_appended=False):
    import json
    scene=start(SMALL)
    begin=sports17.apply(scene)
    repeat=sports17.apply(scene)
    if repeat["applied_geometry"] or repeat["changed_original_slot_links"]:
        raise ValueError("运动场重复追加结果不一致")
    signed_review=sports17.review(scene)
    if not signed_review["passed"]:
        raise ValueError(json.dumps(signed_review,ensure_ascii=False))
    rolled=sports17.rollback(scene)
    sports17.check_original(*sports17.populations(scene))
    readded=sports17.apply(scene)
    if readded!=begin or not sports17.review(scene)["passed"]:
        raise ValueError("运动场可撤回的重复接回检验失败")
    if save_appended:
        save(PBR)
    scene=start(PBR)
    result=sports17.review(scene)
    result.update({"pbr_sha256":sha(PBR),"library_sha256":sha(PATCH),
                   "append":begin,"repeat":repeat,"rollback":rolled,"reapply":readded,
                   "append_review":signed_review["passed"]})
    put(HERE/"材质装配独立重开.json",result)
    print("SPORTS_PBR_REVIEW",result["passed"],result["checked"],result["packed_maps"],flush=True)
    if not result["passed"]:
        raise ValueError("运动场材质独立回读未通过")


if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1])
