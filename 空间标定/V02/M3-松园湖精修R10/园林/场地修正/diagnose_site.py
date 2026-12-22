"""Inspect ground, duplicate support surfaces, and the flagged camera rays."""

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "取证暂存" / "初版整合.blend"
GROUND = "R10/SITE/GROUND"
REF_PARTS = {"000274", "000278", "000287"}
ALUMNI_XY = (339.16823322178413, 363.22559430530106)
ALUMNI_YAW = math.radians(20.45)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def coords(obj):
    data = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", data)
    data = data.reshape(-1, 3).astype(np.float64)
    matrix = np.asarray(obj.matrix_world)
    return data @ matrix[:3, :3].T + matrix[:3, 3]


def mesh_bvh(obj, vertices=None):
    xyz = coords(obj) if vertices is None else vertices
    obj.data.calc_loop_triangles()
    faces = np.empty(len(obj.data.loop_triangles) * 3, dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices", faces)
    faces = faces.reshape(-1, 3)
    return BVHTree.FromPolygons(xyz.tolist(), faces.tolist(), all_triangles=True)


def altitude(tree, x, y, z=55.0):
    point, _, _, _ = tree.ray_cast((x, y, z), (0, 0, -1), 100)
    return None if point is None else float(point.z)


def world_from_alumni(u, v):
    c, s = math.cos(ALUMNI_YAW), math.sin(ALUMNI_YAW)
    return (ALUMNI_XY[0] + c * u - s * v, ALUMNI_XY[1] + s * u + c * v)


def camera_ray(scene, name, u, v):
    camera = bpy.data.objects[name]
    corners = camera.data.view_frame(scene=scene)
    x = min(p.x for p in corners) + u * (max(p.x for p in corners) - min(p.x for p in corners))
    y = max(p.y for p in corners) - v * (max(p.y for p in corners) - min(p.y for p in corners))
    return camera.matrix_world.translation, (camera.matrix_world.to_3x3() @ Vector((x, y, corners[0].z))).normalized()


def camera_probes(scene):
    probes = {
        "06_同舟轩西廊": [(285, 286), (328, 279), (370, 271), (428, 265), (485, 265), (522, 259), (260, 280)],
        "13_校友之家展室": [(536, 325), (515, 324), (528, 307), (540, 278), (502, 320), (450, 313)],
        "07_松涛园南弧": [(522, 279), (515, 274), (470, 272), (389, 266), (302, 256), (182, 225), (70, 215)],
    }
    depsgraph = bpy.context.evaluated_depsgraph_get()
    results = {}
    for name, images in probes.items():
        values = []
        for px, py in images:
            origin, direction = camera_ray(scene, name, px / 544, py / 340)
            hit, point, normal, face, obj, _ = scene.ray_cast(depsgraph, origin, direction, distance=180.)
            values.append({"pixel_544x340": [px, py], "obj": None if not hit else obj.name,
                           "id": None if not hit else obj.get("component_id"), "hide_render": None if not hit else obj.hide_render,
                           "value_hit": None if not hit else list(point), "face": None if not hit else face})
        results[name] = values
    return results


def soil_shapes(scene):
    names = {"site-grade", "site-local-adjustment", "site.land_to_shared_edge", GROUND}
    return {obj.get("component_id"): mesh_bvh(obj) for obj in scene.objects if obj.type == "MESH" and obj.get("component_id") in names}


def tree_roots(scene):
    result = []
    for obj in scene.objects:
        if obj.type != "EMPTY" or obj.parent or not obj.get("part_id", "").startswith(("R10-TREES", "R10-UNDERSTORY")):
            continue
        pos = list(obj.matrix_world.translation)
        x, y, _ = pos
        if (317 < x < 365 and 346 < y < 400) or (374 < x < 437 and 290 < y < 327):
            result.append({"id": obj.get("id", obj.get("entity_id", obj.name)), "object": obj.name,
                           "xyz": pos, "role": obj.get("role"), "support": obj.get("support"), "zone": obj.get("zone")})
    return result


def execute():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE), load_ui=False, use_scripts=False)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    nodes = []
    for obj in scene.objects:
        p = obj.get("part_id", "")[-6:]
        cid = obj.get("component_id", "")
        if obj.type != "MESH" or p not in REF_PARTS or not cid:
            continue
        if any(s in cid for s in ("floor", "porch", "stair", "steps", "paving", "paver", "platform", "west-walk", "west-step",
                                  "deck", "south-wall", "site", "slab", "rail", "foundation")):
            xyz = coords(obj)
            nodes.append({"name": obj.name, "id": cid, "part": p, "bounds": np.round([xyz.min(0), xyz.max(0)], 6).tolist(),
                          "vertex_count": len(xyz), "hide_render": obj.hide_render, "room": obj.get("room_id")})
    probes = camera_probes(scene)
    grounds = soil_shapes(scene)
    table = []
    for u in (-12, -10, -8, -5, -3.6, -3.15, -2.1, -.2, 0., 1.2, 7.6, 16.5, 20.):
        for v in (-3, -.12, 1.2, 3, 6.7, 8.19, 9.68, 11.9, 15.0):
            x, y = world_from_alumni(u, v)
            table.append({"uv": [u, v], "world_xy": [x, y], "hits": {cid: altitude(bvh, x, y) for cid, bvh in grounds.items()}})
    results = {"source": SOURCE.name, "objects": nodes, "camera_probes": probes, "alumni_surface": table, "roots": tree_roots(scene)}
    save(HERE / "初版几何诊断.json", results)
    print("Shapes", len(nodes), "supports", list(grounds), "local trees", len(results["roots"]), flush=True)
    for name, result in probes.items():
        print(name, [(row["pixel_544x340"], row["id"], row["value_hit"]) for row in result], flush=True)


if __name__ == "__main__":
    execute()
