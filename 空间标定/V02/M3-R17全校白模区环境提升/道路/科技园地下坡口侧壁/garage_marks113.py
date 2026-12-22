"""Shorten only demonstrably unsupported B1 parking paint before batching 000113."""

from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
FRAME = HERE.parents[2] / "全校高精度白模/批次23/000113_中大科技园二期/骨架尺度与坐标.json"
DATA = json.loads(FRAME.read_text(encoding="utf-8"))
ORIGIN = np.array(DATA["world_origin_sw"])
BASIS = np.array((DATA["east_u_dir"], DATA["north_v_dir"]))
B1 = "B1-PARK-FIXTURES"
B2 = "B2-PARK-FIXTURES"
DECKS = {"B1": "B1-STRUCTURAL-SLAB", "B2": "B2-STRUCTURAL-SLAB"}
RAMP = "SITE-INFERRED-GARAGE-RAMPS"
PREVIOUS = "r171_113_untrimmed_marking_mesh"
RECEIPT = "r171_113_marking_lip_controls"


def objects(scene):
    needed = {B1, B2, *DECKS.values(), RAMP}
    found = defaultdict(list)
    for obj in scene.objects:
        key = obj.get("component_id")
        if obj.type == "MESH" and key in needed:
            found[key].append(obj)
    if any(len(found[key]) != 1 for key in needed):
        raise ValueError("The writable, unbatched 000113 must contain both decks, both parking fixtures and the original ramp")
    return {key: found[key][0] for key in needed}


def co(obj, mesh=None):
    mesh = mesh or obj.data
    floats = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", floats.ravel())
    return floats


def local(obj, mesh=None):
    matrix = np.asarray(obj.matrix_world, dtype=float)
    points = co(obj, mesh) @ matrix[:3, :3].T + matrix[:3, 3]
    points[:, :2] = (points[:, :2] - ORIGIN) @ BASIS.T
    return points


def mesh_sha(obj, mesh=None):
    mesh = mesh or obj.data
    digest = sha256(co(obj, mesh).tobytes())
    for rows, name in ((mesh.polygons, "material_index"), (mesh.polygons, "loop_total"), (mesh.loops, "vertex_index")):
        values = np.empty(len(rows), np.int32)
        rows.foreach_get(name, values)
        digest.update(values.tobytes())
    return digest.hexdigest()


def surface(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    return BVHTree.FromPolygons(local(obj), [tuple(tri.vertices) for tri in mesh.loop_triangles], all_triangles=True)


def top(tree, u, v, floor, height=.15):
    p, n, _, _ = tree.ray_cast(Vector((u, v, floor + height)), Vector((0, 0, -1)), 2*height)
    return None if p is None or n.z < .70 else float(p.z)


def groups(mesh):
    roots = list(range(len(mesh.vertices)))

    def root(i):
        while roots[i] != i:
            i = roots[i]
        return i

    for edge in mesh.edges:
        a, b = edge.vertices
        roots[root(b)] = root(a)
    by_root = defaultdict(list)
    for i in range(len(roots)):
        by_root[root(i)].append(i)
    by_face = defaultdict(set)
    for p in mesh.polygons:
        by_face[root(p.vertices[0])].add(p.material_index)
    return [(key, indices, by_face[key]) for key, indices in by_root.items()]


def boundary(tree, u, lo, hi, floor):
    for _ in range(22):
        mid = (lo + hi)*.5
        if top(tree, u, mid, floor) is not None:
            lo = mid
        else:
            hi = mid
    return lo


def controls(mark, deck, ramp, floor, scan_source=None):
    mesh = scan_source or mark.data
    points = local(mark, mesh)
    result = {"white_strips": 0, "supported_strips": 0, "crossing_strips": [], "stops": 0, "unsupported_stops": [], "fixture_groups": 0}
    for _, indices, materials in groups(mesh):
        coords = points[indices]
        lo, hi = coords.min(0), coords.max(0)
        u, v, _ = (lo + hi) *.5
        width, length, height = hi - lo
        names = [mesh.materials[i].name for i in materials if mesh.materials[i]]
        result["fixture_groups"] += 1
        if .033 < width < .042 and 1.0 < length < 3.625 and height < .016 and .004 <= lo[2] - floor < .012:
            if not any("white" in name.casefold() for name in names):
                raise ValueError("The local thin strip no longer has its signed white paint material")
            result["white_strips"] += 1
            near, far = [top(deck, u, v0, floor) for v0 in (lo[1] + .012, hi[1] - .012)]
            if near is not None and far is not None:
                result["supported_strips"] += 1
                continue
            if near is None or far is not None or not (18.5 < u < 39.1 and 15.0 < lo[1] < 15.02 and 18.60 < hi[1] < 18.64 and len(indices) == 8):
                raise ValueError("A different unsupported parking strip lies outside this correction")
            edge = boundary(deck,u,lo[1]+.012,hi[1]-.012,floor)
            if not 17.23 < edge < 17.25:
                raise ValueError("The actual B1 slab lip no longer matches the documented cut")
            far_deck = top(ramp, u, hi[1]-.012, floor, 4.)
            result["crossing_strips"].append({"local_u": float(u), "old_end_v": float(hi[1]), "actual_B1_lip_v": edge,
                 "new_end_v": edge-.0045, "paint_z": float(lo[2]), "ramp_below_old_end_z": far_deck,
                 "end_vertices": [i for i in indices if abs(points[i,1]-hi[1]) < .001]})
        if 1.91 < width < 1.93 and .14 < length < .17 and .10 < height < .12:
            result["stops"] += 1
            footprint = [(uu,vv) for uu in (lo[0]+.017,hi[0]-.017) for vv in (lo[1]+.017,hi[1]-.017)]
            if any(top(deck,uu,vv,floor) is None for uu,vv in footprint):
                result["unsupported_stops"].append(np.round((u,v),6).tolist())
    return result


def audit(scene):
    items = objects(scene)
    ramp = surface(items[RAMP])
    return {label: controls(items[label + "-PARK-FIXTURES"], surface(items[key]), ramp, z)
            for label,key,z in (("B1",DECKS["B1"],10.72),("B2",DECKS["B2"],7.32))}


def review(scene):
    try:
        items = objects(scene)
        fixture = items[B1]
        original = fixture.get(PREVIOUS)
        if original is None:
            return {"passed": False, "error": "The optional 000113 parking paint relief is not installed"}
        check = audit(scene)
        control = json.loads(fixture[RECEIPT])
        old, new = local(fixture, original), local(fixture)
        changed = np.flatnonzero(np.linalg.norm(new-old,axis=1) > .001).tolist()
        endpoints = sorted(i for row in control["strips"] for i in row["end_vertices"])
        fit = all(max(abs(new[i,1]-row["new_end_v"]) for i in row["end_vertices"]) < .0002 for row in control["strips"])
        preserved = all(mesh_sha(items[key]) == value for key,value in control["held_meshes"].items())
        return {"passed": bool(fit and preserved and changed == endpoints and all(not row["crossing_strips"] and not row["unsupported_stops"] for row in check.values())),
                "changed_vertex_indices": changed, "original_vertices_in_confirmation": len(old), "other_component_hashes_held": preserved,
                "fixture_audits": check, "retracted_strips": control["strips"]}
    except (AttributeError, IndexError, KeyError, ValueError, RuntimeError) as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    fixture = None
    try:
        items = objects(scene)
        fixture = items[B1]
        if fixture.get(PREVIOUS) is not None:
            return {"added": 0, **review(scene)}
        if fixture.library or fixture.data.library:
            raise ValueError("The optional paint repair needs the writable unbatched B1 parking fixture")
        current = audit(scene)
        strips = current["B1"]["crossing_strips"]
        if len(strips) != 7 or current["B2"]["crossing_strips"] or any(r["unsupported_stops"] for r in current.values()):
            raise ValueError(f"Parking fixture geometry does not match seven unsupported B1 paint strips: {current}")
        original = fixture.data
        candidate = original.copy()
        candidate.name = original.name + " · 坡口标线收口"
        inverse = np.asarray(fixture.matrix_world.inverted(),dtype=float)
        base = local(fixture)
        for row in strips:
            ends = row["end_vertices"]
            point = base[ends].copy()
            point[:, 1] = row["new_end_v"]
            point[:, :2] = ORIGIN + point[:, :2] @ BASIS
            raw = point @ inverse[:3, :3].T + inverse[:3, 3]
            for i, xyz in zip(ends, raw, strict=True):
                candidate.vertices[i].co = xyz
        fixture[PREVIOUS] = original
        fixture[RECEIPT] = json.dumps({"strips": strips, "held_meshes": {k:mesh_sha(item) for k,item in items.items() if k != B1}})
        fixture.data = candidate
        candidate.update()
        scene.view_layers[0].update()
        result = review(scene)
        if not result["passed"]:
            undo(scene)
        return {"added": int(result["passed"]), **result}
    except (AttributeError, IndexError, KeyError, ValueError, RuntimeError) as error:
        if fixture is not None and fixture.get(PREVIOUS) is not None:
            undo(scene)
        return {"passed": False, "added": 0, "error": str(error)}


def undo(scene):
    original = objects(scene)[B1]
    if (old := original.get(PREVIOUS)) is None:
        return {"passed": True, "removed": 0}
    original.data = old
    del original[PREVIOUS]
    del original[RECEIPT]
    scene.view_layers[0].update()
    return {"passed": True, "removed": 1}
