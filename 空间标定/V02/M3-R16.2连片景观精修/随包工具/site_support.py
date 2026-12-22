"""Extracted project helpers. See 同源工具.json for the originating file and checksum."""
import numpy as np
from mathutils.bvhtree import BVHTree

def world_vertices(obj):
    raw = np.empty(len(obj.data.vertices)*3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", raw)
    matrix = np.asarray(obj.matrix_world)
    return raw.reshape(-1, 3).astype(np.float64) @ matrix[:3, :3].T + matrix[:3, 3]

def triangles(obj):
    obj.data.calc_loop_triangles()
    faces = np.empty(3*len(obj.data.loop_triangles), dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices", faces)
    return faces.reshape(-1, 3)

def bvh(xyz, faces):
    return BVHTree.FromPolygons(xyz.tolist(), faces.tolist(), all_triangles=True)

def material_indices(obj, attr):
    values = np.empty(len(obj.data.polygons), dtype=np.int32)
    attr.foreach_get("value", values)
    if len(values) == len(obj.data.loop_triangles):
        return values
    owners = np.empty(len(obj.data.loop_triangles), dtype=np.int32)
    obj.data.loop_triangles.foreach_get("polygon_index", owners)
    return values[owners]
