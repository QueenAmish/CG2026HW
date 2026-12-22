"""Read the two western and northern entry approaches from the archived R05 scene."""

import argparse
from pathlib import Path
import gzip
import json
import sys

import bpy
from mathutils import Vector
import numpy as np


ROOT = Path(__file__).resolve().parent
R05 = ROOT.parent / "M3-中轴景观道精修R05"
BASE = R05 / "中山大学南校园_全校园环境R05.blend"
sys.path[:0] = [str(R05), str(R05 / "共用")]
from blender_campus_environment import DOWN, PAVING, SURFACE, bounds_from_objects, overlap, read, sha, write
from render_axis import Views


AREAS = {
    "000291": (116., 239., 154., 284.),
    "000129": (3., -145., 54., -101.),
}
NEARBY = {"000291": ("000291", "000047"), "000129": ("000129",)}


def extract_object(obj, points=False):
    mesh = obj.data
    mesh.calc_loop_triangles()
    xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", xyz)
    matrix = np.asarray(obj.matrix_world)
    xyz = xyz.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
    tri = [[*r.vertices, r.material_index] for r in mesh.loop_triangles]
    return {
        "name": obj.name, "component": obj.get("component_id"), "role": obj.get("role"),
        "walk_role": obj.get("walk_role"), "part": obj.get("part_id", "")[-6:],
        "vertices": xyz.tolist(), "faces": tri,
        "materials": [{"name": m.name, "rgba_linear": list(m.diffuse_color)}
                      for m in mesh.materials if m is not None],
    }


def extract():
    bpy.ops.wm.open_mainfile(filepath=str(BASE), load_ui=False, use_scripts=False)
    child = bpy.data.collections["现有白模 · 高精度外观"].children_recursive
    assets = {c.get("part_id", "")[-6:]: c for c in child if c.get("integration_scope") == "exterior"}
    cases = {}
    for part, window in AREAS.items():
        buildings, terrain, slabs = [], [], []
        for sibling in NEARBY[part]:
            for obj in assets[sibling].all_objects:
                if obj.type != "MESH" or not overlap(window, bounds_from_objects([obj])):
                    continue
                token = str(obj.get("component_id", "")).lower()
                role = str(obj.get("role", "")).lower()
                if any(x in token + " " + role for x in ("step", "stair", "staircase", "tread", "landing",
                                                         "ground", "site", "plinth", "threshold", "approach",
                                                         "pav", "forecourt", "base_foot", "entry", "公园", "踏步")):
                    buildings.append(obj)
        for collection in bpy.data.collections[SURFACE].children:
            if overlap(window, collection["bounds_xy"]):
                terrain.extend(o for o in collection.objects if o.type=="MESH")
        for obj in bpy.data.collections[PAVING].objects:
            if obj.type=="MESH" and overlap(window, bounds_from_objects([obj])):
                slabs.append(obj)
        saved = [extract_object(o) for o in buildings]
        cases[part] = {"bounds": list(window), "site_and_entries": saved,
                       "surface_ids": [o.get("feature_id") for o in terrain],
                       "paving": [o.get("feature_id") for o in slabs]}
        print("PART", part, "site and stair components", len(saved), "paving pieces", len(slabs), flush=True)
        for row in saved:
            p = np.asarray(row["vertices"])
            if len(p) and any(w in str(row["component"]) for w in ("west", "front", "north", "ground", "site", "entry", "porch")):
                print(row["component"], row["role"], row["walk_role"], row["name"],
                      np.round(p.min(axis=0), 3).tolist(), np.round(p.max(axis=0), 3).tolist(), flush=True)
    with gzip.open(ROOT / "R05入口保存网格.json.gz", "wt", encoding="utf-8") as out:
        json.dump({"source_blend_sha256": sha(BASE), "cases": cases}, out, ensure_ascii=False, separators=(",", ":"))


def render():
    viewer = Views(R05)
    viewer.vision = ROOT / "预览"
    viewer.vision.mkdir(exist_ok=True)
    for row in read(ROOT / "入口机位.json"):
        viewer.image("R05_" + row["key"], row["camera"], (1360, 880), row["bounds"], False, False, False, True)
    write(viewer.vision / "R05入口基线渲染.json", {"blend_sha256": sha(BASE), "images": viewer.rendered})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["extract", "render"])
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    {"extract": extract, "render": render}[args.action]()
