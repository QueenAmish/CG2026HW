"""Finish the three R10 buildings using their saved geometry and material slots.

Call apply_materials with local Blender objects indexed by six-digit part ID.
Geometry, placement and existing texture coordinates are retained. The module
adds a metre-scaled texture coordinate layer and only replaces finish slots.
"""

from collections import Counter
import json
import math
from pathlib import Path
import re

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
PALETTES = json.loads((HERE / "饰面参数.json").read_text(encoding="utf-8"))
BUILDING_NO = {"000287": "386", "000274": "371", "000278": "359"}
UV_LAYER = "R10 Surface Metres"
NORMAL_PATH = HERE / "贴图" / "fired_clay_normal.png"
MATERIAL_PREFIX = "R10 Building"
SCENE_SURFACES = {"site.lake_surface_near_386", "site.lakeshore_transition"}
SUPPORTED_OBJECTS = {"MESH", "FONT", "CURVE", "SURFACE"}

# These frequencies operate on metres. Each height is a maximum shader relief
# amplitude in metres; neither bump nor the normal map alter the saved mesh.
#                      fine   broad   depth      rough band    coat   metal
PROFILES = {
    "brick":          (205.0, 5.0,    0.00130,   0.12,         0.00,  0.00),
    "fired":          (215.0, 4.4,    0.00150,   0.15,         0.00,  0.00),
    "weathered_tile": (170.0, 7.5,    0.00078,   0.19,         0.00,  0.00),
    "glazed_tile":    (168.0, 9.3,    0.00014,   0.16,         0.24,  0.00),
    "render":         (260.0, 3.5,    0.00029,   0.11,         0.00,  0.00),
    "granite":        (310.0, 5.5,    0.00039,   0.14,         0.04,  0.00),
    "limestone":      (260.0, 8.0,    0.00050,   0.11,         0.00,  0.00),
    "floor_tile":     (290.0, 12.0,   0.00018,   0.105,        0.05,  0.00),
    "asphalt":        (135.0, 2.6,    0.00180,   0.13,         0.00,  0.00),
    "painted_metal":  (680.0, 9.0,    0.00007,   0.10,         0.13,  0.08),
    "brushed":        (680.0, 8.0,    0.00007,   0.13,         0.03,  0.86),
    "grooved":        (405.0, 8.0,    0.00011,   0.14,         0.06,  0.78),
    "wood":           (370.0, 8.0,    0.00018,   0.13,         0.16,  0.00),
    "wood_vertical":  (370.0, 8.0,    0.00018,   0.13,         0.16,  0.00),
    "coated_wood":    (370.0, 8.0,    0.00018,   0.13,         0.14,  0.00),
    "boards":         (370.0, 5.5,    0.00018,   0.13,         0.08,  0.00),
    "coating":        (355.0, 8.0,    0.000085,  0.10,         0.06,  0.00),
    "ceramic":        (465.0, 8.0,    0.000040,  0.08,         0.25,  0.00),
    "acoustic":       (220.0, 6.0,    0.00047,   0.11,         0.00,  0.00),
    "cloth":          (420.0, 7.0,    0.00015,   0.10,         0.00,  0.00),
    "woven":          (370.0, 7.0,    0.00026,   0.12,         0.03,  0.00),
    "carpet":         (325.0, 7.0,    0.00045,   0.11,         0.00,  0.00),
    "paper":          (570.0, 9.0,    0.000080,  0.09,         0.00,  0.00),
    "ground":         (110.0, 2.7,    0.0032,    0.14,         0.00,  0.00),
    "foliage":        (215.0, 8.0,    0.00012,   0.13,         0.04,  0.00),
    "light":          (515.0, 9.0,    0.000045,  0.08,         0.00,  0.00),
}
MAPPED_NORMAL = {"brick", "fired", "weathered_tile"}
TIMBER = {"wood", "wood_vertical", "coated_wood", "boards"}
BRUSHED = {"brushed", "grooved"}
METER_UV = MAPPED_NORMAL | TIMBER | BRUSHED | {"floor_tile", "woven"}

STABLE_SUFFIX = re.compile(r"\.\d{3,}$")

# Coordinate axes of the original models in the campus coordinate system.
ROTATIONS = {"000287": -9.82671, "000274": 20.45, "000278": 0.0}
SOUTH_CURVE = np.asarray((
    (360.00, 319.85), (366.30, 312.30), (372.90, 308.63), (379.40, 305.71),
    (386.30, 303.52), (393.60, 302.07), (400.80, 301.68), (407.90, 302.30),
    (414.60, 304.12), (422.10, 307.55), (428.90, 312.00), (435.10, 317.10),
    (442.00, 325.40),
), dtype=np.float32)

SHANSI_SLOTS = {
    "brick": "terracotta", "brick_dark": "terracotta_dark", "trim": "painted_trim",
    "stone": "sills", "steel": "steel", "frame": "dark_frame", "glass": "glass",
    "roof": "roof", "floor": "interior_floor", "ground": "court_ground",
    "paving": "path", "plaster": "plaster", "ceiling": "ceiling",
    "case": "table_wood", "fabric": "class_seating", "foam": "class_seating",
    "board": "whiteboard", "screen": "screen", "light": "light",
}
ALUMNI_SLOTS = {
    "brick": "brick", "brick_light": "brick_light", "mortar": "mortar",
    "stone": "stone", "tile": "tile", "tile_light": "tile_light",
    "wood": "joinery", "wood_high": "table", "structure": "roof_timber",
    "metal": "stainless", "hardware": "dark_fittings", "glass": "glass",
    "plaster": "plaster", "floor": "interior_floor", "paper": "paper",
    "upholstery": "soft",
}
SONGTAO_SLOTS = {
    "shell": "brick", "pilaster": "pier_brick", "stone": "stone", "rock": "steps",
    "roof": "roof", "roof_light": "roof_light", "glass": "glass",
    "frame": "green_frame", "skylight": "skylight", "skylight_frame": "skylight_frame",
    "opal": "light", "slab": "main_floor", "paver": "paver", "accent": "accent",
    "interior": "interior", "rail_glass": "rail_glass", "metal": "trim_metal",
    "casework": "casework", "wood": "wood", "soft": "soft", "woven": "woven",
    "dark": "rubber", "soil": "ground", "green": "green",
    "kitchen": "kitchen", "tray": "tray", "piano_case": "piano",
    "boothback": "boothback", "upholstery_piping": "piping",
    "table_linen": "table_linen", "turntable_glass": "turntable_glass",
}


def _rgb(value):
    def linear(n):
        channel = int(n, 16) / 255
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
    return (*(linear(value[i:i + 2]) for i in (0, 2, 4)), 1.0)


def _input(nodes, value, socket):
    if isinstance(value, bpy.types.NodeSocket):
        nodes.links.new(value, socket)
    else:
        socket.default_value = value


def _node(nodes, kind, label, xy):
    node = nodes.nodes.new(kind)
    node.label = label
    node.location = xy
    return node


def _noise(nodes, vector, frequency, detail, label, xy):
    node = _node(nodes, "ShaderNodeTexNoise", label, xy)
    _input(nodes, vector, node.inputs["Vector"])
    node.inputs["Scale"].default_value = frequency
    node.inputs["Detail"].default_value = detail
    node.inputs["Roughness"].default_value = 0.58
    return node.outputs["Fac"]


def _color(nodes, factor, dark, bright, label, xy):
    node = _node(nodes, "ShaderNodeMixRGB", label, xy)
    _input(nodes, factor, node.inputs[0])
    _input(nodes, dark, node.inputs[1])
    _input(nodes, bright, node.inputs[2])
    return node.outputs[0]


def _number(nodes, operation, a, b, label, xy):
    node = _node(nodes, "ShaderNodeMath", label, xy)
    node.operation = operation
    _input(nodes, a, node.inputs[0])
    _input(nodes, b, node.inputs[1])
    return node.outputs[0]


def _range(nodes, socket, low, high, label, xy, input_low=0.0, input_high=1.0):
    node = _node(nodes, "ShaderNodeMapRange", label, xy)
    node.clamp = True
    _input(nodes, socket, node.inputs["Value"])
    node.inputs["From Min"].default_value = input_low
    node.inputs["From Max"].default_value = input_high
    node.inputs["To Min"].default_value = low
    node.inputs["To Max"].default_value = high
    return node.outputs[0]


def _scaled(nodes, vector, scales, label, xy):
    node = _node(nodes, "ShaderNodeVectorMath", label, xy)
    node.operation = "MULTIPLY"
    _input(nodes, vector, node.inputs[0])
    node.inputs[1].default_value = scales
    return node.outputs["Vector"]


def _bump(nodes, relief, height, inherited, label, xy, strength=0.60):
    node = _node(nodes, "ShaderNodeBump", label, xy)
    node.inputs["Strength"].default_value = strength
    node.inputs["Distance"].default_value = relief
    _input(nodes, height, node.inputs["Height"])
    if inherited is not None:
        _input(nodes, inherited, node.inputs["Normal"])
    return node.outputs["Normal"]


def _mapped_normal(nodes, uv, family):
    image = bpy.data.images.load(str(NORMAL_PATH), check_existing=True)
    image.colorspace_settings.name = "Non-Color"
    if not image.packed_file:
        image.pack()
    metres = _scaled(nodes, uv, (1 / .36, 1 / .36, 1), "0.36 m normal repeat", (-1120, -455))
    texture = _node(nodes, "ShaderNodeTexImage", "Original fired-clay tangent normal", (-900, -455))
    texture.image = image
    texture.interpolation = "Linear"
    _input(nodes, metres, texture.inputs["Vector"])
    node = _node(nodes, "ShaderNodeNormalMap", "OpenGL tangent normal", (-660, -455))
    node.uv_map = UV_LAYER
    node.inputs["Strength"].default_value = 0.43 if family != "weathered_tile" else 0.28
    _input(nodes, texture.outputs["Color"], node.inputs["Color"])
    return node.outputs["Normal"]


def _brick_or_floor(nodes, uv, color, normal, family, detail):
    width, height, gap, grout = detail
    brick = _node(nodes, "ShaderNodeTexBrick", "Bed and joints in metres", (-1080, 320))
    brick.offset = 0.5 if family == "brick" else 0.0
    brick.offset_frequency = 2
    _input(nodes, uv, brick.inputs["Vector"])
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = width
    brick.inputs["Row Height"].default_value = height
    brick.inputs["Mortar Size"].default_value = gap
    brick.inputs["Mortar Smooth"].default_value = gap * 0.25
    brick.inputs["Color1"].default_value = (0.74, 0.74, 0.74, 1)
    brick.inputs["Color2"].default_value = (1, 1, 1, 1)
    brick.inputs["Mortar"].default_value = (1, 1, 1, 1)
    shade = _node(nodes, "ShaderNodeMixRGB", "Course-to-course variation", (-485, 355))
    shade.blend_type = "MULTIPLY"
    shade.inputs[0].default_value = 0.52 if family == "brick" else 0.32
    _input(nodes, color, shade.inputs[1])
    _input(nodes, brick.outputs["Color"], shade.inputs[2])
    color = _color(nodes, brick.outputs["Fac"], shade.outputs[0], _rgb(grout),
                   "Grout and mortar", (-255, 365))
    solid = _number(nodes, "SUBTRACT", 1.0, brick.outputs["Fac"], "Recessed joints", (-520, -216))
    relief = 0.00145 if family == "brick" else 0.00062
    normal = _bump(nodes, relief, solid, normal, "Masonry joint profile", (-221, -130), .67)
    return color, normal


def _wave(nodes, uv, axis, metres, label, xy):
    node = _node(nodes, "ShaderNodeTexWave", label, xy)
    node.wave_type = "BANDS"
    node.bands_direction = axis
    node.inputs["Scale"].default_value = (2 * math.pi / 20) / metres
    _input(nodes, uv, node.inputs["Vector"])
    return node.outputs["Fac"]


def _surface(nodes, shader, material, family, dark, light, roughness, parameters):
    fine_hz, broad_hz, relief, rough_band, coat, metallic = PROFILES[family]
    world = _node(nodes, "ShaderNodeNewGeometry", "Metre-scale position", (-1550, 30)).outputs["Position"]
    uv = None
    if family in METER_UV:
        mapping = _node(nodes, "ShaderNodeUVMap", "Per face texture coordinates", (-1550, 340))
        mapping.uv_map = UV_LAYER
        uv = mapping.outputs["UV"]
    coords = world
    if family in TIMBER:
        axes = (38, 1, 1) if family == "wood_vertical" else (1, 38, 1)
        coords = _scaled(nodes, uv, axes, "Elongated grain", (-1335, 55))
    elif family in BRUSHED:
        coords = _scaled(nodes, uv, (0.4, 18, 1), "Brushing direction", (-1335, 55))
    coarse = _noise(nodes, coords, broad_hz, 3.0, "Natural colour variation", (-1075, 23))
    fine = _noise(nodes, coords, fine_hz, 2.0, "Surface microstructure", (-1080, -210))
    mix = _number(nodes, "MULTIPLY_ADD", fine, 0.76, "Fine variation", (-790, 135))
    mix.node.inputs[2].default_value = 0.07
    mix = _color(nodes, .42, coarse, mix, "Fine and broad variation", (-590, 122))
    color = _color(nodes, mix, dark, light, "Surface reflectance", (-365, 138))
    if family == "fired":
        axes = _node(nodes, "ShaderNodeSeparateXYZ", "Height above the historic base", (-1075, 820))
        _input(nodes, world, axes.inputs[0])
        foot = _range(nodes, axes.outputs["Z"], .63, 0.0, "Wall foot ageing", (-845, 820), 9.55, 10.42)
        diffuse = _number(nodes, "MULTIPLY", foot, coarse, "Varied damp staining", (-615, 820))
        color = _color(nodes, diffuse, color, _rgb("634838"), "Shaded clay at the base", (-155, 820))

    normal = _mapped_normal(nodes, uv, family) if family in MAPPED_NORMAL else None
    normal = _bump(nodes, relief, fine, normal, "Fine relief", (-470, -400))
    if family in {"brick", "floor_tile"}:
        color, normal = _brick_or_floor(nodes, uv, color, normal, family, parameters)
    if family == "boards":
        spacing = _wave(nodes, uv, "Y", parameters[0], "Timber board pitch", (-1000, 570))
        seam = _range(nodes, spacing, 0.24, 1.0, "Close board joints", (-760, 490), .012, .071)
        dark_joint = _color(nodes, seam, dark, color, "Board seams", (-310, 510))
        color = dark_joint
        normal = _bump(nodes, .00065, seam, normal, "Shallow board edge", (-220, -290), .62)
    if family == "grooved":
        grooves = _wave(nodes, uv, "X", .010, "Safety grooves, 10 mm pitch", (-820, 520))
        normal = _bump(nodes, .00063, grooves, normal, "Tread grip", (-220, -290), .50)
    if family == "woven":
        warp = _wave(nodes, uv, "X", .006, "Wicker warp", (-1050, 580))
        weft = _wave(nodes, uv, "Y", .006, "Wicker weft", (-1050, 800))
        weave = _number(nodes, "MULTIPLY", warp, weft, "Woven relief", (-720, 580))
        normal = _bump(nodes, .00052, weave, normal, "Wicker interlace", (-220, -290), .55)

    _input(nodes, color, shader.inputs["Base Color"])
    _input(nodes, normal, shader.inputs["Normal"])
    rough = _range(nodes, fine, max(.035, roughness - rough_band / 2),
                   min(.99, roughness + rough_band / 2), "Local gloss variation", (-235, 40))
    _input(nodes, rough, shader.inputs["Roughness"])
    shader.inputs["Coat Weight"].default_value = coat
    shader.inputs["Coat Roughness"].default_value = max(.18, roughness * .79)
    shader.inputs["Metallic"].default_value = metallic
    if family in BRUSHED:
        shader.inputs["Anisotropic"].default_value = .40
        tangent = _node(nodes, "ShaderNodeTangent", "Finish grain tangent", (-230, -620))
        tangent.direction_type = "UV_MAP"
        tangent.uv_map = UV_LAYER
        _input(nodes, tangent.outputs["Tangent"], shader.inputs["Tangent"])
    if family in {"cloth", "carpet", "woven", "acoustic"}:
        shader.inputs["Sheen Weight"].default_value = .16 if family != "woven" else .08
    if family == "light":
        shader.inputs["Emission Strength"].default_value = parameters[0]
        shader.inputs["Emission Color"].default_value = _rgb(parameters[1])
    material["texture_method"] = "metres and packed normal" if family in MAPPED_NORMAL else "procedural metres"


def _material(part, key):
    label, family, low, high, roughness, *parameters = PALETTES[part][key]
    name = f"{MATERIAL_PREFIX} {BUILDING_NO[part]} | {label}"
    material = bpy.data.materials.get(name)
    if material and material.get("r10_finish_part") == part:
        return material
    material = bpy.data.materials.new(name)
    material["r10_finish_part"] = part
    material["r10_finish_key"] = key
    material["r10_finish_family"] = family
    dark, light = _rgb(low), _rgb(high)
    material.diffuse_color = tuple((a + b) * .5 for a, b in zip(dark, light))
    material.roughness = roughness
    material.use_nodes = True
    nodes = material.node_tree
    shader = nodes.nodes.get("Principled BSDF")
    shader.location = (250, 240)
    shader.inputs["Base Color"].default_value = material.diffuse_color
    shader.inputs["Roughness"].default_value = roughness
    output = nodes.nodes.get("Material Output")
    output.location = (760, 240)
    if family == "glass":
        shader.inputs["IOR"].default_value = 1.47
        shader.inputs["Transmission Weight"].default_value = parameters[0]
        # Preserve angle-dependent visible glazing and approximate transmitted
        # direct light through thin architectural panes in Cycles.
        path = _node(nodes, "ShaderNodeLightPath", "Direct light transmission", (120, -350))
        transparent = _node(nodes, "ShaderNodeBsdfTransparent", "Thin glass shadow", (245, -205))
        transparent.inputs[0].default_value = (.958, .975, .966, 1)
        mix = _node(nodes, "ShaderNodeMixShader", "Through glazing", (525, 245))
        nodes.links.new(path.outputs["Is Shadow Ray"], mix.inputs[0])
        nodes.links.new(shader.outputs[0], mix.inputs[1])
        nodes.links.new(transparent.outputs[0], mix.inputs[2])
        nodes.links.new(mix.outputs[0], output.inputs["Surface"])
    elif family == "mirror":
        shader.inputs["Metallic"].default_value = 1.0
    else:
        _surface(nodes, shader, material, family, dark, light, roughness, parameters)
    return material


def _shansi_finish(old, name, role, room):
    if name.startswith("m203."):
        if old in {"fabric", "foam"}:
            return "blue_seating"
        if old in {"case", "steel", "frame"} and name.startswith("m203.fixed_seat."):
            return "seat_veneer" if old == "case" else "dark_frame"
        if old == "floor":
            return "aisle"
        if old == "case" and ".acoustic." in name:
            return "acoustic_wall"
        if old == "case" and "stage.floor" in name:
            return "stage"
    if old == "glass" and any(tag in name for tag in ("entry.", "lake.arc", "tower.", "court.")):
        return "curtainwall_glass"
    if role == "sign":
        return "bronze" if old in {"frame", "steel"} else "painted_trim"
    if old == "frame" and role in {"window", "door", "threshold"}:
        return "window_frame"
    if old == "frame" and ("coat" in name or "blind" in name):
        return "blind"
    if old == "steel" and role in {"handrail", "stair"}:
        return "steel"
    if old == "stone" and (role in {"foundation", "stair", "floor"} or name.startswith("entry.")):
        return "steps"
    if old == "case" and role == "door":
        return "door_wood"
    if old == "case" and "lectern" in name:
        return "lectern"
    if old == "case" and "desk_apron" in name:
        return "table_apron"
    if old == "case" and ("meeting_table" in name or name.startswith("m202.")):
        return "hall_veneer"
    if old == "case" and role == "equipment":
        return "casework"
    if old in {"fabric", "foam"} and any(tag in name for tag in ("blind", "shade", "curtain")):
        return "blind"
    if old == "fabric" and "court." in name:
        return "parasol"
    if old in {"trim", "roof"} and "wave.curved_metal" in name:
        return "sheet_roof"
    if old == "floor" and "-wc" in room:
        return "wet_floor"
    if old == "screen" and ("projection" in name or "projector_screen" in name):
        return "projection"
    return SHANSI_SLOTS.get(old)


def _alumni_finish(old, name, role, room):
    if name == "west-number-plaque":
        return "plaque"
    if name == "west-number-371":
        return "characters"
    if name == "wc-mirror":
        return "mirror"
    if name.startswith("east-condenser") or name == "west-wall-lantern-mounts":
        return "painted_metal"
    if name.startswith(("porch-lamp-", "salon-light-", "west-wall-lantern")):
        return "dark_fittings"
    if name.startswith("wc-") and old in {"paper", "plaster"}:
        return "porcelain"
    if "projector-screen" in name:
        return "projection"
    if old in {"wood", "wood_high", "structure"}:
        if name.startswith("west-deck") or name == "west-timber-rail":
            return "deck"
        if name.startswith("roof-"):
            return "roof_timber"
        if name.startswith("gallery-"):
            return "gallery_wood"
        if name.startswith("salon-chair") and old == "wood_high":
            return "seat"
        if role == "door":
            return "door"
        if room and role == "furniture":
            return "table"
    if role == "wall" and old == "brick":
        return "mortar"
    if role == "plinth":
        return "dark_base"
    if role == "ceiling":
        return "ceiling"
    if name in {"south-porch-slab", "west-walk"}:
        return "porch_floor"
    if name == "pantry-tap":
        return "stainless"
    return ALUMNI_SLOTS.get(old)


def _songtao_finish(old, name, role, room):
    if old == "stone":
        if name.startswith("escalator-"):
            return "escalator_side"
        if role == "stair" or "-platform" in name:
            return "steps"
        if any(tag in name for tag in ("-counter", "-base", "piano", "-lift-doors")):
            return "granite_dark"
    if old == "roof_light" and name == "roof-main-plates":
        return "roof_membrane"
    if name.startswith("atrium-edge-") and old == "casework":
        return "fascia"
    if old == "frame" and any(tag in name for tag in ("escalator-", "atrium-edge-", "atrium-guard-")):
        return "rubber"
    if name.startswith("escalator-") and old == "metal" and "-treads" in name:
        return "escalator_metal"
    if name == "l4-restaurant-ceilings":
        if old == "casework":
            return "slats"
        if old == "stone":
            return "ceiling"
    if old == "slab" and (name == "slab-b1" or "-b1-" in name):
        return "wet_floor"
    if old == "interior" and any(tag in room + name for tag in ("b1-hot", "b1-cool", "wash", "-wc", "-prep")):
        return "hygiene_wall"
    if old == "interior" and "ceiling" in name:
        return "ceiling"
    return SONGTAO_SLOTS.get(old)


FINISHES = {"000287": _shansi_finish, "000274": _alumni_finish, "000278": _songtao_finish}
FALLBACKS = {
    "000287": {"window": "glass", "door": "door_wood", "roof": "roof", "sign": "bronze", "floor": "interior_floor", "default": "plaster"},
    "000274": {"window": "glass", "door": "door", "roof": "tile", "sign": "characters", "floor": "interior_floor", "default": "plaster"},
    "000278": {"window": "glass", "door": "green_frame", "roof": "roof", "sign": "accent", "floor": "main_floor", "default": "interior"},
}


def _current_key(part, material):
    if material is not None and material.get("r10_finish_part") == part:
        return material.get("r10_finish_key")
    return None


def _source_id(part, obj, material, single_slot):
    if material and material.get("material_id"):
        return str(material["material_id"]).lower()
    if single_slot and obj.get("material_id"):
        return str(obj["material_id"]).lower()
    if material is None:
        return ""
    original = STABLE_SUFFIX.sub("", material.name).lower()
    if part == "000274":
        return original.removeprefix("371 ")
    return original


def _materials_read(obj, part, name, role, room, report):
    keys = []
    slots = list(obj.material_slots)
    materials = [slot.material for slot in slots] or [None]
    for material in materials:
        key = _current_key(part, material)
        if key is None:
            source_id = _source_id(part, obj, material, len(materials) == 1)
            key = FINISHES[part](source_id, name, role, room)
        if key is None:
            key = FALLBACKS[part].get(role, FALLBACKS[part]["default"])
            report["unmapped_source_slots"][source_id or "(empty)"] += 1
            if len(report["unmapped_examples"]) < 20:
                report["unmapped_examples"].append({"object": obj.name, "source_slot": source_id})
        keys.append(key)
    return keys


def _alumni_face_split(obj, name):
    sides = {
        "wall-west": (0, 1), "wall-east": (0, -1), "wall-north": (1, -1),
        "wall-south-w": (1, 1), "wall-south-recessed": (1, 1), "wall-south-return": (0, -1),
    }
    if name in sides:
        axis, direction = sides[name]
        return "plaster", [p.normal[axis] * direction > .92 for p in obj.data.polygons]
    if name == "wc-washbasin-and-tap":
        return "stainless", [p.center.z > 10.468 for p in obj.data.polygons]
    if name.startswith(("salon-light-", "porch-lamp-")):
        z = min(v[2] for v in obj.bound_box)
        return "light", [p.center.z < z + .047 for p in obj.data.polygons]
    if name == "west-wall-lanterns":
        return "light", [p.center.z < 12.225 and abs(p.normal.z) < .4 for p in obj.data.polygons]
    return None


def _face_split(obj, part, name, keys):
    """Fit finishes to identifiable surfaces of existing combined meshes."""
    if obj.type != "MESH":
        return None
    polygons = obj.data.polygons
    if part == "000274" and len(keys) == 1:
        return _alumni_face_split(obj, name)
    if part == "000287" and name == "m201.partition.w":
        return "hall_veneer", [p.normal.x > .92 for p in polygons]
    if part == "000278" and name.startswith("slab-l"):
        return "ceiling", [p.normal.z < -.78 for p in polygons]
    if part == "000278" and name in {
        "east-walls", "fifth-south-walls", "north-center-walls", "north-east-walls",
        "north-west-walls", "south-walls", "west-walls"
    }:
        return "interior", [
            keys[p.material_index] == "brick"
            and (402.0 - p.center.x) * p.normal.x + (333.0 - p.center.y) * p.normal.y > 4
            for p in polygons
        ]
    return None


def _arc_distance(points):
    """Approximate shell arc length without changes to the curved facade."""
    a, b = SOUTH_CURVE[:-1], SOUTH_CURVE[1:]
    steps = b - a
    lengths = np.linalg.norm(steps, axis=1)
    offsets = np.r_[0, np.cumsum(lengths[:-1])]
    closest = np.full(len(points), np.inf, dtype=np.float32)
    along = np.zeros(len(points), dtype=np.float32)
    for start, step, length, offset in zip(a, steps, lengths, offsets):
        delta = points - start
        fraction = np.clip((delta @ step) / (length * length), 0, 1)
        separation = delta - fraction[:, None] * step
        error = np.einsum("ij,ij->i", separation, separation)
        improved = error < closest
        closest[improved] = error[improved]
        along[improved] = offset + fraction[improved] * length
    return along


def _build_uv(obj, part, name, local_scale):
    mesh = obj.data
    if not mesh.loops:
        return
    coords = np.empty((len(mesh.vertices), 3), dtype=np.float32)
    mesh.vertices.foreach_get("co", coords.ravel())
    normals = np.empty((len(mesh.polygons), 3), dtype=np.float32)
    mesh.polygons.foreach_get("normal", normals.ravel())
    if local_scale is None:
        world = np.asarray(obj.matrix_world, dtype=np.float32)
        angle = math.radians(ROTATIONS[part])
        c, s = math.cos(angle), math.sin(angle)
        basis = np.asarray(((c, -s, 0), (s, c, 0), (0, 0, 1)), dtype=np.float32)
        coords = (coords @ world[:3, :3].T + world[:3, 3]) @ basis
        direction = normals @ np.linalg.inv(world[:3, :3]) @ basis
    else:
        coords *= local_scale
        direction = normals / local_scale
    vertical = np.abs(direction[:, 2]) < np.linalg.norm(direction[:, :2], axis=1) * .87
    sideways = np.abs(direction[:, 0]) > np.abs(direction[:, 1])
    n_loops = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_total", n_loops)
    use_y = np.repeat(vertical & sideways, n_loops)
    vertical = np.repeat(vertical, n_loops)
    indices = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", indices)
    points = coords[indices]
    uv = np.empty((len(points), 2), dtype=np.float32)
    uv[:, 0] = np.where(use_y, points[:, 1], points[:, 0])
    uv[:, 1] = np.where(vertical, points[:, 2], points[:, 1])
    if local_scale is None and part == "000278" and name in {"south-walls", "south-details"} and vertical.any():
        uv[vertical, 0] = _arc_distance(points[vertical, :2])
    layer = mesh.uv_layers.get(UV_LAYER)
    if layer is None:
        previously_active = mesh.uv_layers.active
        layer = mesh.uv_layers.new(name=UV_LAYER, do_init=False)
        if previously_active:
            mesh.uv_layers.active = previously_active
    layer.uv.foreach_set("vector", uv.ravel())


def apply_materials(objects_by_part):
    """Assign tested PBR finishes and return counts by object, slot and surface."""
    report = {}
    cache = {}
    shared_uv_meshes = {}
    bpy.context.view_layer.update()
    for part in BUILDING_NO:
        counts = {
            "objects": 0, "slots": 0, "meter_uv_objects": 0, "panel_face_objects": 0,
            "shared_finish_mesh_reuses": 0,
            "surfaces": Counter(), "preserved_scene_surfaces": [],
            "unmapped_source_slots": Counter(), "unmapped_examples": [],
        }
        report[part] = counts
        for obj in objects_by_part.get(part, ()):
            if obj.type not in SUPPORTED_OBJECTS:
                continue
            name = str(obj.get("component_id", obj.name)).rsplit(":", 1)[-1].lower()
            if part == "000287" and name in SCENE_SURFACES:
                counts["preserved_scene_surfaces"].append(name)
                continue
            role = str(obj.get("role", "")).lower()
            room = str(obj.get("room_id", "")).lower()
            keys = _materials_read(obj, part, name, role, room, counts)
            split = _face_split(obj, part, name, keys)
            if split is not None and any(split[1]):
                if split[0] not in keys:
                    keys.append(split[0])
            else:
                split = None
            needs_uv = obj.type == "MESH" and any(PALETTES[part][key][1] in METER_UV for key in keys)
            needs_slots = len(obj.material_slots) < len(keys)
            local_scale = None
            reused = False
            if needs_uv and not needs_slots and split is None:
                scale = tuple(round(v, 6) for v in obj.matrix_world.to_scale())
                mesh_key = (part, obj.data.as_pointer(), scale)
                compatible = shared_uv_meshes.get(mesh_key)
                if compatible is not None:
                    obj.data = compatible
                    reused = True
                    counts["shared_finish_mesh_reuses"] += 1
                elif obj.data.users > 1 and min(scale) > 1e-6:
                    obj.data = obj.data.copy()
                    shared_uv_meshes[mesh_key] = obj.data
                    local_scale = np.asarray(scale, dtype=np.float32)
            elif obj.data.users > 1 and (needs_uv or needs_slots or split is not None):
                obj.data = obj.data.copy()
            for index, key in enumerate(keys):
                pair = (part, key)
                if pair not in cache:
                    cache[pair] = _material(part, key)
                material = cache[pair]
                if index == len(obj.material_slots):
                    obj.data.materials.append(material)
                slot = obj.material_slots[index]
                slot.link = "OBJECT"
                slot.material = material
                counts["surfaces"][key] += 1
                counts["slots"] += 1
            if split is not None:
                selected = np.empty(len(obj.data.polygons), dtype=np.int32)
                obj.data.polygons.foreach_get("material_index", selected)
                selected[np.asarray(split[1], dtype=bool)] = keys.index(split[0])
                obj.data.polygons.foreach_set("material_index", selected)
                counts["panel_face_objects"] += 1
            if needs_uv:
                if not reused:
                    _build_uv(obj, part, name, local_scale)
                counts["meter_uv_objects"] += 1
            counts["objects"] += 1
    return report
