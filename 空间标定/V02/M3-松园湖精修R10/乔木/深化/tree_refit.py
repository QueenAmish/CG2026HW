"""Move the five diagnosed entry plants against the current R10 ground mesh."""

import json
from math import hypot
from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
PLAN = {row["id"]: row for row in json.loads((HERE / "落位修订.json").read_text(encoding="utf-8"))["plants"]}


def saved_ground(scene):
    return next(obj for obj in scene.objects if obj.get("component_id") == "R10/SITE/GROUND")


def ground_level(obj, xy):
    transform = obj.matrix_world
    inverse = transform.inverted()
    down = Vector((0, 0, -1))
    start = inverse @ Vector((*xy, 65.0))
    hit, location, _, index = obj.ray_cast(start, (inverse.to_3x3() @ down).normalized(), distance=130.)
    if not hit:
        raise RuntimeError(f"场地保存网格射线未命中 {xy}")
    material_code = obj.data.attributes.get("source_surface_code")
    return (transform @ location).z, int(material_code.data[index].value) if material_code is not None else None


def refine(scene):
    """Reseat tree origins only and return traceable moves for the assembler."""
    bpy.context.view_layer.update()
    ground = saved_ground(scene)
    staged = []
    for id_, row in PLAN.items():
        root = scene.objects.get(id_)
        if root is None or root.get("entity_id") != id_ or root.type != "EMPTY":
            raise RuntimeError(f"预期树根缺失或标识不一致 {id_}")
        initial = tuple(root.matrix_world.translation)
        x, y = row["xy_m"]
        if hypot(initial[0] - x, initial[1] - y) < .002:
            staged.append((root, initial, initial, None, row))
            continue
        start_x, start_y = row["from_xy_m"]
        if hypot(initial[0] - start_x, initial[1] - start_y) > .015:
            raise RuntimeError(f"树根已在新位置，需先复核 {id_} {initial}")
        z, surface_code = ground_level(ground, (x, y))
        staged.append((root, initial, (x, y, z), surface_code, row))
    updates = []
    for root, before, after, surface_code, row in staged:
        delta = tuple(q - p for p, q in zip(before, after))
        if before != after:
            if root.parent is not None:
                root.location = root.parent.matrix_world.inverted() @ Vector(after)
            else:
                root.location = after
            root["root_z_display"] = after[2]
            root["R10_entry_refit_rule"] = row["reason"]
            root["R10_entry_refit_sources"] = " ".join(row["sources"])
            root["R10_entry_position_status"] = "inferred"
            root["R10_entry_refit_previous_location_m"] = before
        updates.append({"id": root.name, "previous_xyz_m": before, "refitted_xyz_m": after,
                        "delta_xyz_m": delta, "surface_code_at_apply": surface_code,
                        "reason": row["reason"], "sources": row["sources"]})
    bpy.context.view_layer.update()
    return updates
