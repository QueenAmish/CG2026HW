"""Read local ground and terrace triangles directly from the saved R01 review scene."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import bpy


R01 = "R01 · 石栏与铺面试配"
BLEND_R01 = "园东湖东岸_石栏与铺面_试配01.blend"
R01_SHA256 = "45e4b2aa655305d8347edf3d2c8e2bfe3792bba56030ee0f1bd024782cdc9a9e"
WINDOW = (548.0, -112.0, 631.0, -48.0)
SITE_PREFIX = (
    "site.south_terrace", "site.south.", "site.foundation",
    "site.entry", "site.ground", "L1.south", "L1.floor",
)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def geometry(obj, window):
    mesh = obj.data
    points = [tuple(obj.matrix_world @ v.co) for v in mesh.vertices]
    mesh.calc_loop_triangles()
    vertices = []
    mapping = {}
    faces = []
    for triangle in mesh.loop_triangles:
        indices = tuple(triangle.vertices)
        if window is not None:
            a, b, c = (points[i] for i in indices)
            x0, y0, x1, y1 = window
            if max(a[0], b[0], c[0]) < x0 or min(a[0], b[0], c[0]) > x1:
                continue
            if max(a[1], b[1], c[1]) < y0 or min(a[1], b[1], c[1]) > y1:
                continue
        row = []
        for index in indices:
            if index not in mapping:
                mapping[index] = len(vertices)
                vertices.append(points[index])
            row.append(mapping[index])
        faces.append([*row, triangle.material_index])
    return vertices, faces


def extract(source, target):
    sha = digest(source)
    if sha != R01_SHA256:
        raise ValueError(f"R01 保存版指纹不符 {sha}")
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    rows = []
    active = {o.name for o in bpy.data.collections[R01].all_objects}
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        feature_id = obj.get("feature_id", "")
        component = obj.get("component_id", "")
        if not feature_id and obj.get("part_id", "").endswith("000295"):
            if not component.startswith(SITE_PREFIX) and obj.get("role") not in {"site", "ground"}:
                continue
        elif obj.name != "组合地表 · revised" and obj.get("role") != "walk_reference" and not feature_id:
            continue
        if feature_id and "EASTBANK-R01/" not in feature_id:
            continue
        if obj.get("role") == "walk_reference" and obj.name not in active:
            continue
        complete = obj.name in active and obj.get("role") in {
            "local_terrain", "walk_reference", "seam_terrain", "water_connection"
        }
        vertices, faces = geometry(obj, None if complete else WINDOW)
        if faces:
            rows.append({
                "name": obj.name, "feature_id": feature_id, "component_id": component,
                "role": obj.get("role"), "part_id": obj.get("part_id"),
                "material_names": [m.name if m else "" for m in obj.data.materials],
                "vertices": vertices, "faces": faces,
            })
    data = {"input_sha256": sha, "window": WINDOW, "objects": rows}
    with gzip.open(target, "wt", encoding="utf-8", compresslevel=5) as stream:
        json.dump(data, stream, ensure_ascii=False, separators=(",", ":"))
    print(f"Read {len(rows)} local mesh objects from {source.name}", flush=True)


if __name__ == "__main__":
    source, target = (Path(value).resolve() for value in sys.argv[sys.argv.index("--") + 1:])
    extract(source, target)
