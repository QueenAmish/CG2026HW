"""Read the visible R14 terrain carriers without editing the frozen scene."""

from pathlib import Path
import sys
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project_r15 import BASE, BASE_SHA, WORK, digest, write


def world_vertices(obj):
    data = np.empty(len(obj.data.vertices)*3, np.float32)
    obj.data.vertices.foreach_get("co", data)
    matrix = np.array(obj.matrix_world, np.float64)
    return data.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]


def main():
    assert digest(BASE) == BASE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(BASE), load_ui=False, use_scripts=False)
    records = {}
    statistics = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.hide_render:
            continue
        attr = obj.data.attributes.get("source_surface_code")
        if attr is None:
            continue
        xyz = world_vertices(obj)
        obj.data.calc_loop_triangles()
        faces = np.empty(len(obj.data.loop_triangles)*3, np.int32)
        obj.data.loop_triangles.foreach_get("vertices", faces)
        faces = faces.reshape(-1, 3)
        parents = np.empty(len(faces), np.int32)
        obj.data.loop_triangles.foreach_get("polygon_index", parents)
        code = np.empty(len(obj.data.polygons), np.int32)
        attr.data.foreach_get("value", code)
        key = f"layer{len(statistics):02d}"
        records[key] = xyz[faces]
        records[key + "_code"] = code[parents]
        statistics.append({"array": key, "object": obj.name, "component_id": obj.get("component_id"),
                           "triangles": len(faces)})
    assert statistics
    WORK.mkdir(exist_ok=True)
    np.savez_compressed(WORK / "R14保存地表.npz", **records)
    write(WORK / "R14保存地表索引.json", {"input": BASE_SHA, "layers": statistics})
    print("R14 terrain", sum(len(v) for k, v in records.items() if not k.endswith("_code")), flush=True)


if __name__ == "__main__":
    main()
