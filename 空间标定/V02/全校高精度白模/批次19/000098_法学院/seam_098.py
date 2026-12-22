from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def read_site(file):
    bpy.ops.wm.open_mainfile(filepath=str(file), load_ui=False, use_scripts=False)
    objects = bpy.data.collections["Campus_Model"].all_objects
    vertices, triangles, boundary = [], [], set()
    for obj in objects:
        if obj.get("role") != "site":
            continue
        pos = [obj.matrix_world @ v.co for v in obj.data.vertices]
        shift = len(vertices)
        vertices.extend(pos)
        obj.data.calc_loop_triangles()
        triangles.extend(tuple(i + shift for i in t.vertices) for t in obj.data.loop_triangles)
        counts = Counter(tuple(sorted((a, b))) for p in obj.data.polygons
                         for a, b in zip(p.vertices, list(p.vertices)[1:] + list(p.vertices)[:1]))
        boundary.update(tuple(pos[i]) for edge, count in counts.items() if count == 1 for i in edge)
    return BVHTree.FromPolygons(vertices, triangles, all_triangles=True), sorted(boundary)


if __name__ == "__main__":
    args = [Path(p) for p in sys.argv[sys.argv.index("--") + 1:]]
    own, boundary = read_site(args[0])
    neighbor, _ = read_site(args[1])
    contacts = []
    for x, y, z in boundary:
        nearest, _, _, distance = neighbor.find_nearest(Vector((x, y, z)), .34)
        if nearest is not None:
            horizontal = ((x - nearest.x) ** 2 + (y - nearest.y) ** 2) ** .5
            if horizontal <= .005:
                contacts.append((x, y, z, nearest.z))
    proof = {"matches_within_5mm_xy": len(contacts), "max_vertical_difference_m":
             max((abs(row[2] - row[3]) for row in contacts), default=None), "contacts": contacts}
    args[2].write_text(json.dumps(proof, indent=2) + "\n", encoding="utf8")
    print({key: value for key, value in proof.items() if key != "contacts"})
