"""Extract selected ground components from the saved building libraries."""

from pathlib import Path
import json
import gzip
import sys

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
R04 = ROOT.parent / "M3-全校园环境精修"
SITES = {
    "000011": ["site-ground"],
    "000049": ["local-frozen-land-display-contact-and-entry-transition"],
}


def main():
    records = {}
    for part, ids in SITES.items():
        lib = R04 / "建筑库" / f"{part}.blend"
        with bpy.data.libraries.load(str(lib), link=False) as (_, incoming):
            incoming.collections = [f"Exterior_{part}"]
        collection, = incoming.collections
        bpy.context.scene.collection.children.link(collection)
        bpy.context.view_layer.update()
        targets = {obj.get("component_id"): obj for obj in collection.all_objects if obj.get("component_id") in ids}
        if set(targets) != set(ids):
            raise ValueError(f"场地显示构件无法追溯 {part} {set(ids) - set(targets)}")
        for component, obj in targets.items():
            mesh = obj.data
            mesh.calc_loop_triangles()
            coordinates = [list(obj.matrix_world @ v.co) for v in mesh.vertices]
            mats = [{"name": mat.name, "rgba_linear": list(mat.diffuse_color)} for mat in mesh.materials]
            world_normal = obj.matrix_world.to_3x3().inverted().transposed()
            facing = [(world_normal @ loop.normal).normalized().z for loop in mesh.loop_triangles]
            faces = [[*loop.vertices, loop.material_index] for loop in mesh.loop_triangles]
            records[f"{part}/{component}"] = {
                "part": part, "component": component, "vertices": coordinates, "faces": faces,
                "materials": mats, "normal_z": facing,
            }
            world = [obj.matrix_world @ Vector(q) for q in obj.bound_box]
            bounds = [[round(f(q[i] for q in world), 4) for i in range(3)] for f in (min, max)]
            print(part, component, len(faces), bounds, mats, flush=True)
        bpy.context.scene.collection.children.unlink(collection)
    with gzip.open(ROOT / "邻楼场地保存网格.json.gz", "wt", encoding="utf-8") as out:
        json.dump(records, out, separators=(",", ":"), ensure_ascii=False)


if __name__ == "__main__":
    main()
