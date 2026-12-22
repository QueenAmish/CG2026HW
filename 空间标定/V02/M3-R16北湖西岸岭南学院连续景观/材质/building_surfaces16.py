"""Material recipes in local building metres, with packed surface maps."""

from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

import bpy


HERE = Path(__file__).resolve().parent
REVISION = "R16-Lingnan-PBR-01"


@dataclass(frozen=True)
class Surface:
    family: str
    dark: str
    light: str
    roughness: float
    bump_m: float = .0007
    seam: tuple = ()
    asset: str = ""
    repeat_m: float = .7
    reflection: float = 0.0
    coat: float = 0.0
    evidence: str = "室内用途与冻结构件"


SURFACES = {
    "library_tile": Surface("tile", "CBC4B3", "ECE6D9", .48, .0012, (.216, .082, .0019, "BEB5A3"), evidence="WU-02 与学院 576 东照"),
    "library_lintel": Surface("tile", "BA9C76", "DCC7A6", .49, .0010, (.267, .105, .0019, "AA9278"), evidence="基金会与学院 576 东门"),
    "library_red_stone": Surface("granite", "784A3E", "AB7965", .36, .00065, asset="Granite005A", repeat_m=.49, coat=.16, evidence="基金会及学院东门红褐竖边"),
    "library_glazing": Surface("glass", "DAE2DF", "EEF4EF", .084, reflection=.074, evidence="576 原照的明框与弱冷反射"),
    "library_entry_glass": Surface("glass", "EBE9DF", "F8F5EF", .057, reflection=.043, evidence="576 东面自习馆入口可视玻璃"),
    "library_b1_tile": Surface("floor_tile", "8B877B", "BEAF90", .52, .00085, (.655, .564, .0020, "736F62"), asset="Granite005A", repeat_m=.51, evidence="2023 职工小家地面与常规 B1 配套"),
    "library_baffle": Surface("coated", "9CACA9", "C5CFCA", .58, .00052, evidence="2014 博士工作室浅灰蓝卡位挡板"),
    "library_frame": Surface("metal", "8B8D88", "C8C7BD", .31, .00022, evidence="576 东面窗框与室内拉丝构件"),
    "warm_brick": Surface("masonry", "A36545", "C99670", .70, .0025, asset="concrete_wall_003", repeat_m=.88, evidence="2026 586 东口暖砂砖和浅褐粗石"),
    "warm_brick_pale": Surface("masonry", "B1825C", "D6BA9A", .70, .0020, asset="concrete_wall_003", repeat_m=.78, evidence="586 浅色砖带与侧翼"),
    "warm_mortar": Surface("masonry", "827565", "A39A8B", .78, .0015, asset="concrete_wall_003", repeat_m=.73, evidence="586 独立砖灰缝实体"),
    "wz_cylinder_stone": Surface("granite", "A5A395", "CBC7B7", .42, .00085, asset="Granite005A", repeat_m=.50, coat=.08, evidence="586 东正面长柱和两根门廊灰斑石柱"),
    "wz_ashlar": Surface("tile", "AAA495", "D3CDBC", .52, .0010, (.96, .515, .0025, "9D978A"), asset="Granite005A", repeat_m=.49, evidence="586 横带、雨篷梁和灰石分块"),
    "wz_soffit": Surface("paint", "C4BCA8", "E7E1D0", .66, .00040, asset="concrete_wall_003", repeat_m=.75, evidence="2026 门廊暖浅檐底"),
    "wz_front_glass": Surface("glass", "A6C7BD", "D1E5DB", .09, reflection=.17, evidence="586 正立面青绿玻璃"),
    "wz_frost": Surface("glass", "B4C7BC", "DEEBE3", .26, reflection=.14, evidence="586 办公内隔与远端玻璃"),
    "wz_vault_glass": Surface("glass", "9EBEB9", "CBE3DC", .13, reflection=.15, evidence="586 屋顶筒拱蓝绿色分格"),
    "wz_room_wood": Surface("wood", "4E2C25", "88513C", .27, .00065, asset="Wood049", repeat_m=.80, coat=.22, evidence="214 U 桌真实红褐亮木"),
    "wz_emblem": Surface("coated", "7C241E", "AB4031", .39, .0005, coat=.10, evidence="586 东侧红色圆徽"),
    "wz_bust": Surface("bronze", "38271F", "8A6548", .46, .0012, evidence="2022 伍沾德纪念铜像"),
    "fs_tile": Surface("tile", "C3C3B7", "E7E4D9", .48, .0013, (.104, .073, .00185, "AAA9A1"), evidence="海珠区面砖记录与 583 东门 2016 近照"),
    "fs_tile_shadow": Surface("tile", "B3B4AC", "D6D7CA", .51, .00135, (.116, .074, .0019, "A5A49C"), evidence="583 翼侧冷浅色面砖，近地部分推定"),
    "fs_arc": Surface("tile", "C2C1B9", "E8E3D7", .45, .0011, (.157, .105, .0019, "A4A69E"), evidence="丰盛堂弧廊米白小面砖和弧檐"),
    "fs_column": Surface("granite", "AD9486", "C6B2A6", .59, .0012, asset="Granite005A", repeat_m=.44, evidence="丰盛堂东廊暖粉褐柱及柱脚"),
    "fs_window": Surface("glass", "D4D9D3", "EEF1E8", .105, reflection=.080, evidence="丰盛堂东入口铝框玻璃"),
    "fs_skylight": Surface("glass", "AEC1B9", "D5E0D8", .16, reflection=.133, evidence="丰盛堂两翼的青暗长天窗"),
    "fs_blue_seat": Surface("cloth", "214567", "3E6C92", .78, .00055, evidence="2020 A101 蓝布软包及成排座椅"),
    "fs_acoustic": Surface("wood_rib", "552D27", "8E5143", .49, .0016, asset="Wood049", repeat_m=.8, evidence="2020 A101 深红褐水平声学墙"),
    "fs_stage_wood": Surface("wood", "603327", "A56046", .38, .00065, asset="Wood049", repeat_m=.80, coat=.16, evidence="A101 与 A402 的木讲台和护墙"),
    "fs_auditorium_floor": Surface("cloth", "555458", "757075", .85, .00085, evidence="A101 可见灰深座区，具体铺法推定"),
    "fs_labtop": Surface("granite", "242925", "474941", .29, .0006, asset="Granite005A", repeat_m=.49, coat=.13, evidence="B 座实验室深色实体工作面"),
    "ln_curtain": Surface("glass", "A1C3B5", "C7DED2", .072, reflection=.28, evidence="岭南堂绿色镜面玻璃外方内圆"),
    "ln_curtain_soft": Surface("glass", "92B6A9", "C2D9CD", .132, reflection=.35, evidence="岭南堂不同窗格和上悬扇的反射色差"),
    "ln_canopy_glass": Surface("glass", "DDE9DE", "EEF4EA", .055, reflection=.052, evidence="岭南堂北门较通透的门玻璃"),
    "ln_roof_glass": Surface("glass", "C8D5CB", "E3ECE1", .19, reflection=.145, evidence="同址航片圆顶，中性浅绿的透光设计"),
    "ln_mullion": Surface("metal", "434A46", "6A746B", .28, .00020, coat=.12, evidence="岭南堂幕墙暗金属收口和细缝"),
    "ln_portal": Surface("tile", "BCB29F", "D9CFBB", .43, .00080, (.688, .578, .003, "A79F90"), asset="Granite005A", repeat_m=.53, evidence="577 门梁的浅米灰有缝板块"),
    "ln_lion": Surface("weathered_stone", "939589", "C4C2AF", .65, .0014, asset="Granite005A", repeat_m=.43, evidence="577 双狮花灰浅石，鬃、坐面有浅绿风化"),
    "ln_lion_base": Surface("weathered_stone", "777D71", "AAA89A", .67, .0013, asset="Granite005A", repeat_m=.48, evidence="577 狮座与浅刻纹特写"),
    "ln_terrazzo": Surface("floor_tile", "A49175", "CDC0A3", .29, .00048, (.658, .646, .0022, "9E8E77"), asset="Granite005A", repeat_m=.49, coat=.22, evidence="2017 圆中庭的暖色磨光石地面"),
    "ln_timber": Surface("wood", "774430", "B0734B", .34, .00075, asset="Wood049", repeat_m=.8, coat=.17, evidence="302 和圆中庭的暖褐木饰"),
    "ln_stage_red": Surface("cloth", "622C30", "984346", .80, .00072, evidence="2026 302 台口的低明度红色铺面"),
    "ln_piano": Surface("coated", "151719", "252528", .17, .00023, coat=.52, evidence="岭南堂活动中庭黑色亮面钢琴"),
    "roof": Surface("roof", "514D46", "7A756C", .79, .0083, asset="concrete_floor_03", repeat_m=2.05, evidence="四栋航片深灰褐防水平台，面层推定"),
    "roof_light": Surface("roof", "827E73", "ACA79A", .74, .0070, asset="concrete_floor_03", repeat_m=2.05, evidence="航片浅屋面分带，铺层推定"),
    "step": Surface("granite", "9D9C92", "C9C6BA", .56, .00145, asset="Granite005A", repeat_m=.55, evidence="四栋入口浅灰花斑石阶及踏面"),
    "plinth": Surface("weathered_stone", "75756B", "A4A296", .69, .002, asset="Granite005A", repeat_m=.63, evidence="勒脚、石座和近地石材"),
    "stone_light": Surface("granite", "B2ABA0", "DAD3C5", .48, .00080, asset="Granite005A", repeat_m=.55),
    "light_floor": Surface("floor_tile", "A6A394", "CEC9B8", .49, .00072, (.600, .600, .0022, "99988D"), asset="Granite005A", repeat_m=.52),
    "paving": Surface("floor_tile", "85837C", "A7A39A", .72, .0012, (.219, .112, .003, "75736B"), asset="concrete_floor_03", repeat_m=1.0),
    "wall_paint": Surface("paint", "C6C4B8", "E7E5D8", .70, .00038, asset="concrete_wall_003", repeat_m=1.1),
    "wall_accent": Surface("paint", "9D9A8D", "C5C0AC", .69, .00047, asset="concrete_wall_003", repeat_m=.9),
    "ceiling_white": Surface("paint", "D2CEC1", "E8E5DB", .73, .00034),
    "diffuser": Surface("diffuser", "C9CBC4", "F3EFE3", .34, .00023, coat=.09, evidence="冻结灯面的乳白扩散罩和嵌灯透镜"),
    "neutral_glass": Surface("glass", "D6DEDA", "F3F4EC", .084, reflection=.052),
    "interior_glass": Surface("glass", "D5E1DB", "F2F4EA", .11, reflection=.044),
    "grey_metal": Surface("metal", "747874", "A9ABA2", .39, .00027),
    "aluminum": Surface("metal", "ACAEA7", "D7D7CE", .31, .00027),
    "dark_metal": Surface("metal", "363C37", "616762", .34, .00030),
    "painted_metal": Surface("coated", "A1A69E", "D0D1C3", .46, .00037),
    "gold_letter": Surface("metal", "876636", "C2A35E", .33, .00039, evidence="583 丰盛堂金色铭牌和局部设备铜色"),
    "dark_letter": Surface("metal", "343632", "5F5D52", .38, .00036, evidence="576、586、577 门额深色立体字"),
    "oak": Surface("wood", "967858", "BFA17A", .44, .0006, asset="Wood049", repeat_m=.8, coat=.11),
    "oak_pale": Surface("wood", "AC916D", "CFB68E", .48, .00058, asset="Wood049", repeat_m=.8, coat=.08),
    "device": Surface("coated", "686D65", "95978A", .48, .00045),
    "device_white": Surface("coated", "ACAFA5", "D3D3C8", .44, .00040),
    "rubber": Surface("coated", "2D302D", "535550", .71, .0015),
    "screen": Surface("screen", "151B18", "354441", .225, .00014, coat=.22),
    "projection": Surface("cloth", "C5C4B6", "E6E3D7", .77, .00023),
    "marker_board": Surface("coated", "43554A", "65756C", .58, .00029),
    "fabric_grey": Surface("cloth", "63665F", "8F8F83", .85, .00076),
    "fabric_dark": Surface("cloth", "343736", "565B57", .79, .00060),
    "fabric_sand": Surface("cloth", "9F9179", "C0AD8F", .83, .00076),
    "paper": Surface("paper", "B7B398", "D9D3B9", .82, .00025),
    "book_earth": Surface("paper", "704632", "A8754D", .78, .00037),
    "book_muted": Surface("paper", "4A665F", "8A9C8B", .78, .00037),
}


def rgb(code):
    channels = [int(code[index:index + 2], 16) / 255 for index in (0, 2, 4)]
    return tuple(value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4 for value in channels) + (1.0,)


class Nodes:
    def __init__(self, tree):
        self.tree = tree
        self.rows = defaultdict(int)

    def make(self, kind, label, column):
        node = self.tree.nodes.new(kind)
        node.label = label
        node.location = column * 210, -self.rows[column] * 190
        self.rows[column] += 1
        return node

    def bind(self, destination, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, destination)
        else:
            destination.default_value = value

    def math(self, op, left, right, label, column):
        node = self.make("ShaderNodeMath", label, column)
        node.operation = op
        self.bind(node.inputs[0], left)
        self.bind(node.inputs[1], right)
        return node.outputs[0]

    def color(self, factor, low, high, label, column):
        node = self.make("ShaderNodeMixRGB", label, column)
        for socket, value in zip(node.inputs, (factor, low, high), strict=True):
            self.bind(socket, value)
        return node.outputs[0]

    def scale(self, vector, factors, label, column):
        node = self.make("ShaderNodeVectorMath", label, column)
        node.operation = "MULTIPLY"
        self.bind(node.inputs[0], vector)
        node.inputs[1].default_value = factors
        return node.outputs[0]

    def noise(self, coordinate, period, detail, label, column):
        node = self.make("ShaderNodeTexNoise", label, column)
        self.bind(node.inputs["Vector"], coordinate)
        node.inputs["Scale"].default_value = 1 / period
        node.inputs["Detail"].default_value = detail
        return node.outputs["Fac"]

    def range(self, value, source_low, source_high, low, high, label, column):
        node = self.make("ShaderNodeMapRange", label, column)
        node.clamp = True
        for name, amount in (("Value", value), ("From Min", source_low), ("From Max", source_high), ("To Min", low), ("To Max", high)):
            self.bind(node.inputs[name], amount)
        return node.outputs["Result"]

    def bump(self, height, amount, normal, label, column):
        node = self.make("ShaderNodeBump", label, column)
        node.inputs["Distance"].default_value = amount
        node.inputs["Strength"].default_value = .7
        self.bind(node.inputs["Height"], height)
        if normal is not None:
            self.bind(node.inputs["Normal"], normal)
        return node.outputs[0]


class Images:
    def __init__(self):
        self.records = {}
        primary = HERE / "公开PBR贴图与指纹.json"
        inherited = HERE.parents[1] / "M3-园北路北门滨江衔接R15" / "材质贴图" / "扫描资源署名及指纹.json"
        for item in json.loads(primary.read_text(encoding="utf-8-sig")):
            self.records[item["asset"], item["role"]] = item, primary.parent / item["file"]
        roles = {"diff": "color", "rough": "roughness"}
        for item in json.loads(inherited.read_text(encoding="utf-8-sig")):
            if item["asset"] in {"concrete_wall_003", "concrete_floor_03"} and item["role"] in roles:
                self.records[item["asset"], roles[item["role"]]] = item, inherited.parent / item["file"]
        self.images = {}

    def image(self, asset, role):
        key = asset, role
        if key not in self.records:
            return None
        if key not in self.images:
            record, path = self.records[key]
            name = f"R16 Building PBR {asset} {role}"
            image = bpy.data.images.get(name)
            if image is None:
                if sha256(path.read_bytes()).hexdigest() != record["sha256"]:
                    raise ValueError(f"PBR source fingerprint does not match: {path}")
                image = bpy.data.images.load(str(path), check_existing=False)
                image.name = name
                image.colorspace_settings.name = "sRGB" if role == "color" else "Non-Color"
                image["r16_asset_sha256"] = record["sha256"]
                image["r16_asset_license"] = record["license"]
                image["r16_asset_source"] = record["source_page"]
                image.pack()
            if image.packed_file is None or sha256(image.packed_file.data).hexdigest() != record["sha256"]:
                raise ValueError(f"Invalid packed building map: {name}")
            self.images[key] = image
        return self.images[key]


def rotated(graph, source, angle, label):
    rotate = graph.make("ShaderNodeVectorRotate", label, -7)
    rotate.rotation_type = "Z_AXIS"
    rotate.inputs["Angle"].default_value = -angle
    graph.bind(rotate.inputs["Vector"], source)
    return rotate.outputs[0]


def metric_plane(graph, position, normal, horizontal):
    x, y, z = graph.make("ShaderNodeSeparateXYZ", "米制楼轴坐标", -6).outputs
    graph.bind(x.node.inputs[0], position)
    if horizontal:
        u, v = x, y
    else:
        nx, ny, nz = graph.make("ShaderNodeSeparateXYZ", "楼轴法向", -6).outputs
        graph.bind(nx.node.inputs[0], normal)
        ax, ay, az = [graph.math("ABSOLUTE", channel, 0, "法向分量", -5) for channel in (nx, ny, nz)]
        east = graph.math("GREATER_THAN", ax, ay, "东西墙", -4)
        is_top = graph.math("GREATER_THAN", az, .73, "分辨上表面", -4)
        side = graph.math("MULTIPLY", y, east, "东西面水平轴", -3)
        other = graph.math("MULTIPLY", x, graph.math("SUBTRACT", 1., east, "南北墙", -4), "南北面水平轴", -3)
        u = graph.math("ADD", side, other, "墙水平方向", -2)
        v = graph.math("ADD", graph.math("MULTIPLY", y, is_top, "顶面 Y", -3),
                       graph.math("MULTIPLY", z, graph.math("SUBTRACT", 1., is_top, "竖向板面", -4), "立面 Z", -3), "板缝 V", -2)
    vector = graph.make("ShaderNodeCombineXYZ", "板缝投影米制 UV", -1)
    graph.bind(vector.inputs[0], u)
    graph.bind(vector.inputs[1], v)
    return vector.outputs[0]


def image_texture(graph, image, coordinate, label):
    node = graph.make("ShaderNodeTexImage", label, -3)
    node.image = image
    node.projection = "BOX"
    node.projection_blend = .18
    graph.bind(node.inputs["Vector"], coordinate)
    return node.outputs["Color"]


def thin_glass(material, graph, output, geometry, position, spec):
    transmission = graph.make("ShaderNodeBsdfTransparent", "薄玻璃直通光 · 保留视线", 2)
    transmission.inputs[0].default_value = rgb(spec.light)
    reflected = graph.make("ShaderNodeBsdfAnisotropic", "真实介质镜面反射", 2)
    reflected.inputs["Color"].default_value = rgb(spec.dark)
    variation = graph.noise(position, .52, 2, "轻微反射粗糙变化", -3)
    graph.bind(reflected.inputs["Roughness"], graph.range(variation, 0., 1., spec.roughness * .84, spec.roughness * 1.13, "玻璃粗糙范围", 0))
    fresnel = graph.make("ShaderNodeFresnel", "菲涅尔角度反射", 0)
    fresnel.inputs["IOR"].default_value = 1.48
    coating = graph.range(fresnel.outputs[0], 0., 1., spec.reflection, .99, "直视反射与斜视增强", 1)
    film = graph.make("ShaderNodeMixShader", "单层玻璃膜", 3)
    for socket, value in zip(film.inputs, (coating, transmission.outputs[0], reflected.outputs[0]), strict=True):
        graph.bind(socket, value)
    exit_side = graph.make("ShaderNodeBsdfTransparent", "背面穿出 · 防止双面重复着色", 2)
    combined = graph.make("ShaderNodeMixShader", "薄层前后面", 4)
    for socket, value in zip(combined.inputs, (geometry.outputs["Backfacing"], film.outputs[0], exit_side.outputs[0]), strict=True):
        graph.bind(socket, value)
    graph.bind(output.inputs["Surface"], combined.outputs[0])
    material.surface_render_method = "DITHERED"
    material["r16_layer_transmission"] = "clear transparent forward path with angle-dependent dielectric reflection"
    material["r16_reflection_bias"] = spec.reflection


def solid_surface(graph, output, geo, metric, angle, spec, images):
    shader = graph.make("ShaderNodeBsdfPrincipled", "PBR 主表面", 5)
    graph.bind(output.inputs["Surface"], shader.outputs[0])
    detail = graph.noise(metric, .011 if spec.family != "cloth" else .0018, 2.4, "细粒与织纹", -6)
    broad = graph.noise(metric, .67 if spec.family in {"weathered_stone", "roof"} else .36, 2.5, "自然宽幅色差", -5)
    tone = graph.range(broad, .2, .82, .15, .88, "保留自然色差", -2)
    roughness = graph.range(detail, 0., 1., max(.04, spec.roughness - .07), min(.96, spec.roughness + .06), "程序粗糙度", 0)
    bump_height = detail

    if spec.asset:
        sampled = graph.scale(metric, (1 / spec.repeat_m,) * 3, "每幅 %.2f m" % spec.repeat_m, -5)
        base = image_texture(graph, images.image(spec.asset, "color"), sampled, "CC0 基色细节")
        low, high = (.10, .57) if spec.family.startswith("wood") else (.13, .63)
        image_tone = graph.range(base, low, high, .12, .88, "在实景参考色域内重映射", -1)
        tone = graph.math("ADD", graph.math("MULTIPLY", image_tone, .65, "贴图局部变化", 0),
                          graph.math("MULTIPLY", tone, .35, "低频自然变化", 0), "综合色变化", 1)
        scanned_roughness = image_texture(graph, images.image(spec.asset, "roughness"), sampled, "CC0 粗糙度")
        roughness = graph.range(scanned_roughness, 0., 1., max(.04, spec.roughness - .115), min(.96, spec.roughness + .09), "实景粗糙度范围", 0)
        height_map = images.image(spec.asset, "height")
        if height_map is not None:
            scanned_height = image_texture(graph, height_map, sampled, "CC0 微表面高度")
            bump_height = graph.math("ADD", graph.math("MULTIPLY", scanned_height, .75, "贴图高度", 0),
                                     graph.math("MULTIPLY", detail, .25, "亚毫米面层细粒", 0), "物理表面高度", 1)

    color = graph.color(tone, rgb(spec.dark), rgb(spec.light), "同址证据色域", 2)
    normal = graph.bump(bump_height, spec.bump_m, None, "微表面法线，强度以米计", 2)
    if spec.seam:
        width, height, joint, joint_color = spec.seam
        tilted = rotated(graph, geo.outputs["True Normal"], angle, "楼轴离散法向")
        plane = metric_plane(graph, metric, tilted, spec.family == "floor_tile")
        brick = graph.make("ShaderNodeTexBrick", "米制面砖和接缝", 1)
        brick.offset = .5 if spec.family == "floor_tile" and width / height > 1.75 else 0.
        for socket, value in (("Vector", plane), ("Color1", (0, 0, 0, 1)), ("Color2", (0, 0, 0, 1)),
                              ("Mortar", (1, 1, 1, 1)), ("Scale", 1.), ("Mortar Size", joint), ("Mortar Smooth", joint * .6),
                              ("Brick Width", width), ("Row Height", height)):
            graph.bind(brick.inputs[socket], value)
        grout = brick.outputs["Fac"]
        color = graph.color(grout, color, rgb(joint_color), "砖与接缝分色", 3)
        roughness = graph.range(grout, 0., 1., spec.roughness - .04, min(.94, spec.roughness + .28), "釉面和灰缝反射差", 3) if not spec.asset else graph.math("ADD", roughness, graph.math("MULTIPLY", grout, .16, "灰缝加粗糙", 2), "合成缝面粗糙度", 3)
        normal = graph.bump(graph.math("SUBTRACT", 1., grout, "压低灰缝", 2), joint * .82, normal, "面砖接缝法线", 3)

    if spec.family == "wood_rib":
        wave = graph.make("ShaderNodeTexWave", "密排横向吸音纹", -1)
        wave.bands_direction = "Z"
        graph.bind(wave.inputs["Vector"], metric)
        wave.inputs["Scale"].default_value = 73.
        normal = graph.bump(wave.outputs["Fac"], .00125, normal, "浅刻吸音肋", 3)
        color = graph.color(wave.outputs["Fac"], color, rgb(spec.dark), "木肋阴影色", 3)
    for socket, value in (("Base Color", color), ("Roughness", roughness), ("Normal", normal), ("IOR", 1.47),
                          ("Metallic", .96 if spec.family == "metal" else .78 if spec.family == "bronze" else 0.),
                          ("Coat Weight", spec.coat)):
        graph.bind(shader.inputs[socket], value)
    if spec.family == "cloth":
        shader.inputs["Sheen Weight"].default_value = .22
    if spec.family == "diffuser":
        shader.inputs["Subsurface Weight"].default_value = .055
        shader.inputs["Subsurface Scale"].default_value = .007


def make_material(part, key, angle, images):
    name = f"R16 · {part} · {key}"
    material = bpy.data.materials.get(name)
    if material is not None:
        if material.get("r16_building_finish") != REVISION:
            raise ValueError(f"Material name is already occupied: {name}")
        return material
    spec = SURFACES[key]
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = rgb(spec.light)
    material.roughness = spec.roughness
    material["r16_building_finish"] = REVISION
    material["r16_finish_key"] = key
    material["r16_finish_family"] = spec.family
    material["r16_finish_part"] = part
    material["r16_source_basis"] = spec.evidence
    material["r16_metres_per_asset_repeat"] = spec.repeat_m if spec.asset else 0.
    if spec.seam:
        material["r16_joint_pitch_m"] = list(spec.seam[:3])
    if spec.asset:
        material["r16_texture_asset"] = spec.asset
    material.node_tree.nodes.clear()
    graph = Nodes(material.node_tree)
    output = graph.make("ShaderNodeOutputMaterial", "建筑 PBR 输出", 6)
    geometry = graph.make("ShaderNodeNewGeometry", "世界位置，1 单位 = 1 m", -8)
    metric = rotated(graph, geometry.outputs["Position"], angle, "冻结建筑轴线")
    if spec.family == "glass":
        thin_glass(material, graph, output, geometry, metric, spec)
    else:
        solid_surface(graph, output, geometry, metric, angle, spec, images)
    return material
