"""米制微表面、局部踩磨和已核墙脚湿度的 PBR 节点。"""

from dataclasses import dataclass
from math import radians

import bpy


GROUP_NAME = "R17 · 建筑表面响应"


@dataclass(frozen=True)
class Surface:
    roughness: float
    fine_scale: float
    color_scale: float
    color_variation: float
    bump_m: float


SURFACES = {
    "brick": Surface(.77, 345, 3.1, .084, .00023),
    "joint": Surface(.89, 315, 5.0, .030, .00008),
    "stone": Surface(.63, 660, 39.0, .085, .00015),
    "granite": Surface(.74, 580, 91.0, .28, .00038),
    "tread": Surface(.67, 680, 36.0, .058, .00017),
    "stone_coat": Surface(.79, 430, 53.0, .064, .00017),
    "paint": Surface(.76, 530, 4.4, .026, .00006),
    "tile": Surface(.42, 780, 24.0, .034, .000055),
    "glazed": Surface(.37, 820, 15.0, .058, .000045),
    "roof": Surface(.77, 490, 9.0, .062, .00020),
    "coated_roof": Surface(.49, 880, 13.5, .034, .000044),
    "lining": Surface(.76, 680, 8.0, .024, .00006),
    "wood": Surface(.52, 430, 11.0, .073, .000075),
    "court_wood": Surface(.37, 630, 9.0, .071, .000055),
    "gym_court_line": Surface(.40, 870, 19., .017, .000022),
    "gym_seat": Surface(.35, 900, 18., .024, .000022),
    "gym_aisle": Surface(.73, 420, 19., .061, .00017),
    "gym_concourse": Surface(.61, 540, 27., .035, .00010),
    "gym_rail": Surface(.31, 1100, 14., .021, .000022),
    "gym_frame": Surface(.41, 960, 15., .026, .000034),
    "gym_acoustic": Surface(.77, 550, 13., .051, .000067),
    "cloth": Surface(.88, 920, 8.0, .073, .00010),
    "metal": Surface(.44, 1100, 17.0, .024, .000028),
    "polymer": Surface(.52, 1050, 9.0, .023, .000045),
    "board": Surface(.68, 740, 22.0, .031, .000039),
    "bronze": Surface(.55, 635, 29.0, .13, .00011),
    "exhibit_skin": Surface(.78, 420, 57.0, .19, .00038),
}


INPUTS = (
    ("Source Color", "NodeSocketColor"),
    ("Source Roughness", "NodeSocketFloat"),
    ("Color Target", "NodeSocketColor"),
    ("Color Mix", "NodeSocketFloat"),
    ("Color Scale", "NodeSocketFloat"),
    ("Color Variation", "NodeSocketFloat"),
    ("Micro Scale", "NodeSocketFloat"),
    ("Micro Relief m", "NodeSocketFloat"),
    ("Material Roughness", "NodeSocketFloat"),
    ("Roughness Mix", "NodeSocketFloat"),
    ("Texture Stretch", "NodeSocketVector"),
    ("Contact Polish", "NodeSocketFloat"),
    ("Only Upward", "NodeSocketFloat"),
    ("Moisture", "NodeSocketFloat"),
    ("Moisture Ceiling Z", "NodeSocketFloat"),
    ("Individual Brick Variation", "NodeSocketFloat"),
)


def shared_group(court_wood=False):
    name = f"{GROUP_NAME} · 369 木纹" if court_wood else GROUP_NAME
    group = bpy.data.node_groups.get(name)
    if group is not None:
        return group
    group = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for name, socket in INPUTS:
        group.interface.new_socket(name=name, in_out="INPUT", socket_type=socket)
    for name, socket in (("Color", "NodeSocketColor"), ("Roughness", "NodeSocketFloat"),
                         ("Normal", "NodeSocketVector")):
        group.interface.new_socket(name=name, in_out="OUTPUT", socket_type=socket)

    nodes = group.nodes
    link = group.links.new
    in_ = nodes.new("NodeGroupInput")
    in_.location = (-1100, 330)
    out = nodes.new("NodeGroupOutput")
    out.location = (970, 320)

    def pins(socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            link(value, socket)
        else:
            if socket.type == "RGBA" and isinstance(value, (int, float)):
                value = (value, value, value, 1.0)
            socket.default_value = value

    def arithmetic(operation, left, right, label, xy, clamp=False):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        node.label = label
        node.location = xy
        node.use_clamp = clamp
        pins(node.inputs[0], left)
        pins(node.inputs[1], right)
        return node.outputs[0]

    def color_mix(mode, amount, a, b, label, xy):
        node = nodes.new("ShaderNodeMixRGB")
        node.blend_type = mode
        node.label = label
        node.location = xy
        for socket, value in zip(node.inputs, (amount, a, b), strict=True):
            pins(socket, value)
        return node.outputs[0]

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1100, -80)
    pattern_position = geom.outputs["Position"]
    if court_wood:
        turn = nodes.new("ShaderNodeVectorRotate")
        turn.rotation_type = "Z_AXIS"
        turn.label = "369 木板顺本栋 V 轴"
        turn.inputs["Angle"].default_value = radians(4.13716713)
        turn.inputs["Center"].default_value = (422.06858976, 450.7363509, 0.)
        turn.location = (-1030, -305)
        link(pattern_position, turn.inputs["Vector"])
        pattern_position = turn.outputs["Vector"]
    scaled = nodes.new("ShaderNodeVectorMath")
    scaled.operation = "MULTIPLY"
    scaled.label = "世界米制及木纹方向"
    scaled.location = (-880, -15)
    link(pattern_position, scaled.inputs[0])
    link(in_.outputs["Texture Stretch"], scaled.inputs[1])
    coarse, fine = (nodes.new("ShaderNodeTexNoise") for _ in range(2))
    for noise, scale, xy in ((coarse, "Color Scale", (-670, 10)), (fine, "Micro Scale", (-670, -420))):
        noise.noise_dimensions = "3D"
        noise.location = xy
        link(scaled.outputs["Vector"], noise.inputs["Vector"])
        link(in_.outputs[scale], noise.inputs["Scale"])
        noise.inputs["Detail"].default_value = 2.0
        noise.inputs["Roughness"].default_value = 0.57

    chosen_color = color_mix("MIX", in_.outputs["Color Mix"], in_.outputs["Source Color"],
                             in_.outputs["Color Target"], "有依据部位的底色", (-410, 600))
    centered = arithmetic("SUBTRACT", coarse.outputs["Fac"], .5, "表面低幅色差", (-430, 60))
    grain = arithmetic("MULTIPLY", centered, in_.outputs["Color Variation"], "米制自然色差", (-230, 80))
    island = arithmetic("SUBTRACT", geom.outputs["Random Per Island"], .5, "实体砖的岛编号", (-830, 230))
    calibrated_island = arithmetic("MULTIPLY", island, in_.outputs["Individual Brick Variation"],
                                   "不同烧制砖体的细小差异", (-620, 230))
    combined = arithmetic("ADD", grain, calibrated_island, "砖体及细表面色差", (-30, 100))
    contrast = arithmetic("ADD", combined, 1.0, "色差乘数", (75, 95))
    varied = color_mix("MULTIPLY", 1.0, chosen_color, contrast, "底色与微观起伏", (150, 600))

    vertical = nodes.new("ShaderNodeSeparateXYZ")
    vertical.location = (-880, -630)
    link(geom.outputs["Position"], vertical.inputs[0])
    height_below = arithmetic("SUBTRACT", in_.outputs["Moisture Ceiling Z"], vertical.outputs["Z"],
                              "墙脚范围", (-660, -710))
    damp_gradient = arithmetic("MULTIPLY", height_below, 2.5, "由脚线向上消退", (-450, -710), True)
    damp = arithmetic("MULTIPLY", damp_gradient, in_.outputs["Moisture"], "经查部位的湿度", (-230, -710))
    shaded = color_mix("MULTIPLY", damp, varied, (.67, .70, .66, 1.), "轻微湿润饱和度变化", (570, 560))
    link(shaded, out.inputs["Color"])

    normal = nodes.new("ShaderNodeSeparateXYZ")
    normal.location = (-880, -920)
    link(geom.outputs["Normal"], normal.inputs[0])
    rising = arithmetic("SUBTRACT", normal.outputs["Z"], .66, "向上表面", (-680, -935))
    step_mask = arithmetic("MULTIPLY", rising, 4.0, "踏面渐变", (-470, -940), True)
    horizontal_limit = color_mix("MIX", in_.outputs["Only Upward"], 1.0, step_mask,
                                 "局部接触区", (-270, -970))
    polish = arithmetic("MULTIPLY", horizontal_limit, in_.outputs["Contact Polish"], "轻微接触磨润", (-15, -620))
    base_rough = color_mix("MIX", in_.outputs["Roughness Mix"], in_.outputs["Source Roughness"],
                           in_.outputs["Material Roughness"], "表面本底粗糙度", (-410, 365))
    fluctuation = arithmetic("MULTIPLY", grain, .46, "微观粗糙差异", (150, 40))
    rough = arithmetic("ADD", base_rough, fluctuation, "保留原面差异", (340, 350))
    worn = arithmetic("SUBTRACT", rough, polish, "接触面粗糙度", (555, 345), True)
    link(worn, out.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (560, 70)
    bump.label = "微面法线，米"
    bump.inputs["Strength"].default_value = .44
    link(fine.outputs["Fac"], bump.inputs["Height"])
    link(in_.outputs["Micro Relief m"], bump.inputs["Distance"])
    link(bump.outputs["Normal"], out.inputs["Normal"])
    return group


def surface_node(material):
    tree = material.node_tree
    if tree is None:
        return None
    output = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if output is None or not output.inputs["Surface"].is_linked:
        return None
    node = output.inputs["Surface"].links[0].from_node
    return node if node.type == "BSDF_PRINCIPLED" else None


def principled(material):
    node = surface_node(material)
    if node is None:
        return None
    for key, fallback in (("Alpha", 1.0), ("Transmission Weight", 0.0), ("Emission Strength", 0.0)):
        socket = node.inputs.get(key)
        if socket and (socket.is_linked or abs(socket.default_value - fallback) > .005):
            return None
    return node


def srgba(value):
    if isinstance(value, tuple):
        return value
    channels = [int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return (*[x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in channels], 1.0)


def architectural_glass(material, kind, tint):
    """仅以同栋照片可辨的玻璃色域调整原槽，沿用现有透明度连接。"""
    surface = surface_node(material)
    if surface is None:
        raise ValueError(f"玻璃无可保留的原节点 {material.name}")
    base = surface.inputs["Base Color"]
    if base.is_linked:
        return
    optical = srgba(tint)
    base.default_value = optical
    opacity = material.diffuse_color[3]
    material.diffuse_color = (*optical[:3], opacity)
    if kind == "martin_glass":
        surface.inputs["Transmission Weight"].default_value = .56
        surface.inputs["IOR"].default_value = 1.47
        surface.inputs["Roughness"].default_value = .23
    elif kind == "museum_glass":
        surface.inputs["Roughness"].default_value = .24


def interior_face_coating(material, normal, inset, tint):
    """同一实体围护两侧的饰面，浅色内面限定在馆内法向和实际内缩位置。"""
    surface = principled(material)
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-875, 720)
    vect = []
    for index, source in enumerate(("True Normal", "Position")):
        dot = nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.location = (-665, 740 - index * 160)
        dot.inputs[1].default_value = normal
        links.new(geom.outputs[source], dot.inputs[0])
        vect.append(dot.outputs["Value"])
    terms = []
    for index, (value, limit) in enumerate(zip(vect, (.88, inset), strict=True)):
        compare = nodes.new("ShaderNodeMath")
        compare.operation = "GREATER_THAN"
        compare.location = (-485, 740 - index * 160)
        compare.inputs[1].default_value = limit
        links.new(value, compare.inputs[0])
        terms.append(compare.outputs[0])
    inside = nodes.new("ShaderNodeMath")
    inside.operation = "MULTIPLY"
    inside.label = "馆内侧面"
    inside.location = (-300, 710)
    for index, term in enumerate(terms):
        links.new(term, inside.inputs[index])
    color = nodes.new("ShaderNodeMixRGB")
    color.label = "馆内浅色墙面"
    color.location = (-105, 725)
    color.inputs[2].default_value = srgba(tint)
    original = surface.inputs["Base Color"].links[0]
    old = original.from_socket
    links.remove(original)
    links.new(inside.outputs[0], color.inputs[0])
    links.new(old, color.inputs[1])
    links.new(color.outputs[0], surface.inputs["Base Color"])



SCHOLAR_GLASS = {
    "scholar_west": ((0.0, "b98c46"), (.18, "628149"), (.38, "dbad60"), (.53, "a98242"),
                     (.61, "e3d7ac"), (.71, "4894ac"), (1., "356984")),
    "scholar_east": ((0.0, "678b42"), (.22, "afad48"), (.37, "c89540"), (.56, "d5a251"),
                     (.72, "aa8235"), (.84, "4c8098"), (1., "5e688d")),
    "scholar_lamp": ((0.0, "782c1c"), (.27, "a14227"), (.43, "ce7529"),
                     (.55, "d69632"), (.66, "eeb954"), (.82, "d29037"), (1., "b86a36")),
}


def scholar_glass(variant, kind):
    """现有两个圆窗和文库灯罩的色域，由各自原有铅条与实体造型继续分格。"""
    surface = principled(variant)
    if surface is None:
        raise ValueError(f"文库饰面缺少可复验的原节点 {variant.name}")
    nodes = variant.node_tree.nodes
    link = variant.node_tree.links.new
    geo = nodes.new("ShaderNodeNewGeometry")
    geo.location = (-790, 30)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-585, -164)
    grain.noise_dimensions = "3D"
    grain.inputs["Scale"].default_value = 24.0 if kind == "scholar_lamp" else 6.0
    grain.inputs["Detail"].default_value = 2.0
    link(geo.outputs["Position"], grain.inputs["Vector"])
    palette = nodes.new("ShaderNodeValToRGB")
    palette.location = (-155, 116)
    palette.label = "照片所见色域，阴影下保持含蓄"
    for i, (coordinate, color) in enumerate(SCHOLAR_GLASS[kind]):
        item = palette.color_ramp.elements[i] if i < 2 else palette.color_ramp.elements.new(coordinate)
        item.position = coordinate
        item.color = srgba(color)
    if kind == "scholar_lamp":
        link(grain.outputs["Fac"], palette.inputs["Fac"])
    else:
        altitude = nodes.new("ShaderNodeSeparateXYZ")
        altitude.location = (-585, 116)
        link(geo.outputs["Position"], altitude.inputs[0])
        bands = nodes.new("ShaderNodeMapRange")
        bands.location = (-385, 127)
        bands.inputs["From Min"].default_value = 26.799
        bands.inputs["From Max"].default_value = 28.687
        link(altitude.outputs["Z"], bands.inputs["Value"])
        radiant = nodes.new("ShaderNodeMixRGB")
        radiant.location = (-214, -91)
        radiant.inputs[0].default_value = .19
        link(bands.outputs["Result"], radiant.inputs[1])
        link(grain.outputs["Fac"], radiant.inputs[2])
        link(radiant.outputs[0], palette.inputs["Fac"])
    link(palette.outputs["Color"], surface.inputs["Base Color"])
    link(palette.outputs["Color"], surface.inputs["Emission Color"])
    surface.inputs["Emission Strength"].default_value = .26 if kind == "scholar_lamp" else .13
    surface.inputs["Roughness"].default_value = .28


def lintel_runoff(material, east_normal, edge_coordinate, top_z):
    """伍沾德堂东侧石雨篷实照中的细窄水线，限向东的石楣前脸。"""
    surface = principled(material)
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new

    def math_node(operation, a, b, location, clamp=False):
        node = nodes.new("ShaderNodeMath")
        node.operation = operation
        node.location = location
        node.use_clamp = clamp
        for index, value in enumerate((a, b)):
            socket = node.inputs[index]
            if isinstance(value, bpy.types.NodeSocket):
                link(value, socket)
            else:
                socket.default_value = value
        return node.outputs[0]

    origin = nodes.new("ShaderNodeNewGeometry")
    origin.location = (-1380, -120)
    normal = nodes.new("ShaderNodeVectorMath")
    normal.operation = "DOT_PRODUCT"
    normal.location = (-1170, -120)
    normal.inputs[1].default_value = east_normal
    link(origin.outputs["True Normal"], normal.inputs[0])
    front = math_node("SUBTRACT", normal.outputs["Value"], .55, (-990, -90), True)
    facing = math_node("MULTIPLY", front, 2.58, (-982, -170), True)
    edge = nodes.new("ShaderNodeVectorMath")
    edge.operation = "DOT_PRODUCT"
    edge.location = (-1170, -355)
    edge.inputs[1].default_value = east_normal
    link(origin.outputs["Position"], edge.inputs[0])
    at_front = math_node("GREATER_THAN", edge.outputs["Value"], edge_coordinate - .037, (-980, -320))
    only_stone_front = math_node("MULTIPLY", facing, at_front, (-780, -75))

    z = nodes.new("ShaderNodeSeparateXYZ")
    z.location = (-1170, -575)
    link(origin.outputs["Position"], z.inputs[0])
    height = math_node("SUBTRACT", z.outputs["Z"], top_z - .665, (-980, -545), True)
    fade = math_node("MULTIPLY", height, 1.51, (-780, -363), True)
    limited = math_node("MULTIPLY", only_stone_front, fade, (-585, -160))

    stretch = nodes.new("ShaderNodeVectorMath")
    stretch.operation = "MULTIPLY"
    stretch.location = (-1165, -780)
    stretch.inputs[1].default_value = (1.55, 7.4, .30)
    link(origin.outputs["Position"], stretch.inputs[0])
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-940, -765)
    noise.inputs["Scale"].default_value = 1.0
    noise.inputs["Detail"].default_value = 2.7
    link(stretch.outputs["Vector"], noise.inputs["Vector"])
    channels = math_node("SUBTRACT", noise.outputs["Fac"], .46, (-725, -675), True)
    veins = math_node("MULTIPLY", channels, 4.2, (-530, -510), True)
    mask = math_node("MULTIPLY", veins, limited, (-365, -215))
    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.label = "只处理靠外的石楣面"
    mix.location = (-230, 680)
    mix.inputs[2].default_value = (.51, .56, .52, 1.0)
    source = surface.inputs["Base Color"].links[0]
    original = source.from_socket
    material.node_tree.links.remove(source)
    link(mask, mix.inputs[0])
    link(original, mix.inputs[1])
    link(mix.outputs[0], surface.inputs["Base Color"])
    roughness = surface.inputs["Roughness"]
    source = roughness.links[0]
    old_roughness = source.from_socket
    material.node_tree.links.remove(source)
    deposit = math_node("MULTIPLY", mask, .13, (-365, -365))
    link(math_node("ADD", old_roughness, deposit, (-180, -302), True), roughness)


def layer(variant, kind, tint, tint_strength, polish, upward, moisture, ceiling_z, stretch, islands=0.0):
    bsdf = principled(variant)
    if bsdf is None:
        raise ValueError(f"不支持的外观节点 {variant.name}")
    material = SURFACES[kind]
    node = variant.node_tree.nodes.new("ShaderNodeGroup")
    node.node_tree = shared_group(court_wood=kind == "court_wood")
    node.name = "R17 Surface Finish"
    node.label = kind
    node.location = (bsdf.location.x - 255, bsdf.location.y + 233)
    source_pins = (("Base Color", "Source Color", "Color"), ("Roughness", "Source Roughness", "Roughness"))
    for source_pin, input_pin, output_pin in source_pins:
        original = bsdf.inputs[source_pin]
        layers = variant.node_tree.links
        if original.is_linked:
            connection = original.links[0]
            previous = connection.from_socket
            layers.remove(connection)
            layers.new(previous, node.inputs[input_pin])
        else:
            value = original.default_value
            if source_pin == "Base Color" and all(abs(channel - .8) < .0001 for channel in value[:3]):
                value = variant.diffuse_color
            node.inputs[input_pin].default_value = value
        layers.new(node.outputs[output_pin], original)
    if not bsdf.inputs["Normal"].is_linked:
        variant.node_tree.links.new(node.outputs["Normal"], bsdf.inputs["Normal"])

    values = {
        "Color Target": srgba(tint) if tint else node.inputs["Source Color"].default_value,
        "Color Mix": tint_strength,
        "Color Scale": material.color_scale,
        "Color Variation": material.color_variation,
        "Micro Scale": material.fine_scale,
        "Micro Relief m": material.bump_m,
        "Material Roughness": material.roughness,
        "Roughness Mix": .94 if kind == "court_wood" else .72,
        "Texture Stretch": stretch,
        "Contact Polish": polish,
        "Only Upward": float(upward),
        "Moisture": moisture,
        "Moisture Ceiling Z": ceiling_z,
        "Individual Brick Variation": islands,
    }
    for name, value in values.items():
        node.inputs[name].default_value = value
    if tint:
        old = variant.diffuse_color
        target = values["Color Target"]
        variant.diffuse_color = tuple((1.0 - tint_strength) * a + tint_strength * b for a, b in zip(old, target))
    if kind == "bronze" and not bsdf.inputs["Metallic"].is_linked:
        bsdf.inputs["Metallic"].default_value = .72
