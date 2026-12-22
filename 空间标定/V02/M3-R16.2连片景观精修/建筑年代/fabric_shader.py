"""Cycles material layers on copies of the existing node trees."""
from hashlib import blake2s
from math import cos, sin

import bpy

from fabric_rules import PARAMETERS, REVISION
from fabric_water import PADDING

RGB = (1., 1., 1., 1.)
METRIC_ROUGHNESS = {
    "mortar": (220., .00035, .052), "brick": (114., .00028, .046),
    "stone": (203., .00024, .032), "tile": (240., .000105, .025),
    "paint": (340., .00015, .036), "wood": (95., .00016, .023),
    "textile": (272., .00017, .043), "metal": (200., .000052, .026),
    "coated metal": (230., .000085, .037), "polymer": (270., .000062, .026),
    "roof membrane": (144., .00030, .057),
}
FIELD_MODES = {"facade", "portico fascia", "joinery", "grip exterior", "service",
               "walk exterior", "tread exterior", "roof", "mark"}


def socket(tree, name, direction, kind="Float", default=None):
    s = tree.interface.new_socket(name=name, in_out=direction, socket_type="NodeSocket"+kind)
    if default is not None:
        s.default_value = default
    return s


class Nodes:
    def __init__(self, tree):
        self.tree = tree
        self.next_row = {}

    def node(self, klass, label, column):
        n = self.tree.nodes.new(klass)
        n.label = label
        n.width = 187
        row = self.next_row.get(column, 0)
        n.location = (column*230, -row)
        self.next_row[column] = row + 170
        return n

    def put(self, target, value):
        if value is None:
            return
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, target)
        else:
            target.default_value = value

    def calc(self, op, a, b=None, label="", column=2):
        n = self.node("ShaderNodeMath", label or op, column)
        n.operation = op
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs[0]

    def add(self, a, b, label="", column=2):
        return self.calc("ADD", a, b, label, column)

    def sub(self, a, b, label="", column=2):
        return self.calc("SUBTRACT", a, b, label, column)

    def mul(self, a, b, label="", column=2):
        return self.calc("MULTIPLY", a, b, label, column)

    def remap(self, v, minimum, maximum, low, high, label, column=3, smooth=True):
        n = self.node("ShaderNodeMapRange", label, column)
        n.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
        n.clamp = True
        for j, val in enumerate((v, minimum, maximum, low, high)):
            self.put(n.inputs[j], val)
        return n.outputs[0]

    def vector(self, a, b, op, label, column):
        n = self.node("ShaderNodeVectorMath", label, column)
        n.operation = op
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs["Value"] if op == "DOT_PRODUCT" else n.outputs["Vector"]

    def combine(self, x, y, z, label, column):
        n = self.node("ShaderNodeCombineXYZ", label, column)
        self.put(n.inputs[0], x)
        self.put(n.inputs[1], y)
        self.put(n.inputs[2], z)
        return n.outputs[0]

    def separate(self, source, label, column):
        n = self.node("ShaderNodeSeparateXYZ", label, column)
        self.put(n.inputs[0], source)
        return n.outputs

    def rotate(self, vector, angle, label, column):
        n = self.node("ShaderNodeVectorRotate", label, column)
        n.rotation_type = "Z_AXIS"
        n.inputs["Angle"].default_value = angle
        self.put(n.inputs["Vector"], vector)
        return n.outputs["Vector"]

    def mix(self, factor, old, new, label, column=7, mode="MIX"):
        n = self.node("ShaderNodeMixRGB", label, column)
        n.blend_type = mode
        self.put(n.inputs[0], factor)
        self.put(n.inputs[1], old)
        self.put(n.inputs[2], new)
        return n.outputs[0]

    def noise(self, vector, scale, detail, roughness, label, column=2):
        n = self.node("ShaderNodeTexNoise", label, column)
        n.noise_dimensions = "3D"
        self.put(n.inputs["Vector"], vector)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = roughness
        return n.outputs["Fac"]


def make_field(part, atlas):
    tree = bpy.data.node_groups.new(f"R16.2 {part} · 降雨与墙脚场", "ShaderNodeTree")
    for name in ("Sill runoff", "Ground damp", "Sun exposure"):
        socket(tree, name, "OUTPUT")
    g = Nodes(tree)
    out = g.node("NodeGroupOutput", "方位、墙脚、实际雨痕", 10)
    geo = g.node("ShaderNodeNewGeometry", "世界米制坐标", -4)
    adjusted = g.vector(geo.outputs["Position"], atlas.origin, "SUBTRACT", "定向原点", -3)
    xyz = g.separate(g.rotate(adjusted, -atlas.theta, "楼栋局部坐标", -2), "横纵跨度与标高", -1)
    normal = g.rotate(geo.outputs["True Normal"], -atlas.theta, "立面真实法向", -2)
    normal_xyz = g.separate(normal, "四向侧面", -1)
    nx, ny, nz = normal_xyz
    along_y = g.calc("GREATER_THAN", g.calc("ABSOLUTE", nx), g.calc("ABSOLUTE", ny), "东西面采用 Y 纵坐标", 3)
    index_x = g.calc("LESS_THAN", nx, 0., "东或西", 3)
    index_y = g.add(2., g.calc("LESS_THAN", ny, 0., "北或南", 3), "南北面图块", 4)
    index = g.add(index_y, g.mul(along_y, g.sub(index_x, index_y)), "方位对应图块", 5)
    x0, sx, y0, sy, hz, z0 = atlas.extent
    ux = g.remap(xyz["X"], x0, x0+sx, 0., 1., "X 米制范围", 1, smooth=False)
    uy = g.remap(xyz["Y"], y0, y0+sy, 0., 1., "Y 米制范围", 1, smooth=False)
    uv_x = g.add(ux, g.mul(along_y, g.sub(uy, ux)), "水平查表", 6)
    rows = atlas.row_height+2*PADDING
    per_pixel = 1.0/(4*rows)
    z = g.remap(xyz["Z"], z0, z0+hz, PADDING*per_pixel, (rows-PADDING)*per_pixel, "实际标高查表", 1, smooth=False)
    uv_y = g.add(g.mul(index, .25), z, "纵向查表", 6)
    img = g.node("ShaderNodeTexImage", "R 雨线 · G 墙脚 · B 对应墙深", 7)
    img.image = atlas.image
    img.extension = "EXTEND"
    img.interpolation = "Linear"
    g.put(img.inputs["Vector"], g.combine(uv_x, uv_y, 0., "定位到同向墙面", 6))
    r, damp, height_weighted = g.separate(img.outputs["Color"], "实构件控制带", 8)
    pos_d = g.add(uy, g.mul(along_y, g.sub(ux, uy)), "相邻平行墙区分", 6)
    depth = g.calc("DIVIDE", height_weighted, g.calc("MAXIMUM", r, .007), "从雨量恢复墙深", 8)
    normalized = g.calc("ABSOLUTE", g.sub(depth, pos_d), None, "与实际挂接墙的距离", 8)
    exact_wall = g.remap(normalized, .006, max(.025, 1.48/min(sx, sy)), 1., 0., "限定本墙", 8)
    vertical = g.remap(g.calc("ABSOLUTE", nz), .38, .77, 1., 0., "横面避开立面雨线", 7)
    g.put(out.inputs["Sill runoff"], g.mul(g.mul(r, exact_wall), vertical))
    g.put(out.inputs["Ground damp"], g.mul(damp, vertical))
    dot = g.vector(geo.outputs["True Normal"], (-.40, -.70, .55), "DOT_PRODUCT", "朝西南和上方的晾干面", 6)
    sun = g.remap(dot, -.62, .76, .20, 1., "方向性日晒", 8)
    g.put(out.inputs["Sun exposure"], sun)
    return tree


GROUP_INPUTS = (
    ("Original Base Color", "Color", RGB),
    ("Original Roughness", "Float", .57),
    ("Original Normal", "Vector", None),
    ("Original Metal", "Float", 0.),
    ("Age response", "Float", .7),
    ("Runoff response", "Float", .5),
    ("Damp response", "Float", .5),
    ("Wear response", "Float", .6),
    ("Sill runoff", "Float", 0.),
    ("Ground damp", "Float", 0.),
    ("Sun exposure", "Float", 0.),
    ("Solar response", "Float", .5),
    ("Deposit tint", "Color", (.72, .68, .59, 1.)),
    ("Algae tint", "Color", (.56, .60, .40, 1.)),
)
GROUP_OUTPUTS = (("Base Color", "Color"), ("Roughness", "Float"), ("Normal", "Vector"), ("Metallic", "Float"))


def _contrast_variation(g, geo, kind, age, broad_noise):
    amount = {"brick": .14, "mortar": .095, "tile": .095, "roof membrane": .10,
              "wood": .055, "stone": .075}.get(kind, .050)
    v = broad_noise
    if kind in {"brick", "tile"}:
        random = geo.outputs.get("Random Per Island")
        if random is not None:
            v = g.add(g.mul(broad_noise, .61), g.mul(random, .39), "单片烧成、批次和分格", 3)
    centred = g.sub(v, .5, "围绕原饰面色值变化", 3)
    return g.add(1., g.mul(g.mul(centred, age), amount*2.), "保留原底色", 4)


def _wet_profile(g, args, pos, fine, mode, kind):
    elongated = g.vector(pos, (1.55, 1.55, .36), "MULTIPLY", "与竖向径流同向的细纹", 1)
    streak_noise = g.noise(elongated, 8.0, 2.0, .64, "矿物水线断续", 2)
    local_shape = g.remap(streak_noise, .24, .76, .28, 1., "雨线断续及强弱", 3)
    rain = g.mul(g.mul(args["Sill runoff"], args["Runoff response"]), local_shape, "檐口窗台排水", 4)
    foot_noise = g.noise(pos, 5.9, 2.6, .72, "墙脚颗粒与短斑", 2)
    wet = g.mul(args["Ground damp"], args["Damp response"], "晚干的墙脚", 4)
    wet = g.mul(wet, g.remap(foot_noise, .23, .76, .29, 1., "墙脚半连续润湿", 3))
    if kind in {"paint", "mortar", "brick", "stone"}:
        green = g.mul(wet, g.remap(fine, .43, .71, .0, .8, "阴湿区剥离的微生物边缘", 5))
    else:
        green = g.mul(wet, .21, "致密釉和留缝积尘", 5)
    if mode == "mark":
        return g.mul(rain, .19), g.mul(wet, .10), g.mul(green, .06)
    return rain, wet, green


def _contact(g, mode, k, top, surface):
    gx, gy, gz = k
    if mode.startswith(("tread", "walk")):
        # Cross the shorter axis on treads and the longer axis in circulation lanes.
        tread = mode.startswith("tread")
        cross = (gy if surface.wear_axis else gx) if tread else (gx if surface.wear_axis else gy)
        delta = g.calc("ABSOLUTE", g.sub(cross, .50), None, "高使用率通行中段", 3)
        main = g.remap(delta, .035, .37 if tread else .48, 1., .04, "以渐变表示常走的范围", 4)
        if tread:
            side = g.calc("ABSOLUTE", g.sub(delta, .29), None, "侧边两条分散的通行线", 3)
            side = g.remap(side, .02, .15, .29, .0, "侧线弱于中线", 4)
            main = g.calc("MAXIMUM", main, side)
        return g.mul(main, top, "限制在实际踏面", 5)
    if mode.startswith("grip"):
        return g.remap(gz, .48, .89, .12, 1., "握住栏杆上部和扶手", 4)
    if mode == "hardware":
        return g.remap(gz, .19, .68, .19, .62, "金属反复接触", 4)
    if mode == "door leaf":
        f = gx if not surface.wear_axis else gy
        edge = g.calc("ABSOLUTE", g.sub(f, .5), None, "门扇开合侧", 3)
        edge = g.remap(edge, .25, .47, 0., 1., "门边接触", 4)
        waist = g.calc("ABSOLUTE", g.sub(gz, .51), None, "手摸的通常高度", 3)
        return g.mul(edge, g.remap(waist, .02, .145, 1., 0., "把手边缘接触范围", 4), column=5)
    if mode == "seat or table":
        edge = g.calc("MAXIMUM", g.calc("ABSOLUTE", g.sub(gx, .5)), g.calc("ABSOLUTE", g.sub(gy, .5)))
        contact = g.remap(edge, .13, .47, .24, .91, "桌沿及织物受压区", 4)
        return g.mul(g.remap(gz, .32, .93, .20, 1., "坐面和桌面", 4), contact, column=5)
    return 0.


def make_layer(surface):
    mode, kind = surface.mode, surface.kind
    variant_axis = surface.wear_axis if mode in {"walk exterior", "walk interior", "tread exterior",
                                                "tread interior", "door leaf", "seat or table"} or kind == "wood" else 0
    title = f"R16.2 · {mode} / {kind} / {variant_axis}"
    found = bpy.data.node_groups.get(title)
    if found and found.get("r162_fabric_revision") == REVISION:
        return found
    tree = bpy.data.node_groups.new(title, "ShaderNodeTree")
    tree["r162_fabric_revision"] = REVISION
    for name, kind_socket, default in GROUP_INPUTS:
        socket(tree, name, "INPUT", kind_socket, default)
    for name, kind_socket in GROUP_OUTPUTS:
        socket(tree, name, "OUTPUT", kind_socket)
    g = Nodes(tree)
    args = g.node("NodeGroupInput", "沿用原饰面、物理作用参数", -3).outputs
    out = g.node("NodeGroupOutput", "材质分层输出", 11).inputs
    geo = g.node("ShaderNodeNewGeometry", "世界米制微纹理", -3)
    frame = g.node("ShaderNodeTexCoord", "构件表面相对坐标", -3)
    pos = geo.outputs["Position"]
    normal = g.separate(geo.outputs["True Normal"], "实际面法向", 0)
    object_coords = g.separate(frame.outputs["Generated"], "触点区域", 0)
    top = g.remap(normal["Z"], .40, .88, 0., 1., "朝上的实体表面", 3)
    default_roughness = args["Original Roughness"]
    default_color = args["Original Base Color"]
    initial_normal = args["Original Normal"]
    default_metal = args["Original Metal"]
    age = args["Age response"]
    freq, distance, micro_roughness = METRIC_ROUGHNESS[kind]
    metric = pos
    if kind == "wood":
        stretch = (.13, 2.25, .77) if surface.wear_axis == 0 else (2.25, .13, .77)
        if mode in {"door leaf", "joinery"}:
            stretch = (2.1, 2.1, .10)
        metric = g.vector(pos, stretch, "MULTIPLY", "顺木材纤维", 1)
    elif kind in {"textile", "metal", "coated metal"}:
        scale = (.57, 1.9, 1.15) if kind == "textile" else (.14, 1.6, 1.6)
        metric = g.vector(pos, scale, "MULTIPLY", "细丝和拉丝方向", 1)
    grain = g.noise(metric, freq, 2., .61, "有尺寸的微观颗粒", 2)
    coarse = g.noise(pos, 1.15 if mode == "facade" else 3.6, 2., .67, "材料批次及自然低频", 2)
    gain = _contrast_variation(g, geo, kind, age, coarse)
    base_color = g.mix(1., default_color, gain, "原材质上的低幅差异", 6, mode="MULTIPLY")
    partial_roughness = g.add(default_roughness, g.mul(g.sub(grain, .5), micro_roughness*2.), "细颗粒反射")
    metallic = default_metal
    height_texture = grain
    if mode in {"facade", "portico fascia", "joinery", "mark"}:
        rain, damp, green = _wet_profile(g, args, pos, grain, mode, kind)
        sun_ray = g.mul(args["Sun exposure"], args["Solar response"])
        faint = g.mul(g.mul(sun_ray, age), .051 if kind in {"wood", "brick", "paint", "coated metal"} else .021)
        pale = (.74, .71, .65, 1.) if kind == "paint" else (.64, .59, .50, 1.)
        base_color = g.mix(faint, base_color, pale, "日晒下的轻微褪色", 7)
        base_color = g.mix(g.mul(rain, .71), base_color, args["Deposit tint"], "檐下和窗台局部沉积", 8, mode="MULTIPLY")
        base_color = g.mix(g.mul(damp, .52), base_color, (.57, .59, .54, 1.), "湿墙脚暗化", 8, mode="MULTIPLY")
        base_color = g.mix(g.mul(green, .56), base_color, args["Algae tint"], "点状苔色限底脚", 9, mode="MULTIPLY")
        partial_roughness = g.add(partial_roughness, g.sub(g.mul(rain, .125), g.mul(damp, .17)), "沉积增粗糙、含湿减粗糙", 8)
        height_texture = g.add(grain, g.mul(rain, .12), "少量矿物颗粒")
        if mode == "portico fascia":
            # This one stone fascia shows clear, narrow vertical marks in the 2026 head-on photograph.
            front = g.vector(geo.outputs["True Normal"], (.976, -.220, 0.), "DOT_PRODUCT", "东向迎雨的楣额", 2)
            front = g.remap(front, .56, .94, 0., 1., "只作用在石楣东面", 3)
            upper = g.remap(object_coords["Z"], .82, .99, .03, .82, "从现有楣顶向下衰减", 4)
            fibre = g.vector(pos, (1.8, 1.8, .155), "MULTIPLY", "沿楣额垂下的窄痕", 1)
            streaks = g.noise(fibre, 4.3, 2.8, .64, "照片可见的不等宽水线", 2)
            narrow = g.remap(streaks, .47, .72, 0., 1., "压低无水线的大面", 4)
            band = g.mul(g.mul(front, upper), narrow, "确认部位的风化幅度", 6)
            base_color = g.mix(band, base_color, (.39, .45, .37, 1.), "楣前局部石灰水线", 9, mode="MULTIPLY")
            partial_roughness = g.add(partial_roughness, g.mul(band, .18), "矿物沉积粗糙度", 8)
    elif mode == "roof":
        weather = g.mul(g.mul(top, age), g.remap(coarse, .28, .77, .16, .89, "面层日晒与积尘", 4))
        base_color = g.mix(g.mul(weather, .23), base_color, args["Deposit tint"], "上坡旧表面局部晦化", 7, mode="MULTIPLY")
        base_color = g.mix(g.mul(weather, .04), base_color, (.52, .50, .44, 1.), "局部较浅的露天片区", 8)
        partial_roughness = g.add(partial_roughness, g.mul(weather, .14), "晴干较粗糙的屋面", 8)
    elif mode == "service":
        stain = g.mul(age, g.remap(object_coords["Z"], .18, .62, .85, .04, "冷凝出口及设备下沿", 4))
        natural = g.mul(stain, g.remap(coarse, .28, .71, .13, .70, "小块镀层氧化", 5))
        base_color = g.mix(g.mul(natural, .26), base_color, args["Deposit tint"], "维护过的机壳褪色及风口灰边", 7, mode="MULTIPLY")
        partial_roughness = g.add(partial_roughness, g.mul(natural, .16), "局部粉化的粗糙度", 8)
        if kind == "coated metal":
            metallic = g.add(default_metal, g.mul(natural, .16), "少量涂层薄处露底", 8)
    elif mode in {"interior base", "repaint interior"}:
        if mode == "repaint interior":
            base_color = g.mix(g.remap(coarse, .29, .73, .1, .64, "矿物漆微幅色差", 4),
                               (.64, .613, .558, 1.), (.71, .683, .639, 1.), "教学内墙暖白罩面", 7)
            partial_roughness = g.add(.64, g.mul(grain, .16))
            initial_normal = geo.outputs["Normal"]
        foot = g.remap(object_coords["Z"], .014, .105, 1., 0., "踢脚线以上的细微蹭痕", 4)
        scuffs = g.mul(g.mul(foot, age), g.remap(coarse, .47, .83, 0., .32, "局部鞋和保洁接触", 5))
        base_color = g.mix(g.mul(scuffs, .46), base_color, (.64, .61, .55, 1.), "墙角低位旧漆", 8, mode="MULTIPLY")
        partial_roughness = g.add(partial_roughness, g.mul(scuffs, .11), "旧漆摩擦区", 8)
    else:
        mask = _contact(g, mode, object_coords, top, surface)
        contact = g.mul(mask, args["Wear response"], "位于接触区域的使用磨损", 6)
        polish_range = {"textile": -.07, "wood": -.19, "metal": -.18, "coated metal": -.14,
                        "tile": -.16, "stone": -.18, "polymer": -.105}.get(kind, -.09)
        partial_roughness = g.add(partial_roughness, g.mul(contact, polish_range), "重复触碰抛光", 8)
        base_color = g.mix(g.mul(contact, .073), base_color, (.81, .76, .66, 1.), "接触区域的轻微色温差", 8)
        if mode in {"tread exterior", "walk exterior"}:
            rain = g.mul(args["Ground damp"], .13)
            base_color = g.mix(rain, base_color, (.63, .65, .61, 1.), "近地边侧湿痕", 9, mode="MULTIPLY")
        if kind == "coated metal" and (mode.startswith("grip") or mode == "hardware"):
            metallic = g.add(default_metal, g.mul(contact, .19), "反复接触的少量金属露底", 8)
        height_texture = g.mul(grain, g.sub(1., g.mul(contact, .51)), "接触区压实微法线")
    bump = g.node("ShaderNodeBump", "毫米级的材质微法线", 10)
    g.put(bump.inputs["Normal"], initial_normal)
    g.put(bump.inputs["Height"], height_texture)
    bump.inputs["Strength"].default_value = .62
    bump.inputs["Distance"].default_value = distance
    g.put(out["Normal"], bump.outputs["Normal"])
    g.put(out["Base Color"], base_color)
    roughness = g.calc("MINIMUM", g.calc("MAXIMUM", partial_roughness, .11), .96, "保持物理粗糙度边界", 9)
    g.put(out["Roughness"], roughness)
    if metallic != default_metal:
        metallic = g.calc("MINIMUM", metallic, 1.0, "保持金属度范围", 10)
    g.put(out["Metallic"], metallic)
    return tree


def primary_pbr(m):
    if not m or not m.node_tree:
        return None
    nodes = m.node_tree.nodes
    principled = [n for n in nodes if n.type == "BSDF_PRINCIPLED"]
    protected = {"BSDF_GLASS", "BSDF_TRANSPARENT", "EMISSION", "HOLDOUT"}
    if len(principled) != 1 or any(n.type in protected for n in nodes):
        return None
    bsdf = principled[0]
    for name in ("Transmission Weight", "Emission Strength", "Alpha"):
        value = bsdf.inputs[name]
        limit = .99 if name == "Alpha" else .0001
        active = value.default_value < limit if name == "Alpha" else value.default_value > limit
        if active or value.is_linked:
            return None
    return bsdf


def coat_material(part, material, surface, field):
    digest = blake2s(f"{REVISION}|{part}|{material.name}|{surface}".encode(), digest_size=5).hexdigest()
    title = f"R16.2 · {part} · {digest} · {surface.kind}"
    existing = bpy.data.materials.get(title)
    if existing is not None and existing.get("r162_fabric_revision") == REVISION:
        return existing
    new = material.copy()
    new.name = title
    new["r162_fabric_revision"] = REVISION
    new["r162_fabric_part"] = part
    new["r162_fabric_source_name"] = material.name
    new["r162_fabric_surface_group"] = surface.mode
    new["r162_fabric_physical_family"] = surface.kind
    new["r162_fabric_period"] = surface.period
    new["r162_fabric_params"] = [surface.wetness, surface.ageing, surface.contact, surface.wear_axis]
    new["r162_fabric_age_evidence"] = "inferred"
    new["r162_fabric_source"] = material
    g = Nodes(new.node_tree)
    bsdf = primary_pbr(new)
    assert bsdf is not None, material.name
    layer = g.node("ShaderNodeGroup", f"R16.2 · {surface.period}", 0)
    layer.node_tree = make_layer(surface)
    layer.location = (bsdf.location.x-300., bsdf.location.y)
    layer.width = 245.
    layer.label = f"{surface.mode} · {surface.kind}"
    layer.name = "R16.2 PBR surface layer"
    if field and surface.mode in FIELD_MODES:
        flow = g.node("ShaderNodeGroup", "实构件径流和墙脚", 0)
        flow.node_tree = field
        flow.location = (layer.location.x-300, layer.location.y-510.)
        for pin in ("Sill runoff", "Ground damp", "Sun exposure"):
            g.put(layer.inputs[pin], flow.outputs[pin])
    params = PARAMETERS[part]
    for pin, value in {
        "Age response": surface.ageing, "Runoff response": surface.wetness*params["rain"],
        "Damp response": surface.wetness*params["damp"], "Wear response": surface.contact,
        "Solar response": params["solar"], "Deposit tint": (*params["deposit_rgb"], 1.),
        "Algae tint": (*params["moss_rgb"], 1.),
    }.items():
        g.put(layer.inputs[pin], value)
    for name, _ in GROUP_OUTPUTS:
        src = bsdf.inputs[name]
        original = next(iter(src.links), None)
        destination = layer.inputs[{"Base Color": "Original Base Color", "Roughness": "Original Roughness",
                                    "Normal": "Original Normal", "Metallic": "Original Metal"}[name]]
        if original:
            g.put(destination, original.from_socket)
        elif name == "Normal":
            geo = g.node("ShaderNodeNewGeometry", "原法向输入", 0)
            geo.location = (layer.location.x-300, layer.location.y-280.)
            g.put(destination, geo.outputs["Normal"])
        else:
            g.put(destination, src.default_value)
        g.put(src, layer.outputs[name])
    return new
