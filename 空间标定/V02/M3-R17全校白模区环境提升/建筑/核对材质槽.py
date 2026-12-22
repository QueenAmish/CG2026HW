"""逐个打开 R09 小库，核对室内外有哪些实用槽位进入材质方案。"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fabric17 import controls, plan


WORKSPACE = HERE.parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("code", nargs="+", choices=tuple(controls()))
    arguments = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    output = HERE / "工作" / "R09材质槽清单"
    output.mkdir(parents=True, exist_ok=True)
    for code in arguments.code:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        source = controls()[code]
        file = WORKSPACE / source["r09_asset"]
        with file.open("rb") as asset:
            signature = hashlib.file_digest(asset, "sha256").hexdigest()
        if signature != source["r09_asset_sha256"]:
            raise ValueError(f"母库指纹不符 {file}")
        scene = bpy.context.scene
        with bpy.data.libraries.load(str(file), link=False) as (_, selected):
            selected.collections = list(source["building_collection_names"])
        for group in selected.collections:
            scene.collection.children.link(group)
        bpy.context.view_layer.update()
        data = plan(scene, code)
        path = output / f"{code}.json"
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(code, [row["scheduled_slots"] for row in data.values()], flush=True)


if __name__ == "__main__":
    main()
