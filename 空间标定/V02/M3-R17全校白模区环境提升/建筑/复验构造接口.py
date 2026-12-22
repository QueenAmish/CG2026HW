"""以总装相同的库集合入口保存重开独立白模补件。"""

import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fabric17 import controls
from pieces17 import BUILDERS, apply_white, review_white


WORKSPACE = HERE.parents[3]
OUTPUT = HERE / "工作" / "构造接口"


def open_assets(path, group_names):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(path), link=False) as (_, selected):
        selected.collections = list(group_names)
    for group in selected.collections:
        scene.collection.children.link(group)
    bpy.context.view_layer.update()
    return scene, tuple(selected.collections)


def verify(code):
    row = controls()[code]
    groups = row["building_collection_names"]
    scene, imported = open_assets(WORKSPACE / row["r09_asset"], groups)
    before = apply_white(scene, code)
    target = OUTPUT / (code + ".blend")
    bpy.data.libraries.write(str(target), set(imported), fake_user=True, compress=True)
    scene, _ = open_assets(target, groups)
    after = review_white(scene, code)
    clean_reapply = apply_white(scene, code)
    if not (before["passed"] and after["passed"] and clean_reapply == after):
        raise ValueError(f"构造接口保存回读未通过 {code}")
    target.unlink()
    print(f"{code} {after['added']} 件 {len(after['contacts'])} 接点", flush=True)
    return after


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    empty = apply_white(None, "000043")
    if empty != review_white(None, "000043") or empty["components"]:
        raise ValueError("无新增件的回执异常")
    results = [empty, *(verify(code) for code in BUILDERS)]
    (OUTPUT / "保存回读.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
