"""Object-slot display materials for R09 hard surfaces and separate water bodies."""

from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
SLOT_REGISTER = HERE / "R09地表原始槽位.json.gz"
SOURCE_CODE = "source_surface_code"
VEHICLE_CODE = "r17_vehicle_finish"
MATERIAL_STATE = "r17_road_materials"
BANK_COMPONENT = "R17/BANK/000291/WEST/LANDING"

# Per-family anchor colors are linear RGB. Dimensions used by the noise nodes are in metres.
HARD = {
    "asphalt": ((.066, .071, .073), .69, 42., .010, .0028, 1.3),
    "vehicle": ((.116, .121, .120), .71, 35., .013, .0023, .81),
    "concrete": ((.259, .251, .229), .73, 29., .016, .0021, 1.2),
    "walkway": ((.293, .262, .222), .72, 33., .018, .0016, .98),
    "granite": ((.360, .318, .265), .56, 36., .023, .0013, 1.6),
    "granite_edge": ((.295, .283, .252), .64, 37., .019, .0021, 1.1),
    "stone_joint": ((.203, .192, .165), .81, 48., .012, .0013, 2.15),
    "brick": ((.289, .154, .113), .77, 42., .022, .0024, 1.77),
    "shore_dry": ((.333, .285, .226), .68, 25., .027, .0026, 1.3),
    "shore_wet": ((.174, .146, .107), .55, 18., .022, .0027, 1.52),
    "drain_metal": ((.080, .091, .085), .55, 35., .014, .0010, 2.28),
}
WATER = {
    "way/262345157": ((.056, .091, .070), .115, 1.9, 4.2, .020),
    "way/291549766": ((.049, .083, .058), .080, 2.7, 5.2, .014),
    "way/300917761": ((.048, .076, .055), .125, 2.8, 6.6, .013),
    "way/300957326": ((.085, .115, .060), .119, 2.7, 5.9, .012),
    "way/301035486": ((.067, .092, .059), .148, 3.7, 8.1, .012),
    "way/301035487": ((.051, .075, .051), .135, 2.4, 6.4, .014),
}
# Same construction in six measured model slots. Stone type and weathering are display estimates.
LANDING = {
    "landing_joint": ((.197,.182,.150),.85,64.,.018,.0015,.24,.35),
    "landing_cap_1": ((.373,.345,.299),.57,51.,.018,.00118,.11,.13),
    "landing_cap_2": ((.350,.326,.287),.61,57.,.017,.00147,.13,.19),
    "landing_cap_3": ((.360,.332,.282),.59,46.,.019,.00129,.12,.15),
    "landing_bed_1": ((.279,.250,.209),.77,38.,.023,.0024,.22,.29),
    "landing_bed_2": ((.301,.273,.231),.73,43.,.023,.00198,.19,.25),
}
DISPLAY_NAMES = {
    "asphalt": "沥青车行面", "vehicle": "未确认面层的车道", "vehicle_partition": "按已有路材登记的车道",
    "math_cross_walk": "数学楼南路步带与相邻旧场地",
    "concrete": "混凝土路面", "walkway": "支路与步行硬地",
    "granite": "花岗岩铺面", "granite_edge": "齐平石边", "stone_joint": "板缝与承托", "brick": "图书馆西引道砖",
    "shore_dry": "岸壁与桥体露面", "shore_wet": "临水石面", "drain_metal": "嵌框与排水盖板",
    "water:way/262345157": "园东湖", "water:way/291549766": "北湖", "water:way/300917761": "园西湖",
    "water:way/300957326": "松园湖", "water:way/301035486": "岭南学院附近水面",
    "water:way/301035487": "东北小水面",
    "landing_joint": "一教西阶灰缝", "landing_cap_1": "一教西阶压顶浅石",
    "landing_cap_2": "一教西阶压顶暖石", "landing_cap_3": "一教西阶压顶中灰石",
    "landing_bed_1": "一教西阶下部托面1", "landing_bed_2": "一教西阶下部托面2",
}
EXPLICIT = {
    1: "walkway", 2: "vehicle", 8: "granite", 9: "vehicle", 14: "walkway", 15: "stone_joint", 17: "vehicle",
    24: "walkway", 25: "walkway", 27: "asphalt", 28: "walkway", 33: "walkway", 34: "granite",
    35: "vehicle", 37: "walkway", 45: "walkway", 47: "walkway", 48: "walkway", 50: "walkway", 54: "vehicle",
    55: "walkway", 56: "walkway", 58: "walkway", 62: "walkway", 64: "walkway", 65: "granite_edge",
    68: "vehicle", 69: "granite", 70: "stone_joint", 72: "walkway", 74: "walkway", 76: "walkway",
    78: "vehicle", 81: "vehicle", 82: "granite", 83: "walkway", 84: "walkway", 87: "granite", 89: "walkway",
    92: "vehicle", 94: "walkway", 95: "walkway", 96: "vehicle", 98: "walkway", 100: "walkway",
    102: "walkway", 105: "walkway", 106: "walkway", 107: "walkway", 112: "vehicle", 113: "walkway",
    116: "walkway", 117: "granite", 118: "granite_edge", 122: "walkway", 123: "stone_joint",
    124: "granite", 125: "granite", 126: "granite", 127: "concrete", 128: "asphalt", 132: "stone_joint",
    134: "granite", 135: "granite", 136: "granite", 137: "granite", 138: "granite", 139: "drain_metal",
    140: "shore_wet", 142: "shore_wet", 143: "shore_wet", 144: "stone_joint", 145: "granite_edge",
    146: "granite", 147: "granite", 148: "granite", 149: "granite", 150: "granite", 152: "granite",
    153: "stone_joint", 154: "stone_joint", 155: "granite_edge", 156: "granite", 157: "granite", 158: "granite",
    160: "stone_joint", 161: "granite_edge", 162: "granite", 163: "granite", 164: "granite", 165: "granite",
    167: "walkway", 168: "walkway", 169: "walkway", 170: "walkway", 171: "granite", 172: "walkway",
    173: "stone_joint",
}
WATER_CODES = {3, 129, 141}
R03_ROLES = {
    "shore_wall": "shore_wet", "shore_cap": "shore_dry", "shore_trim": "shore_wet", "finish_stone": "granite",
    "paving": "granite", "post": "shore_dry", "coping": "shore_dry", "panel_moulding": "shore_dry",
    "pierced_panel": "shore_dry", "walk_reference": "walkway", "walk_underlay": "stone_joint",
    "walk_bed": "stone_joint", "extension_bed": "stone_joint", "legacy_pilot_walk": "walkway",
    "legacy_pilot_square": "granite", "legacy_pilot_joint": "stone_joint",
}
R09_PAVING_ROLES = {"granite_slabs", "axis_granite_units", "entry_stone_paving", "entry_curb", "polished_road_stone"}
R17_EXTRA_HARD_FINISH = {
    "CAMPUS/R17/EXTRA/L06/WALK": "walkway",
    "CAMPUS/R17/EXTRA/N01/FORECOURT": "granite",
    "CAMPUS/R17/EXTRA/E03/NORTH-EDGE": "shore_dry",
}


def load_slots():
    return json.loads(gzip.decompress(SLOT_REGISTER.read_bytes()))


def material_name(mat):
    return mat.name if mat else None


def integer_attribute(mesh, name):
    attribute = mesh.attributes.get(name)
    if attribute is None:
        return None
    if attribute.domain != "FACE" or attribute.data_type != "INT":
        raise ValueError(f"道路来源属性 {name} 类型不符 {mesh.name}")
    values = np.empty(len(attribute.data), dtype=np.int32)
    attribute.data.foreach_get("value", values)
    return values


def indices_for(mesh):
    values = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("material_index", values)
    return values


def array_sha(array):
    return sha256(np.asarray(array, dtype="<i4").tobytes()).hexdigest() if array is not None else None


def named_family(name, fallback):
    if "引道铺砖" in name:
        return "brick"
    if any(text in name for text in ("切石边", "浅石边")):
        return "granite_edge"
    return fallback


def terrain_families(obj, original, register):
    feature = obj.get("feature_id")
    expected = register["objects"].get(feature)
    if expected is None:
        return {}
    codes = expected["slot_codes"]
    planned = [f"全校 · {register['palette'][code]}" for code in codes]
    names = [material_name(mat) for mat in original]
    if names != planned:
        raise ValueError(f"R09 地表源槽和实际槽不同 {feature}: {names} != {planned}")
    display_indices = indices_for(obj.data)
    original_codes = integer_attribute(obj.data, SOURCE_CODE)
    if original_codes is None:
        source_codes = np.asarray(codes, dtype=np.int32)[display_indices]
        attribute = obj.data.attributes.new(SOURCE_CODE, "INT", "FACE")
        attribute.data.foreach_set("value", source_codes)
    sector = expected["car_sector_face_indices"]
    if sector and integer_attribute(obj.data, VEHICLE_CODE) is None:
        if len(display_indices) != sum(expected["face_counts"]):
            raise ValueError(f"车行面来源三角顺序变更 {feature}")
        vehicle_codes = np.zeros(len(display_indices), dtype=np.int32)
        for code, face_indices in sector.items():
            if not np.all(display_indices[face_indices] == codes.index(2)):
                raise ValueError(f"车行面来源三角超出原车道槽 {feature}")
            vehicle_codes[face_indices] = int(code)
        attribute = obj.data.attributes.new(VEHICLE_CODE, "INT", "FACE")
        attribute.data.foreach_set("value", vehicle_codes)
        obj["r17_car_road_sources_json"] = json.dumps(expected["car_sector_sources"], ensure_ascii=False)
    families = {}
    for slot, code in enumerate(codes):
        if code in WATER_CODES:
            candidates = expected["water_source_counts"].get(str(code), {})
            if candidates:
                family = max(candidates, key=candidates.get)
                families[slot] = f"water:{family}"
        elif code in EXPLICIT:
            if feature=="CAMPUS/TERRAIN/0/0/0" and code==54:
                # A generic borrowed site slot includes this light, separately evidenced walking strip.
                families[slot]="math_cross_walk"
            else:
                families[slot] = "vehicle_partition" if code == 2 and sector else EXPLICIT[code]
    return families


def families_for(obj, original, register):
    if obj.get("component_id") == BANK_COMPONENT:
        slots = [(index, int(mat.get("r17_bank_slot",-1))) for index, mat in enumerate(original) if mat]
        if sorted(num for _,num in slots)!=list(range(6)):
            raise ValueError(f"一教压边六原槽需要完整保留 {slots}")
        return {index: tuple(LANDING)[slot] for index,slot in slots}
    if obj.get("r17_road_repair"):
        return {0: obj["r17_road_repair"]}
    if obj.get("candidate_kind") in {"bridge_body", "bridge_parapet", "bridge_arch_stone"}:
        return {0: {"bridge_body": "shore_dry", "bridge_parapet": "granite_edge",
                    "bridge_arch_stone": "granite"}[obj["candidate_kind"]]}
    if obj.get("stable_id") == "way/301319408/bridge":
        return {0: "granite"}
    role = obj.get("environment_role")
    if role == "r17_extra_road_geometry":
        family = R17_EXTRA_HARD_FINISH.get(obj.get("component_id"))
        return {0: family} if family else {}
    if role == "continuous_surface":
        return terrain_families(obj, original, register)
    if role in R09_PAVING_ROLES:
        return {index: named_family(mat.name, "granite") for index, mat in enumerate(original) if mat}
    if role in {"water", "water_connection"} and "EASTBANK" in obj.get("feature_id", ""):
        return {index: "water:way/262345157" for index, mat in enumerate(original) if mat}
    if role in R03_ROLES:
        return {index: R03_ROLES[role] for index, mat in enumerate(original) if mat}
    if role == "polished_drain":
        return {index: "drain_metal" if "嵌框" in mat.name else "shore_wet"
                for index, mat in enumerate(original) if mat}
    if obj.get("feature_id") == "CAMPUS/OPEN/way/262345156/tiles":
        return {index: "granite" for index, mat in enumerate(original) if mat}
    return {}


def noise(nodes, links, vector, scale, detail, roughness, label, location):
    texture = nodes.new("ShaderNodeTexNoise")
    texture.label = label
    texture.location = location
    texture.inputs["Scale"].default_value = scale
    texture.inputs["Detail"].default_value = detail
    texture.inputs["Roughness"].default_value = roughness
    links.new(vector, texture.inputs["Vector"])
    return texture.outputs["Fac"]


def ramp(nodes, links, fac, colors, label, location):
    item = nodes.new("ShaderNodeValToRGB")
    item.label = label
    item.location = location
    for value, color, entry in zip((.13, .87), colors, item.color_ramp.elements, strict=True):
        entry.position = value
        entry.color = (*color, 1.)
    links.new(fac, item.inputs["Fac"])
    return item.outputs["Color"]


def bump(nodes, links, fac, distance, strength, label, location, initial=None):
    normal = nodes.new("ShaderNodeBump")
    normal.label = label
    normal.location = location
    normal.inputs["Distance"].default_value = distance
    normal.inputs["Strength"].default_value = strength
    links.new(fac, normal.inputs["Height"])
    if initial is not None:
        links.new(initial, normal.inputs["Normal"])
    return normal.outputs["Normal"]


def wire_hard(mat, shader, coordinates, family, original_color):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    anchor, roughness, grain, variation, relief, macro = HARD[family]
    weight = .24 if family in {"granite", "brick", "shore_dry"} else .10
    if family in {"asphalt", "granite_edge"}:
        weight = 0.
    base = tuple((1-weight)*a + weight*b for a, b in zip(anchor, original_color[:3], strict=True))
    coarse = noise(nodes, links, coordinates, macro, 2.5, .62, "表面色差的米制尺度", (-600, 240))
    fine = noise(nodes, links, coordinates, grain, 2.0, .64, "骨料或石面细粒", (-600, -80))
    color = ramp(nodes, links, coarse, [tuple(max(0., c-variation) for c in base),
                                       tuple(min(1., c+variation) for c in base)], "表层明暗", (-340, 235))
    links.new(color, shader.inputs["Base Color"])
    rough = ramp(nodes, links, fine, [(.88*roughness,)*3, (min(1.,roughness*1.12),)*3], "日常磨耗的粗糙度", (-340, 0))
    links.new(rough, shader.inputs["Roughness"])
    links.new(bump(nodes, links, fine, relief, .26, "原实体表面的细部起伏", (-120, -240)), shader.inputs["Normal"])
    if family == "drain_metal":
        shader.inputs["Metallic"].default_value = .59
    mat.diffuse_color = (*base, 1.)


def wire_water(mat, shader, coordinates, water_id):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    tint, roughness, low_frequency, high_frequency, relief = WATER[water_id]
    direction = nodes.new("ShaderNodeVectorMath")
    direction.operation = "MULTIPLY"
    direction.label = "宽水纹沿局地风向拉长"
    direction.location = (-830, 240)
    direction.inputs[1].default_value = (1., .43, 1.)
    links.new(coordinates, direction.inputs[0])
    wide = noise(nodes, links, direction.outputs["Vector"], low_frequency, 2., .53, "低频长波", (-600, 240))
    fine = noise(nodes, links, coordinates, high_frequency, 2., .58, "短尺度反光水纹", (-600, -75))
    broad_normal = bump(nodes, links, wide, relief, .24, "长波法线", (-330, -225))
    links.new(bump(nodes, links, fine, relief*.37, .22, "两级水面法线合成", (-120, -225), broad_normal), shader.inputs["Normal"])
    color = ramp(nodes, links, wide, [tuple(c*.77 for c in tint), tuple(c*1.22 for c in tint)], "湖面色相", (-340, 235))
    links.new(color, shader.inputs["Base Color"])
    rough = ramp(nodes, links, fine, [(roughness*.78,)*3, (roughness*1.25,)*3], "反射粗糙度", (-340, 16))
    links.new(rough, shader.inputs["Roughness"])
    shader.inputs["IOR"].default_value = 1.333
    shader.inputs["Transmission Weight"].default_value = .22
    shader.inputs["Coat Weight"].default_value = .16
    shader.inputs["Coat Roughness"].default_value = roughness*.78
    mat.diffuse_color = (*tint, 1.)


def wire_vehicle_partition(mat, shader, coordinates):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = VEHICLE_CODE
    attr.label = "冻结道路参考段的沥青、混凝土、石板"
    attr.location = (-820, 320)
    scale = nodes.new("ShaderNodeMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = 1/3
    scale.location = (-600, 340)
    links.new(attr.outputs["Fac"], scale.inputs[0])
    palette = nodes.new("ShaderNodeValToRGB")
    palette.label = "车行材料分区，沿用原面槽"
    palette.location = (-370, 338)
    palette.color_ramp.interpolation = "CONSTANT"
    colors = [(*HARD[family][0], 1.) for family in ("vehicle", "asphalt", "concrete", "granite")]
    first, last = palette.color_ramp.elements
    first.color = colors[0]
    last.position = 1.-1/6
    last.color = colors[3]
    for position, color in zip((1/6, .5), colors[1:3], strict=True):
        palette.color_ramp.elements.new(position).color = color
    links.new(scale.outputs[0], palette.inputs["Fac"])
    coarse = noise(nodes, links, coordinates, 1.05, 2.5, .63, "不同车行面的自然色差", (-600, 55))
    color_scale = ramp(nodes, links, coarse, [(.82,)*3, (1.,)*3], "不改变面层类别的磨耗", (-370, 52))
    mixed = nodes.new("ShaderNodeMixRGB")
    mixed.blend_type = "MULTIPLY"
    mixed.inputs[0].default_value = 1.
    mixed.location = (-90, 265)
    links.new(palette.outputs["Color"], mixed.inputs[1])
    links.new(color_scale, mixed.inputs[2])
    links.new(mixed.outputs["Color"], shader.inputs["Base Color"])
    fine = noise(nodes, links, coordinates, 35., 2., .66, "车道细骨料", (-600, -245))
    links.new(bump(nodes, links, fine, .0025, .22, "车行面细部起伏", (-90, -205)), shader.inputs["Normal"])
    shader.inputs["Roughness"].default_value = .69
    mat.diffuse_color = (*HARD["vehicle"][0], 1.)


def map_scalar(nodes, links, value, values, label, location):
    node = nodes.new("ShaderNodeMapRange")
    node.label = label
    node.location = location
    for key,num in zip(("From Min","From Max","To Min","To Max"),values,strict=True):
        node.inputs[key].default_value=num
    links.new(value,node.inputs["Value"])
    return node.outputs["Result"]


def scalar_node(nodes,links,mode,one,two,label,location):
    item=nodes.new("ShaderNodeMath")
    item.operation=mode
    item.label=label
    item.location=location
    for i,num in enumerate((one,two)):
        if isinstance(num,(int,float)):
            item.inputs[i].default_value=num
        else:
            links.new(num,item.inputs[i])
    return item.outputs[0]


def wire_math_walk(mat, shader, coordinates, original_color):
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    wire_hard(mat,shader,coordinates,"vehicle",original_color)
    before={node.name for node in nodes}
    pedestrian=nodes.new("ShaderNodeBsdfPrincipled")
    wire_hard(mat,pedestrian,coordinates,"walkway",original_color)
    for node in nodes:
        if node.name not in before:
            node.location.y -= 805
    pedestrian.location=(145,-420)
    pedestrian.label="数学楼南侧已有步道"
    origin=nodes.new("ShaderNodeVectorMath")
    origin.operation="SUBTRACT"
    origin.label="数学楼南横道过主轴后的起点"
    origin.location=(-1038,605)
    origin.inputs[1].default_value=(104.16,104.02,0.)
    links.new(coordinates,origin.inputs[0])
    along=(.9858,-.1680,0.)
    cross=(.1680,.9858,0.)

    def span(direction,name,y):
        item=nodes.new("ShaderNodeVectorMath")
        item.operation="DOT_PRODUCT"
        item.label=name
        item.location=(-797,y)
        item.inputs[1].default_value=direction
        links.new(origin.outputs["Vector"],item.inputs[0])
        return item.outputs["Value"]

    length=span(along,"沿步带距离，米",820)
    width=span(cross,"沿两边宽度，米",602)
    absolute=scalar_node(nodes,links,"ABSOLUTE",width,0.,"距步带中心线",(-583,585))
    edge=map_scalar(nodes,links,absolute,(.97,1.38,1.,0.),"路边软接入原硬地",(-381,704))
    lead=map_scalar(nodes,links,length,(-.10,.36,0.,1.),"与西侧已有铺面同位接续",(-583,1110))
    end=map_scalar(nodes,links,length,(24.8,27.1,1.,0.),"延伸到数学楼南阶引道",(-381,969))
    active=scalar_node(nodes,links,"MULTIPLY",lead,end,"有证据支持的横道范围",(-164,948))
    mask=scalar_node(nodes,links,"MULTIPLY",active,edge,"按同一路带分开显示饰面",(35,615))
    final=nodes.new("ShaderNodeMixShader")
    final.location=(437,369)
    final.label="既有场地到真实步带"
    links.new(mask,final.inputs[0]);links.new(shader.outputs[0],final.inputs[1]);links.new(pedestrian.outputs[0],final.inputs[2])
    output=next(o for o in nodes if o.type=="OUTPUT_MATERIAL")
    output.location=(706,345)
    links.new(final.outputs[0],output.inputs["Surface"])


def wire_landing(mat, shader, geometry, family, original_color):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    anchor, dry_rough, grain, drift, relief, darken, moist_amount = LANDING[family]
    base = tuple(.77*a+.23*b for a,b in zip(anchor,original_color[:3],strict=True))
    world = geometry.outputs["Position"]
    broad = noise(nodes,links,world,3.6,2.5,.58,"压顶与托面的石色变化",(-828,442))
    pores = noise(nodes,links,world,grain,2.75,.61,"石粒、灰与细孔的米制尺度",(-828,-318))
    streak_scale = nodes.new("ShaderNodeVectorMath")
    streak_scale.operation="MULTIPLY"
    streak_scale.inputs[1].default_value=(1.18,1.06,.49)
    streak_scale.location=(-1040,160)
    streak_scale.label="沿托面竖向的浅渗痕"
    links.new(world,streak_scale.inputs[0])
    wet = noise(nodes,links,streak_scale.outputs["Vector"],7.8,2.5,.59,"渗水和阴湿斑的软边",(-828,137))
    damp = map_scalar(nodes,links,wet,(.36,.74,.025,moist_amount),"不同饰面的含湿上限",(-592,130))
    light = ramp(nodes,links,broad,[tuple(max(0.,c-drift) for c in base),tuple(min(1.,c+drift) for c in base)],
                 "参考原西侧压边色",(-574,441))
    deposit = ramp(nodes,links,pores,[tuple(c*(1.-darken*.63) for c in base),tuple(c*.97 for c in base)],
                   "灰缝积尘与砂眼",(-574,-270))
    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type="MIX"
    mix.location=(-238,316)
    mix.label="干石至局部渗湿"
    links.new(damp,mix.inputs[0]);links.new(light,mix.inputs[1]);links.new(deposit,mix.inputs[2])
    links.new(mix.outputs[0],shader.inputs["Base Color"])
    rough = map_scalar(nodes,links,wet,(.24,.86,min(.97,dry_rough+.047),max(.42,dry_rough-.12)),
                       "干燥颗粒与含湿面粗糙度",(-354,30))
    links.new(rough,shader.inputs["Roughness"])
    links.new(bump(nodes,links,pores,relief,.36,"真实缝边内的石质微凹凸",(-194,-244)),shader.inputs["Normal"])
    shader.inputs["IOR"].default_value=1.46
    mat.diffuse_color=(*base,1.)


def display_material(family, original):
    stable_key = f"R17-signed|{family}|{original.name}"
    name = f"R17 路水 · {DISPLAY_NAMES[family]} · {sha256(stable_key.encode('utf8')).hexdigest()[:9]}"
    match = bpy.data.materials.get(name)
    if match is not None:
        return match
    material = bpy.data.materials.new(name)
    if material.node_tree is None:
        material.use_nodes = True
    material["r17_road_family"] = family
    material["r17_road_source_material"] = original.name
    citation=["R09-TIN", "SYSU-2022-YIXIAN", "WIKI-2026-LIBRARY-WEST"]
    if family.startswith("water:"):
        citation=["SYSU-2024-LAKES", "WESTLAKE-2026", "SYSU-2026-EASTLAKE", "R09-TIN"]
    elif family in LANDING:
        material["r17_bank_slot"]=int(original["r17_bank_slot"])
        material["r17_bank_weathering"]= "inferred subtle wear matched to existing 000291 west entry stone"
        citation=["R17-000291-APPROVED-WHITE", "R09-000291-WEST-PAVEMENT", "SYSU-2022-YIXIAN"]
    material["r17_citation_ids"]=json.dumps(citation,ensure_ascii=False)
    nodes = material.node_tree.nodes
    shader = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
    shader.location = (145, 170)
    next(node for node in nodes if node.type == "OUTPUT_MATERIAL").location = (450, 170)
    geometry = nodes.new("ShaderNodeNewGeometry")
    geometry.label = "共享世界坐标，单位米"
    geometry.location = (-1045, 140)
    coordinates = geometry.outputs["Position"]
    if family.startswith("water:"):
        wire_water(material, shader, coordinates, family.split(":", 1)[1])
    elif family == "vehicle_partition":
        wire_vehicle_partition(material, shader, coordinates)
    elif family=="math_cross_walk":
        wire_math_walk(material,shader,coordinates,original.diffuse_color)
    elif family in LANDING:
        wire_landing(material,shader,geometry,family,original.diffuse_color)
    else:
        wire_hard(material, shader, coordinates, family, original.diffuse_color)
    return material


def scoped_meshes(scene):
    return [obj for obj in scene.objects if obj.type == "MESH" and not (obj.library or obj.data.library or
            obj.get("r17_retained_r162") or obj.get("r17_hidden_bridge_reference") or obj.name.startswith("R16.2"))]


def assign(scene):
    register = load_slots()
    changed = []
    stats = Counter()
    for obj in scoped_meshes(scene):
        if obj.get(MATERIAL_STATE):
            row = json.loads(obj[MATERIAL_STATE])
            changed.append(obj.name)
            stats.update(item["family"] for item in row["slots"])
            continue
        original = list(obj.data.materials)
        families = families_for(obj, original, register)
        if not families:
            continue
        index_hash = array_sha(indices_for(obj.data))
        source_hash = array_sha(integer_attribute(obj.data, SOURCE_CODE))
        vehicle_hash = array_sha(integer_attribute(obj.data, VEHICLE_CODE))
        slots = []
        for index, family in families.items():
            if original[index] is None:
                continue
            target = obj.material_slots[index]
            previous = material_name(target.material)
            variant = display_material(family, original[index])
            prior_link = target.link
            target.link = "OBJECT"
            target.material = variant
            slots.append({"index": index, "family": family, "previous_reference": previous,
                          "previous_link": prior_link, "source": original[index].name, "display": variant.name})
        obj[MATERIAL_STATE] = json.dumps({"faces_sha256": index_hash, "source_code_sha256": source_hash,
                                          "vehicle_code_sha256": vehicle_hash,
                                          "original_slots": [material_name(mat) for mat in original],
                                          "slots": slots}, ensure_ascii=False)
        changed.append(obj.name)
        stats.update(item["family"] for item in slots)
    scene[MATERIAL_STATE] = json.dumps(sorted(changed), ensure_ascii=False)
    return {"objects": len(changed), "bound_slots": sum(stats.values()), "families": dict(stats),
            "TIN_sha256": register["terrain_sha256"]}


def review(scene):
    changed = json.loads(scene.get(MATERIAL_STATE, "[]"))
    errors, families = [], Counter()
    for name in changed:
        obj = scene.objects.get(name)
        label = obj.get(MATERIAL_STATE) if obj else None
        if not label:
            errors.append({"object": name, "error": "missing saved binding"})
            continue
        row = json.loads(label)
        slots = [material_name(mat) for mat in obj.data.materials]
        if (slots != row["original_slots"] or array_sha(indices_for(obj.data)) != row["faces_sha256"] or
                array_sha(integer_attribute(obj.data, SOURCE_CODE)) != row["source_code_sha256"] or
                array_sha(integer_attribute(obj.data, VEHICLE_CODE)) != row["vehicle_code_sha256"]):
            errors.append({"object": name, "error": "saved source material, indices or source_surface_code differ"})
        for item in row["slots"]:
            slot = obj.material_slots[item["index"]]
            target = slot.material
            family = item["family"]
            families[family] += 1
            if (target is None or slot.link != "OBJECT" or target.name != item["display"] or
                    target.get("r17_road_family") != family or target.get("r17_road_source_material") != item["source"]):
                errors.append({"object": name, "slot": item["index"], "error": "display binding"})
    missing_water = sorted(set(WATER) - {item.split(":", 1)[1] for item in families if item.startswith("water:")})
    return {"passed": bool(changed) and not errors and not missing_water, "objects": len(changed),
            "bound_slots": sum(families.values()), "families": dict(families), "errors": errors,
            "missing_water_regions": missing_water}
