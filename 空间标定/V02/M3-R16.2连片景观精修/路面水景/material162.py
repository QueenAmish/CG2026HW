"""Meter-scaled hardscape weathering over the existing PBR and planting masks."""

from dataclasses import dataclass
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "参数"
PREFIX = "R162/SURFACE/"
RAIN = "R16.2 · 路面雨后"


class Graph:
    def __init__(self, tree, origin=(0, 0)):
        self.tree = tree
        self.origin = origin
        self.rows = {}

    def set(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def node(self, kind, label, column, values=None):
        node = self.tree.nodes.new(kind)
        node.label = label
        row = self.rows.get(column, 0)
        node.location = (self.origin[0] + 225 * column, self.origin[1] - 200 * row)
        self.rows[column] = row + 1
        if values:
            for key, value in values.items():
                self.set(node.inputs[key], value)
        return node

    def math(self, op, a, b=None, c=None, *, column=3, label=""):
        node = self.node("ShaderNodeMath", label, column)
        node.operation = op
        for socket, value in zip(node.inputs, (a, b, c)):
            if value is not None:
                self.set(socket, value)
        return node.outputs[0]

    def vector(self, op, a, b=None, *, column=1, label=""):
        node = self.node("ShaderNodeVectorMath", label, column)
        node.operation = op
        self.set(node.inputs[0], a)
        if b is not None:
            self.set(node.inputs["Scale"] if op == "SCALE" else node.inputs[1], b)
        return node.outputs["Value"] if op in ("DOT_PRODUCT", "DISTANCE", "LENGTH") else node.outputs[0]

    def noise(self, p, scale, detail=2.0, *, column=2, label=""):
        node = self.node("ShaderNodeTexNoise", label, column)
        self.set(node.inputs["Vector"], p)
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = .62
        return node.outputs["Fac"]

    def range(self, value, a, b, c=0.0, d=1.0, *, column=4, label=""):
        node = self.node("ShaderNodeMapRange", label, column, {
            "Value": value, "From Min": a, "From Max": b, "To Min": c, "To Max": d,
        })
        node.interpolation_type = "SMOOTHSTEP"
        node.clamp = True
        return node.outputs["Result"]

    def color(self, factor, a, b, *, mode="MIX", column=6, label=""):
        node = self.node("ShaderNodeMixRGB", label, column, {0: factor, 1: a, 2: b})
        node.blend_type = mode
        return node.outputs[0]

    def scalar_mix(self, factor, a, b, *, column=7, label=""):
        diff = self.math("SUBTRACT", b, a, column=column - 1)
        return self.math("MULTIPLY_ADD", factor, diff, a, column=column, label=label)

    def bump(self, height, strength, distance, under=None, *, column=7, label=""):
        node = self.node("ShaderNodeBump", label, column, {
            "Height": height, "Strength": strength, "Distance": distance,
        })
        if under is not None:
            self.set(node.inputs["Normal"], under)
        return node.outputs["Normal"]

    def field(self, record, p, label):
        x0, y0, x1, y1 = record["bounds_m"]
        local = self.vector("SUBTRACT", p, (x0, y0, 0), label="V01 局部原点")
        uv = self.vector("MULTIPLY", local, (1 / (x1 - x0), 1 / (y1 - y0), 0), column=2)
        filename = str(DATA / record["file"])
        image = bpy.data.images.load(filename, check_existing=True)
        image.colorspace_settings.name = "Non-Color"
        image.alpha_mode = "CHANNEL_PACKED"
        if not image.packed_file:
            image.pack()
        tex = self.node("ShaderNodeTexImage", label, 3, {"Vector": uv})
        tex.image = image
        tex.extension = "CLIP"
        tex.interpolation = "Linear"
        split = self.node("ShaderNodeSeparateColor", "读取独立物理通道", 4, {0: tex.outputs["Color"]})
        return (*[split.outputs[k] for k in ("Red", "Green", "Blue")], tex.outputs["Alpha"])


def drive_value(output, scene, expression, variables):
    driver = output.driver_add("default_value").driver
    for name, path in variables.items():
        item = driver.variables.new()
        item.name = name
        item.type = "SINGLE_PROP"
        target = item.targets[0]
        target.id_type = "SCENE"
        target.id = scene
        target.data_path = path
    driver.expression = expression
    return driver


def time_value(g, scene, title="动画时间（秒）", column=0):
    value = g.node("ShaderNodeValue", title, column)
    drive_value(value.outputs[0], scene, "frame * ratio / fps", {
        "fps": "render.fps",
        "ratio": "render.fps_base",
    })
    return value.outputs[0]


def scene_control(g, scene, prop, title, column=0):
    node = g.node("ShaderNodeValue", title, column)
    drive_value(node.outputs[0], scene, "v", {"v": f'["{prop}"]'})
    return node.outputs[0]


@dataclass(frozen=True)
class Finish:
    label: str
    kind: str
    field: str
    micro_m: float
    relief_m: float
    weather: float
    wear: float
    tint: tuple = (1., 1., 1.)
    shore: str = ""
    riser: float = 0.


FINISHES = {
    "city_asphalt": Finish("滨江东路密配沥青", "asphalt", "city_motor", .0058, .0010, .32, .29, (.94, .97, 1.01)),
    "city_slow": Finish("北门隧道洞口慢行沥青", "asphalt", "city_walk", .0048, .00078, .16, .13, (.95, .98, .98)),
    "city_slow_concrete": Finish("北门隧道新铺水泥砼", "stone", "city_walk", .0047, .00084, .16, .14, (.99, .99, .97)),
    "city_concrete": Finish("北门与滨江步行硬地", "stone", "city_walk", .0060, .00125, .30, .21, (.95, .93, .89)),
    "city_curb": Finish("市政凿面压石", "edge", "city_walk", .0068, .00162, .32, .17, (.98, .99, .97)),
    "city_quay": Finish("珠江岸墙与潮痕", "wet_stone", "", .0095, .00200, .40, .19, (1.02, .99, .94), "pearl", .48),
    "city_coping": Finish("珠江步道压顶", "wet_stone", "", .0062, .00150, .30, .09, (.96, .97, .94), "pearl", .48),
    "city_wall": Finish("市政挡墙矿物与排水痕", "edge", "", .0080, .00175, .41, .08, (.99, .974, .926)),
    "yuanbei": Finish("园北路细粒沥青", "asphalt", "campus_motor", .0050, .00098, .27, .22, (.974, 1., 1.005)),
    "gym_road": Finish("体育馆接驳夹道沥青", "asphalt", "song_motor", .0048, .00092, .25, .25, (.96, .97, .98)),
    "service": Finish("岭南学院服务窄道", "asphalt", "lingnan", .0050, .00108, .37, .17, (1.01, 1., .96)),
    "yixian": Finish("逸仙路翻修花岗岩", "stone", "campus_walk", .0048, .00110, .25, .19, (1.04, 1.01, .96)),
    "north_plaza": Finish("北门广场分带硬面", "stone", "campus_walk", .0052, .00115, .28, .17, (1.006, .989, .956)),
    "north_walk": Finish("北湖北门浅石步道", "stone", "campus_walk", .0055, .00128, .34, .21, (1.028, 1.005, .968)),
    "north_edge": Finish("北湖路缘花岗岩", "edge", "campus_walk", .0062, .00148, .30, .16),
    "north_coping": Finish("北湖低石压顶", "wet_stone", "", .0048, .00122, .33, .11, (1.005, 1.006, .996), "north", .094),
    "north_wet": Finish("北湖砂浆与湿石脚", "wet_stone", "", .0080, .00185, .43, .11, (1.01, 1.015, .973), "north", .107),
    "song_granite": Finish("2020 年松园路花岗岩", "stone", "song_walk", .0046, .00112, .25, .23, (1.005, 1., .974)),
    "song_plaza": Finish("松涛园北侧浅灰方板", "stone", "song_walk", .0052, .00104, .23, .18, (.99, .99, .974)),
    "song_warm": Finish("松涛园暖灰院坪", "stone", "song_walk", .0051, .00130, .32, .18, (1.027, 1.01, .969)),
    "song_path": Finish("湖畔水洗石与林径", "aggregate", "song_walk", .0080, .00160, .37, .24, (.985, .966, .941)),
    "song_step": Finish("松园湖亲水台地露骨料", "wet_stone", "song_walk", .0082, .00172, .39, .22, (1.018, 1., .959), "song", .123),
    "song_wet": Finish("松园湖湖岸湿石", "wet_stone", "", .0073, .00152, .42, .08, (1.020, 1.012, .976), "song", .12),
    "song_edge": Finish("松园湖栏顶及校道路缘", "edge", "song_walk", .0056, .00128, .34, .11),
    "song_joint": Finish("松园石缝沉积", "joint", "song_walk", .0079, .00108, .32, .08, (1.08, 1.025, .958)),
    "ln_granite": Finish("岭南园路浅暖灰花岗岩", "stone", "lingnan", .0045, .00112, .29, .21, (1.031, .998, .968)),
    "ln_stone": Finish("岭南林径灰石料", "stone", "lingnan", .0059, .00120, .38, .24, (.985, .978, .934)),
    "ln_edge": Finish("岭南园路分段缘石", "edge", "lingnan", .0068, .00130, .38, .13, (1.01, .995, .961)),
    "ln_brick": Finish("岭南院径块砖", "aggregate", "lingnan", .0064, .00122, .32, .18, (1.049, 1.012, .962)),
    "ln_bed": Finish("岭南块石接缝细砂", "joint", "lingnan", .0096, .00178, .32, .11, (1.02, .990, .915)),
    "chao_stone": Finish("超泉浅灰石压顶", "wet_stone", "", .0050, .00118, .30, .12, (1.01, .99, .97), "chao", .12),
    "chao_tile": Finish("超泉浅蓝砖釉及水线", "tile", "", .0029, .00033, .24, .08, (.78, .95, 1.10), "chao", .055),
    "chao_metal": Finish("超泉喷口的铜合金暗色", "metal", "", .0037, .00042, .32, .15, (.99, 1.01, .90), "chao", .055),
    "mark_city": Finish("市政热熔标线磨耗", "paint", "city_motor", .0038, .00046, .24, .20),
    "mark_campus": Finish("校园过街标线磨耗", "paint", "song_motor", .0042, .00058, .26, .23),
    "iron": Finish("旧铸铁箅与雨水口", "metal", "", .0032, .00047, .36, .13, (.99, 1.01, .97)),
    "channel": Finish("雨箅下槽与接缝砂浆", "joint", "", .0072, .00153, .40, .09, (.95, .95, .92)),
}


def time_of_wetness(g, p, bands, scene, exposed_paving):
    field_wear, edge, patch, seal = bands
    variation = g.noise(p, .31, 2.7, label="尺度数米的旧铺养护差异")
    mottling = g.noise(p, 2.1, 2.4, label="局部干湿与踩踏断续")
    rain = scene_control(g, scene, RAIN, "统一雨后强度 0–1")
    shelter = g.range(mottling, .30, .78, .07, .70, label="只在背阴或近缘形成暗斑")
    wet_edge = g.math("MULTIPLY", edge, shelter, column=5)
    wet_rain = g.math("MULTIPLY_ADD", rain, .85, .24, column=4)
    damp = g.math("MULTIPLY", wet_edge, wet_rain, column=6)
    if exposed_paving:
        film = g.range(variation, .26, .76, .09, .63, column=5, label="阵雨后硬面残留的薄水膜")
        damp = g.math("MAXIMUM", damp, g.math("MULTIPLY", rain, film, column=6), column=7)
    footfall = g.math("MULTIPLY", field_wear, g.range(variation, .22, .80, .40, 1.), column=5)
    return variation, mottling, footfall, damp, patch, seal


def tidal_or_pool(g, level, rise, p, z, mottling, fine):
    irregular = g.noise(g.vector("MULTIPLY", p, (1., 1., 2.2)), 2.70, 2.3, label="水线小幅不均")
    line = g.math("MULTIPLY_ADD", irregular, rise * .51, level + rise * .52, column=4)
    delta = g.math("SUBTRACT", z, line, column=5)
    damp = g.range(delta, -rise * .30, rise * .15, .98, .0, label="返湿区域与干压顶间过渡")
    trace = g.range(g.math("ABSOLUTE", delta, column=5), .002, min(.056, rise * .32), .85, .0,
                    label="显水线上方的沉积带")
    asym = g.math("MULTIPLY", g.range(mottling, .47, .74, .05, .8), g.range(fine, .29, .72, .10, .95), column=6)
    moss = g.math("MULTIPLY", trace, asym, column=7, label="湿缝微苔的沿岸簇状分布")
    return damp, trace, moss


def caustic_field(g, scene, p, z, level):
    time = time_value(g, scene, "浅池光纹随风变化")
    transparent = scene_control(g, scene, "超泉 · 显示静水", "仅在超泉有水时显示水下光纹")
    local = g.vector("MULTIPLY", p, (1., 1., .32), column=2)
    travel = g.vector("SCALE", (.045, -.018, .025), time, column=2)
    drift = g.vector("ADD", local, travel, column=3)
    cell = g.node("ShaderNodeTexVoronoi", "浅池水面聚光尺度", 4, {"Vector": drift, "Scale": 3.8})
    cell.feature = "DISTANCE_TO_EDGE"
    edge = g.range(cell.outputs["Distance"], .0, .069, .63, .0, column=6)
    fade = g.range(z, level - .21, level + .002, .92, .0, column=6)
    return g.math("MULTIPLY", edge, g.math("MULTIPLY", fade, transparent, column=7), column=8)


def setup_group(profile, scene, data):
    finish = FINISHES[profile]
    group = bpy.data.node_groups.new(PREFIX + "PBR/" + profile, "ShaderNodeTree")
    group["label_zh"] = finish.label
    for name, socket_type in (
        ("原基色", "NodeSocketColor"),
        ("原粗糙度", "NodeSocketFloat"),
        ("原法线", "NodeSocketVector"),
        ("硬面权重", "NodeSocketFloat"),
    ):
        group.interface.new_socket(name=name, in_out="INPUT", socket_type=socket_type)
    for name, socket_type in (
        ("精修基色", "NodeSocketColor"),
        ("精修粗糙度", "NodeSocketFloat"),
        ("精修法线", "NodeSocketVector"),
    ):
        group.interface.new_socket(name=name, in_out="OUTPUT", socket_type=socket_type)
    g = Graph(group)
    source = g.node("NodeGroupInput", "保留既有 PBR 纹理与接缝", 0).outputs
    geo = g.node("ShaderNodeNewGeometry", "V01 世界米制", 0).outputs
    p = geo["Position"]
    z = g.node("ShaderNodeSeparateXYZ", "世界标高", 1, {0: p}).outputs["Z"]
    up = g.node("ShaderNodeSeparateXYZ", "物理面朝向", 1, {0: geo["True Normal"]}).outputs["Z"]
    if finish.field:
        bands = g.field(data["controls"][finish.field], p, "道路等级和收边依据")
    else:
        bands = (.14, .17 if finish.kind == "edge" else .07, 0., 0.)
    variation, mottling, wear, damp, patch, seal = time_of_wetness(g, p, bands, scene, bool(finish.field))
    contrast = g.range(variation, .22, .80, 1. - finish.weather * .25, 1. + finish.weather * .22,
                       label="米级面层色差")
    micro = g.noise(p, 1 / finish.micro_m, 2.0, label="毫米级骨料与结晶")
    specular_grains = g.range(micro, .43, .82, .0, 1.0, label="小比例硬质颗粒露骨")
    tone = g.math("MULTIPLY", contrast, g.range(micro, .28, .70, .88, 1.12), column=5)
    tint = (
        (*finish.tint, 1.)
        if finish.kind not in ("metal", "paint")
        else (1., 1., 1., 1.)
    )
    colour = g.color(1., source["原基色"], tint, mode="MULTIPLY", column=5)
    colour = g.vector("SCALE", colour, tone, column=6)
    roughness = source["原粗糙度"]
    relief = micro
    scale = .35

    if finish.kind == "asphalt":
        cells = g.node("ShaderNodeTexVoronoi", "粗细混铺粒径约 3–10 毫米", 3,
                       {"Vector": p, "Scale": 107.0, "Randomness": 1.})
        chips = g.range(cells.outputs["Distance"], .23, .48, .85, .0, column=4)
        selection = g.range(micro, .39, .70, .018, .31, column=5)
        aggregate = g.math("MULTIPLY", chips, selection, column=6)
        colour = g.color(aggregate, colour, (.188, .183, .165, 1.), column=7, label="露出的深浅矿物骨料")
        colour = g.color(g.range(micro, .23, .45, .19, 0.), colour, (.033, .036, .034, 1.),
                         column=8, label="细粒沥青暗孔与骨料分离")
        colour = g.color(g.math("MULTIPLY", wear, finish.wear, column=5), colour,
                         (.052, .055, .053, 1.), column=7, label="车轮沿道路走向压磨")
        patch_face = g.math("MULTIPLY_ADD", mottling, .09, .25, column=5)
        patch_tone = g.math("MULTIPLY", patch, patch_face, column=6)
        colour = g.color(patch_tone, colour, (.041, .045, .040, 1.), column=8, label="少量冷补色差")
        colour = g.color(g.math("MULTIPLY", seal, .54, column=6), colour, (.025, .027, .026, 1.),
                         column=9, label="不等宽的封边沥青")
        roughness = g.scalar_mix(patch, roughness, .81, column=7)
        relief = g.math("MULTIPLY_ADD", seal, -.21, g.math("MULTIPLY_ADD", chips, .23, micro), column=6)
        if profile == "gym_road":
            o = g.vector("SUBTRACT", p, (369.78, 452.32, 0.), column=1)
            o = g.vector("MULTIPLY", o, (1., 1., 0.), column=2)
            radius = g.vector("LENGTH", o, column=3)
            cracked = g.math("MULTIPLY_ADD", mottling, .065, radius, column=5)
            collar = g.range(g.math("ABSOLUTE", g.math("SUBTRACT", cracked, .402)), .014, .064, .78, 0.,
                             column=7, label="西 T 口井圈旧料补边")
            patch_color = (.059, .057, .049, 1.)
            colour = g.color(collar, colour, patch_color, column=10, label="随井框锚点变化的封缝")
        scale = .55
    elif finish.kind == "paint":
        flakes = g.math("MULTIPLY", specular_grains, g.math("MULTIPLY_ADD", wear, .33, .42), column=5)
        colour = g.color(flakes, colour, (.074, .071, .066, 1.), column=7, label="行车磨掉的局部面漆")
        damp = g.math("MULTIPLY", damp, .38, column=6)
        scale = .34
    elif finish.kind == "metal":
        patina = g.range(mottling, .41, .75, .03, finish.weather, label="铸铁氧化或喷口铜绿")
        alloy = (.075, .127, .092, 1.) if finish.shore == "chao" else (.122, .078, .047, 1.)
        colour = g.color(g.math("MULTIPLY", patina, micro, column=5), colour, alloy, column=7)
        roughness = g.scalar_mix(patina, roughness, .77, column=7)
        scale = .32
    else:
        polished = g.math("MULTIPLY", wear, finish.wear, column=5)
        colour = g.color(polished, colour, (1.06, 1.036, .97, 1.), mode="MULTIPLY", column=7,
                         label="步行线上较平滑的石英与微小色差")
        flake = .115 if finish.kind == "aggregate" else .056
        colour = g.color(g.math("MULTIPLY", specular_grains, flake, column=5), colour,
                         (.440, .422, .365, 1.), column=8, label="稀疏矿粒而非重复斑点")
        if finish.kind in ("edge", "wet_stone", "joint"):
            side = g.range(up, -.14, .83, .76, .01, label="石侧受湿强于顶面")
            dust = g.math("MULTIPLY", side, g.range(mottling, .41, .68, .03, finish.weather), column=6)
            colour = g.color(dust, colour, (.139, .125, .092, 1.), column=9, label="凿面洼点的灰尘沉积")
            chips = g.math("MULTIPLY", side, g.range(micro, .51, .78, 0., .48), column=6)
            relief = g.math("MULTIPLY_ADD", chips, .54, micro, column=7, label="石缘毫米磨耗与缺粒")
        scale = .38 if finish.kind != "tile" else .19

    if finish.shore:
        level = data["water"][finish.shore]["water_z_m"]
        immersion, rim, moss = tidal_or_pool(g, level, finish.riser, p, z, mottling, micro)
        if finish.kind == "tile":
            rim_tint = (.084, .109, .071, 1.)
            colour = g.color(g.math("MULTIPLY", rim, .28, column=7), colour, rim_tint, column=10,
                             label="浅蓝釉砖的毛细水痕和窄矿物线")
            colour = g.color(caustic_field(g, scene, p, z, level), colour, (1.22, 1.24, 1.21, 1.),
                             mode="MULTIPLY", column=11, label="水下缓和的折射亮纹")
            smooth = g.range(immersion, 0., 1., .37, .23)
            roughness = g.scalar_mix(.42, roughness, smooth, column=9)
        elif finish.kind != "metal":
            colour = g.color(g.math("MULTIPLY", rim, .32, column=7), colour, (.141, .135, .092, 1.), column=10,
                             label="水位上下的薄矿物纹")
            colour = g.color(g.math("MULTIPLY", moss, .72, column=8), colour, (.077, .111, .041, 1.), column=11,
                             label="近水阴侧的局部微苔")
            relief = g.math("MULTIPLY_ADD", moss, .48, relief, column=8)
        damp = g.math("MAXIMUM", damp, immersion, column=8)

    darkening = .42 if finish.kind in ("wet_stone", "joint") else .27
    colour = g.color(g.math("MULTIPLY", damp, darkening, column=8), colour, (.51, .58, .51, 1.),
                     mode="MULTIPLY", column=12, label="潮湿石材及边缘降低亮度")
    dust = g.math("MULTIPLY", g.range(mottling, .45, .72, .0, .07), bands[1], column=8)
    if finish.kind in ("stone", "aggregate", "joint"):
        colour = g.color(dust, colour, (.185, .152, .107, 1.), column=13, label="细尘只留在低频边带")
    smooth_amount = g.math("ADD", g.math("MULTIPLY", damp, -.22), g.math("MULTIPLY", wear, -.087 * finish.wear), column=8)
    new_roughness = g.math("ADD", roughness, smooth_amount, column=9)
    new_roughness = g.math("MAXIMUM", .17, g.math("MINIMUM", .96, new_roughness, column=9), column=10)
    mask = source["硬面权重"]
    out = g.node("NodeGroupOutput", "通过原硬面分区回接", 15).inputs
    g.set(out["精修基色"], g.color(mask, source["原基色"], colour, column=14))
    g.set(out["精修粗糙度"], g.scalar_mix(mask, source["原粗糙度"], new_roughness, column=14))
    normals = g.bump(relief, g.math("MULTIPLY", mask, scale, column=13), finish.relief_m, source["原法线"],
                     column=14, label="米制微表面与保留的原法线")
    g.set(out["精修法线"], normals)
    return group


def source_value(socket):
    return socket.links[0].from_socket if socket.is_linked else socket.default_value


def hard_shader(tree):
    """Follow only the opaque hard branch through the known planted material switches."""
    output = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    if not output or not output.inputs["Surface"].is_linked:
        return None
    node = output.inputs["Surface"].links[0].from_node
    while node.type == "MIX_SHADER":
        if not all(node.inputs[i].is_linked for i in (0, 1, 2)):
            return None
        mask = node.inputs[0].links[0].from_node
        if mask.type != "GROUP" or not mask.node_tree:
            return None
        label = f"{mask.label} {mask.node_tree.name}"
        if not any(s in label for s in ("草", "花植", "花床", "绿地", "turf", "vegetation")):
            return None
        node = node.inputs[1].links[0].from_node
    return node if node.type == "BSDF_PRINCIPLED" else None


def extend_shader(material, group, profile, mixed=False):
    tree = material.node_tree
    shader = hard_shader(tree)
    if shader is None:
        return False
    x, y = shader.location
    g = Graph(tree, (x - 560, y - 360))
    weight = 1.
    old_mask = tree.nodes.get("R151_GROUND_MASK")
    if mixed and old_mask and profile in ("north_plaza", "north_walk"):
        # The older matte shader was compiled as parameter blends of stone,
        # gravel, lawn and planting beds. Reuse its original two plant masks.
        split = g.node("ShaderNodeSeparateColor", "保留原花床及草坪遮罩", 0, {0: old_mask.outputs["Color"]})
        lawn = g.math("SUBTRACT", 1., split.outputs["Red"], column=1)
        soil = g.math("SUBTRACT", 1., split.outputs["Green"], column=1)
        weight = g.math("MULTIPLY", lawn, soil, column=2)
    elif mixed and not old_mask:
        terminal = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        if terminal.inputs["Surface"].links[0].from_node == shader:
            # Never treat a formerly planted material as a uniformly hard slot.
            return False
    node = g.node("ShaderNodeGroup", FINISHES[profile].label, 1)
    node.name = "R162_PBR"
    node.node_tree = group
    node.width = 260
    normal = shader.inputs["Normal"]
    original_normal = (
        source_value(normal)
        if normal.is_linked
        else g.node("ShaderNodeNewGeometry", "保留物理几何法线", 0).outputs["Normal"]
    )
    for name, input_value in (
        ("原基色", source_value(shader.inputs["Base Color"])),
        ("原粗糙度", source_value(shader.inputs["Roughness"])),
        ("原法线", original_normal),
        ("硬面权重", weight),
    ):
        g.set(node.inputs[name], input_value)
    for destination, name in (
        ("Base Color", "精修基色"),
        ("Roughness", "精修粗糙度"),
        ("Normal", "精修法线"),
    ):
        g.set(shader.inputs[destination], node.outputs[name])
    return True


def active_pbr_nodes(material):
    if not material or not material.use_nodes:
        return []
    return [
        node for node in material.node_tree.nodes
        if node.type == "GROUP" and node.node_tree is not None
        and node.node_tree.name.startswith(PREFIX + "PBR/")
    ]
