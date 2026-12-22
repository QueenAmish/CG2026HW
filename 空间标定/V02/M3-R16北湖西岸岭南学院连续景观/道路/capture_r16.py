"""Read the locked R09 paving and R15 surface ownership without saving either scene."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R09 = V02 / "M3-核心区步行接合R09"
R15 = V02 / "M3-园北路北门滨江衔接R15"
WORK = HERE / "取证暂存"
REGION_BOUNDS = (-54., 313., 173., 540.)
NORTH_BOUNDS = (103., 485., 195., 638.)
SOURCES = {
    "R09": (R09 / "中山大学南校园_全校园环境R09.blend",
            "ee5da2e3c856a352941a8fb85f146f6985798cca50dc60814dff9df57b327338"),
    "R15": (V02 / "M3-R15.2北湖岸线与草地精修/北湖岸线与草地_R15.2.blend",
            "a2d9a43c5fd102dd39242faf280fe86e1b4847a460a2add3f6d3819ad84382b2"),
}
CAMPUS_PAVE = "CAMPUS/PAVE/"
AXIS_PAVE = "CAMPUS/R05/PAVING/"
CODE = "source_surface_code"
HOTEL_SITE = "local-frozen-land-display-contact-and-entry-transition"


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(1)
    return scene


def take(collection, field, count, dtype):
    a = np.empty(count, dtype=dtype)
    collection.foreach_get(field, a)
    return a


def key(o):
    return str(o.get("component_id") or o.get("feature_id") or o.name)


def active(o):
    return o.type == "MESH" and not o.hide_render and any(not c.hide_render for c in o.users_collection)


def world(o, p):
    transform = np.asarray(o.matrix_world, dtype=float)
    return np.asarray(p, dtype=float) @ transform[:3, :3].T + transform[:3, 3]


def object_xyz(o):
    return world(o, take(o.data.vertices, "co", 3 * len(o.data.vertices), np.float32).reshape(-1, 3))


def triangle_indices(o):
    o.data.calc_loop_triangles()
    t = o.data.loop_triangles
    return take(t, "vertices", 3 * len(t), np.int32).reshape(-1, 3), take(t, "polygon_index", len(t), np.int32)


def overlap(p, rect=REGION_BOUNDS):
    a, b = p[..., :2].min(axis=-2), p[..., :2].max(axis=-2)
    return (a[..., 0] < rect[2]) & (a[..., 1] < rect[3]) & (b[..., 0] > rect[0]) & (b[..., 1] > rect[1])


def ground_role(stage, o):
    id_ = key(o)
    if stage in {"R15", "R15北向"}:
        if CODE in o.data.attributes:
            return "ground"
        if stage=="R15北向" and (id_.endswith(HOTEL_SITE) or o.name.startswith(HOTEL_SITE)):
            return "ground"
        if CAMPUS_PAVE in str(o.get("feature_id", "")) or id_.startswith("R15/ROAD/R09-PAVING/"):
            return "pavers"
        return None
    if str(o.get("feature_id", "")).startswith((CAMPUS_PAVE, AXIS_PAVE)):
        return "pavers"
    if o.name.startswith(("校园连续地表", "校园组合地表")):
        return "ground"
    return None


def capture(stage):
    north=stage=="R15北向"
    scene_path, sha = SOURCES["R15" if north else stage]
    rect=NORTH_BOUNDS if north else REGION_BOUNDS
    if digest(scene_path) != sha:
        raise ValueError(f"{stage} 锁定保存件指纹不符")
    scene = load(scene_path)
    arrays, rows = {}, []
    for o in scene.objects:
        if not active(o):
            continue
        role = ground_role(stage, o)
        if not role or not overlap(world(o, o.bound_box),rect):
            continue
        verts = object_xyz(o)
        faces, parents = triangle_indices(o)
        subset = overlap(verts[faces],rect)
        if not subset.any():
            continue
        # For closed road blocks keep the complete edge graph for filter-by-unit.
        keep = slice(None) if role == "pavers" else subset
        faces, parents = faces[keep], parents[keep]
        used, inv = np.unique(faces.ravel(), return_inverse=True)
        prefix = f"obj{len(rows):02d}"
        attr = o.data.attributes.get(CODE)
        code = take(attr.data, "value", len(o.data.polygons), np.int32) if attr else None
        arrays[prefix + "_v"] = verts[used]
        arrays[prefix + "_f"] = inv.reshape(-1, 3).astype(np.int32)
        arrays[prefix + "_a"] = (code if code is not None else
                                 take(o.data.polygons, "material_index", len(o.data.polygons), np.int32))[parents]
        rows.append({"key": key(o), "feature_id": str(o.get("feature_id", "")), "role": role,
                     "array_prefix": prefix, "attribute": CODE if code is not None else "material_index",
                     "name": o.name, "material_names": [m.name if m else None for m in o.data.materials],
                     "triangles": len(faces), "vertices": len(used),
                     "bounds_m": [verts[used].min(axis=0).tolist(), verts[used].max(axis=0).tolist()]})
    WORK.mkdir(exist_ok=True)
    np.savez_compressed(WORK / (stage + "道路保存网格.npz"), **arrays)
    write(WORK / (stage + "道路地表索引.json"), {"source_sha256": sha, "objects": rows})
    print("R16 SAVED ROAD INPUT", stage, [(r["key"], r["role"], r["triangles"]) for r in rows], flush=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", nargs="*", choices=[*SOURCES,"R15北向"])
    opts = parser.parse_args(args)
    for stage in opts.stage or list(SOURCES):
        capture(stage)


if __name__ == "__main__":
    main()
