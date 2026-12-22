"""在已装入的选区上追加按真实灯面落位的室内分时灯。"""

from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from math import radians
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


HERE = Path(__file__).resolve().parent
LOOKUPS = HERE.parents[1] / "装配" / "构件定位"
TIMING = "照明 · 00 时段"
ROOT_LABEL = "R17 · 室内分时照明"
MARK = "r17_inside_light_rev"
REVISION = "R17-indoor-01"
PREFIX = "R17/INDOOR/"
CAMERA_SWITCH = "照明 · 室内相机限域"
ROOM_FILTER = "照明 · 室内选定房间"
ROOM_PRIORITY = {"porch": 0, "entry": 1, "reading": 2, "teaching": 3, "exhibit": 4,
                 "hall": 5, "corridor": 6, "daily": 7, "office": 8, "support": 9}
ACTIVE_PER_CODE = 48
ACTIVE_TOTAL = 132


@dataclass(frozen=True)
class Anchor:
    obj: object
    first_face: int
    face_count: int
    first_vertex: int
    vertex_count: int
    kind: str


def id_of(obj):
    return str(obj.get("component_id", obj.name))


def length(vector):
    return Vector(vector).length


def as_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


@lru_cache(maxsize=20)
def read_plan(code):
    path = HERE / "灯位" / f"{code}.json"
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else None


@lru_cache(maxsize=16)
def packed_lookup(code):
    path = LOOKUPS / f"{code}.json.gz"
    if not path.is_file():
        return None
    with gzip.open(path, "rt", encoding="utf-8-sig") as stream:
        return json.load(stream)


def packed_index(target, packed, code):
    mapping = packed_lookup(code)
    plan = read_plan(code)
    if mapping is None or plan is None or mapping.get("source_sha") != plan["source_sha256"]:
        return
    columns = mapping["columns"]
    keys = {name: columns.index(name) for name in ("component_id", "mesh", "vertex_start", "vertex_count", "face_start", "face_count")}
    for rows in mapping["parts"].values():
        for row in rows:
            matches = packed.get(row[keys["mesh"]], ())
            if len(matches) != 1:
                continue
            obj = matches[0]
            first_face, count = (row[keys[name]] for name in ("face_start", "face_count"))
            first_vertex, vertices = (row[keys[name]] for name in ("vertex_start", "vertex_count"))
            if first_face + count > len(obj.data.polygons) or first_vertex + vertices > len(obj.data.vertices):
                continue
            target[row[keys["component_id"]]].append(Anchor(obj, first_face, count, first_vertex, vertices, "packed_face"))


def component_index(scene, codes):
    by_code = {code: defaultdict(list) for code in codes}
    batches = {code: defaultdict(list) for code in codes}
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        code = str(obj.get("part_id", ""))[-6:]
        if code not in by_code:
            candidates = {c.name.rsplit("_", 1)[-1].split(".")[0] for c in obj.users_collection
                          if c.name.startswith(("Interior_", "Exterior_", "R17_In_", "R17_Out_"))}
            if len(candidates & by_code.keys()) != 1:
                continue
            code = next(iter(candidates & by_code.keys()))
        key = id_of(obj)
        if key.startswith("R17/DISPLAY/") and obj.get("r17_lookup"):
            batches[code][key.removeprefix("R17/DISPLAY/")].append(obj)
        else:
            by_code[code][key].append(Anchor(obj, 0, len(obj.data.polygons), 0, len(obj.data.vertices), "single_library_face"))
    for code, packed in batches.items():
        if packed:
            packed_index(by_code[code], packed, code)
    return by_code


def match_anchor(objects, row):
    found = []
    expected = Vector(row["source_center_m"])
    pinned = row.get("face_center_m")
    for binding in objects.get(row["component"], ()):
        obj = binding.obj
        source_face = row["source_face"]
        index = binding.first_face + source_face
        if obj.hide_render or not 0 <= source_face < binding.face_count:
            continue
        transform = obj.matrix_world
        face = obj.data.polygons[index]
        if binding.kind == "packed_face" and any(not binding.first_vertex <= v < binding.first_vertex + binding.vertex_count for v in face.vertices):
            continue
        normal = (transform.inverted_safe().to_3x3().transposed() @ face.normal).normalized()
        point = transform @ face.center
        if (normal - Vector(row["source_surface_normal"])).length > .065:
            continue
        if pinned and (point - Vector(pinned)).length > .022:
            continue
        if not pinned and abs((expected - point).dot(normal)) > .037:
            continue
        bounds = [transform @ Vector(corner) for corner in obj.bound_box]
        if any(expected[i] < min(v[i] for v in bounds) - .019 or expected[i] > max(v[i] for v in bounds) + .019
               for i in range(3)):
            continue
        found.append(binding)
    if len(found) == 1:
        return found[0]
    matching_names = [binding for binding in found if binding.kind == "single_library_face" and binding.obj.name == row["object"]]
    return matching_names[0] if len(matching_names) == 1 else None


def phase(scene, initialize=False):
    if TIMING not in scene and initialize:
        scene[TIMING] = 0
        scene.id_properties_ui(TIMING).update(min=0, max=2, default=0, description="0 日间，1 傍晚，2 夜晚")
    value = scene.get(TIMING)
    if type(value) is not int or value not in (0, 1, 2):
        raise ValueError(f"场景时段须为 0、1 或 2 {TIMING}")
    return value


def root_collection(scene, create=False):
    for col in scene.collection.children:
        if col.get(MARK) == REVISION:
            return col
    if not create:
        return None
    result = bpy.data.collections.new(ROOT_LABEL)
    result[MARK] = REVISION
    scene.collection.children.link(result)
    return result


def part_collection(root, code, create=False):
    for col in root.children:
        if col.get("r17_light_code") == code:
            return col
    if not create:
        return None
    result = bpy.data.collections.new(f"室内照明 · {code}")
    result["r17_light_code"] = code
    root.children.link(result)
    return result


def camera_order(scene, row):
    eye = scene.camera.matrix_world.translation
    the_point = Vector(row["origin_m"])
    delta = the_point - eye
    view = scene.camera.matrix_world.to_quaternion() @ Vector((0., 0., -1.))
    along = delta.dot(view)
    distance = delta.length
    lower = -3.0 if row["purpose"] in {"entry", "porch"} else -4.5
    upper = 14.2 if row["purpose"] in {"porch", "hall", "entry"} else 8.1
    if distance > (74. if row["purpose"] == "porch" else 57.) or not lower <= delta.z <= upper:
        return None
    if distance > 12. and along < -5.:
        return None
    side = (delta - along * view).length
    return distance + (.47 * max(0., side - 3.4)) + 3.2 * ROOM_PRIORITY[row["purpose"]]


def choose(scene, plan):
    selected_rooms = {part.strip() for part in str(scene.get(ROOM_FILTER, "")).split(",") if part.strip()}
    camera = scene.camera and scene.get(CAMERA_SWITCH, 1)
    rows = []
    for row in plan["lights"]:
        if selected_rooms and row["room_id"] not in selected_rooms and f"{plan['code']}/{row['room_id']}" not in selected_rooms:
            continue
        rank = camera_order(scene, row) if camera else ROOM_PRIORITY[row["purpose"]]
        if rank is not None:
            rows.append((rank, row))
    if camera or selected_rooms:
        return sorted(rows, key=lambda value: (value[0], value[1]["id"]))[:ACTIVE_PER_CODE]
    by_room = defaultdict(list)
    for rank, row in rows:
        by_room[row["room_id"]].append((rank, row))
    # Preserve a useful small set of lights across selected rooms before filling any large hall.
    ordered = sorted(by_room.values(), key=lambda entries: (entries[0][0], entries[0][1]["room_id"]))
    balanced = [(rank + i * .7, row) for i in range(max(map(len, ordered), default=0))
                for entries in ordered for rank, row in entries[i:i + 1]]
    return balanced[:ACTIVE_PER_CODE]


def driver_expression(watts):
    day, dusk, night = (float(value) for value in watts)
    return f"{day:.2f} if stage < 0.5 else ({dusk:.2f} if stage < 1.5 else {night:.2f})"


def driver_for(driver, scene, stages):
    driver.type = "SCRIPTED"
    var = driver.variables.new()
    var.name = "stage"
    var.type = "SINGLE_PROP"
    target = var.targets[0]
    target.id_type = "SCENE"
    target.id = scene
    target.data_path = f'["{TIMING}"]'
    driver.expression = driver_expression(stages)


def add_light(scene, group, plan, row, binding):
    label = f"{plan['code']} · {row['room_name']} · {row['id'][-5:]}"
    data = bpy.data.lights.new(label, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = row["size_m"]
    data.color = row["tint"]
    data.spread = radians(107. if row["purpose"] == "porch" else 121.)
    data.energy = row["watts"][phase(scene)]
    driver_for(data.driver_add("energy").driver, scene, row["watts"])
    obj = bpy.data.objects.new(label, data)
    group.objects.link(obj)
    obj.location = row["origin_m"]
    axis = Vector(row["axis"])
    up = Vector((0., 0., 1.))
    obj.rotation_euler = Matrix((axis, up.cross(axis), up)).transposed().to_euler()
    obj[MARK] = REVISION
    obj["part_id"] = plan["part_id"]
    obj["geometry_revision"] = plan["geometry_revision"]
    obj["component_id"] = row["id"]
    obj["room_id"] = row["room_id"]
    obj["role"] = "interior_luminaire"
    obj["evidence_state"] = row["light_level_evidence"]
    obj["source_component_id"] = row["component"]
    obj["r17_anchor_kind"] = binding.kind
    obj["r17_anchor_polygon"] = binding.first_face + row["source_face"]
    obj["r17_light_record"] = as_json(row)
    return obj


def needs_diffuser(code, row):
    return (code == "000288" and row["component"] == "L1-ELECTRONIC-CEILING-LIGHT-VENT" or
            code == "000291" and row["component"] == "L3_308_flush_square_troffers")


def diffuser_vertices(binding, row):
    obj = binding.obj
    face = obj.data.polygons[binding.first_face + row["source_face"]]
    center = obj.matrix_world @ face.center
    points = [obj.matrix_world @ obj.data.vertices[index].co for index in face.vertices]
    return [center.lerp(v, .967) - Vector((0., 0., .0023)) for v in points]


def diffuser_material(scene, row):
    area = row["size_m"][0] * row["size_m"][1]
    output = [0. if watts <= .01 else round(min(2.85, .60 + .034 * watts / max(.12, area)), 2)
              for watts in row["watts"]]
    key = sha256(as_json([row["tint"], output]).encode()).hexdigest()[:7]
    name = f"R17 · 受控灯面 {key}"
    material = next((item for item in bpy.data.materials if item.name.startswith(name) and
                     item.get("r17_diffuser_scene") == scene and item.get(MARK) == REVISION), None)
    if material is not None:
        return material
    material = bpy.data.materials.new(name)
    material[MARK] = REVISION
    material["r17_diffuser_scene"] = scene
    material["r17_diffuser_emission"] = output
    material.diffuse_color = (.70, .72, .70, 1.)
    material.use_nodes = True
    tree = material.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = material.diffuse_color
    bsdf.inputs["Roughness"].default_value = .46
    bsdf.inputs["Emission Color"].default_value = (*row["tint"], 1.)
    radiant = tree.nodes.new("ShaderNodeValue")
    radiant.name = "R17 Lens Schedule"
    driver_for(radiant.outputs[0].driver_add("default_value").driver, scene, output)
    rays = tree.nodes.new("ShaderNodeLightPath")
    visible = tree.nodes.new("ShaderNodeMath")
    visible.operation = "MAXIMUM"
    multiply = tree.nodes.new("ShaderNodeMath")
    multiply.operation = "MULTIPLY"
    tree.links.new(rays.outputs["Is Camera Ray"], visible.inputs[0])
    tree.links.new(rays.outputs["Is Glossy Ray"], visible.inputs[1])
    tree.links.new(visible.outputs[0], multiply.inputs[0])
    tree.links.new(radiant.outputs[0], multiply.inputs[1])
    tree.links.new(multiply.outputs[0], bsdf.inputs["Emission Strength"])
    return material


def sync_diffusers(scene, group, code, active):
    child = next((item for item in group.children if item.get("r17_indoor_diffusers") == code), None)
    expected = {key: (row, binding) for key, (row, binding) in active.items() if needs_diffuser(code, row)}
    if child is None:
        if not expected:
            return 0
        child = bpy.data.collections.new(f"局部漫射面 · {code}")
        child["r17_indoor_diffusers"] = code
        group.children.link(child)
    old = {item.get("r17_diffuser_for"): item for item in child.objects if item.get(MARK) == REVISION}
    for key, item in old.items():
        if key not in expected or item.get("r17_light_record") != as_json(expected[key][0]):
            data = item.data
            bpy.data.objects.remove(item, do_unlink=True)
            if data.users == 0:
                bpy.data.meshes.remove(data)
            expected_item = expected.get(key)
            if expected_item:
                old[key] = None
    for key, (row, binding) in expected.items():
        if old.get(key) is not None:
            continue
        label = f"{code} · 局部灯面 · {key[-5:]}"
        vertices = diffuser_vertices(binding, row)
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata(vertices, [], [tuple(range(len(vertices)))])
        mesh.update()
        mesh.materials.append(diffuser_material(scene, row))
        obj = bpy.data.objects.new(label, mesh)
        child.objects.link(obj)
        obj[MARK] = REVISION
        obj["role"] = "interior_luminaire_diffuser"
        obj["evidence_state"] = "photo_estimated"
        obj["component_id"] = key + "/DIFFUSER"
        obj["source_component_id"] = row["component"]
        obj["r17_diffuser_for"] = key
        obj["r17_light_record"] = as_json(row)
    return len(expected)


def remove_light(obj):
    data = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if data.users == 0:
        bpy.data.lights.remove(data)


def apply(scene, codes):
    """只在当前场景追加所给六位部件号的灯。已有几何、材质与世界光按原场景保留。"""
    supplied = [codes] if isinstance(codes, str) else list(codes)
    if any(not isinstance(code, str) or len(code) != 6 or not code.isdigit() for code in supplied):
        raise ValueError("室内照明分区使用六位部件尾号")
    requested = sorted(set(supplied))
    phase(scene, initialize=True)
    scene.view_layers[0].update()
    indexes = component_index(scene, requested)
    root = root_collection(scene, create=bool(requested))
    groups, omitted = {}, {}
    candidates = []
    for code in requested:
        plan = read_plan(code)
        if plan is None:
            omitted[code] = "灯位待生成"
            continue
        if not indexes[code]:
            omitted[code] = "该编号建筑网格尚未追加到场景"
            continue
        groups[code] = plan
        candidates.extend((rank, code, row) for rank, row in choose(scene, plan))
    active = defaultdict(dict)
    miss = Counter()
    for rank, code, row in sorted(candidates, key=lambda x: (x[0], x[1], x[2]["id"])):
        if sum(map(len, active.values())) >= ACTIVE_TOTAL:
            break
        binding = match_anchor(indexes[code], row)
        if binding is None:
            miss[code] += 1
            continue
        active[code][row["id"]] = (row, binding)
    report = {}
    for code, plan in groups.items():
        group = part_collection(root, code, create=bool(active[code]))
        if group is None:
            report[code] = {"lights": 0, "registered": len(plan["lights"]), "skipped_anchor": miss[code], "diffusers": 0}
            continue
        prior = {id_of(obj): obj for obj in group.objects if obj.get(MARK) == REVISION and obj.type == "LIGHT"}
        for key, obj in prior.items():
            if key not in active[code]:
                remove_light(obj)
        for key, (row, binding) in active[code].items():
            old = prior.get(key)
            if old is not None and (old.get("r17_anchor_kind") != binding.kind or
                                    old.get("r17_anchor_polygon") != binding.first_face + row["source_face"] or
                                    old.get("r17_light_record") != as_json(row)):
                remove_light(old)
                old = None
            if old is None:
                add_light(scene, group, plan, row, binding)
        report[code] = {"lights": len(active[code]), "registered": len(plan["lights"]), "skipped_anchor": miss[code],
                        "anchor_modes": dict(Counter(binding.kind for _, binding in active[code].values())),
                        "diffusers": sync_diffusers(scene, group, code, active[code])}
    scene.view_layers[0].update()
    return {"passed": not omitted and not miss, "requested": requested, "omitted": omitted,
            "parts": report, "lights": sum(x["lights"] for x in report.values())}


def verify_light(scene, obj, row, record, current):
    problems = []
    binding = match_anchor(record, row)
    if binding is None:
        problems.append("既有灯面回读不符")
    elif obj.get("r17_anchor_kind") != binding.kind or obj.get("r17_anchor_polygon") != binding.first_face + row["source_face"]:
        problems.append("灯面合批索引与保存回读不符")
    if length(obj.location - Vector(row["origin_m"])) > .005:
        problems.append("灯位脱离灯面")
    look = obj.matrix_world.to_quaternion() @ Vector((0., 0., -1.))
    if look.z > -.995:
        problems.append("光轴偏离室内下向")
    if row["purpose"] == "porch" and row["watts"][0] != 0.:
        problems.append("白天门廊供电")
    animation = obj.data.animation_data
    if animation is None or len(animation.drivers) != 1:
        return [*problems, "缺少单个时段驱动"]
    curve = animation.drivers[0]
    d = curve.driver
    var = d.variables[0] if len(d.variables) == 1 else None
    target = var.targets[0] if var else None
    if curve.data_path != "energy" or not d.is_simple_expression or d.expression != driver_expression(row["watts"]) or (
            target is None or target.id != scene or target.data_path != f'["{TIMING}"]'):
        problems.append("时段值或驱动源不符")
    if current is not None and abs(obj.data.evaluated_get(current).energy - row["watts"][phase(scene)]) > .05:
        problems.append("保存场景的当前时段输出不符")
    return problems


def diffuser_driver_verified(scene, material):
    shading = material.node_tree.animation_data
    if shading is None or len(shading.drivers) != 1:
        return False
    d = shading.drivers[0].driver
    var = d.variables[0] if len(d.variables) == 1 else None
    target = var.targets[0] if var else None
    return (d.is_simple_expression and d.expression == driver_expression(material["r17_diffuser_emission"]) and
            target is not None and target.id == scene and target.data_path == f'["{TIMING}"]')


def review(scene):
    """核对保存场景内的实体灯面、位置、时段驱动及当前输出。"""
    root = root_collection(scene)
    if root is None:
        return {"passed": True, "parts": {}, "lights": 0, "issues": []}
    phase(scene)
    codes = sorted(col.get("r17_light_code") for col in root.children if col.get("r17_light_code"))
    indexes = component_index(scene, codes)
    issues = []
    by_part = Counter()
    diffuser_count = 0
    current = bpy.context.evaluated_depsgraph_get() if bpy.context.scene == scene else None
    ids = set()
    for group in root.children:
        code = group.get("r17_light_code")
        if not code or code not in indexes:
            continue
        for obj in group.objects:
            if obj.type != "LIGHT" or obj.get(MARK) != REVISION:
                issues.append([obj.name, "该对象不属于所登记的室内灯"])
                continue
            row = json.loads(obj["r17_light_record"])
            if row["id"] in ids or row["id"] != id_of(obj):
                issues.append([obj.name, "灯位编号重复或不符"])
            ids.add(row["id"])
            for message in verify_light(scene, obj, row, indexes[code], current):
                issues.append([id_of(obj), message])
            by_part[code] += 1
        for child in group.children:
            if child.get("r17_indoor_diffusers") != code:
                continue
            for obj in child.objects:
                row = json.loads(obj["r17_light_record"])
                binding = match_anchor(indexes[code], row)
                expected = diffuser_vertices(binding, row) if binding else []
                saved = [obj.matrix_world @ v.co for v in obj.data.vertices]
                if row["id"] not in ids or len(saved) != len(expected) or any((a - b).length > .005 for a, b in zip(saved, expected)):
                    issues.append([obj.name, "局部漫射面与源面不一致"])
                if not diffuser_driver_verified(scene, obj.data.materials[0]):
                    issues.append([obj.name, "局部漫射面缺少可禁脚本的驱动"])
                diffuser_count += 1
    return {"passed": not issues, "phase": phase(scene), "parts": dict(by_part), "lights": sum(by_part.values()),
            "diffusers": diffuser_count, "issues": issues}
