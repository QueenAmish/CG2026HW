"""Append the verified upper shore connection and southwest landing as one layer."""

from collections import Counter
import json
from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
ASSET = HERE / "西湖桥头实铺增量.blend"
CONTROL = HERE / "桥头保存版控制.json"
GROUP = "R17.1 · 园西湖两端既有步路"
REVISION = "R171-WESTLAKE-APPROACH-R02"
TILE = "CAMPUS/TERRAIN/-2/-2/0"
BODY = "CAMPUS/R17/BRIDGE/WESTLAKE/BODY"
TRAFFIC = "R171/BRIDGE/609/TRAFFIC"
CRAZY_PAVING = "R171/BRIDGE/609/CRAZY-PAVING"
WATER = "R171/609/WESTLAKE/FRONTAGE-WATER"
NORTH = "R171/609/WESTLAKE/NORTH-APPROACH"
SOUTH = "R171/609/WESTLAKE/SOUTH-LANDING"
PARTS = (NORTH, SOUTH)
KINDS = tuple(key + tail for key in PARTS for tail in ("/BED", "/FLAGS"))


def cid(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name)


def ray(obj, xy, z=14.1, up=False):
    inverse = obj.matrix_world.inverted()
    direction = inverse.to_3x3() @ Vector((0., 0., 1. if up else -1.))
    direction.normalize()
    hit, location, normal, index = obj.ray_cast(inverse @ Vector((*xy, z)), direction, distance=4.)
    if not hit:
        return None, None
    return (obj.matrix_world @ location).z, index


def top(objects, xy, z=14.1):
    levels = [level for obj in objects if (level := ray(obj, xy, z=z)[0]) is not None]
    return max(levels) if levels else None


def active_originals(scene):
    scene.view_layers[0].update()
    keys = (TILE, BODY, TRAFFIC, CRAZY_PAVING, WATER)
    matches = {key: [obj for obj in scene.objects if obj.type == "MESH" and cid(obj) == key and not obj.hide_render] for key in keys}
    if any(len(objects) != 1 for objects in matches.values()):
        raise ValueError({key: len(objects) for key, objects in matches.items() if len(objects) != 1})
    return {key: objects[0] for key, objects in matches.items()}


def verify_inputs(models, records):
    original_rail = (models[BODY], models[CRAZY_PAVING], models[TRAFFIC])
    failures = []
    for key, near, far, ground_z in records["bridge"]:
        new_grade, _ = ray(models[TILE], far)
        existing = top(original_rail, near, 14.05)
        if (new_grade is None or abs(new_grade - ground_z) > .012 or existing is None
                or abs(existing - ground_z) > .045):
            failures.append([key, near, far, existing, new_grade, ground_z])
    return failures


def mesh_state(obj):
    edges = Counter(edge for face in obj.data.polygons for edge in face.edge_keys)
    return {"faces": len(obj.data.polygons), "vertices": len(obj.data.vertices),
            "incorrect_edges": sum(count != 2 for count in edges.values()),
            "editable": not (obj.library or obj.data.library),
            "revision_ok": obj.get("geometry_revision") == REVISION,
            "materials": [slot.material.name for slot in obj.material_slots if slot.material]}


def evaluate(scene, records, original):
    failures = verify_inputs(original, records)
    found = {key: [obj for obj in scene.objects if obj.type == "MESH" and cid(obj) == key and not obj.hide_render] for key in KINDS}
    if strange := {key: len(objects) for key, objects in found.items() if len(objects) != 1}:
        return {"passed": False, "missing_or_duplicate": strange}
    models = {key: objects[0] for key, objects in found.items()}
    land = original[TILE]
    walking = {}
    for key, x, y, old_z, supporting_id, slot in records["walk"]:
        xy = x, y
        grade, _ = ray(land, xy)
        bottom, _ = ray(models[key + "/BED"], xy, z=12.14, up=True)
        surface = top((models[key + "/BED"], models[key + "/FLAGS"]), xy)
        if None in (grade, bottom, surface):
            failures.append(["dry_route", key, xy, grade, bottom, surface])
            continue
        uplift, bearing = surface - grade, grade - bottom
        walking.setdefault(key, []).append([uplift, bearing])
        if abs(grade - old_z) > .012 or not -.002 <= uplift <= .022 or not .020 <= bearing <= .047:
            failures.append(["walking_contact", key, xy, grade, bottom, surface, old_z])
    connections = {"bridge": [], "to_existing_shore_walk": []}
    for key, old_xy, new_xy, grade in records["bridge"]:
        existing = top((original[BODY], original[CRAZY_PAVING], original[TRAFFIC]), old_xy, 14.05)
        recovered = top((models[key + "/BED"], models[key + "/FLAGS"]), new_xy)
        gap = None if existing is None or recovered is None else recovered - existing
        connections["bridge"].append([key, old_xy, new_xy, gap])
        if gap is None or abs(gap) > .026:
            failures.append(["bridge_lip", key, old_xy, new_xy, gap])
    for before, after, old_after_z in records["north_exit"]:
        restored = top((models[NORTH + "/BED"], models[NORTH + "/FLAGS"]), before)
        existing, face = ray(land, after)
        material = None if face is None else land.material_slots[land.data.polygons[face].material_index].material
        grade_code = land.data.attributes.get("source_surface_code")
        source_code = grade_code.data[face].value if grade_code is not None and face is not None else None
        drop = None if restored is None or existing is None else existing - restored
        connections["to_existing_shore_walk"].append([before, after, drop, source_code, material.name if material else None])
        if drop is None or abs(drop) > .035 or abs(existing - old_after_z) > .014 or source_code != 142:
            failures.append(["existing_paving", before, after, drop, source_code])
    inspections = {key: mesh_state(obj) for key, obj in models.items()}
    for key, state in inspections.items():
        if state["incorrect_edges"] or not state["editable"] or not state["materials"] or not state["revision_ok"]:
            failures.append(["mesh", key, state])
    support = {key: {"checked": len(pairs), "uplift_minmax_m": [min(x[0] for x in pairs), max(x[0] for x in pairs)],
                     "embedding_minmax_m": [min(x[1] for x in pairs), max(x[1] for x in pairs)]}
               for key, pairs in walking.items()}
    return {"passed": not failures, "geometry_revision": REVISION, "failures": failures, "support": support,
            "abutting_faces": connections, "mesh": inspections}


def review(scene):
    try:
        return evaluate(scene, json.loads(CONTROL.read_text(encoding="utf8")), active_originals(scene))
    except (OSError, ValueError) as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    if any(cid(obj) in KINDS for obj in scene.objects):
        return {"created": 0, **review(scene)}
    try:
        originals = active_originals(scene)
        control = json.loads(CONTROL.read_text(encoding="utf8"))
        preliminary = verify_inputs(originals, control)
        if preliminary:
            return {"passed": False, "created": 0, "failures": preliminary}
        asset = next((group for group in bpy.data.collections if group.get("r171_westwalk") == REVISION), None)
        if asset is None:
            with bpy.data.libraries.load(str(ASSET), link=False) as (available, selected):
                if GROUP not in available.collections:
                    raise ValueError(f"No authored collection {GROUP}")
                selected.collections = [GROUP]
            asset = selected.collections[0]
        scene.collection.children.link(asset)
        result = evaluate(scene, control, originals)
        if not result["passed"]:
            scene.collection.children.unlink(asset)
        return {"created": len(KINDS) if result["passed"] else 0, **result}
    except (OSError, ValueError) as error:
        return {"passed": False, "created": 0, "error": str(error)}


def rollback(scene):
    groups = [group for group in scene.collection.children if group.get("r171_westwalk") in (REVISION, "R171-WESTLAKE-APPROACH-R01")]
    for group in groups:
        scene.collection.children.unlink(group)
    remainder = [cid(obj) for obj in scene.objects if cid(obj) in KINDS]
    return {"passed": not remainder, "removed_collections": len(groups), "remaining": remainder}
