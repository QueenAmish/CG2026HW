"""Material-only west entrance refinement for SYSU Guangzhou South Campus 348."""

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import sys

import bpy

BUILDINGS = Path(__file__).resolve().parents[1]
if str(BUILDINGS) not in sys.path:
    sys.path.insert(0, str(BUILDINGS))
import shader17


CODE = "000291"
PROFILE = "一教348 · 西廊色彩依据"
ARCHIVE = "archive_west_red"
NEUTRAL = "source_neutral"
PROFILES = (ARCHIVE, NEUTRAL)
PREFIX = "R17 一教348"
ORIGINAL = "r171_348_original_material"
FINISH = "r171_348_recipe"
CONTACT = "R17 · 门坪共面修订"
COLUMNS = "west_open_rectangular_portico_colonnade"
RISERS = "west_gate_stone_risers_and_bearing_landing"
BEARING = "L2_west_portico_bearing_slab"

EXACT = {
    COLUMNS: {"gray": "shaft", "seal": "shaft-joint", "granite": "base"},
    RISERS: {"granite": "stone-tread", "precast": "landing"},
    "west_gate_stone_drip_and_riser_joints": {"gray": "riser-joint"},
    "west_gate_nosings_rails_and_baseplates": {"aluminum": "rail", "metal": "bracket"},
    "west_portico_floor_plinths_beneath_all_four_piers": {"granite": "base"},
    "west_shallow_portico_deep_footing_deck": {"precast": "landing"},
    "west_portico_reinforced_soffit_and_header": {"cream": "fascia", "precast": "soffit"},
    "L1_west_portico_setback_glazed_door_run": {"cream": "covered-wall"},
}
UPPER = re.compile(r"^L3_west_low_310_311_312_front_[0-2](?:$|_)")
DOORS = "L1_west_portico_setback_glazed_door_run_"


@dataclass(frozen=True)
class Finish:
    tint: str
    roughness: float
    color_scale: float
    variation: float
    micro_scale: float
    relief: float
    polish: float = 0.0
    wet_band: float = 0.0
    wet_ceiling: float = 0.0


FINISHES = {
    "shaft-red": Finish("915c4f", .66, 14., .14, 235., .00038, wet_band=.08, wet_ceiling=17.97),
    "shaft-neutral": Finish("a5a099", .66, 14., .12, 235., .00038, wet_band=.08, wet_ceiling=17.97),
    "shaft-joint-red": Finish("9b7b6d", .82, 44., .07, 290., .00026),
    "shaft-joint-neutral": Finish("8c8881", .82, 44., .07, 290., .00026),
    "base": Finish("85827b", .76, 41., .19, 185., .00058, wet_band=.13, wet_ceiling=14.63),
    "stone-tread": Finish("9a9589", .66, 46., .31, 174., .00072, polish=.11, wet_band=.095, wet_ceiling=17.39),
    "landing": Finish("a6a196", .69, 30., .21, 210., .00049, polish=.09),
    "riser-joint": Finish("827e74", .82, 36., .08, 240., .00032),
    "rail": Finish("a6a196", .38, 48., .11, 290., .00012),
    "bracket": Finish("85837c", .46, 60., .09, 230., .00010),
    "fascia": Finish("c5bdae", .58, 16., .08, 222., .00028),
    "soffit": Finish("b9b2a5", .75, 22., .15, 166., .00042),
    "covered-wall": Finish("c9c0ae", .63, 13., .09, 245., .00021),
    "wall": Finish("d2c9b8", .61, 17., .11, 247., .00028),
    "sill": Finish("b8b3a8", .72, 23., .13, 182., .00042),
    "frame": Finish("a39e93", .38, 49., .07, 300., .00010),
    "gasket": Finish("5d5c56", .78, 36., .07, 270., .00011),
}
GLAZING = {"room-glass": (.151, .071), "door-glass": (.183, .055)}


def source(material):
    original = material.get(ORIGINAL)
    if isinstance(original, bpy.types.Material):
        material = original
    base = material.get("r17_source_surface")
    if isinstance(base, bpy.types.Material):
        return base.name
    return material.get("r17_finish_review_source") or material.name


def recipe(component, raw, profile):
    material = EXACT.get(component, {}).get(raw)
    if material in {"shaft", "shaft-joint"}:
        return material + ("-red" if profile == ARCHIVE else "-neutral")
    if material:
        return material
    if UPPER.match(component):
        return {"cream": "wall", "precast": "sill", "aluminum": "frame",
                "seal": "gasket", "glass": "room-glass"}.get(raw)
    if component.startswith(DOORS):
        return {"aluminum": "frame", "seal": "gasket", "glass": "door-glass",
                "door_glass": "door-glass"}.get(raw)
    return None


def targets(scene, profile):
    exterior = bpy.data.collections.get(f"Exterior_{CODE}")
    if exterior is None:
        return [], set(EXACT)
    scene_names = {o.name for o in scene.objects}
    selected = []
    exact_found = set()
    for obj in exterior.all_objects:
        if obj.type != "MESH" or obj.name not in scene_names or obj.hide_render:
            continue
        component = obj.get("component_id") or obj.get("feature_id")
        if not component or not (component in EXACT or UPPER.match(component) or component.startswith(DOORS)):
            continue
        counts = Counter(p.material_index for p in obj.data.polygons)
        for slot_number, slot in enumerate(obj.material_slots):
            if slot.material is None or not counts[slot_number]:
                continue
            raw = source(slot.material)
            name = recipe(component, raw, profile)
            if name:
                selected.append((component, obj, slot_number, raw, name, counts[slot_number]))
                if component in EXACT:
                    exact_found.add(component)
    return sorted(selected, key=lambda row: (row[0], row[1].name, row[2])), set(EXACT) - exact_found


def apply_physically(material, name):
    shader = shader17.surface_node(material)
    if shader is None:
        raise ValueError(f"{material.name} lacks its original Principled surface")
    if name in GLAZING:
        transmission = shader.inputs["Transmission Weight"]
        if transmission.is_linked or transmission.default_value < .55:
            raise ValueError(f"{material.name} lacks the clear glazing from its signed source")
        roughness, coat = GLAZING[name]
        for socket_name, value in (("Roughness", roughness), ("Coat Weight", coat), ("Coat Roughness", .19)):
            socket = shader.inputs[socket_name]
            if not socket.is_linked:
                socket.default_value = value
        return
    f = FINISHES[name]
    group = material.node_tree.nodes.get("R17 Surface Finish")
    if group is None:
        shader17.layer(material, "stone", f.tint, 1., 0., False, 0., 0., (1., 1., 1.))
        group = material.node_tree.nodes.get("R17 Surface Finish")
    settings = {
        "Color Target": shader17.srgba(f.tint), "Color Mix": 1.0,
        "Color Scale": f.color_scale, "Color Variation": f.variation,
        "Micro Scale": f.micro_scale, "Micro Relief m": f.relief,
        "Material Roughness": f.roughness, "Roughness Mix": .92,
        "Moisture": f.wet_band, "Moisture Ceiling Z": f.wet_ceiling,
        "Only Upward": 1.0, "Contact Polish": f.polish,
        "Individual Brick Variation": 0.0,
    }
    for key, value in settings.items():
        group.inputs[key].default_value = value
    material.diffuse_color = settings["Color Target"]


def variant(current, name):
    original = current.get(ORIGINAL)
    if not isinstance(original, bpy.types.Material):
        original = current
    if current.get(FINISH) == name:
        return current
    key = f"{PREFIX} {name} {original.name.rsplit(' ', 1)[-1]}"
    existing = bpy.data.materials.get(key)
    if existing and existing.get(ORIGINAL) == original and existing.get(FINISH) == name:
        return existing
    refined = original.copy()
    refined.name = key
    apply_physically(refined, name)
    refined[ORIGINAL] = original
    refined[FINISH] = name
    return refined


def apply(scene, code):
    if str(code) != CODE:
        return {"code": str(code), "passed": True, "bindings": [], "applicable": False}
    profile = scene.get(PROFILE, ARCHIVE)
    if profile not in PROFILES:
        raise ValueError(f"Unknown 348 west portico profile: {profile}")
    selected, missing = targets(scene, profile)
    if missing or not scene.objects or not any(row[0] == RISERS and row[1].get(CONTACT) for row in selected):
        raise ValueError(f"000291 needs its editable signed model, including the earlier stair fit: {sorted(missing)}")
    prepared = [(obj.material_slots[index], variant(obj.material_slots[index].material, recipe_name))
                for _, obj, index, _, recipe_name, _ in selected]
    for slot, material in prepared:
        slot.link = "OBJECT"
        slot.material = material
    scene[PROFILE] = profile
    return review(scene, code)


def review(scene, code):
    if str(code) != CODE:
        return {"code": str(code), "passed": True, "bindings": [], "applicable": False}
    profile = scene.get(PROFILE, ARCHIVE)
    if profile not in PROFILES:
        return {"code": CODE, "passed": False, "profile": profile, "error": "unknown west portico profile"}
    selected, missing = targets(scene, profile)
    rows, errors = [], []
    for component, obj, index, raw, recipe_name, count in selected:
        slot = obj.material_slots[index]
        effective = slot.material
        if slot.link != "OBJECT" or effective.get(FINISH) != recipe_name or not effective.get(ORIGINAL):
            errors.append([component, index])
        rows.append({"component_id": component, "slot": index, "source": raw, "recipe": recipe_name,
                     "faces": count, "material": effective.name})
    visible_sources = [obj for obj in scene.objects if obj.get("component_id") == RISERS]
    marker = next((obj.get(CONTACT) for obj in visible_sources if obj.get(CONTACT)), None)
    recipes = {row["recipe"] for row in rows}
    required = {"shaft-red" if profile == ARCHIVE else "shaft-neutral", "stone-tread", "soffit", "wall",
                "room-glass", "door-glass", "frame", "riser-joint"}
    return {"code": CODE, "building": "348 第一教学楼", "applicable": True, "profile": profile,
            "color_status": "photo_estimated_undated_chemistry_photo" if profile == ARCHIVE else "inferred_neutral",
            "2026_paint_verified": False, "stair_fit": marker,
            "missing_components": sorted(missing), "missing_recipes": sorted(required - recipes),
            "binding_errors": errors, "objects": len({row["component_id"] for row in rows}),
            "slots": len(rows), "faces": sum(row["faces"] for row in rows), "bindings": rows,
            "passed": bool(rows and marker and not missing and not errors and required <= recipes)}
