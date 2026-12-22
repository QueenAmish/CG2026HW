"""Apply two restrained mineral finishes to the native Blackstone entrance approaches."""

from array import array
from hashlib import sha256
import json
from pathlib import Path

import bpy


HERE = Path(__file__).resolve().parent
PLAN = HERE / "黑石屋西阶原硬面控制.json"
PART = "SYSU-SC-DRAFT-PART-000091"
REV = "R171-091-NATIVE-APPROACH-FINISH-01"
KEY = "r171_091_approach_finish"
KITS = {
    "BS-W-path": {"label": "黑石屋西阶 · 旧灰矿物路面", "limits": [-16.12, -2.52, -12., .52],
                  "colors": ((.180, .192, .189), (.246, .263, .256), (.322, .342, .327)), "roughness": (.69, .86), "bump": .00136},
    "BS-N-path": {"label": "黑石屋北口 · 阴处旧灰硬面", "limits": [-7.23, 12.35, -4.53, 16.69],
                  "colors": ((.160, .169, .156), (.212, .226, .210), (.288, .302, .280)), "roughness": (.75, .89), "bump": .00120},
}


def plan():
    return json.loads(PLAN.read_text(encoding="utf8"))


def signature(obj):
    mesh = obj.data
    h = sha256()
    lists = ((mesh.vertices, "co", "f", 3), (mesh.loops, "vertex_index", "i", 1),
             (mesh.polygons, "loop_total", "i", 1), (mesh.polygons, "material_index", "i", 1))
    for data, field, storage, width in lists:
        buffer = array(storage, [0]) * (len(data) * width)
        data.foreach_get(field, buffer)
        h.update(buffer.tobytes())
    h.update(array("f", (value for row in obj.matrix_world for value in row)).tobytes())
    return h.hexdigest()


def transform(info, u, v):
    a, b = info["axis_uv"]
    org = info["world_origin_xy"]
    return [org[i] + u * a[i] + v * b[i] for i in range(2)]


def bounds(obj, info):
    axes = info["axis_uv"]
    origin = info["world_origin_xy"]
    uv = []
    levels = []
    for v in obj.data.vertices:
        p = obj.matrix_world @ v.co
        uv.append(tuple(sum((p[i] - origin[i]) * direction[i] for i in range(2)) for direction in axes))
        levels.append(p.z)
    limits = [min(p[0] for p in uv), min(p[1] for p in uv), max(p[0] for p in uv), max(p[1] for p in uv)]
    return limits, [min(levels), max(levels)]


def editable(scene):
    targets = {key: [obj for obj in scene.objects if obj.type == "MESH" and obj.get("part_id") == PART
                     and obj.get("component_id") == key] for key in KITS}
    if any(len(group) != 1 for group in targets.values()):
        raise ValueError("Use the editable 000091 library before packing the exterior")
    result = {key: found[0] for key, found in targets.items()}
    for key, obj in result.items():
        if obj.library or obj.data.library or len(obj.material_slots) != 2:
            raise ValueError(f"Expected one editable native path and its two existing material slots: {key}")
        measured, levels = bounds(obj, plan())
        if max(abs(a - b) for a, b in zip(measured, KITS[key]["limits"], strict=True)) > .012:
            raise ValueError(f"The valid native approach range changed: {key}, {measured}")
    return result


def connect(graph, socket, value):
    if isinstance(value, bpy.types.NodeSocket):
        graph.links.new(value, socket)
    else:
        socket.default_value = value


def scalar(graph, op, a, b, label):
    node = graph.nodes.new("ShaderNodeMath")
    node.operation, node.label = op, label
    connect(graph, node.inputs[0], a)
    connect(graph, node.inputs[1], b)
    return node.outputs[0]


def vector(graph, op, a, b, label):
    node = graph.nodes.new("ShaderNodeVectorMath")
    node.operation, node.label = op, label
    connect(graph, node.inputs[0], a)
    connect(graph, node.inputs[1], b)
    return node.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]


def remap(graph, value, low, high, a, b, label):
    node = graph.nodes.new("ShaderNodeMapRange")
    node.clamp, node.label = True, label
    for name, item in zip(("Value", "From Min", "From Max", "To Min", "To Max"), (value, low, high, a, b), strict=True):
        connect(graph, node.inputs[name], item)
    return node.outputs["Result"]


def noise(graph, position, scale, detail, label):
    node = graph.nodes.new("ShaderNodeTexNoise")
    node.label = label
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    connect(graph, node.inputs["Vector"], position)
    return node.outputs["Fac"]


def spatial_tone(graph, position, identity, settings):
    anchor = plan()
    local = vector(graph, "SUBTRACT", position, (*anchor["world_origin_xy"], 0.), "V01 原位坐标")
    a, b = anchor["axis_uv"]
    u = vector(graph, "DOT_PRODUCT", local, (*a, 0.), "建筑横向")
    v = vector(graph, "DOT_PRODUCT", local, (*b, 0.), "建筑纵向")
    left, south, right, north = settings["limits"]
    west = scalar(graph, "SUBTRACT", u, left, "西包边内距")
    east = scalar(graph, "SUBTRACT", right, u, "东包边内距")
    low = scalar(graph, "SUBTRACT", v, south, "南边内距")
    high = scalar(graph, "SUBTRACT", north, v, "北边内距")
    outer = scalar(graph, "MINIMUM", scalar(graph, "MINIMUM", west, east, "侧缘"),
                   scalar(graph, "MINIMUM", low, high, "两端"), "原硬面外沿距离")
    lane = scalar(graph, "ADD", v if identity == "BS-W-path" else u, 1.0 if identity == "BS-W-path" else 5.88, "原走向中央")
    return outer, scalar(graph, "ABSOLUTE", lane, 0., "离中央步带的距离")


def surface(identity):
    registered = next((mat for mat in bpy.data.materials if mat.get(KEY) == REV and mat.get("r171_091_path") == identity), None)
    if registered is not None:
        return registered
    settings = KITS[identity]
    mat = bpy.data.materials.new(settings["label"])
    mat.diffuse_color = (*settings["colors"][1], 1.)
    mat.use_nodes = True
    mat[KEY], mat["r171_091_path"] = REV, identity
    mat["r171_finish_state"] = "photo_estimated" if identity == "BS-W-path" else "inferred"
    graph = mat.node_tree
    graph.nodes.clear()
    combined = graph.nodes.new("ShaderNodeBsdfPrincipled")
    output = graph.nodes.new("ShaderNodeOutputMaterial")
    graph.links.new(combined.outputs["BSDF"], output.inputs["Surface"])
    position = graph.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    outer, lane = spatial_tone(graph, position, identity, settings)
    weather = noise(graph, position, 1.8, 3.1, "旧矿物面大范围浅斑")
    coarse = noise(graph, position, 42., 2.8, "细碎浅砂粒")
    fine = noise(graph, position, 145., 2.1, "毫米骨料和孔口")
    pigment = scalar(graph, "ADD", weather, scalar(graph, "MULTIPLY", fine, .21, "细砂明暗"), "近阶色差")
    palette = graph.nodes.new("ShaderNodeValToRGB")
    palette.label = "同址所见灰质硬铺的色阶"
    palette.color_ramp.elements[0].position = .17
    palette.color_ramp.elements[0].color = (*settings["colors"][0], 1.)
    palette.color_ramp.elements[1].position = .91
    palette.color_ramp.elements[1].color = (*settings["colors"][2], 1.)
    palette.color_ramp.elements.new(.56).color = (*settings["colors"][1], 1.)
    connect(graph, palette.inputs["Fac"], pigment)
    damp = remap(graph, outer, .005, .26, .36, 0., "靠既有土缘的暗润距离")
    tint = graph.nodes.new("ShaderNodeMixRGB")
    tint.blend_type = "MULTIPLY"
    tint.inputs[2].default_value = (.61, .64, .59, 1.)
    connect(graph, tint.inputs[0], damp)
    connect(graph, tint.inputs[1], palette.outputs["Color"])
    connect(graph, combined.inputs["Base Color"], tint.outputs[0])
    rough = remap(graph, weather, .14, .84, *settings["roughness"], "维护与暴露后的微光泽")
    wear = remap(graph, lane, .24, 1.33, -.046, .012, "原中央行走带的轻磨耗")
    connect(graph, combined.inputs["Roughness"], scalar(graph, "ADD", rough, wear, "原地面足迹响应"))
    relief = scalar(graph, "ADD", fine, scalar(graph, "MULTIPLY", coarse, .58, "细料团粒"), "实际近看可辨的微起伏")
    bump = graph.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .36
    bump.inputs["Distance"].default_value = settings["bump"]
    connect(graph, bump.inputs["Height"], relief)
    connect(graph, combined.inputs["Normal"], bump.outputs[0])
    return mat


def review(scene):
    try:
        objects = editable(scene)
        records = {}
        for identity, obj in objects.items():
            selected = [slot.material for slot in obj.material_slots]
            historic = [obj.get(f"r171_091_old_mat_{index}") for index in range(len(selected))]
            geometry = signature(obj)
            limits, levels = bounds(obj, plan())
            alive = (all(mat and mat.get(KEY) == REV and mat.get("r171_091_path") == identity for mat in selected)
                     and all(historic) and obj.get("r171_091_original_geometry") == geometry)
            records[identity] = {"passed": bool(alive), "original_materials": [m.name if m else None for m in historic],
                                 "new_materials": [m.name if m else None for m in selected], "geometry_sha256": geometry,
                                 "original_vertices": len(obj.data.vertices), "original_faces": len(obj.data.polygons),
                                 "local_bounds_m": limits, "world_z_m": levels}
        return {"passed": all(r["passed"] for r in records.values()), "revision": REV, "native_paths": records}
    except (OSError, ValueError, AttributeError) as error:
        return {"passed": False, "error": str(error)}


def apply(scene):
    try:
        scene.view_layers[0].update()
        objects = editable(scene)
        state = [obj.get(KEY) == REV for obj in objects.values()]
        if all(state):
            return {"changed_components": 0, **review(scene)}
        if any(state):
            raise ValueError("The native west/north approach pair has an incomplete earlier assignment")
        if any(slot.material is None for obj in objects.values() for slot in obj.material_slots):
            raise ValueError("An actual 091 site material slot is empty")
        paint = {key: surface(key) for key in objects}
        for key, obj in objects.items():
            obj["r171_091_original_geometry"] = signature(obj)
            for index, slot in enumerate(obj.material_slots):
                obj[f"r171_091_old_mat_{index}"] = slot.material
                obj[f"r171_091_old_link_{index}"] = slot.link
                slot.link = "OBJECT"
                slot.material = paint[key]
            obj[KEY] = REV
        answer = review(scene)
        if not answer["passed"]:
            rollback(scene)
        return {"changed_components": len(objects) if answer["passed"] else 0, **answer}
    except (OSError, ValueError, AttributeError) as error:
        return {"passed": False, "changed_components": 0, "error": str(error)}


def rollback(scene):
    selected = editable(scene)
    restored = 0
    for obj in selected.values():
        if obj.get(KEY) != REV:
            continue
        for index, slot in enumerate(obj.material_slots):
            mat, mode = f"r171_091_old_mat_{index}", f"r171_091_old_link_{index}"
            slot.link, slot.material = obj[mode], obj[mat]
            del obj[mode]
            del obj[mat]
        del obj["r171_091_original_geometry"]
        del obj[KEY]
        restored += 1
    return {"passed": True, "restored_components": restored}
