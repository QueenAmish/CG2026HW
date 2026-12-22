"""Read the full-height retaining and tread geometry directly from the signed small library."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
BUILDING = STAGE / "实景精修/装配/实网格/000129.blend"


def copy_face_part(obj, row):
    _, _, _, first, count, start_face, face_count, _ = row
    points = np.asarray([(obj.matrix_world @ v.co)[:] for v in obj.data.vertices[first:first + count]])
    obj.data.calc_loop_triangles()
    faces = [tuple(j - first for j in t.vertices) for t in obj.data.loop_triangles
             if start_face <= t.polygon_index < start_face + face_count]
    indices = np.asarray(faces, dtype="i4")
    if not len(indices) or min(indices.ravel()) < 0 or max(indices.ravel()) >= len(points):
        raise ValueError("The packed index no longer addresses whole native pieces")
    return points[indices]


def main():
    c = STAGE / "实景精修/装配/构件定位/000129.json.gz"
    with gzip.open(c, "rt", encoding="utf8") as source:
        widths = json.load(source)["parts"]["R17_Out_000129"]
    subset = {entry[0]: entry for entry in widths if entry[0] in ["lower-entry-landing", "lower-entry-retainer"]}
    with BUILDING.open("rb") as stream:
        fingerprint = file_digest(stream, "sha256").hexdigest()
    expected = json.loads((HERE / "怀士堂下梯分面与通行回读.json").read_text(encoding="utf8"))
    if fingerprint != expected["native_actor_sha256"] or len(subset) != 2:
        raise ValueError("The signed 492 gate or side wall changed")
    checks = {row[2] for row in subset.values()}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    with bpy.data.libraries.load(str(BUILDING), link=False) as (available, selected):
        selected.objects = sorted(checks.intersection(available.objects))
    loaded = {obj.name: obj for obj in selected.objects}
    for obj in loaded.values():
        scene.collection.objects.link(obj)
    scene.view_layers[0].update()
    payload = {key: copy_face_part(loaded[row[2]], row) for key, row in subset.items()}
    np.savez_compressed(HERE / "怀士堂原护壁及踏步完整三角.npz", **payload)
    print("129_signed_walls", {k: len(v) for k, v in payload.items()}, flush=True)


if __name__ == "__main__":
    main()
