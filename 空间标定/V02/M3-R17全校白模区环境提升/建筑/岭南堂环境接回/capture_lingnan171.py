"""Extract selective R17 ground and entry meshes, and locate saved R16 architectural assets."""

import argparse
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
OLD = STAGE.parent / "M3-R16北湖西岸岭南学院连续景观"
PUBLIC = STAGE / "装配/校园连续地表.blend"
BUILD = STAGE / "建筑/材质库/000038.blend"
OUT = HERE / "读取"
REGIONS = {
    "north": (119., 413.6, 145.3, 429.2),
    "south": (98.0, 316.2, 140.8, 389.),
}
CURRENT_OBJECT = re.compile(r"^site\.|^guardian\.|colonnade|door.*sills|entry|floor.L1", re.I)
OLD_NAMES = re.compile(r"超泉|北门弧阶|北门弧形|北门接地硬铺|北入口弧阶|双狮共用|岭南堂南庭|577北门|北门外院")
GROUND_PREFIX = ("CAMPUS/TERRAIN/", "CAMPUS/PAVE/", "CAMPUS/R05/", "CAMPUS/R17/EXTRA/", "R17/BANK/")


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return json.load(f)
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(file):
    with file.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def visible_bounds(bounds, area):
    if not bounds:
        return False
    lo, hi = bounds
    return lo[0] <= area[2] and hi[0] >= area[0] and lo[1] <= area[3] and hi[1] >= area[1]


def append(path, predicate):
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(path), link=False) as (available, used):
        used.objects = [n for n in available.objects if predicate(n)]
    for obj in used.objects:
        if obj:
            scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return [o for o in used.objects if o and o.type == "MESH"]


def component(o):
    return str(o.get("component_id") or o.get("feature_id") or o.name)


def members(kind, boxes):
    if kind == "public":
        index = read(STAGE / "工作/环境构件索引.json.gz")
        rows = [r for r in index if r["kind"] == "MESH" and r["visible"] and
                (r["id"].startswith(GROUND_PREFIX) or OLD_NAMES.search(r["name"]))]
    else:
        rows = [r for r in read(STAGE / "工作/外观构件索引.json.gz")["000038"] if not r["hidden"] and CURRENT_OBJECT.search(r["id"])]
    return {r["name"] for r in rows if any(visible_bounds(r.get("bounds"), box) for box in boxes)}


def extract(o, box):
    mesh = o.data
    mesh.calc_loop_triangles()
    local = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", local)
    matrix = np.array(o.matrix_world)
    world = local.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]
    triangles = np.empty(len(mesh.loop_triangles) * 3, np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangles)
    tri = world[triangles.reshape(-1, 3)]
    if not len(tri):
        return None
    low, high = np.min(tri, axis=1), np.max(tri, axis=1)
    inside = ((low[:, 0] <= box[2]) & (high[:, 0] >= box[0]) &
              (low[:, 1] <= box[3]) & (high[:, 1] >= box[1]))
    if not inside.any():
        return None
    indices = np.empty(len(mesh.loop_triangles), np.int32)
    mesh.loop_triangles.foreach_get("polygon_index", indices)
    slots = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("material_index", slots)
    sub = slots[indices[inside]]
    ground_codes = np.full(len(sub), -1, np.int32)
    for tag in ("source_surface_code", "surface_code", "r17_source_surface_code", "R09_surface_code"):
        a = mesh.attributes.get(tag)
        if a and a.domain == "FACE" and a.data_type == "INT":
            values = np.empty(len(a.data), np.int32)
            a.data.foreach_get("value", values)
            ground_codes = values[indices[inside]]
            break
    return tri[inside], np.column_stack((indices[inside], sub, ground_codes))


def main(kind, suffix=""):
    OUT.mkdir(exist_ok=True)
    if kind == "old":
        originals = {
            "R16-arc-test": OLD / "建筑/岭南堂入口/工作/577北门独立复验.blend",
            "R16-pool-test": OLD / "建筑/超泉/工作/实际主网裁口样件.blend",
        }
        for label, path in originals.items():
            objects = append(path, OLD_NAMES.search)
            result = [{"id": component(o), "name": o.name, "faces": len(o.data.polygons),
                       "finish": o.get("r16_surface_finish"),
                       "bounds": [np.min(coords,axis=0).tolist(),np.max(coords,axis=0).tolist()],
                       "materials": [s.material.name if s.material else None for s in o.material_slots]}
                      for o in objects
                      if len(coords := np.asarray([list(o.matrix_world @ Vector(c)) for c in o.bound_box]))]
            write(OUT / (label + "-库存.json"), {"file": str(path), "objects": result})
            print(label, [(x["id"], x["name"], x["faces"]) for x in result], flush=True)
            bpy.ops.wm.read_factory_settings(use_empty=True)
        return
    box = REGIONS[kind]
    public = append(PUBLIC, lambda n: n in environment)
    building = append(BUILD, lambda n: n in architecture)
    bank, meta = {}, []
    for feed, objs in (("public", public), ("signed", building)):
        for o in objs:
            captured = extract(o, box)
            if not captured:
                continue
            label = str(len(meta))
            bank[label], bank["slots_" + label] = captured
            xyz = captured[0]
            meta.append({"id": component(o), "name": o.name, "kind": feed, "role": str(o.get("role") or ""), "key": label,
                         "mesh_faces": len(o.data.polygons), "count": len(xyz),
                         "bounds": [np.min(xyz,axis=(0,1)).tolist(),np.max(xyz,axis=(0,1)).tolist()],
                         "materials": [s.material.name if s.material else None for s in o.material_slots]})
    path = OUT / (kind + suffix + "-实网格.npz")
    np.savez_compressed(path, **bank)
    write(OUT / (kind + suffix + "-实网格.json"), {"source_sha": {"public": digest(PUBLIC), "signed": digest(BUILD)},
                                        "bounds_xy": box, "asset_sha256": digest(path), "objects": meta})
    print(kind, len(public), len(building), len(meta), sum(r["count"] for r in meta), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--kind", choices=("north", "south", "old"), required=True)
    cli.add_argument("--derived", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.kind != "old":
        region = REGIONS[args.kind]
        environment = members("public", [region])
        architecture = members("building", [region])
    if args.derived:
        PUBLIC = STAGE / "实景精修/装配/南校园地表与景观.blend"
    main(args.kind, "-派生" if args.derived else "")
