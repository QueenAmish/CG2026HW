"""Reversible optical finish-only corrections for evidence-confirmed R17 surfaces."""

from hashlib import blake2s
import json
from pathlib import Path
import re

import bpy


REVISION = "R17-饰面复查-2"
PATCH = "r17_finish_review"
SOURCE = "r17_source_surface"
GLAZING = json.loads((Path(__file__).resolve().parent / "玻璃用途.json").read_text(encoding="utf-8"))
DINING_WALL = re.compile(r"^L[12]-(?:road_front|east_end|north_main|return|lake|west_end|south_dining)-\d+-wall$")
DINING_CASEMENT = re.compile(r"^L[12]-(?:road_front|east_end|north_main|return|lake|west_end|south_dining)-\d+-casement-\d+$")
BLACKSTONE_MORTAR = "R17 000091 joint d02a5e912c9"
BLACKSTONE_BRICK = "R17 000091 brick 1261d7ab294"
DINING_MORTAR = "R17 000218 joint 632be14a10e"
DINING_ENTRY = "south-door-open-glazed-pair"
CHEN_BRICK = "R17 000139 brick a45b4ff1199"
TAN_BRICK = "R17 000052 brick d0929b91226"
CHEN_WALL = re.compile(r"^(?:(?:NORTH|EAST)-[12]|WEST-ANNEX-[12]|WEST-RETURN(?:-\d+)+|SOUTH-(?:LOGGIA|ARCHES))$")
DOCUMENTED_MASONRY = {
    "000096": ("280 /alt", "R17 000096 brick 033850174e3", re.compile(r"^L[12]-[SENW]-masonry-wall$")),
    "000098": ("campus-505 /alt", "R17 000098 brick 1de42961c5e",
               re.compile(r"^(?:south|east|west|north)-structural-masonry-with-openings$")),
    "000276": ("388 /alt", "R17 000276 brick 7e1018cfe18",
               re.compile(r"^388-(?:l1-side-\d+|west-(?:return-\d+|middle)-wall|upper-wall-\d+-\d+)(?:-wall)?$")),
}
GLASS_SLOT = re.compile(r"glass|glaz|frost|pane(?:[\W_]|$)|玻璃|磨砂", re.I)
GLASS_PLACEMENT = re.compile(
    r"window|fenestr|glaz|casement|transom|sidelight|opening|facade|curtain.?wall|door|portal|"
    r"rail|balustr|vestibule|canopy|screen|clerestory|skylight|窗|门|玻璃|栏杆|幕墙|雨篷", re.I)
KEEP_SOLID = re.compile(
    r"spandrel|backpan|opaque|louvre|louver|shutter|fake|water|plant|screen[_ -]?off|"
    r"lamp|fixture|reflector|armor|镜|玻璃砖|盲窗|磨花挡板|灯具|水面", re.I)
GLASS_PROFILES = {
    "heritage": ("e0eae6", .19, .91),
    "mid_century": ("e1ece9", .17, .93),
    "research": ("dae7eb", .16, .90),
    "institution": ("dce8ea", .172, .92),
    "hospitality": ("d4e3e9", .152, .83),
    "food_service": ("e5eeed", .153, .96),
    "curtain_a": ("c5dce4", .135, .80),
    "curtain_b": ("cbe0e7", .158, .83),
    "residential": ("d8e6e5", .195, .87),
    "community": ("e0ebe6", .161, .94),
    "museum": ("d3e4e9", .198, .89),
}


def linear(hex_color):
    values = [int(hex_color[i:i + 2], 16) / 255. for i in (0, 2, 4)]
    return (*[x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in values], 1.)


def component(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or "")


def for_code(scene, code, include_hidden=False):
    names = {f"Exterior_{code}", f"Interior_{code}", f"R17_Out_{code}", f"R17_In_{code}"}
    groups = [c for c in bpy.data.collections if c.name in names]
    active = set(scene.objects)
    objects = {o for grp in groups for o in grp.all_objects if o in active}
    if not objects:
        objects = {o for o in active if str(o.get("part_id", "")).endswith("-" + code)}
    return sorted((o for o in objects if o.type == "MESH" and (include_hidden or not o.hide_render)), key=lambda o: o.name)


def physical_surface(m):
    tree = m.node_tree
    if tree:
        out = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
        if out and out.inputs["Surface"].is_linked:
            src = out.inputs["Surface"].links[0].from_node
            if src.type == "BSDF_PRINCIPLED":
                return src
    raise ValueError(f"活跃光学表面不是原 Principled BSDF。{m.name}")


def set_coating(m, color, roughness):
    pbr = physical_surface(m)
    port = pbr.inputs["Base Color"]
    if port.is_linked:
        physical = port.links[0].from_node
        if physical.type != "GROUP" or "Source Color" not in physical.inputs:
            raise ValueError(f"原表面节点不匹配。{m.name}")
        for key in ("Source Color", "Color Target"):
            channel = physical.inputs[key]
            if channel.is_linked:
                raise ValueError(f"原表面带外部色彩连接。{m.name}")
            channel.default_value = color
        physical.inputs["Source Roughness"].default_value = roughness
    else:
        port.default_value = color
        pbr.inputs["Roughness"].default_value = roughness
    m.diffuse_color = color


def set_glass(m, color, roughness, transmission):
    pbr = physical_surface(m)
    if any(pbr.inputs[name].is_linked for name in ("Base Color", "Alpha", "Transmission Weight", "Roughness")):
        raise ValueError(f"留给原着色团队已有光学接线。{m.name}")
    pbr.inputs["Base Color"].default_value = color
    pbr.inputs["Roughness"].default_value = roughness
    pbr.inputs["Transmission Weight"].default_value = transmission
    pbr.inputs["Alpha"].default_value = 1.
    pbr.inputs["IOR"].default_value = 1.47
    pbr.inputs["Metallic"].default_value = 0.
    m.diffuse_color = color
    m.roughness = roughness


def blackstone(cid, m):
    wall = (cid.startswith("BS-E-") and cid.endswith("-wall")) or cid.startswith("BS-O-W")
    detail = cid.startswith("BS-O-D") or cid in {"BS-E-W-trim", "BS-N-piers", "BS-W-entry-parapets"}
    if m.name == "BS / alt" and (wall or detail):
        return ("red-brick-bond", None, BLACKSTONE_BRICK)
    if m.name == BLACKSTONE_MORTAR and wall:
        return ("red-brick-recessed-joint", ("8f8276", .8), None)
    return None


def dining(cid, m):
    if m.name == DINING_MORTAR and DINING_WALL.fullmatch(cid):
        return ("light-exterior-coating", ("d0cfc5", .84), None)
    if DINING_CASEMENT.fullmatch(cid) and m.name == "609 /glass_light":
        return ("clear-outer-casement", ("e5eeef", .145, .96), None)
    if cid == DINING_ENTRY and m.name == "609 /glass_mid":
        return ("clear-entry-pair", ("e5ede9", .115, .97), None)
    return None


def chen(cid, m):
    wall = CHEN_WALL.fullmatch(cid)
    detail = cid in {"NORTH-DETAIL", "NORTH-PORCH-SUPPORT", "SOUTH-ARCHES-OPENINGS", "SOUTH-LOGGIA-OPENINGS", "ROOF-CHIMNEYS"}
    if m.name == "BS / alt" and (wall or detail):
        return ("red-brick-bond", None, CHEN_BRICK)
    if m.name == "R17 000139 joint d02a5e912c9" and wall:
        return ("red-brick-recessed-joint", ("887a6d", .82), None)
    return None


def tan(cid, m):
    wall = re.fullmatch(r"WALL-(?:B1|L1|L2)-[NSEW]", cid)
    detail = cid in {"BAND-N", "BAND-S", "SIGN-PARAPET", "CHIMNEY"}
    if m.name == "BS / alt" and (wall or detail):
        return ("red-brick-bond", None, TAN_BRICK)
    if m.name == "R17 000052 joint d02a5e912c9" and wall:
        return ("red-brick-recessed-joint", ("817265", .81), None)
    return None


RULES = {"000052": tan, "000091": blackstone, "000139": chen, "000218": dining}


def uncalibrated_glass(code, m):
    if m.get("r17_revision") or not GLASS_SLOT.search(m.name) or KEEP_SOLID.search(m.name):
        return False
    tree = m.node_tree
    if tree is None:
        return False
    out = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if not out or not out.inputs["Surface"].is_linked:
        return False
    surface = out.inputs["Surface"].links[0].from_node
    if surface.type != "BSDF_PRINCIPLED":
        return False
    inputs = surface.inputs
    if any(inputs[n].is_linked for n in ("Base Color", "Alpha", "Transmission Weight", "Roughness", "Metallic")):
        return False
    transmission = .27 if code == "000072" and m.name == "357 · glass" else .07
    metallic = .24 if code == "000140" and m.name == "Glass" else .04
    return (inputs["Alpha"].default_value >= .98 and inputs["Transmission Weight"].default_value < transmission
            and inputs["Metallic"].default_value < metallic and inputs["Emission Strength"].default_value < .01)


def general_glass(obj, code, cid, m):
    if code not in GLAZING or not uncalibrated_glass(code, m):
        return None
    role = str(obj.get("role") or "")
    detail = " ".join((cid, role, str(obj.get("room_id", ""))))
    if KEEP_SOLID.search(detail):
        return None
    if re.search(r"exhibit|casework|furniture|equipment|showcase|relic|标本|展柜|家具", role, re.I):
        return None
    anchored = GLASS_PLACEMENT.search(detail) or role.lower() in {"wall", "porch"}
    if not anchored:
        return None
    family = GLAZING[code][0]
    cid_slot = blake2s(m.name.encode("utf8"), digest_size=3).hexdigest()
    prototype = GLASS_PROFILES[family]
    surface_family = physical_surface(m).inputs["Base Color"].default_value
    original_tint = max(surface_family[:3]) - min(surface_family[:3])
    if re.search(r"frost|bath|toilet|lavatory|wc(?:[\W_]|$)|privacy|磨砂|卫生|盥洗", m.name + " " + detail, re.I):
        kind, spec = "frosted-window", ("e0e9e4", .41 if family == "heritage" else .355, .90)
    elif code == "000091" and cid == "BS-E-W-trim" and "glass_mid" in m.name.lower():
        kind, spec = "leaded-transom", ("d6e2dd", .225, .88)
    elif re.search(r"rail|balustr|栏杆", detail, re.I):
        kind, spec = "safety-glass", ("e2eeea", .138, .96)
    elif re.search(r"door|entry|portal|vestibule|门", detail, re.I):
        exterior = any(c.name == f"Exterior_{code}" for c in obj.users_collection)
        kind = "public-entry" if exterior else "interior-door"
        spec = ("e8f0ed", .115, .97) if exterior else ("e3ece8", .164, .94)
    elif re.search(r"matte|satin|压花", m.name, re.I):
        color, rough, trans = prototype
        kind, spec = "soft-reflection", (color, rough + .085, trans + .015)
    elif original_tint > .14:
        kind, spec = "existing-tint", (tuple(surface_family), .175, .92)
    elif any(c.name == f"Interior_{code}" for c in obj.users_collection) and role.lower() != "wall":
        kind, spec = "interior-view", ("e4eee9", .157, .95)
    else:
        kind, spec = family, prototype
    return (f"clear-{kind}-{cid_slot}", spec, None)


def plan_for(obj, code, material):
    if material is None or material.get(PATCH):
        return None
    cid = component(obj)
    authored = RULES.get(code)
    specific = authored(cid, material) if authored else None
    if not specific and code in DOCUMENTED_MASONRY:
        alt, donor, affected = DOCUMENTED_MASONRY[code]
        if material.name == alt and affected.fullmatch(cid):
            return ("red-brick-bond", None, donor)
    return specific or general_glass(obj, code, cid, material)


def copy_surface(material, code, plan):
    label, spec, donor = plan
    name = f"R17 饰面 {code} {label}"
    found = bpy.data.materials.get(name)
    if found is not None:
        if found.get(PATCH) != REVISION or found.get("r17_finish_review_source") != material.name:
            raise ValueError(f"发现重名的光学修订副本。{found.name}")
        return found
    basis = bpy.data.materials.get(donor) if donor else material
    if basis is None:
        raise ValueError(f"原红砖槽未追加。{donor}")
    child = basis.copy()
    child.name = name
    try:
        if donor:
            child[SOURCE] = material
        elif label.startswith("clear-"):
            tint, roughness, transmission = spec
            set_glass(child, linear(tint) if isinstance(tint, str) else tint, roughness, transmission)
        else:
            tint, roughness = spec
            set_coating(child, linear(tint), roughness)
    except Exception:
        bpy.data.materials.remove(child)
        raise
    child[PATCH] = REVISION
    child["r17_finish_review_code"] = code
    child["r17_finish_review_source"] = material.name
    return child


def review(scene, code):
    if code not in RULES and code not in GLAZING:
        return {"passed": True, "code": code, "patched_slots": 0, "remaining_slots": 0, "empty_scope": True}
    old, new = [], []
    for obj in for_code(scene, code):
        cid = component(obj)
        for i, slot in enumerate(obj.material_slots):
            material = slot.material
            if material is None:
                continue
            if material.get(PATCH) == REVISION and material.get("r17_finish_review_code") == code:
                new.append([cid, i, material.name])
            elif plan_for(obj, code, material):
                old.append([cid, i, material.name])
    screened = "唯一未着色 frost 为南侧建筑号牌，实际窗已校准" if code == "000004" and not new and not old else None
    return {"passed": (bool(new) or screened is not None) and not old, "code": code,
            "screened_unchanged": screened, "patched_slots": len(new), "remaining_slots": len(old),
            "applied": new, "pending": old}


def apply(scene, code):
    if code not in RULES and code not in GLAZING:
        return review(scene, code)
    pending = []
    for obj in for_code(scene, code):
        if obj.library or obj.data.library:
            raise RuntimeError("饰面修订应在本地单栋追加后、聚合前执行")
        for i, slot in enumerate(obj.material_slots):
            material = slot.material
            plan = plan_for(obj, code, material)
            if plan:
                pending.append((obj, i, copy_surface(material, code, plan)))
    for obj, i, material in pending:
        # Preserve face material indices while isolating this object's slot.
        slot = obj.material_slots[i]
        slot.link = "OBJECT"
        slot.material = material
    return review(scene, code)
