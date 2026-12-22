"""Read the relevant saved R02 scene surfaces in fixed project coordinates."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy


ROOT = Path(__file__).resolve().parent
ACTIVE = "R02 · 东岸与步道接续"
SOURCE = ROOT.parent / "M3-园东湖岸实景02" / "园东湖东岸_岸弯与场地接续02.blend"
SOURCE_SHA = "e95ac68bdbcb702319d0ceacc07a720547e2a9895f73916b96b661acfce4bb30"
WINDOW = (550., -108., 618., -55.)
KEEP_ROLES = {
    "walk_bed", "walk_subgrade", "walk_slab", "walk_reference", "walk_underlay",
    "local_terrain", "local_grade", "seam_terrain", "paving", "shore_wall",
    "shore_cap", "water", "water_connection", "soft_shore_toe",
}
FULL_ROLES = {"local_terrain", "local_grade", "seam_terrain", "walk_reference"}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def extract_row(obj, whole):
    points = [tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]
    obj.data.calc_loop_triangles()
    indexes = []
    x0, y0, x1, y1 = WINDOW
    for triangle in obj.data.loop_triangles:
        v = tuple(triangle.vertices)
        if not whole:
            a, b, c = (points[i] for i in v)
            if max(a[0], b[0], c[0]) < x0 or min(a[0], b[0], c[0]) > x1:
                continue
            if max(a[1], b[1], c[1]) < y0 or min(a[1], b[1], c[1]) > y1:
                continue
        indexes.append([*v, triangle.material_index])
    if not indexes:
        return None
    selected = sorted({i for face in indexes for i in face[:3]})
    compact = {i: j for j, i in enumerate(selected)}
    return {
        "name": obj.name, "source_mesh": obj.get("source_mesh"),
        "feature_id": obj.get("feature_id"), "component_id": obj.get("component_id"),
        "role": obj.get("role"), "part_id": obj.get("part_id"),
        "materials": [m.name if m else None for m in obj.data.materials],
        "vertices": [points[i] for i in selected],
        "faces": [[compact[a], compact[b], compact[c], m] for a, b, c, m in indexes],
    }


def run(source, target):
    source_sha = digest(source)
    if source_sha != SOURCE_SHA:
        raise ValueError(f"冻结 R02 指纹发生变化 {source_sha}")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    after = list(bpy.data.collections[ACTIVE].all_objects)
    terraces = [
        o for o in bpy.context.scene.objects
        if o.type == "MESH" and o.get("part_id", "").endswith("000295")
        and o.get("component_id", "").startswith(("site.south", "site.foundation"))
    ]
    layers = [o for o in after if o.type == "MESH" and o.get("role") in KEEP_ROLES]
    results = []
    for item in layers + terraces:
        row = extract_row(item, item.get("role") in FULL_ROLES)
        if row:
            results.append(row)
    data = {"source_sha256": source_sha, "window_m": WINDOW, "meshes": results}
    with gzip.open(target, "wt", encoding="utf-8", compresslevel=5) as stream:
        json.dump(data, stream, ensure_ascii=False, separators=(",", ":"))
    print(f"Extracted {len(results)} saved R02 surface meshes.", flush=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    run(Path(argv[0]).resolve() if argv else SOURCE, ROOT / "R02保存版局部网格.json.gz")
