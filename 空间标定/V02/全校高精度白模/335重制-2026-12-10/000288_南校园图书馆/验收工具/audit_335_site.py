"""Measure saved site grading against the frozen terrain triangles in Blender."""

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def polygon_above_zero(vertices):
    clipped = []
    for start, end in zip(vertices[-1:] + vertices[:-1], vertices):
        if (start.z < 0) != (end.z < 0):
            clipped.append(start.lerp(end, start.z / (start.z - end.z)))
        if end.z >= 0:
            clipped.append(end)
    return clipped


def measure(vertices):
    area = 0.0
    volume = 0.0
    for a, b in zip(vertices[1:], vertices[2:]):
        origin = vertices[0]
        part = abs((a - origin).cross(b - origin).z) * 0.5
        area += part
        volume += part * (origin.z + a.z + b.z) / 3.0
    return area, volume


def audit(folder):
    scene_path = folder / "model.blend"
    with gzip.open(folder / "terrain_input.json.gz", "rt", encoding="utf-8") as terrain_file:
        terrain = json.load(terrain_file)
    reference = BVHTree.FromPolygons(terrain["vertices"], terrain["faces"])
    bpy.ops.wm.open_mainfile(filepath=str(scene_path), load_ui=False, use_scripts=False)
    objects = bpy.data.collections["Campus_Model"].all_objects
    surface = next(obj for obj in objects if obj.get("component_id") == "GROUND-BLEND")
    surface.data.calc_loop_triangles()
    points = [surface.matrix_world @ vertex.co for vertex in surface.data.vertices]
    differences = []
    shared_xy = {}
    for pt in points:
        src = reference.ray_cast(Vector((pt.x, pt.y, 300.0)), Vector((0.0, 0.0, -1.0)))[0]
        if src is None:
            raise ValueError(f"地形补片超出冻结地形 {tuple(pt)}")
        differences.append(Vector((pt.x, pt.y, pt.z - src.z)))
        shared_xy.setdefault((round(pt.x, 4), round(pt.y, 4)), set()).add(round(pt.z, 5))

    footprint = fill = cut = fill_area = cut_area = 0.0
    threshold = 0.002
    for tri in surface.data.loop_triangles:
        shifts = [differences[index] for index in tri.vertices]
        footprint += measure(shifts)[0]
        if max(abs(pt.z) for pt in shifts) < threshold:
            continue
        raised = polygon_above_zero(shifts)
        lowered = polygon_above_zero([Vector((pt.x, pt.y, -pt.z)) for pt in shifts])
        raised_area, raised_volume = measure(raised)
        lowered_area, lowered_volume = measure(lowered)
        fill += raised_volume
        cut += lowered_volume
        fill_area += raised_area
        cut_area += lowered_area

    conflicts = [{"xy_m": xy, "range_m": max(zs) - min(zs), "z_m": sorted(zs)}
                 for xy, zs in shared_xy.items() if max(zs) - min(zs) > 0.03]
    with scene_path.open("rb") as source:
        saved_hash = hashlib.file_digest(source, "sha256").hexdigest()
    high = max(differences, key=lambda pt: pt.z)
    low = min(differences, key=lambda pt: pt.z)
    return {
        "saved_model_sha256": saved_hash,
        "method": "Saved ground triangles against frozen terrain at their vertices. Signed linear volume split at zero; 2 mm unchanged tolerance per triangle.",
        "site_mesh": surface.get("component_id"),
        "triangles": len(surface.data.loop_triangles),
        "vertices": len(points),
        "surface_plan_area_m2": footprint,
        "earthwork": {"fill_m3": fill, "cut_m3": cut, "fill_area_m2": fill_area, "cut_area_m2": cut_area,
                      "maximum_fill_m": high.z, "maximum_cut_m": -low.z,
                      "maximum_fill_xy_m": list(high.xy), "maximum_cut_xy_m": list(low.xy)},
        "multi_height_xy_over_30mm": len(conflicts),
        "multi_height_xy_top10": sorted(conflicts, key=lambda hit: hit["range_m"], reverse=True)[:10],
        "scope": "GROUND-BLEND; distinct steps, paving, retaining elements and plinths are excluded.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("building", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    result = audit(args.building.resolve())
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
