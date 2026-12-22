"""Save a local four-building fixture or reopen the actual R16 white-model candidate."""

import argparse
from pathlib import Path
import json
import sys

import bpy


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from building_r16 import HERE, V02, apply, digest, load, review_final


def write(path, info):
    path.write_text(json.dumps(info, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def fixture(output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "R16 · 岭南学院四楼构件原位独立复验"
    scene.unit_settings.system = "METRIC"
    for unit, row in load(HERE / "完模输入验签.json").items():
        source = V02 / row["model_path"]
        if digest(source) != row["model_sha256"]:
            raise ValueError(f"Approved model changed for {unit}")
        with bpy.data.libraries.load(str(source), link=False) as (available, copy):
            if row["collection"] not in available.collections:
                raise ValueError(f"Missing approved collection for {unit}")
            copy.collections = [row["collection"]]
        group = copy.collections[0]
        scene.collection.children.link(group)
        group.name = f"R16 fixture {unit} Campus_Model"
    bpy.context.view_layer.update()

    def bodies():
        out = {}
        for obj in scene.objects:
            if obj.type == "MESH" and obj.get("component_id") != "site-ground":
                key = (obj["part_id"], obj["component_id"])
                out[key] = (obj.data.as_pointer(), tuple(tuple(row) for row in obj.matrix_world))
        return out

    preserved = bodies()
    implemented = apply(scene)
    repeated = apply(scene)
    assert not repeated["r05_geometry_installed_this_call"]
    assert bodies() == preserved, "An unrelated body mesh or world matrix changed"
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True, relative_remap=False)
    return {"apply": implemented, "repeated_apply": repeated, "unchanged_body_meshes": len(preserved)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--fixture", type=Path)
    inputs.add_argument("--scene", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    installation = None
    path = (args.fixture or args.scene).resolve()
    if args.fixture:
        installation = fixture(path)
    before = digest(path)
    scene = open_scene(path)
    results = review_final(scene)
    after = digest(path)
    assert before == after
    assert all(x["control_points_passed"] and not x["fixture_misses"] for x in results["buildings"].values())
    write(args.output, {"scene": path.name, "scene_sha256": before, "scope": "full scene" if not args.fixture else
                       "four approved buildings and two historic display choices; no final terrain or roads",
                       "installation": installation, **results})
    for part, row in results["buildings"].items():
        print(part, "control", row["max_control_error_m"], "terrain", row["indoor_over_floor_count"],
              "path support", row["route_station_failures"], "clearance", row["clearance_hit_count"], flush=True)


if __name__ == "__main__":
    main()
