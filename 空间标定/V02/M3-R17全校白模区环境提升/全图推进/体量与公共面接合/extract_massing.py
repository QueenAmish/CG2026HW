"""Extract only the signed visible massing collection and its actual world meshes."""

from hashlib import file_digest, sha256
import json
from pathlib import Path

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
RECEIPT = STAGE / "实景精修/复核/装配复验/full.json"
ASSEMBLY = STAGE / "实景精修/复核/装配记录/full.json"
INPUT = STAGE / "实景精修/装配/南校园地表与景观.blend"
COLLECTION = "Building_Massing"


def extract_vertices(obj):
    matrix = np.asarray(obj.matrix_world, dtype=np.float64)
    coordinates = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get("co", coordinates.ravel())
    return coordinates @ matrix[:3, :3].T + matrix[:3, 3]


def mesh_record(obj):
    vertices = extract_vertices(obj)
    obj.data.calc_loop_triangles()
    matrix = np.empty((len(obj.data.loop_triangles), 3), np.int32)
    obj.data.loop_triangles.foreach_get("vertices", matrix.ravel())
    fingerprint = sha256(vertices.tobytes() + matrix.tobytes()).hexdigest()
    properties = {key: obj.get(key) for key in obj.keys() if isinstance(obj.get(key), (str, int, bool, float))}
    return {"name": obj.name, "part_id": obj.get("part_id"), "geometry_fingerprint": fingerprint, "source_properties": properties,
            "world_bounds": [vertices.min(0).tolist(), vertices.max(0).tolist()],
            "vertices_world": vertices.tolist(), "triangles": matrix.tolist()}


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    expected = json.loads(RECEIPT.read_text(encoding="utf-8"))
    with INPUT.open("rb") as stream:
        fingerprint = file_digest(stream, "sha256").hexdigest()
    approval = json.loads(ASSEMBLY.read_text(encoding="utf-8"))
    assert expected["passed"] and expected["massing"] == 198 and expected["sha256"] == approval["sha256"]
    assert approval["source"] == fingerprint
    with bpy.data.libraries.load(str(INPUT), link=False) as (available, selected):
        if COLLECTION not in available.collections:
            raise ValueError("Missing the approved context massing collection")
        selected.collections = [COLLECTION]
    root, = selected.collections
    scene.collection.children.link(root)
    scene.view_layers[0].update()
    data = [mesh_record(obj) for obj in root.all_objects if obj.type == "MESH" and not obj.hide_render]
    assert len(data) == len({row["part_id"] for row in data}) == 198 and all(row["part_id"] for row in data)
    data.sort(key=lambda row: row["part_id"])
    target = HERE / "198体量保存网格.json"
    target.write_text(json.dumps({"source_sha256": fingerprint, "source": INPUT.name, "extracted_collection": COLLECTION,
                        "objects": data, "unneeded_linked_assemblies": sum(item.users > 0 for item in bpy.data.libraries)},
                        ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("Signed selected masses", len(data), "vertices", sum(len(q["vertices_world"]) for q in data), flush=True)


if __name__ == "__main__":
    main()
