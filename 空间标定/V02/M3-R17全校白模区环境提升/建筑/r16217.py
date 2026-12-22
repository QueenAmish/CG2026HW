"""按部件、包围盒、面数和实用槽分配验证 R16.2 饰面对应。"""

from dataclasses import replace
from functools import lru_cache
import json
from pathlib import Path

from mathutils import Vector


CALIBRATION = Path(__file__).resolve().parent / "R16.2对应饰面.json"
PARTS = frozenset(("000002", "000010", "000011", "000037", "000038", "000049", "000274", "000277", "000278", "000287", "000289"))
FAMILY_KIND = {
    "brick": "brick", "masonry": "brick", "fired": "brick",
    "weathered_tile": "tile", "glazed_tile": "glazed", "tile": "tile", "floor_tile": "tile",
    "polished": "tile", "ceramic": "tile", "glaze": "glazed",
    "stone": "stone", "weathered_stone": "granite", "granite": "granite", "limestone": "stone", "veined": "stone",
    "wood": "wood", "wood_rib": "wood", "wood_vertical": "wood", "coated_wood": "wood", "boards": "wood",
    "cloth": "cloth", "carpet": "cloth", "woven": "cloth", "acoustic": "cloth",
    "metal": "metal", "brushed": "metal", "bronze": "bronze", "grooved": "metal",
    "painted_metal": "metal", "coated": "polymer", "coating": "polymer",
    "render": "paint", "paint": "paint", "glass": "r16_glass", "roof": "roof", "asphalt": "roof",
}
RECIPE_KIND = {"mortar": "joint", "textile": "cloth", "coated metal": "metal", "roof membrane": "roof"}
PROTECTED_FAMILIES = {"mirror", "light", "diffuser", "screen", "paper", "foliage", "ground"}


@lru_cache(maxsize=1)
def catalog():
    return json.loads(CALIBRATION.read_text(encoding="utf-8-sig"))


def calibrated_slots(code, obj, occupies):
    if code not in PARTS or obj.hide_render:
        return {}
    data = catalog()
    part_record = data["parts"][code]
    candidates = part_record["components"].get(str(obj.get("component_id", obj.name)), ())
    if not candidates:
        return {}
    extent = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    bounds = [[fn(v[i] for v in extent) for i in range(3)] for fn in (min, max)]
    slot_count = [occupies.get(i, 0) for i in range(len(obj.material_slots))]
    role = str(obj.get("role", ""))
    valid = [row for row in candidates if row["role"] == role and row["faces"] == len(obj.data.polygons) and
             [t[1] for t in row["slots"]] == slot_count and
             max(abs(row["bounds"][n][i] - bounds[n][i]) for n in range(2) for i in range(3)) <= .01]
    if not valid or any(row["slots"] != valid[0]["slots"] for row in valid[1:]):
        return {}
    return {i: (name, data["source_materials"][name], data["recipes"][index] if index is not None else None)
            for i, (name, _, index) in enumerate(valid[0]["slots"]) if name}


def weather_for(code, role, cid, base, exterior, recipe=None):
    if code not in PARTS:
        return base
    info = catalog()["parts"][code]["parameters"]
    contact = recipe[5] if recipe else info["touch"]
    wetness = recipe[3] if recipe else 1.0
    polish = base.polish * (.52 + .48 * contact)
    if recipe and recipe[0].startswith(("grip", "tread")):
        polish = max(polish, .063 * contact)
    moisture = base.moisture
    cutoff = base.ceiling_z
    wall_foot = role in {"wall_base", "plinth", "foundation"} or any(
        name in cid for name in ("lakeside-plinth", "lake.wall-base", "low-socle", "base-of-wall", "plinth-"))
    if exterior and wall_foot and base.kind in {"brick", "stone", "tile", "granite", "paint", "joint"}:
        moisture = max(moisture, .148 * info["damp"] * wetness)
        cutoff = max(cutoff, round(info["foot_reference_z_m"] + .37, 2))
    if code == "000274" and cid.startswith(("wall-south-recessed", "wall-south-return")):
        moisture *= .34
    return replace(base, polish=round(polish, 4), moisture=round(moisture, 4), ceiling_z=cutoff)
