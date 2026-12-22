"""Reversibly remove the public display skin inside the saved 496 basement and court."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit496_ground as known


REV = "R171-496-B1-GRADE-01"
SOURCE_MESH = "r171_496_original_public_mesh"
TAG = "r171_496_public_b1"
REPORT = "r171_496_clip_report"
LATERAL = np.asarray([tuple(known.mounts.U)[:2], tuple(known.mounts.V)[:2]])
ORIGIN = np.asarray(tuple(known.mounts.ORIGIN)[:2])
# Limits sit within the corresponding saved 232mm wall, court wall and stair cheek.
BOXES = (
    (2.08, .28, 11.35, 24.22, 35.02, 14.20),
    (-4.22, 5.08, 11.35, 2.14, 35.02, 14.20),
    (-8.12, 17.68, 11.35, -4.16, 35.02, 14.20),
    (3.91, -5.84, 11.35, 22.99, .30, 14.20),
    (17.13, -10.097, 11.35, 20.33, -5.80, 14.20),
)
ALLOWED_CODES = {0, 76}


def vec(data, field, shape, dtype):
    array = np.empty(shape, dtype)
    data.foreach_get(field, array.ravel())
    return array


def active(scene, needed=known.ID0):
    objects = [obj for obj in scene.objects if obj.type == "MESH" and not obj.hide_render and known.cid(obj) == needed]
    if len(objects) != 1:
        raise ValueError(f"Expected one active saved tile {needed}")
    return objects[0]


def world_arrays(obj):
    mesh = obj.data
    xyz = vec(mesh.vertices, "co", (len(mesh.vertices), 3), "f4").astype(float)
    transform = np.asarray(obj.matrix_world, dtype=float)
    world = xyz @ transform[:3, :3].T + transform[:3, 3]
    local = np.column_stack(((world[:, :2] - ORIGIN) @ LATERAL.T, world[:, 2]))
    mesh.calc_loop_triangles()
    triangles = vec(mesh.loop_triangles, "vertices", (len(mesh.loop_triangles), 3), "i4")
    mesh_faces = vec(mesh.loop_triangles, "polygon_index", len(triangles), "i4")
    return xyz, local, triangles, mesh_faces


def compact(points):
    if not points:
        return None
    distinct = [points[0]]
    for p in points[1:]:
        if np.max(abs(p[:3] - distinct[-1][:3])) > 1e-8:
            distinct.append(p)
    if len(distinct) > 1 and np.max(abs(distinct[0][:3] - distinct[-1][:3])) <= 1e-8:
        distinct.pop()
    return np.asarray(distinct) if len(distinct) > 2 else None


def partition(loop, axis, edge, sign):
    """Split a convex loop by a plane, interpolating the original triangle weights."""
    inside, outside = [], []
    scalars = sign * (loop[:, axis] - edge)
    for i, (a, distance) in enumerate(zip(loop, scalars, strict=True)):
        other = i - 1
        previous = scalars[other]
        if (previous < -1e-10 and distance > 1e-10) or (previous > 1e-10 and distance < -1e-10):
            intersection = (loop[other] * distance - a * previous) / (distance - previous)
            intersection[axis] = edge
            inside.append(intersection)
            outside.append(intersection)
        if distance >= -1e-10:
            inside.append(a)
        if distance <= 1e-10:
            outside.append(a)
    return compact(inside), compact(outside)


def polygon_area(poly):
    if poly is None:
        return 0.
    units = poly[1:, :3] - poly[0, :3]
    return .5 * np.linalg.norm(np.sum(np.cross(units[:-1], units[1:]), axis=0))


def subtract(loop, box):
    remains = loop
    result = []
    for axis in range(3):
        for limit, direction in ((box[axis], 1.), (box[axis + 3], -1.)):
            remains, away = partition(remains, axis, limit, direction)
            if remains is None or polygon_area(remains) < 1e-9:
                return [loop], 0.
            if away is not None and polygon_area(away) > 1e-9:
                result.append(away)
    return result, polygon_area(remains)


def changes(obj):
    xyz, local, indices, mesh_faces = world_arrays(obj)
    points = local[indices]
    lo, hi = points.min(1), points.max(1)
    possible_change = np.zeros(len(indices), bool)
    for box in BOXES:
        possible_change |= ((hi >= box[:3]) & (lo <= box[3:])).all(axis=1)
    changes = {}
    removed_area = 0.
    codes = obj.data.attributes.get("source_surface_code")
    affected_codes = Counter()
    for i in np.flatnonzero(possible_change):
        loop = np.column_stack((points[i], np.identity(3)))
        running, removed = [loop], 0.
        parent = int(mesh_faces[i])
        surface_code = codes.data[parent].value if codes else None
        for section, box in enumerate(BOXES):
            fragments = []
            for part in running:
                keep, area = subtract(part, box)
                if surface_code == 76 and section < 3 and area > 1e-8:
                    raise ValueError("A road-classified face now reaches inside the 496 basement beyond the signed courtyard")
                fragments.extend(keep)
                removed += area
            running = fragments
        if removed <= 1e-8:
            continue
        affected_codes[surface_code] += 1
        changes[i] = running
        removed_area += removed
    return xyz, local, indices, mesh_faces, changes, affected_codes, removed_area


def bindings(obj):
    return [(slot.link, slot.material) for slot in obj.material_slots]


def set_bindings(obj, original):
    for slot, (kind, material) in zip(obj.material_slots, original, strict=True):
        slot.link = kind
        slot.material = material


def rebuild(obj, edits):
    xyz, local, indices, mesh_faces, changed, codes, removed_area = edits
    if not changed or not set(codes) <= ALLOWED_CODES:
        raise ValueError(f"Unrecognized geometry or pavement in the 496 clip: {dict(codes)}")
    src = obj.data
    coords = xyz.tolist()
    known_new = {}
    recently = set(int(mesh_faces[i]) for i in changed)
    order, old_faces, fixed_corners = [], [], []
    source_loops = vec(src.loops, "vertex_index", len(src.loops), "i4")
    starts = vec(src.polygons, "loop_start", len(src.polygons), "i4")
    count = vec(src.polygons, "loop_total", len(src.polygons), "i4")
    starts_ends = starts + count
    for i, (first, last) in enumerate(zip(starts, starts_ends, strict=True)):
        if i not in recently:
            order.append(i)
            old_faces.append(source_loops[first:last].tolist())
            fixed_corners.extend(range(first, last))
    normals = vec(src.corner_normals, "vector", (len(src.loops), 3), "f4") if src.has_custom_normals else None
    extra_normals = []
    corner_indices = vec(src.loop_triangles, "loops", (len(indices), 3), "i4") if normals is not None else None
    for i in np.flatnonzero(np.isin(mesh_faces, tuple(recently))):
        parent = int(mesh_faces[i])
        slots = indices[i]
        candidates = changed.get(i, [np.column_stack((local[slots], np.identity(3)))])
        for poly in candidates:
            for j in range(1, len(poly) - 1):
                picked = poly[[0, j, j + 1]]
                if polygon_area(picked) < 1e-9:
                    continue
                bary = picked[:, 3:]
                result = []
                for fraction in bary:
                    if max(fraction) > 1. - 1e-8:
                        result.append(int(slots[fraction.argmax()]))
                        continue
                    new = fraction @ xyz[slots]
                    key = tuple(np.round(new, 5))
                    if key not in known_new:
                        known_new[key] = len(coords)
                        coords.append(new.tolist())
                    result.append(known_new[key])
                if len(set(result)) != 3:
                    continue
                old_faces.append(result)
                order.append(parent)
                if normals is not None:
                    extra_normals.extend(bary @ normals[corner_indices[i]])
    mesh = bpy.data.meshes.new(src.name + " · 496仅地下餐厅内裁接")
    mesh.from_pydata(coords, [], old_faces)
    for m in src.materials:
        mesh.materials.append(m)
    mesh.update()
    order = np.asarray(order, dtype="i4")
    for original in src.attributes:
        if original.domain != "FACE" or original.name.startswith(".") or original.name in {"material_index", "sharp_face"}:
            continue
        data_types = {"INT": "i4", "FLOAT": "f4", "BOOLEAN": "?"}
        if original.data_type not in data_types:
            raise ValueError(f"Unsupported saved face attribute concerned by 496: {original.name}")
        values = vec(original.data, "value", len(src.polygons), data_types[original.data_type])
        new_attr = mesh.attributes.new(original.name, original.data_type, "FACE")
        new_attr.data.foreach_set("value", values[order])
    mat = vec(src.polygons, "material_index", len(src.polygons), "i4")
    smooth = vec(src.polygons, "use_smooth", len(src.polygons), "?")
    mesh.polygons.foreach_set("material_index", mat[order])
    mesh.polygons.foreach_set("use_smooth", smooth[order])
    if src.uv_layers:
        raise ValueError("New 496 receiver UV channel requires a dedicated transfer")
    if normals is not None:
        mesh.normals_split_custom_set(np.vstack((normals[fixed_corners], extra_normals)).tolist())
    return mesh, {"original_faces": len(src.polygons), "preserved_outside_faces": len(src.polygons) - len(recently),
                  "clipped_faces": len(recently), "clipped_input_triangles": len(changed), "result_faces": len(mesh.polygons),
                  "source_codes_affected": {str(key): amount for key, amount in codes.items()}, "removed_surface_area_m2": round(removed_area, 6)}


def protected(scene, obj):
    floor_entries = [(12.65, v) for v in (43.6, 44.2, 44.75, 45.23, 45.6, 46.02, 47.26)]
    exterior = [(29.65, 22.6), (-11.47, 22.7), (.45, -2.2), (24.95, -7.3), (18.73, -10.19), (18.73, -10.35), (18.73, -11.1)]
    return [(u, v, result["z"] if (result := known.ground_cast(obj, u, v)) else None) for u, v in floor_entries + exterior]


def lights(scene):
    return [dict(id=unit.uid, u_v=unit.center, first=known.scene_cast(scene, *unit.center, unit.underside - .009))
            for unit in known.mounts.interior_layout() if unit.room == known.mounts.B1]


def review(scene):
    try:
        obj = active(scene)
        if obj.get(TAG) != REV or obj.get(SOURCE_MESH) is None:
            return {"passed": False, "error": "496 public clip has not been applied"}
        details = obj[REPORT].to_dict()
        indoor_probes = [(u, v) for u, v in ((5., 8.35), (17.7, 8.35), (17.7, 14.1), (17.7, 20.7),
                       (9., 31.), (-5., 25.), (13.5, .38), (13.5, -.40), (13.5, -4.1), (18.73, -9.5), (18.73, -6.5))]
        collision = [(u, v, result["z"]) for u, v in indoor_probes if (result := known.ground_cast(obj, u, v, 14.18))
                     and result["z"] > 11.37]
        baseline = np.asarray(obj["r171_496_protected_grade"], dtype=float)
        can = protected(scene, obj)
        errors = [abs(float(hit[2]) - float(z)) for hit, z in zip(can, baseline, strict=True) if hit[2] is not None and z > -80.]
        same_shape = not any((hit[2] is None) != (z < -80.) for hit, z in zip(can, baseline, strict=True))
        house = any(c.name == "R17_In_000272" for c in scene.collection.children_recursive)
        results = lights(scene) if house else []
        wrong = [item for item in results if not item["first"] or not item["first"]["id"].startswith("R17/DISPLAY/")
                 or item["first"]["clear_m"] < 1.52]
        return {"passed": not collision and same_shape and max(errors, default=0.) < .002 and not wrong,
                "geometry_revision": REV, "public_component": known.ID0, "clip": details, "unexpected_public_hits": collision,
                "outer_grade_points": len(can), "outer_grade_max_delta_m": max(errors, default=0.),
                "assembled_lights": results, "unsafe_first_hits": wrong}
    except (ValueError, AttributeError) as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    try:
        scene.view_layers[0].update()
        obj = active(scene)
        if obj.get(TAG) == REV:
            return {"changed": 0, **review(scene)}
        if obj.library or obj.data.library:
            raise ValueError("Run the 496 correction in the writable public environment library")
        hits = [known.ground_cast(obj, *unit.center, start=14.00) for unit in known.mounts.interior_layout() if unit.room == known.mounts.B1]
        if len(hits) != 15 or any(hit is None or hit["code"] != 0 or not 12.8 < hit["z"] < 13.85 for hit in hits):
            raise ValueError("The saved 496 basement intrusion controls do not match this environment")
        other = active(scene, known.ID1)
        if changes(other)[4]:
            raise ValueError("The separate vehicle and plaza tile enters the authorised excavation footprint")
        original, refs = obj.data, bindings(obj)
        baseline = [hit[2] if hit[2] is not None else -99. for hit in protected(scene, obj)]
        mesh, details = rebuild(obj, changes(obj))
        obj[SOURCE_MESH] = original
        obj.data = mesh
        set_bindings(obj, refs)
        obj[TAG] = REV
        obj[REPORT] = details
        obj["r171_496_protected_grade"] = baseline
        scene.view_layers[0].update()
        report = review(scene)
        if not report["passed"]:
            rollback(scene)
        return {"changed": int(report["passed"]), **report}
    except (ValueError, AttributeError) as error:
        return {"passed": False, "changed": 0, "error": str(error)}


def rollback(scene):
    obj = active(scene)
    if obj.get(TAG) != REV:
        return {"passed": True, "restored": 0}
    refs = bindings(obj)
    obj.data = obj[SOURCE_MESH]
    set_bindings(obj, refs)
    for key in (TAG, SOURCE_MESH, REPORT, "r171_496_protected_grade"):
        del obj[key]
    scene.view_layers[0].update()
    return {"passed": True, "restored": 1}
