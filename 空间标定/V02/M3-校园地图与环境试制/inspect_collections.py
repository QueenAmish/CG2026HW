"""Inspect the saved Blender asset contract and exterior/site organization."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]


def inspect(record):
    bpy.ops.wm.open_mainfile(filepath=str(PROJECT / record["source"]), load_ui=False, use_scripts=False)
    selected = bpy.data.collections.get(record["source_collection"]) if record["source_collection"] else None
    if selected:
        objects = selected.all_objects
        collections = [selected, *selected.children_recursive]
    else:
        scene = bpy.context.scene
        objects = scene.objects
        collections = scene.collection.children_recursive
    meshes = [obj for obj in objects if obj.type == "MESH"]
    groups = Counter(str(obj.get("group")) for obj in meshes)
    roles = Counter(str(obj.get("role")) for obj in meshes)
    rooms = [obj for obj in meshes if obj.get("room_id")]
    site = [obj for obj in meshes if obj.get("role") == "site" or any("ground" in name.lower() or "site" in name.lower()
            for name in (obj.name, str(obj.get("stable_id", "")), str(obj.get("group", ""))))]
    return {"id": record["part_id"], "scene": bpy.context.scene.name,
            "screens": [{"name": a.name, "objects": len(a.objects)} for a in bpy.data.scenes],
            "collection": selected.name if selected else None,
            "collections": [(col.name, len(col.objects)) for col in collections],
            "types": dict(Counter(obj.type for obj in objects)), "mesh_roles": dict(roles),
            "mesh_groups": dict(groups), "room_count": len(rooms), "room_vertices": sum(len(o.data.vertices) for o in rooms),
            "total_vertices": sum(len(o.data.vertices) for o in meshes),
            "sites": [(o.name, o.get("component_id"), o.get("stable_id"), o.get("role"), len(o.data.vertices),
                       [m.name for m in o.data.materials if m]) for o in site],
            "external_libraries": [library.filepath for library in bpy.data.libraries]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts", nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    records = json.loads((HERE / "地图输入清单.json").read_text(encoding="utf-8"))["detailed"]
    for suffix in args.parts:
        row = inspect(next(record for record in records if record["part_id"].endswith(suffix)))
        print("ASSET_SCAN " + json.dumps(row, ensure_ascii=False), flush=True)
