"""Photo-led finish refinement for five R17 buildings. Work on local pre-pack copies."""

from dataclasses import asdict, dataclass
from hashlib import blake2s
import json
import re

import bpy


REVISION = "R17-实景观感-01"
STAMP = "r17_appearance_revision"


@dataclass(frozen=True)
class Spot:
    xy: tuple[float, float]
    tangent: tuple[float, float]
    width: float
    top: float
    depth: float
    density: float
    tone: tuple[float, float, float]
    reach: float = 1.15


@dataclass(frozen=True)
class Finish:
    key: str
    color: str | None = None
    roughness: float | None = None
    grain: float | None = None
    relief_m: float | None = None
    per_brick: float | None = None
    transmission: float | None = None
    coat: float | None = None
    spots: tuple[Spot, ...] = ()
    edge_color: tuple[str, tuple[float, float, float]] | None = None


BS_BASE = (
    Spot((150.25, -105.13), (.148, .989), .62, 21.16, .76, .29, (.64, .63, .57)),
    Spot((151.35, -101.31), (.148, .989), .33, 21.07, .58, .24, (.66, .65, .59)),
)
HS_FOOT = (
    Spot((22.22, -130.92), (.989, -.146), .82, 18.26, .87, .24, (.61, .59, .51)),
    Spot((35.70, -132.95), (.989, -.146), .56, 18.03, .73, .18, (.70, .67, .56)),
)
HS_STONE = (
    Spot((28.65, -131.46), (.989, -.146), 1.16, 18.38, 1.28, .18, (.63, .60, .51)),
    Spot((31.52, -132.21), (.989, -.146), .42, 18.90, .80, .21, (.65, .64, .54)),
)
WU_FOOT = (Spot((83.51, 370.50), (-.188, .982), .92, 10.75, .77, .19, (.72, .69, .61)),)
TEACH_CLEAN_STONE = (Spot((190.07, 444.51), (.18, .984), .44, 8.02, .63, .13, (.76, .73, .66)),)
DORM_FOOT = (
    Spot((653.73, 318.00), (.994, .106), .49, 10.94, .40, .13, (.69, .66, .58)),
    Spot((660.57, 318.66), (.994, .106), .29, 10.84, .33, .097, (.72, .69, .64)),
)


def srgb(hex_color):
    values = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in values], 1.)


def source_label(material):
    original = material.get("r17_source_surface")
    name = original.name if isinstance(original, bpy.types.Material) else material.get("r17_finish_review_source", material.name)
    return re.sub(r"\.\d{3,}$", "", name).rsplit("/", 1)[-1].strip().lower()


def component(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or "")


def materials_for(scene, code):
    names = {f"Exterior_{code}", f"Interior_{code}"}
    active = set(scene.objects)
    candidates = {o for group in bpy.data.collections if group.name in names for o in group.all_objects if o in active}
    if not candidates:
        candidates = {o for o in active if str(o.get("part_id", "")).endswith("-" + code)}
    return sorted((o for o in candidates if o.type == "MESH" and not o.hide_render), key=lambda o: o.name)


def blackstone(cid, role, source):
    masonry = ((cid.startswith(("bs-e-", "bs-o-w")) and cid.endswith("-wall"))
               or cid.startswith(("bs-o-w", "bs-o-d")) or cid in {"bs-e-w-trim", "bs-w-entry-parapets", "bs-n-piers"})
    if masonry and source in {"brick", "alt"}:
        return Finish("west-red-brick", "a86a50", .77, .105, .00029, .125)
    if masonry and source == "mortar":
        return Finish("fine-mortar-joints", "a29683", .91, .039, .00011)
    if cid.startswith("bs-p-") and source in {"stone", "stone_dark", "stone_light", "mortar"}:
        colors = {"stone": "a39e91", "stone_dark": "999489", "stone_light": "aba699", "mortar": "9b9385"}
        return Finish("rough-stone-socle-" + source, colors[source], .73, .093, .00039, spots=BS_BASE)
    if cid.startswith(("bs-r-", "bs-o-")) and role in {"roof_tile", "roof_detail", "flashing"} and source in {"tile", "ridge"}:
        return Finish("green-roof-glaze", "385f56" if source == "tile" else "426b60", .38, .073, .000058, coat=.21)
    if cid in {"bs-w-entry-parapets", "bs-w-entry-stairs"} and source in {"stone", "stone_dark", "stone_light"}:
        levels = {"stone": "a29d8b", "stone_dark": "898574", "stone_light": "b2ad9b"}
        return Finish(f"stair-stone-{source}", levels[source], .68, .14, .00035, spots=BS_BASE)
    if cid == "bs-e-w-trim" and source == "glass_mid":
        return Finish("leaded-transom", "b8c8b0", .177, transmission=.87)
    if cid.startswith(("bs-e-w", "bs-o-d")) and source in {"glass", "glass_light"}:
        return Finish("west-clear-window", "dbe6e3", .137, transmission=.94)
    return None


def swasey(cid, role, source):
    façade = cid.startswith(("north-tower-", "north-low-", "north-portico-", "portico-"))
    if façade and source == "brick":
        treatment = "b77353" if cid.endswith("-relief") else "aa684f"
        return Finish("north-masonry", treatment, .76, .088, .00027, .135)
    if façade and source == "mortar":
        return Finish("north-mortar", "b2a28a", .88, .030, .000095)
    if façade and source in {"ceramic", "tile"}:
        return Finish("pier-green-glaze", "3d725f", .34, .062, .000048, coat=.28)
    if "portico" in cid and source in {"white", "wall"} and role in {"column", "trim", "roof"}:
        return Finish("north-pier-caps", "c3b49a", .76, .065, .00016, spots=HS_STONE)
    if cid == "portico-columns" and source == "stone":
        return Finish("portico-carved-stone", "baae98", .72, .070, .00017)
    if cid in {"roof-tower-west", "roof-tower-east"} and source == "roof":
        return Finish("north-wood-bargeboard", edge_color=("95483c", (.1458682, .9893040, 0.)))
    if cid.startswith("north-stone-") and source in {"stone", "stone_cap", "stone_medium"}:
        tint = "9a927d" if source != "stone_cap" else "aea38b"
        return Finish("stone-at-entry", tint, .70, .125, .00036, spots=HS_STONE)
    if (cid.startswith("north-tower-") or cid.startswith("north-portico-plinth")) and source in {"stone", "stone_medium"} and role == "wall":
        return Finish("weathered-plinth-stone", "a19a86", .73, .13, .00031, spots=HS_FOOT)
    if (façade or cid.startswith("main-")) and source == "glass" and role in {"window", "door"}:
        return Finish("wood-sash-clear-pane", "e2ebe6", .142, transmission=.94)
    return None


def wu_library(cid, role, source):
    if cid == "east/stone_shell/stucco" and source == "wall":
        return Finish("east-maintained-mineral-face", "ded9c9", .78, .043, .00010, spots=WU_FOOT)
    if cid == "east/trim_and_entablature/shadow" and source == "case":
        return Finish("reveal-plaster", "c4bcab", .81, .029, .00009)
    if cid.startswith("entry/ten_stair") and source in {"stone", "trim"}:
        return Finish("granite-entry-" + source, "adab9c" if source == "stone" else "c7c2b3", .66, .093, .00025, spots=WU_FOOT)
    if cid == "east/three_portals/glass" and source == "glass":
        return Finish("clear-main-door", "e9f0ed", .117, transmission=.98)
    if cid == "east/rebated_frames/glass" and source == "glass":
        return Finish("low-glare-library-pane", "d7e6e8", .165, transmission=.93)
    return None


def teaching(cid, role, source):
    if cid == "site-west-canopy" and source == "stone":
        return Finish("new-entrance-mineral-finish", "cbc7ba", .75, .045, .00010, spots=TEACH_CLEAN_STONE)
    if re.match(r"l[1-3]-west-(plaza-wing|portal)-(wall|piers)$", cid) and source == "court_masonry":
        return Finish("retained-old-clay-facing", "a7654f", .68, .089, .00017)
    if cid.startswith("l1-west-portal") and source == "pane":
        return Finish("renovated-main-door-glass", "e5eeea", .105, transmission=.97)
    if re.match(r"l[1-3]-west-(portal|plaza-wing)-glazing$", cid) and source == "pane":
        return Finish("old-wing-window-bands", "dbe8e4", .153, transmission=.94)
    if cid.startswith("l1-west-portal") and source == "window":
        return Finish("painted-door-frame", "596358", .43, .025, .000040)
    if cid in {"l1-lobby-coffer", "l1-lobby-piers"} and source in {"interior", "stone"}:
        return Finish("renovated-lobby-pale-finish-" + source, "dfdbcf" if source == "interior" else "d0cabc",
                      .73 if role == "ceiling" else .62, .027, .000075)
    return None


def dormitory(cid, role, source):
    on_porch = cid.startswith(("l1-s-porch-", "l1-s-main-porch-"))
    if on_porch and source in {"161 brick", "161 masonry", "161 brick_detail"}:
        return Finish("recent-south-facing-brick", "ad7767", .71, .063, .00014, spots=DORM_FOOT)
    if cid == "l1-s-porch-canopy" and source == "161 trim":
        return Finish("frequently-maintained-soffit", "dedbd1", .74, .028, .00006)
    if cid == "l1-s-porch-deck" and source == "161 paving":
        return Finish("modern-porch-paving", "b1ad9f", .66, .081, .00023)
    if (cid == "l1-s-entry-panes" or cid.startswith("l1-s-porch-sidelight")) and source == "161 glass":
        return Finish("lobby-clear-glass", "e7eeec", .125, transmission=.97)
    if cid == "l1-s-entry-frame" and source == "161 frame":
        return Finish("lobby-powder-coated-frame", "4e5353", .44, .020, .000042)
    return None


PROJECTS = {"000010": wu_library, "000091": blackstone, "000129": swasey, "000283": dormitory, "000289": teaching}


def existing_surface(m):
    tree = m.node_tree
    if tree is None:
        return None, None
    output = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    surface = output.inputs["Surface"].links[0].from_node if output and output.inputs["Surface"].is_linked else None
    return output, surface


def material_color(m, bsdf, style):
    base = bsdf.inputs["Base Color"]
    layer = base.links[0].from_node if base.is_linked else None
    color = srgb(style.color) if style.color else None
    if layer and layer.type == "GROUP" and layer.inputs.get("Micro Relief m"):
        if color is not None:
            layer.inputs["Source Color"].default_value = color
            layer.inputs["Color Target"].default_value = color
        control = {"Material Roughness": style.roughness, "Color Variation": style.grain, "Micro Relief m": style.relief_m,
                   "Individual Brick Variation": style.per_brick}
        for name, value in control.items():
            if value is not None:
                layer.inputs[name].default_value = value
        if style.roughness is not None:
            layer.inputs["Source Roughness"].default_value = style.roughness
    elif not base.is_linked:
        if color is not None:
            base.default_value = color
        if style.roughness is not None and not bsdf.inputs["Roughness"].is_linked:
            bsdf.inputs["Roughness"].default_value = style.roughness
    else:
        raise ValueError(f"未识别的色彩接线。{m.name}")
    if color is not None:
        m.diffuse_color = color
    if style.coat is not None:
        bsdf.inputs["Coat Weight"].default_value = style.coat
        bsdf.inputs["Coat Roughness"].default_value = .23


def add_mark(tree, base, p, mark):
    add = tree.nodes.new
    connect = tree.links.new

    def scalar(operation, a, b):
        n = add("ShaderNodeMath")
        n.operation = operation
        for i, v in enumerate((a, b)):
            if isinstance(v, bpy.types.NodeSocket):
                connect(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def remap(source, start, end):
        n = add("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        n.clamp = True
        n.inputs["From Min"].default_value = start
        n.inputs["From Max"].default_value = end
        connect(source, n.inputs["Value"])
        return n.outputs["Result"]

    z = add("ShaderNodeSeparateXYZ")
    connect(p, z.inputs[0])
    origin = add("ShaderNodeVectorMath")
    origin.operation = "SUBTRACT"
    connect(p, origin.inputs[0])
    origin.inputs[1].default_value = (*mark.xy, 0.)
    along = add("ShaderNodeVectorMath")
    along.operation = "DOT_PRODUCT"
    connect(origin.outputs["Vector"], along.inputs[0])
    along.inputs[1].default_value = (*mark.tangent, 0.)
    across = scalar("ABSOLUTE", along.outputs["Value"], 0.)
    falloff = scalar("SUBTRACT", 1., remap(across, .08 * mark.width, mark.width))
    wall_depth = add("ShaderNodeVectorMath")
    wall_depth.operation = "DOT_PRODUCT"
    connect(origin.outputs["Vector"], wall_depth.inputs[0])
    a, b = mark.tangent
    wall_depth.inputs[1].default_value = (-b, a, 0.)
    distance = scalar("ABSOLUTE", wall_depth.outputs["Value"], 0.)
    near_wall = scalar("SUBTRACT", 1., remap(distance, .26 * mark.reach, mark.reach))
    top = scalar("SUBTRACT", 1., remap(z.outputs["Z"], mark.top - mark.depth, mark.top))
    volume = scalar("MULTIPLY", scalar("MULTIPLY", falloff, near_wall), top)
    mask = scalar("MULTIPLY", volume, mark.density)
    mix = add("ShaderNodeMixRGB")
    mix.label = "按踏面、勒脚或邻接构件登记的表面痕迹"
    mix.blend_type = "MULTIPLY"
    connect(mask, mix.inputs[0])
    if isinstance(base, bpy.types.NodeSocket):
        connect(base, mix.inputs[1])
    else:
        mix.inputs[1].default_value = base
    mix.inputs[2].default_value = (*mark.tone, 1.)
    return mix.outputs[0]


def local_finish(m, bsdf, style):
    if not style.spots and not style.edge_color:
        return
    nt = m.node_tree
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    socket = bsdf.inputs["Base Color"]
    previous = socket.links[0].from_socket if socket.is_linked else tuple(socket.default_value)
    for spot in style.spots:
        previous = add_mark(nt, previous, geom.outputs["Position"], spot)
    if style.edge_color:
        tint, direction = style.edge_color
        normal = nt.nodes.new("ShaderNodeVectorMath")
        normal.operation = "DOT_PRODUCT"
        normal.inputs[1].default_value = direction
        nt.links.new(geom.outputs["True Normal"], normal.inputs[0])
        mask = nt.nodes.new("ShaderNodeMath")
        mask.operation = "GREATER_THAN"
        mask.inputs[1].default_value = .94
        nt.links.new(normal.outputs["Value"], mask.inputs[0])
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.label = "原北端实檐面，红漆山墙檐板"
        nt.links.new(mask.outputs[0], mix.inputs[0])
        if isinstance(previous, bpy.types.NodeSocket):
            nt.links.new(previous, mix.inputs[1])
        else:
            mix.inputs[1].default_value = previous
        mix.inputs[2].default_value = srgb(tint)
        previous = mix.outputs[0]
    nt.links.new(previous, socket)


def set_optics(m, output, surface, style):
    if surface.type != "BSDF_PRINCIPLED":
        if surface.type != "MIX_SHADER" or style.key not in {"clear-main-door", "low-glare-library-pane"}:
            raise ValueError(f"该原玻璃接线需要独立核对。{m.name}")
        surface = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        surface.label = "入口清玻及可核透光窗"
        m.node_tree.links.new(surface.outputs["BSDF"], output.inputs["Surface"])
    for key, value in {"Base Color": srgb(style.color), "Roughness": style.roughness, "IOR": 1.48,
                       "Transmission Weight": style.transmission, "Alpha": 1., "Metallic": 0.}.items():
        socket = surface.inputs[key]
        if socket.is_linked:
            raise ValueError(f"保留原有光学接线。{m.name} {key}")
        socket.default_value = value
    m.diffuse_color = srgb(style.color)
    m.roughness = style.roughness


def variant(material, code, style):
    payload = json.dumps((material.name, asdict(style)), ensure_ascii=False, sort_keys=True)
    hash_key = blake2s(payload.encode("utf8"), digest_size=4).hexdigest()
    name = f"R17 观感 {code} {style.key} {hash_key}"
    found = bpy.data.materials.get(name)
    if found:
        if found.get(STAMP) != REVISION:
            raise ValueError(f"材质重名。{name}")
        return found
    child = material.copy()
    child.name = name
    try:
        output, surface = existing_surface(child)
        if output is None or surface is None:
            raise ValueError(f"找不到原活跃表面。{material.name}")
        if style.transmission is not None:
            set_optics(child, output, surface, style)
        elif surface.type == "BSDF_PRINCIPLED":
            material_color(child, surface, style)
            local_finish(child, surface, style)
        else:
            raise ValueError(f"原构件的光学类型不适用于实体饰面。{material.name}")
    except Exception:
        bpy.data.materials.remove(child)
        raise
    child[STAMP] = REVISION
    child["r17_appearance_source_name"] = material.name
    child["r17_appearance_case"] = code
    child["r17_appearance_scope"] = style.key
    return child


def choice(code, obj, slot):
    finish = PROJECTS.get(code)
    if finish is None or slot is None or slot.get(STAMP):
        return None
    return finish(component(obj).lower(), str(obj.get("role", "")).lower(), source_label(slot))


def review(scene, code):
    if code not in PROJECTS:
        return {"passed": True, "code": code, "unrelated": True}
    found, pending = [], []
    for obj in materials_for(scene, code):
        for i, s in enumerate(obj.material_slots):
            m = s.material
            if m and m.get(STAMP) == REVISION and m.get("r17_appearance_case") == code:
                found.append([component(obj), i, m["r17_appearance_scope"], m.name])
            elif choice(code, obj, m):
                pending.append([component(obj), i, m.name])
    return {"passed": bool(found) and not pending, "code": code, "patched_slots": len(found),
            "remaining_slots": len(pending), "material_slots": found, "pending": pending}


def apply(scene, code):
    if code not in PROJECTS:
        return review(scene, code)
    planned = []
    for obj in materials_for(scene, code):
        if obj.library or obj.data.library:
            raise ValueError("实景饰面应在本地单栋追加后、网格聚合前执行")
        for i, slot in enumerate(obj.material_slots):
            if style := choice(code, obj, slot.material):
                planned.append((obj, i, variant(slot.material, code, style)))
    for obj, i, material in planned:
        slot = obj.material_slots[i]
        slot.link = "OBJECT"
        slot.material = material
    return review(scene, code)
