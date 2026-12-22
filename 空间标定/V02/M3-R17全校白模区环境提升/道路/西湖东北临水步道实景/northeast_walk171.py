"""Place the supported north-bank walk and soften the separately retained sloping shore."""

from array import array
from hashlib import sha256
import json
from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
PLAN = HERE / "西湖北岸步道与护岸限界.json"
RAW_PLAN = HERE / "工作" / "按现地三角制片.json"
ASSET = HERE / "园西湖北岸上缘旧硬面增量.blend"
GROUP = "R17.1 · 园西湖东北上缘步路"
WALK = "R171/WESTLAKE/NORTHEAST/DRY-WALK"
REV = "R171-WESTLAKE-NORTHEAST-01"
SHORE_STYLE = "aged-mineral-and-moss-02"
TAG = "r171_northeast_westlake_overlay"
OLD = "r171_northeast_westlake_original_shore"
OLDLINK = "r171_northeast_westlake_original_shore_link"
EDGE = "r171_northeast_westlake_edge_m"
RECEIVER = "CAMPUS/TERRAIN/-2/-2/0"
BRIDGE = "R171/609/WESTLAKE/NORTH-APPROACH/"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def cid(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name)


def base(scene):
    sites = [obj for obj in scene.objects if obj.type == "MESH" and cid(obj) == RECEIVER and not obj.hide_render]
    if len(sites) != 1:
        raise ValueError("The actual northeastern West Lake ground receiver is missing")
    return sites[0]


def fingerprint(obj):
    mesh = obj.data
    signature = sha256()
    x = mesh.attributes["source_surface_code"]
    values = [(mesh.vertices, "co", "f", 3), (mesh.loops, "vertex_index", "i", 1), (mesh.polygons, "loop_total", "i", 1),
              (mesh.polygons, "material_index", "i", 1), (x.data, "value", "i", 1)]
    for rows, name, kind, width in values:
        buffer = array(kind, [0]) * (len(rows) * width)
        rows.foreach_get(name, buffer)
        signature.update(buffer.tobytes())
    signature.update(array("f", (p for row in obj.matrix_world for p in row)).tobytes())
    return signature.hexdigest()


def ray(obj, xy):
    inv = obj.matrix_world.inverted()
    vector = (inv.to_3x3() @ Vector((0., 0., -1.))).normalized()
    hit, p, n, index = obj.ray_cast(inv @ Vector((*xy, 14.83)), vector, distance=6.)
    if hit:
        return (obj.matrix_world @ p).z, index
    return None


def shore_slots(obj):
    x = obj.data.attributes.get("source_surface_code")
    result = []
    for code, xy in ((142, (-476.593, -345.886)), (143, (-478.431, -347.653))):
        at = ray(obj, xy)
        if at is None or x is None or x.data[at[1]].value != code:
            raise ValueError("Ground does not match the two actual northeastern shore bands")
        result.append(obj.data.polygons[at[1]].material_index)
    if len(set(result)) != 2:
        raise ValueError("Both original shore stone slots must retain their identities")
    return tuple(result)


def link(graph, socket, value):
    if isinstance(value, bpy.types.NodeSocket):
        graph.links.new(value, socket)
    else:
        socket.default_value = value


def scalar(graph, op, a, b, label):
    item = graph.nodes.new("ShaderNodeMath")
    item.operation, item.label = op, label
    link(graph, item.inputs[0], a)
    link(graph, item.inputs[1], b)
    return item.outputs[0]


def expression(graph, x, minimum, maximum, result_min, result_max, label):
    node = graph.nodes.new("ShaderNodeMapRange")
    node.clamp, node.label = True, label
    for name, value in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (x, minimum, maximum, result_min, result_max), strict=True):
        link(graph, node.inputs[name], value)
    return node.outputs["Result"]


def noise(graph, position, scale, detail, label):
    node = graph.nodes.new("ShaderNodeTexNoise")
    node.label = label
    link(graph, node.inputs["Vector"], position)
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    return node.outputs["Fac"]


def palette(graph, factor, rows, label):
    group = graph.nodes.new("ShaderNodeValToRGB")
    group.label = label
    for i, (station, value) in enumerate(rows):
        mark = group.color_ramp.elements[i] if i < 2 else group.color_ramp.elements.new(station)
        mark.position = station
        mark.color = (*value, 1.)
    link(graph, group.inputs["Fac"], factor)
    return group.outputs["Color"]


def colors(graph, kind, weight, one, two, label):
    mix = graph.nodes.new("ShaderNodeMixRGB")
    mix.blend_type, mix.label = kind, label
    for i, value in enumerate((weight, one, two)):
        link(graph, mix.inputs[i], value)
    return mix.outputs[0]


def bump(graph, contours, scale, label):
    n = graph.nodes.new("ShaderNodeBump")
    n.label = label
    n.inputs["Distance"].default_value = scale
    n.inputs["Strength"].default_value = .36
    link(graph, n.inputs["Height"], contours)
    return n.outputs[0]


def mix_shader(graph, fac, bottom, top, label):
    blend = graph.nodes.new("ShaderNodeMixShader")
    blend.label = label
    for slot, value in zip(blend.inputs, (fac, bottom, top), strict=True):
        link(graph, slot, value)
    return blend


def walk_material():
    mat = bpy.data.materials.new("园西湖北岸 · 旧灰防滑骨料硬面")
    mat.use_nodes = True
    mat.diffuse_color = (.245, .241, .216, 1.)
    graph = mat.node_tree
    graph.nodes.clear()
    p = graph.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    step = graph.nodes.new("ShaderNodeBsdfPrincipled")
    target = graph.nodes.new("ShaderNodeOutputMaterial")
    link(graph, target.inputs[0], step.outputs[0])
    main = noise(graph, p, 1.91, 3.5, "旧灰表面的分布变化")
    aggregate = noise(graph, p, 59., 3., "颗粒毫米至近厘米")
    grain = noise(graph, p, 217., 2.2, "近眼抗滑细料")
    f = scalar(graph, "ADD", main, scalar(graph, "MULTIPLY", aggregate, .21, "砂粒色散"), "旧表层综合色")
    warm_gray = palette(graph, f, ((.22, (.172, .177, .162)), (.54, (.248, .246, .22)), (.86, (.341, .325, .286))),
                        "旧浅灰至湿暗暖灰")
    a = graph.nodes.new("ShaderNodeAttribute")
    a.attribute_name = EDGE
    dust = expression(graph, a.outputs["Fac"], .005, .19, .60, 0., "原土缘积尘到已走踏面")
    dust = scalar(graph, "MULTIPLY", dust, noise(graph, p, 14., 3.0, "稀疏土褐和湿叶色差"), "边缘自然分段")
    painted = colors(graph, "MIX", dust, warm_gray, (.102, .095, .076, 1.), "落叶、潮土接边")
    roughness = expression(graph, aggregate, .21, .75, .74, .90, "步面颗粒粗糙变化")
    pattern = scalar(graph, "ADD", grain, scalar(graph, "MULTIPLY", aggregate, .57, "粗料微轮廓"), "露细料凹凸")
    link(graph, step.inputs["Base Color"], painted)
    link(graph, step.inputs["Roughness"], roughness)
    link(graph, step.inputs["Normal"], bump(graph, pattern, .0017, "防滑面微起伏"))
    return mat


def original_soil(obj):
    candidates = [slot.material for slot in obj.material_slots if slot.material and slot.material.name.startswith("R17 · 校园土草过渡")
                  and "背景地表" in slot.material.name]
    if not candidates:
        raise ValueError("The existing ground soil group is necessary for the retained top grass edge")
    mat = candidates[0]
    surface = next(n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    group = surface.inputs["Surface"].links[0].from_socket
    if group.node.type != "GROUP":
        raise ValueError("The existing northeastern ground soil material was changed")
    return group


def shore_coordinates(graph, place):
    split = graph.nodes.new("ShaderNodeSeparateXYZ")
    link(graph, split.inputs[0], place)
    x, y, z = split.outputs
    left = scalar(graph, "ADD", -460.49, scalar(graph, "MULTIPLY", scalar(graph, "ADD", y, 368., "沿岸起点"), -.702, "已签斜岸方向"), "上沿东边线")
    alt = scalar(graph, "ADD", -476.41, scalar(graph, "MULTIPLY", scalar(graph, "ADD", y, 344., "北端折湾"), -.333, "折湾沿坡方向"), "北湾上沿")
    t = expression(graph, y, -349.35, -346.90, 0., 1., "原折点平缓合并")
    trace = scalar(graph, "ADD", left, scalar(graph, "MULTIPLY", t, scalar(graph, "SUBTRACT", alt, left, "原岸方向折转"), "坡边缓顺段"), "有效保留坡界")
    d = scalar(graph, "SUBTRACT", x, trace, "距原岸上缘")
    first = expression(graph, y, -371.75, -369.85, 0., 1., "止于原桥前而不侵桥后")
    second = expression(graph, y, -333.8, -331.8, 1., 0., "相机背后旧岸渐回原状")
    west = expression(graph, d, -4.62, -3.98, 0., 1., "保留对岸与水线")
    east = expression(graph, d, .03, .52, 1., 0., "留出原土草外缘")
    return scalar(graph, "MULTIPLY", scalar(graph, "MULTIPLY", first, second, "当前岸段"),
                  scalar(graph, "MULTIPLY", west, east, "实际岸坡横向"), "W10实岸限定"), d, z


def shore_finish(original, grass):
    mat = original.copy()
    mat.name = "R17.1 西湖北岸 · 旧护坡与草缘 · " + original.name
    mat.use_nodes = True
    graph = mat.node_tree
    target = next(n for n in graph.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    connector = target.inputs["Surface"]
    prior = connector.links[0].from_socket
    place = graph.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    mask, d, z = shore_coordinates(graph, place)
    leafy = graph.nodes.new("ShaderNodeGroup")
    leafy.node_tree = grass.node.node_tree
    leafy.label = "沿用相邻原草土和腐叶"
    for a, b in zip(grass.node.inputs, leafy.inputs, strict=True):
        if a.is_linked:
            raise ValueError("The nearby grass material now needs external group inputs")
        if hasattr(a, "default_value"):
            b.default_value = a.default_value
    tint = noise(graph, place, 3.7, 3.7, "原岸硬面粗细斑块")
    aggregate = noise(graph, place, 14.7, 3.0, "可见厘米级的碎石与砂浆")
    grain = noise(graph, place, 85., 2.7, "老硬岸露砂和细孔")
    stone_tone = scalar(graph, "ADD", tint, scalar(graph, "MULTIPLY", aggregate, .25, "露料色散"), "现岸原色与露料")
    dry = palette(graph, stone_tone, ((.27, (.076, .080, .057)), (.63, (.156, .155, .119)), (.94, (.267, .245, .195))),
                  "真实坡面的旧灰褐矿物")
    humidity = expression(graph, z, 12.89, 13.32, .57, .12, "低岸潮润与近土边")
    humidity = scalar(graph, "MULTIPLY", humidity, expression(graph, tint, .25, .79, .82, .36, "有间断的风化程度"), "原岸潮暗层")
    damp_stone = colors(graph, "MULTIPLY", humidity, dry, (.39, .47, .36, 1.), "旧岸北荫潮暗")
    moss_noise = noise(graph, place, 3.15, 2.7, "不规则苔土斑")
    moss = expression(graph, moss_noise, .49, .78, 0., .57, "分散的旧石苔层")
    moss = scalar(graph, "MULTIPLY", moss, expression(graph, z, 12.91, 13.34, .92, .45, "按已保存坡高递减"), "近水坡苔色")
    painted = colors(graph, "MIX", moss, damp_stone, (.064, .086, .042, 1.), "旧矿物与苔痕自然混合")
    rough = expression(graph, grain, .2, .76, .80, .94, "无抛光斜岸")
    mineral = graph.nodes.new("ShaderNodeBsdfPrincipled")
    link(graph, mineral.inputs["Base Color"], painted)
    link(graph, mineral.inputs["Roughness"], rough)
    texture = scalar(graph, "ADD", grain, scalar(graph, "MULTIPLY", aggregate, .79, "较大砾料微凸"), "不等粒径起伏")
    link(graph, mineral.inputs["Normal"], bump(graph, texture, .0041, "微粗岸面，不画假拼缝"))
    irregular = noise(graph, place, 5.2, 2.5, "原土草缘轻微参差")
    fuzz = scalar(graph, "ADD", d, scalar(graph, "MULTIPLY", irregular, .21, "草缘毫米至厘米变化"), "坡顶软边")
    break_edge = expression(graph, fuzz, -.43, .11, 0., 1., "高岸融回原草土")
    soil_border = mix_shader(graph, break_edge, mineral.outputs[0], leafy.outputs[grass.name], "石岸和原草土边缘衔接")
    mix = mix_shader(graph, mask, prior, soil_border.outputs[0], "只修 W10 同侧的旧斜岸")
    mix.name = "R171_NORTHEAST_RETAINED_OUTSIDE"
    link(graph, connector, mix.outputs[0])
    mat[TAG], mat[OLD] = REV, original
    mat["r171_northeast_shore_style"] = SHORE_STYLE
    return mat


def review(scene):
    try:
        host = base(scene)
        matches = [o for o in scene.objects if cid(o) == WALK and not o.hide_render]
        if len(matches) != 1 or host.get(TAG) != REV:
            return {"passed": False, "error": "The northeastern paving and shore finish are not installed"}
        obj = matches[0]
        slots = [host.material_slots[i].material for i in shore_slots(host)]
        closure = all(m and m.get(TAG) == REV and m.get("r171_northeast_shore_style") == SHORE_STYLE
                      and m.node_tree.nodes.get("R171_NORTHEAST_RETAINED_OUTSIDE") for m in slots)
        inputs = read(RAW_PLAN)
        mounts = read(PLAN)["distances_and_avoidance"]["bridge_footway_probe_xy"]
        checks, defects = [], []
        for px, py, floor, top, code in inputs["samples"]:
            bottom = ray(host, (px, py))
            above = ray(obj, (px, py))
            if not bottom or not above:
                defects.append((px, py, "no support"))
                continue
            z_gap = above[0] - bottom[0]
            checks.append(z_gap)
            if abs(bottom[0] - floor) > .012 or not .005 <= z_gap <= .052 or abs(above[0] - top) > .007:
                defects.append((px, py, bottom[0], above[0], floor, top))
        before = [piece for piece in scene.objects if cid(piece).startswith(BRIDGE) and not piece.hide_render]
        joint = []
        if before:
            for row in mounts:
                old = [hit[0] for piece in before if (hit := ray(piece, row["old_xy"]))]
                fresh = ray(obj, row["new_xy"])
                delta = None if not old or not fresh else fresh[0] - max(old)
                joint.append({"world_xy": row["seam"], "rise_m": delta})
                if delta is None or abs(delta) > .043:
                    defects.append(("bridge join", row["seam"], delta))
        return {"passed": bool(closure and before and not defects and fingerprint(host) == host.get("r171_northeast_mesh_before")),
                "unchanged_public_mesh": fingerprint(host) == host.get("r171_northeast_mesh_before"), "separate_paving_component": WALK,
                "ground_probes": len(checks), "mounting_z_minmax_m": [min(checks, default=0.), max(checks, default=0.)],
                "shore_slots": list(shore_slots(host)), "shore_style": SHORE_STYLE,
                "existing_bridge_contacts": joint, "defects": defects}
    except (OSError, AttributeError, ValueError, IndexError) as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    try:
        scene.view_layers[0].update()
        host = base(scene)
        existing = host.get(TAG) == REV
        if existing and all(host.material_slots[i].material and host.material_slots[i].material.get("r171_northeast_shore_style") == SHORE_STYLE
                            for i in shore_slots(host)):
            return {"added": 0, **review(scene)}
        if host.library or host.data.library:
            raise ValueError("Assign the shore finish in a writable environment once the signed bridge approach is present")
        if existing:
            rollback(scene)
        indices = shore_slots(host)
        soil = original_soil(host)
        group = next((item for item in bpy.data.collections if item.get(TAG) == REV), None)
        if group is None:
            with bpy.data.libraries.load(str(ASSET), link=False) as (available, selected):
                if GROUP not in available.collections:
                    raise ValueError("Missing the prechecked northeast path asset")
                selected.collections = [GROUP]
            group = selected.collections[0]
        materials = []
        for i in indices:
            slot = host.material_slots[i]
            new = shore_finish(slot.material, soil)
            new[OLDLINK] = slot.link
            materials.append((slot, new))
        host["r171_northeast_mesh_before"] = fingerprint(host)
        for slot, material in materials:
            slot.link, slot.material = "OBJECT", material
        scene.collection.children.link(group)
        host[TAG] = REV
        scene.view_layers[0].update()
        answer = review(scene)
        if not answer["passed"]:
            rollback(scene)
        return {"added": int(answer["passed"]), **answer}
    except (OSError, AttributeError, ValueError, IndexError) as error:
        return {"passed": False, "added": 0, "error": str(error)}


def rollback(scene):
    host = base(scene)
    if host.get(TAG) != REV:
        return {"passed": True, "restored": 0}
    edges = [slot for slot in host.material_slots if slot.material and slot.material.get(TAG) == REV]
    for slot in edges:
        finished = slot.material
        slot.link, slot.material = finished[OLDLINK], finished[OLD]
    for group in list(scene.collection.children):
        if group.get(TAG) == REV:
            scene.collection.children.unlink(group)
    del host[TAG]
    del host["r171_northeast_mesh_before"]
    scene.view_layers[0].update()
    return {"passed": True, "restored": len(edges)}
