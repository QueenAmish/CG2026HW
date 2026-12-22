"""Check the two elevated skylight eaves in the signed 576 building mesh."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
REGISTER = HERE.parent / "建筑" / "完模输入验签.json"
PART = "000010"
GLASS = "roof/raised_ridge_skylight/glass"
DECK = "roof/parapet_roof_and_box/roof"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def saved_bvh(objects):
    vertices = []
    faces = []
    owners = []
    for obj in objects:
        offset = len(vertices)
        vertices.extend(obj.matrix_world @ vert.co for vert in obj.data.vertices)
        for polygon in obj.data.polygons:
            faces.append([offset + index for index in polygon.vertices])
            owners.append(obj["component_id"])
    return BVHTree.FromPolygons(vertices, faces), owners


def main():
    entry = read(REGISTER)[PART]
    path = HERE.parents[1] / entry["model_path"]
    with path.open("rb") as stream:
        sha = file_digest(stream, "sha256").hexdigest()
    if sha != entry["model_sha256"]:
        raise ValueError(f"Signed model no longer matches: {path}")
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    collection = bpy.data.collections[entry["collection"]]
    objects = {obj["component_id"]: obj for obj in collection.all_objects if obj.type == "MESH" and obj.get("role") == "roof"}
    bvh, owners = saved_bvh(objects.values())

    plan = read(path.with_name("campus_input.json"))["frozen_plan"]["coordinates"][0]
    origin = Vector(plan[1])
    east = (Vector(plan[2]) - origin).normalized()
    north = Vector((-east.y, east.x))
    direction = Vector((east.x, east.y, 0))

    def local_xy(point):
        horizontal = point.xy - origin
        return horizontal.dot(east), horizontal.dot(north)

    glass = objects[GLASS]
    glass_xy = [local_xy(glass.matrix_world @ vertex.co) for vertex in glass.data.vertices]
    left, right = min(p[0] for p in glass_xy), max(p[0] for p in glass_xy)
    ymin, ymax = min(p[1] for p in glass_xy), max(p[1] for p in glass_xy)
    deck = objects[DECK]
    deck_top = max((deck.matrix_world @ vertex.co).z for vertex in deck.data.vertices)
    edge_use = Counter(edge for face in glass.data.polygons for edge in face.edge_keys)
    results = []
    for side, edge, outward in (("west", left, -1), ("east", right, 1)):
        for fraction in (.275, .525, .775):
            y = ymin + (ymax - ymin) * fraction
            for height in (.225, .241, .242, .243, .244, .248, .268, .285):
                point = origin + (edge + outward * .25) * east + y * north
                start = Vector((point.x, point.y, deck_top + height))
                _, _, face, _ = bvh.ray_cast(start, -outward * direction, .65)
                results.append({
                    "eave": side,
                    "relative_y": fraction,
                    "height_above_deck_m": height,
                    "start_world_m": [round(value, 6) for value in start],
                    "hit": owners[face] if face is not None else None,
                })
    output = {
        "part_id": entry["part_id"],
        "model_sha256": sha,
        "blender": bpy.app.version_string,
        "deck_top_world_z_m": deck_top,
        "glass_component": GLASS,
        "glass_boundary_edges": sum(count == 1 for count in edge_use.values()),
        "rays": results,
    }
    dst = HERE / "伍舜德图书馆采光顶节点射线.json"
    dst.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Glass boundary edges", output["glass_boundary_edges"], "rays without roof intersection", sum(row["hit"] is None for row in results))


if __name__ == "__main__":
    main()
