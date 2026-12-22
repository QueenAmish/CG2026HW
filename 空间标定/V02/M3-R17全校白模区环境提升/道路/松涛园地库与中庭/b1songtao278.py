"""Clip only the public display mesh lying in Songtaoyuan's signed B1 volume."""

from collections import Counter
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit278 as signed

sys.path.insert(0, str(HERE.parent / "496餐层公共面复核"))
from b1ground496 import compact, polygon_area, rebuild, set_bindings, vec


PLAN = HERE / "松涛园地下区限界.json"
REV = "R171-278-B1-GRADE-01"
TAG = "r171_songtao278_b1_cut"
BACKUP = "r171_songtao278_original_mesh"
LEDGER = "r171_songtao278_application"
PROTECTED = "r171_songtao278_unchanged_heights"
SIDE = "R171/000278/B1-BELOW-GRADE-EDGE"
GROUP = "R17.1 · 松涛园B1埋地裁边"
KEYS = (signed.RECEIVER, signed.ROAD)


def tile(scene, key):
    matches = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and signed.cid(o) == key]
    if len(matches) != 1:
        raise ValueError(f"One active signed tile required: {key}")
    return matches[0]


def bindings(obj):
    return [(slot.link, slot.material) for slot in obj.material_slots]


def mesh_arrays(obj):
    mesh = obj.data
    xyz = vec(mesh.vertices, "co", (len(mesh.vertices), 3), "f4").astype(float)
    matrix = np.asarray(obj.matrix_world, dtype=float)
    xyz_world = xyz @ matrix[:3, :3].T + matrix[:3, 3]
    mesh.calc_loop_triangles()
    tri = vec(mesh.loop_triangles, "vertices", (len(mesh.loop_triangles), 3), "i4")
    parents = vec(mesh.loop_triangles, "polygon_index", len(tri), "i4")
    return xyz, xyz_world, tri, parents


def inside(outline, points):
    px, py = points[:, 0], points[:, 1]
    result = np.zeros(len(points), bool)
    for a, b in zip(outline, np.roll(outline, -1, axis=0), strict=True):
        if abs(b[1] - a[1]) < 1e-12:
            continue
        result ^= ((a[1] > py) != (b[1] > py)) & (px < a[0] + (py - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
    return result


def divide(loop, normal, shift):
    distances = loop[:, :3] @ normal - shift
    keep, leave = [], []
    for i, (vertex, cur) in enumerate(zip(loop, distances, strict=True)):
        before = distances[i - 1]
        if before * cur < -1e-19:
            middle = (loop[i - 1] * cur - vertex * before) / (cur - before)
            keep.append(middle)
            leave.append(middle)
        if cur >= -1e-9:
            keep.append(vertex)
        if cur <= 1e-9:
            leave.append(vertex)
    return compact(keep), compact(leave)


def discard(loop, panes):
    remaining = loop
    fragments = []
    for direction, edge in panes:
        remaining, out = divide(remaining, direction, edge)
        if remaining is None or polygon_area(remaining) < 1e-9:
            return [loop], 0.
        if out is not None and polygon_area(out) > 1e-9:
            fragments.append(out)
    return fragments, polygon_area(remaining)


def bands(plan):
    from_z, to_z = plan["remove_only_in_z_m"]
    vertical = [(np.array((0., 0., 1.)), from_z), (np.array((0., 0., -1.)), -to_z)]
    panes = []
    for cell in np.asarray(plan["cells"]):
        sides = []
        for a, b in zip(cell, np.roll(cell, -1, axis=0), strict=True):
            d = b - a
            direction = np.array((-d[1], d[0], 0.)) / np.linalg.norm(d)
            sides.append((direction, direction[:2] @ a))
        panes.append(sides + vertical)
    return panes, vertical


def mask_and_trim(obj, plan):
    xyz, world, indices, parents = mesh_arrays(obj)
    tris = world[indices]
    outline, cells = np.asarray(plan["outline"]), np.asarray(plan["cells"])
    left, bottom, right, top = plan["clip_bounds_world_xy"]
    zmin, zmax = plan["remove_only_in_z_m"]
    lo, hi = tris.min(axis=1), tris.max(axis=1)
    neighborhood = np.flatnonzero(((hi >= (left, bottom, zmin)) & (lo <= (right, top, zmax))).all(axis=1))
    at = tris[neighborhood]
    in_xy = inside(outline, at.reshape(-1, 3)).reshape(-1, 3).all(axis=1)
    local_lo, local_hi = lo[neighborhood, :2], hi[neighborhood, :2]
    near_subdivision = np.zeros(len(neighborhood), bool)
    for a, b in zip(outline, np.roll(outline, -1, axis=0), strict=True):
        near_subdivision |= ((local_hi >= np.minimum(a, b)) & (local_lo <= np.maximum(a, b))).all(axis=1)
    wholly_xy = in_xy & ~near_subdivision
    entirely = wholly_xy & (lo[neighborhood, 2] >= zmin) & (hi[neighborhood, 2] <= zmax)
    removed = neighborhood[entirely]
    triangle_area = .5 * np.linalg.norm(np.cross(tris[removed, 1] - tris[removed, 0], tris[removed, 2] - tris[removed, 0]), axis=1)
    area = float(triangle_area.sum())
    changed = {int(i): [] for i in removed}
    cones, vertical = bands(plan)
    cell_lo, cell_hi = cells.min(axis=1), cells.max(axis=1)
    for i in np.flatnonzero(~entirely & (near_subdivision | wholly_xy)):
        index = int(neighborhood[i])
        loop = np.column_stack((tris[index], np.eye(3)))
        if wholly_xy[i]:
            cols = [vertical]
        else:
            relevant = ((cell_hi >= local_lo[i]) & (cell_lo <= local_hi[i])).all(axis=1)
            cols = [cones[j] for j in np.flatnonzero(relevant)]
        fragments, subtracted = [loop], 0.
        for boundary in cols:
            remain = []
            for one in fragments:
                outside, removed_area = discard(one, boundary)
                remain.extend(outside)
                subtracted += removed_area
            fragments = remain
            if not fragments:
                break
        if subtracted > 1e-8:
            changed[index] = fragments
            area += subtracted
    tags = obj.data.attributes.get("source_surface_code")
    codes = Counter(tags.data[parents[i]].value if tags is not None else None for i in changed)
    return (xyz, world, indices, parents, changed, codes, area), (lo, hi, tris)


def shoulder_sections(edits, peaks, plan, obj):
    """Intersect saved grade triangles with the actual wall-core edge for the hidden soil sides."""
    lo, hi, tris = peaks
    outline = np.asarray(plan["outline"])
    bottom = plan["foundation_top_z_m"] - .025
    upper = plan["remove_only_in_z_m"][1]
    tags = obj.data.attributes["source_surface_code"].data
    parents = edits[3]
    faces = []
    points = []
    registry = {}
    spans = []
    for p, q in zip(outline, np.roll(outline, -1, axis=0), strict=True):
        candidates = ((hi[:, :2] >= np.minimum(p, q)) & (lo[:, :2] <= np.maximum(p, q))).all(axis=1) & (hi[:, 2] > bottom)
        for i in np.flatnonzero(candidates):
            if tags[parents[i]].value != 0:
                continue
            shape = tris[i]
            matrix = (shape[1:, :2] - shape[:1, :2]).T
            if abs(np.linalg.det(matrix)) < 1.e-10:
                continue
            aa = np.linalg.solve(matrix, p - shape[0, :2])
            bb = np.linalg.solve(matrix, q - p)
            constant, gradient = np.r_[1. - aa.sum(), aa], np.r_[-bb.sum(), bb]
            a, b = 0., 1.
            for start, rate in zip(constant, gradient, strict=True):
                if abs(rate) < 1.e-10:
                    if start < -1e-8:
                        b = -1.
                elif rate > 0:
                    a = max(a, -start / rate)
                else:
                    b = min(b, -start / rate)
            if b - a < 1.e-8:
                continue
            z0, gz = constant @ shape[:, 2], gradient @ shape[:, 2]
            if gz > 1e-10:
                a = max(a, (bottom - z0) / gz)
            elif gz < -1e-10:
                b = min(b, (bottom - z0) / gz)
            elif z0 < bottom + .002:
                continue
            if b - a < 1.e-8 or np.linalg.norm((q - p) * (b - a)) < .0002:
                continue
            x, y = p + (q - p) * a
            xx, yy = p + (q - p) * b
            low, high = min(upper, z0 + a * gz), min(upper, z0 + b * gz)
            row = ((x, y, low), (xx, yy, high), (xx, yy, bottom), (x, y, bottom))
            indices = []
            for vertex in row:
                key = tuple(np.round(vertex, 5))
                if key not in registry:
                    registry[key] = len(points)
                    points.append(tuple(float(c) for c in vertex))
                indices.append(registry[key])
            face = tuple(dict.fromkeys(indices))
            if len(face) > 2:
                faces.append(face)
                spans.append((float(np.linalg.norm((q - p) * (b - a))), float(low), float(high)))
    return points, faces, spans


def add_side(scene, geometry):
    points, faces, spans = geometry
    if not faces:
        raise ValueError("The signed 359 ground needs its below-grade dirt edge")
    group = bpy.data.collections.new(GROUP)
    group[TAG] = REV
    scene.collection.children.link(group)
    mesh = bpy.data.meshes.new("松涛园 · 贴原墙芯的埋地切边")
    mesh.from_pydata(points, [], faces)
    mesh.update()
    material = bpy.data.materials.get("359 松涛园 · 埋地土截面") or bpy.data.materials.new("359 松涛园 · 埋地土截面")
    material.diffuse_color = (.149, .126, .102, 1.)
    material.roughness = .89
    mesh.materials.append(material)
    obj = bpy.data.objects.new(SIDE, mesh)
    group.objects.link(obj)
    obj["component_id"] = SIDE
    obj["geometry_revision"] = REV
    obj["entity_id"] = "SYSU-SC-DRAFT-BLDG-000278"
    obj["part_id"] = "SYSU-SC-DRAFT-PART-000278"
    obj["r171_evidence_state"] = "inferred only where retained earth rises above the registered lower wall"
    obj["r171_source"] = "basement-structure + CAMPUS/TERRAIN/1/1/0"
    return group, {"side_faces": len(faces), "side_length_m": sum(row[0] for row in spans),
                   "side_upper_z_m": [min(min(row[1:]) for row in spans), max(max(row[1:]) for row in spans)]}


def outside_heights(obj, plan):
    # The surveyed exterior routes plus nearby already-signed unrelated plots.
    references = [row[:2] for row in plan["protected_grade_xy"]] + [
        (333.8, 369.3), (339.2, 374.1), (401.7, 377.6), (425.3, 376.5), (463.5, 343.1), (467.2, 331.1),
        (350.6, 311.4), (381.8, 291.7), (427.7, 308.2)]
    return [signed.ray(obj, x, y, 17.) for x, y in references]


def compare_controls(obj, plan):
    result = []
    bottom, ceiling = plan["remove_only_in_z_m"]
    for x, y, z_before in plan["void_controls"]:
        hit = signed.ray(obj, x, y, ceiling)
        if hit is not None and hit["z"] > bottom + .006:
            result.append([x, y, hit["z"], z_before])
    return result


def valid_topology(obj):
    arch = obj.get(BACKUP)
    if arch is None:
        return False
    current = obj.data
    old = vec(arch.vertices, "co", (len(arch.vertices), 3), "f4")
    new = vec(current.vertices, "co", (len(current.vertices), 3), "f4")
    return bool(np.array_equal(old, new[:len(old)]))


def review(scene):
    try:
        obj = tile(scene, signed.RECEIVER)
        if obj.get(TAG) != REV or obj.get(BACKUP) is None:
            return {"passed": False, "error": "The Songtaoyuan volume has not been treated"}
        plan = signed.read(PLAN)
        bad = compare_controls(obj, plan)
        before = list(obj[PROTECTED])
        after = [item["z"] if item is not None else -99. for item in outside_heights(obj, plan)]
        moving = max((abs(a - b) for a, b in zip(before, after, strict=True)), default=0.)
        shells = [o for o in scene.objects if signed.cid(o) == SIDE and not o.hide_render]
        unchanged = valid_topology(obj)
        return {"passed": bool(not bad and moving < .001 and unchanged and len(shells) == 1), "geometry_revision": REV,
                "component": signed.RECEIVER, "unchanged_original_world_vertices": unchanged,
                "tested_interior_public_rays": len(plan["void_controls"]), "remaining_public_inside": bad,
                "exterior_support_controls": len(after), "exterior_maximum_delta_m": moving, "clip": obj[LEDGER].to_dict()}
    except (OSError, ValueError, AttributeError) as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    try:
        scene.view_layers[0].update()
        obj = tile(scene, signed.RECEIVER)
        if obj.get(TAG) == REV:
            return {"changed": 0, **review(scene)}
        if obj.library or obj.data.library:
            raise ValueError("Use a writable local environment before making the signed B1 clip")
        plan = signed.read(PLAN)
        material_refs, first_geo = bindings(obj), obj.data
        baseline = [hit["z"] if hit is not None else -99. for hit in outside_heights(obj, plan)]
        controls = plan["void_controls"][::32]
        for x, y, z in controls:
            evidence = signed.ray(obj, x, y, plan["remove_only_in_z_m"][1])
            if evidence is None or evidence["code"] != 0 or abs(evidence["z"] - z) > .009:
                raise ValueError(f"Current 278 soil at {(x, y)} is incompatible with the signed B1 scene")
        other = tile(scene, signed.ROAD)
        if mask_and_trim(other, plan)[0][4]:
            raise ValueError("The separate public road now enters the 278 basement cut")
        edits, peaks = mask_and_trim(obj, plan)
        if set(edits[5]) != {0}:
            raise ValueError(f"A neighbouring or paved terrain classification reaches the 278 cut: {dict(edits[5])}")
        geometry = shoulder_sections(edits, peaks, plan, obj)
        mesh, notes = rebuild(obj, edits)
        mesh.name = first_geo.name + " · 松涛园B1墙内裁接"
        side, side_notes = add_side(scene, geometry)
        obj[BACKUP] = first_geo
        obj.data = mesh
        set_bindings(obj, material_refs)
        obj[TAG] = REV
        obj[PROTECTED] = baseline
        obj[LEDGER] = notes | side_notes
        scene.view_layers[0].update()
        done = review(scene)
        if not done["passed"]:
            rollback(scene)
        return {"changed": int(done["passed"]), **done}
    except (OSError, ValueError, AttributeError) as error:
        return {"passed": False, "changed": 0, "error": str(error)}


def rollback(scene):
    obj = tile(scene, signed.RECEIVER)
    if obj.get(TAG) != REV:
        return {"passed": True, "restored": 0}
    values = bindings(obj)
    obj.data = obj[BACKUP]
    set_bindings(obj, values)
    for k in (TAG, BACKUP, PROTECTED, LEDGER):
        del obj[k]
    for group in list(scene.collection.children):
        if group.get(TAG) == REV:
            scene.collection.children.unlink(group)
            for item in list(group.objects):
                group.objects.unlink(item)
            if not group.users:
                bpy.data.collections.remove(group)
    scene.view_layers[0].update()
    return {"passed": True, "restored": 1}
