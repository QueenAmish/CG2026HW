"""Fixture-based R16 interior lighting with the inherited daylight/evening/night switch."""

from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from math import radians
from pathlib import Path
import re

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[2]
PHASE = "照明 · 00 时段"
MASTER = "照明 · 10 室内总强度"
GROUP = "R16 · 四栋室内照明"
PREFIX = "R16/INTERIOR-LIGHT/"
REVISION = "R16-INTERNAL-02"
FACE_CIRCUIT = "r16_indoor_fixture_circuit"
LENS = {"light", "fixture_light"}
CAMERA_PREFIX = ("I10", "H10", "I11", "H11", "I37", "H37", "I38", "H38")
BUILDINGS = {"000010": "576", "000011": "586", "000037": "583", "000038": "577"}


@dataclass(frozen=True)
class Circuit:
    building: str
    label: str
    watts: tuple
    emissions: tuple
    color: tuple
    area_budget: int
    night_interval: int

    @property
    def prop(self):
        return f"照明 · {self.building} {self.label}"


CIRCUITS = {
    "I10": Circuit("576", "阅览", (40., 49., 27.), (1.45, 2.65, 1.55), (1., .94, .84), 10, 4),
    "H10": Circuit("576", "前厅", (37., 45., 21.), (1.20, 2.25, 1.35), (1., .93, .82), 12, 4),
    "I11": Circuit("586", "二层214", (45., 55., 19.), (1.50, 2.60, 1.10), (1., .88, .70), 12, 5),
    "H11": Circuit("586", "铜像厅", (48., 57., 29.), (1.55, 2.70, 1.65), (1., .86, .69), 11, 3),
    "I37": Circuit("583", "A101座区", (46., 54., 18.), (1.35, 2.45, 1.10), (1., .89, .73), 16, 6),
    "S37": Circuit("583", "A101前场", (54., 65., 0.), (1.55, 2.85, 0.), (1., .88, .72), 6, 0),
    "H37": Circuit("583", "B座中庭", (33., 40., 18.), (1.10, 2.20, 1.15), (1., .92, .80), 7, 4),
    "I38": Circuit("577", "302座区", (38., 46., 16.), (1.25, 2.35, 1.05), (1., .86, .70), 15, 6),
    "S38": Circuit("577", "302前场", (53., 62., 0.), (1.50, 2.65, 0.), (1., .84, .66), 5, 0),
    "H38": Circuit("577", "圆厅", (0., 0., 0.), (0., 0., 0.), (1., .88, .72), 0, 0),
    "F10": Circuit("576", "其他楼层", (19., 31., 15.), (.75, 1.90, 1.15), (1., .92, .80), 2, 5),
    "F11": Circuit("586", "其他楼层", (19., 31., 15.), (.75, 1.90, 1.15), (1., .89, .74), 3, 5),
    "F37": Circuit("583", "其他房间", (20., 31., 13.), (.80, 1.90, 1.05), (1., .94, .84), 2, 5),
    "F38": Circuit("577", "其他会议室", (22., 32., 14.), (.80, 1.95, 1.10), (1., .87, .70), 3, 5),
}
CIRCUIT_CODES = {(key, occupied): 2 * i + 1 + int(occupied)
                 for i, key in enumerate(CIRCUITS) for occupied in (False, True)}


@dataclass
class Fixture:
    obj: bpy.types.Object
    slot: int
    faces: tuple
    face: int
    xyz: np.ndarray
    size: tuple
    level: str
    circuit: str
    occupied: bool = False


def read_source_data():
    camera_data = json.loads((HERE / "室内机位.json").read_text(encoding="utf-8"))["views"]
    lighting = json.loads((HERE / "室内灯位回读.json").read_text(encoding="utf-8"))["parts"]
    path_586 = (V02 / lighting["000011"]["model_path"]).with_name("model.json")
    design_586 = json.loads(path_586.read_text(encoding="utf-8"))["design_representation"]
    return {row["name"][:3]: row for row in camera_data}, lighting, design_586


def source_component(obj):
    return str(obj.get("component_id") or "")


def eligible(part, obj):
    key = source_component(obj)
    if part == "000010":
        return key.endswith("/ceiling_hardware/light") or key == "L1/reading/ceiling_and_bulkheads/light"
    if part == "000011":
        return bool(re.fullmatch(r"lights-L[1-6]", key))
    if part == "000037":
        return obj.get("role") == "ceiling"
    return key == "lecture.302.suspended_grid/light" or key.startswith("meeting.") and key.endswith("/light")


def fixture_level(part, obj):
    key = source_component(obj)
    tagged = obj.get("level_id") or obj.get("level")
    if tagged:
        return str(tagged)
    if part == "000011":
        return key.removeprefix("lights-")
    if part == "000038":
        return "L3" if key.startswith("lecture.") else "L" + key.split(".")[1][0]
    return key.split("/")[0]


def circuit_for(part, obj, level, xyz, design_586):
    x, y, _ = xyz
    key = source_component(obj)
    if part == "000010":
        if "/reading/" in key or level == "L1" and x > 69. and y < 363.5:
            return "I10"
        if level == "L1" and x > 60. and 363.5 <= y <= 380.:
            return "H10"
        return "F10"
    if part == "000011":
        basis = design_586["basis"]
        q = xyz[:2] - basis["origin"]
        u, v = q @ basis["x_hat"], q @ basis["y_hat"]
        if level == "L2":
            room = next(r for r in design_586["plan_uses"] if r["id"] == "L2-214")
            a, b, c, d = room["bounds_local_m"]
            if a <= u <= c and b <= v <= d:
                return "I11"
        if level == "L1" and -4.85 < u < 4.85 and -12.65 < v < -2.2:
            return "H11"
        return "F11"
    if part == "000037":
        if key == "A101-acoustic-ceiling":
            return "S37" if y < 405.7 else "I37"
        if level.startswith("B") and -19.2 < x < 3. and 410.3 < y < 420.8 and level in {"B1", "B2", "B3"}:
            return "H37"
        return "F37"
    if key.startswith("lecture."):
        return "S38" if x < 122.8 else "I38"
    return "F38"


def lens_slots(obj):
    return {
        i for i, slot in enumerate(obj.material_slots)
        if (material := slot.material) and (material.get("r16_finish_family") == "diffuser"
                                            or material.name.split(".")[0] in LENS)
    }


def lamp_mesh(obj, slots):
    """Return connected emitter faces per approved source material slot."""
    mesh = obj.data
    links = defaultdict(list)
    extent = {}
    for polygon in mesh.polygons:
        slot = polygon.material_index
        if slot not in slots:
            continue
        face = polygon.index
        extent[face] = slot
        for v in polygon.vertices:
            links[(slot, v)].append(face)
    while extent:
        seed, slot = extent.popitem()
        stack, bundle = [seed], [seed]
        while stack:
            for index in mesh.polygons[stack.pop()].vertices:
                for neighbor in links.pop((slot, index), ()):
                    if neighbor in extent:
                        extent.pop(neighbor)
                        stack.append(neighbor)
                        bundle.append(neighbor)
        yield slot, tuple(sorted(bundle))


def emitting_location(obj, faces):
    mesh = obj.data
    world = obj.matrix_world
    normal_matrix = world.to_3x3().inverted().transposed()
    lower = [(i, world @ mesh.polygons[i].center) for i in faces
             if (normal_matrix @ mesh.polygons[i].normal).normalized().z < -.45]
    if not lower:
        lower = [(i, world @ mesh.polygons[i].center) for i in faces]
    low = min(v.z for _, v in lower)
    exposed = [(i, q) for i, q in lower if q.z < low + .035]
    mean = np.mean([list(v) for _, v in exposed], axis=0)
    face, at = min(exposed, key=lambda row: np.linalg.norm(np.asarray(row[1]) - mean))
    vertices = {v for index in faces for v in mesh.polygons[index].vertices}
    xy = np.asarray([tuple(world @ mesh.vertices[i].co)[:2] for i in vertices])
    centered = xy - xy.mean(axis=0)
    _, vectors = np.linalg.eigh(centered.T @ centered)
    axes = vectors[:, ::-1]
    a, b = np.ptp(centered @ axes, axis=0)
    rotation = float(np.arctan2(axes[1, 0], axes[0, 0]))
    return face, np.asarray(at), (float(a), float(b), rotation)


def fixtures_for(scene, active, design_586):
    results, surroundings = defaultdict(list), defaultdict(list)
    for obj in scene.objects:
        part = str(obj.get("part_id") or "")[-6:]
        if part not in active or obj.type != "MESH":
            continue
        surroundings[part].append(obj)
        if obj.hide_render or not eligible(part, obj):
            continue
        slots = lens_slots(obj)
        if not slots:
            continue
        level = fixture_level(part, obj)
        for slot, faces in lamp_mesh(obj, slots):
            face, xyz, size = emitting_location(obj, faces)
            circuit = circuit_for(part, obj, level, xyz, design_586)
            results[circuit].append(Fixture(obj, slot, faces, face, xyz, size, level, circuit))
    for key, rows in results.items():
        rows.sort(key=lambda f: (f.level, source_component(f.obj), *f.xyz))
        step = CIRCUITS[key].night_interval
        if step:
            for i, fixture in enumerate(rows):
                fixture.occupied = i % step == 0
    return results, surroundings


def schedule(base, occupied):
    return base[:2] + (base[2] if occupied else 0.,)


def intensity_prop(scene, key, description):
    if key not in scene:
        scene[key] = 1.0
        scene.id_properties_ui(key).update(min=0., max=3., soft_min=0., soft_max=2., description=description)


def scale_driver(fcurve, scene, circuit, samples):
    driver = fcurve.driver
    for name, value in (("stage", PHASE), ("master", MASTER), ("zone", circuit.prop)):
        var = driver.variables.new()
        var.name = name
        var.type = "SINGLE_PROP"
        dest = var.targets[0]
        dest.id_type = "SCENE"
        dest.id = scene
        dest.data_path = f'["{value}"]'
    day, evening, night = samples
    driver.expression = f"master * zone * ({day:.8g} if stage < 0.5 else {evening:.8g} if stage < 1.5 else {night:.8g})"


def copy_diffuser(material, scene, groups):
    variant = material.copy()
    principal = CIRCUITS[groups[0][0]]
    variant.name = f"R16 · 灯面 · {principal.building} {principal.label}"
    if not variant.use_nodes:
        variant.use_nodes = True
    tree = variant.node_tree
    shader = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if shader is None:
        raise ValueError(f"室内灯面缺少 Principled BSDF {material.name}")
    color = shader.inputs["Emission Color"]
    amount = shader.inputs["Emission Strength"]
    for socket in (color, amount):
        for link in list(socket.links):
            tree.links.remove(link)
    selection = tree.nodes.new("ShaderNodeAttribute")
    selection.attribute_type = "GEOMETRY"
    selection.attribute_name = FACE_CIRCUIT
    selection.label = "逐灯面分区"
    selection.location = (shader.location.x - 1010., shader.location.y - 315.)
    total_strength, total_color = None, None
    stored = []
    for i, (key, occupied) in enumerate(groups):
        circuit = CIRCUITS[key]
        code = CIRCUIT_CODES[(key, occupied)]
        samples = schedule(circuit.emissions, occupied)
        caption = f"{circuit.label} · {'留灯' if occupied else '日暮'}"
        z = shader.location.y - 330. - 215. * i
        x = shader.location.x
        timing = tree.nodes.new("ShaderNodeValue")
        timing.name = f"R16强度{code}"
        timing.label = caption
        timing.location = (x - 820., z)
        scale_driver(timing.outputs[0].driver_add("default_value"), scene, circuit, samples)
        mask = tree.nodes.new("ShaderNodeMath")
        mask.operation = "COMPARE"
        mask.label = caption
        mask.inputs[1].default_value = code
        mask.inputs[2].default_value = .1
        mask.location = (x - 820., z - 78.)
        tree.links.new(selection.outputs["Fac"], mask.inputs[0])
        strength = tree.nodes.new("ShaderNodeMath")
        strength.operation = "MULTIPLY"
        strength.location = (x - 595., z)
        tree.links.new(timing.outputs[0], strength.inputs[0])
        tree.links.new(mask.outputs[0], strength.inputs[1])
        hue = tree.nodes.new("ShaderNodeVectorMath")
        hue.operation = "SCALE"
        hue.location = (x - 595., z - 98.)
        hue.inputs[0].default_value = circuit.color
        tree.links.new(mask.outputs[0], hue.inputs["Scale"])
        if total_strength is None:
            total_strength, total_color = strength.outputs[0], hue.outputs["Vector"]
        else:
            add = tree.nodes.new("ShaderNodeMath")
            add.operation = "ADD"
            add.location = (x - 382., z)
            tree.links.new(total_strength, add.inputs[0])
            tree.links.new(strength.outputs[0], add.inputs[1])
            total_strength = add.outputs[0]
            add_color = tree.nodes.new("ShaderNodeVectorMath")
            add_color.operation = "ADD"
            add_color.location = (x - 382., z - 96.)
            tree.links.new(total_color, add_color.inputs[0])
            tree.links.new(hue.outputs["Vector"], add_color.inputs[1])
            total_color = add_color.outputs["Vector"]
        stored.append({"code": code, "circuit": key, "value_node": timing.name, "phase_emission": samples})
    tree.links.new(total_color, color)
    tree.links.new(total_strength, amount)
    variant["r16_finish_family"] = "diffuser"
    variant["r16_diffuser_input"] = material.name
    variant["r16_diffuser_groups"] = json.dumps(stored, ensure_ascii=False)
    return variant


def install_diffusers(scene, fixtures):
    by_object = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for rows in fixtures.values():
        for fixture in rows:
            by_object[fixture.obj][fixture.slot][(fixture.circuit, fixture.occupied)].extend(fixture.faces)
    used = {}
    for obj, slots in by_object.items():
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        mesh = obj.data
        codes = np.zeros(len(mesh.polygons), dtype=np.float32)
        for index, batches in slots.items():
            slot = obj.material_slots[index]
            source = slot.material
            groups = tuple(sorted(batches))
            identity = (source, groups)
            if identity not in used:
                used[identity] = copy_diffuser(source, scene, groups)
            slot.material = used[identity]
            for group, faces in batches.items():
                codes[faces] = CIRCUIT_CODES[group]
        attr = mesh.attributes.new(FACE_CIRCUIT, "FLOAT", "FACE")
        attr.data.foreach_set("value", codes)
        mesh.update()
    return {"fixture_meshes": len(by_object), "diffuser_variants": len(used)}


def choose_lamps(rows, budget):
    """Keep practical lights on sampled existing fixtures across the room."""
    if len(rows) <= budget:
        return rows
    coordinates = np.asarray([row.xyz for row in rows])
    center = np.mean(coordinates, axis=0)
    pool = [i for i, row in enumerate(rows) if row.occupied]
    first = min(pool or range(len(rows)), key=lambda i: np.linalg.norm(coordinates[i] - center))
    picked = [first]
    distances = np.linalg.norm(coordinates - coordinates[first], axis=1)
    for _ in range(budget - 1):
        distances[picked] = -1.
        new = int(np.argmax(distances))
        picked.append(new)
        distances = np.minimum(distances, np.linalg.norm(coordinates - coordinates[new], axis=1))
    return [rows[i] for i in picked]


def area(scene, collection, token, key, origin, aim, shape, powers, role, source, angle=0.):
    circuit = CIRCUITS[key]
    name = f"{circuit.building} {circuit.label} · {token}"
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = shape
    data.color = circuit.color if role == "practical" else (.87, .94, 1.)
    data.spread = radians(122 if role == "practical" else 144)
    scale_driver(data.driver_add("energy"), scene, circuit, powers)
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    obj.location = origin
    if aim is None:
        obj.rotation_euler.z = angle
    else:
        obj.rotation_euler = (Vector(aim) - Vector(origin)).to_track_quat("-Z", "Y").to_euler()
    obj["component_id"] = PREFIX + token
    obj["lighting_circuit"] = key
    obj["lighting_role"] = role
    obj["source_component_id"] = source
    obj["phase_energy_w"] = powers
    return obj


def room_target(row, distance, dz):
    m = np.asarray(row["matrix_world"])
    return m[:3, 3] - m[:3, 2] * distance + (0., 0., dz)


def focus_targets(views, surroundings):
    result = {"S37": room_target(views["I37"], 13.4, -.25),
              "S38": room_target(views["I38"], 17.5, -.28)}
    bust = next((o for o in surroundings["000011"] if source_component(o) == "wu-memorial-bust"), None)
    if bust:
        pts = np.asarray([tuple(bust.matrix_world @ Vector(c)) for c in bust.bound_box])
        result["H11"] = (pts.min(axis=0) + pts.max(axis=0)) * .5
    return result


def practicals(scene, collection, fixtures, views, surroundings):
    purposes = focus_targets(views, surroundings)
    for key, candidates in fixtures.items():
        circuit = CIRCUITS[key]
        levels = defaultdict(list)
        for element in candidates:
            levels[element.level if key.startswith("F") else "primary"].append(element)
        selected = [row for group in levels.values() for row in choose_lamps(group, circuit.area_budget)]
        target = purposes.get(key)
        highlights = sorted(selected, key=lambda f: np.linalg.norm(f.xyz - target))[:2] if target is not None else []
        for i, fixture in enumerate(selected):
            long, short, angle = fixture.size
            footprint = (max(.29, min(1.60, long)), max(.26, min(.84, short)))
            special = any(fixture is r for r in highlights)
            boost = 1.23 if special else 1.
            powers = tuple(w * boost for w in schedule(circuit.watts, fixture.occupied))
            origin = fixture.xyz - (0., 0., .083)
            obj = area(scene, collection, f"{key}/{i+1:02d}", key, origin, target if special else None,
                       footprint, powers, "practical", source_component(fixture.obj), angle)
            obj["source_fixture_xyz_m"] = fixture.xyz.tolist()
            obj["source_emitting_polygon"] = fixture.face
            obj["source_fixture_level"] = fixture.level


def daylight_proxies(scene, collection, surroundings):
    # Broad interior bounce proxies aligned to the saved aperture and its projection through the void.
    fixtures = {
        "H10": ("000010", "roof/raised_ridge_skylight/glass", (
            ("sky", (0., 0., -.34), (5.8, 4.3), (400., 65., 0.), -.2),
            ("bounce", (1.6, -.66, -9.0), (5.8, 4.4), (135., 24., 0.), -.22))),
        "H37": ("000037", "B-skylight", (
            ("sky", (-3.7, .77, -.42), (7.5, 2.5), (425., 58., 0.), -.2),
            ("mid", (-4.1, .68, -11.8), (5.7, 2.4), (132., 24., 0.), -.2),
            ("well", (-7.4, 1.32, -20.2), (5.1, 2.6), (114., 22., 0.), -.2))),
        "H38": ("000038", "roof.crown.circular_glazing/skylight", (
            ("sky", (0., 0., -.6), (5.1, 4.9), (405., 62., 0.), 0.),
            ("bounce", (-.42, -.75, -7.7), (5.1, 4.2), (156., 28., 0.), 0.))),
    }
    for key, (part, source, options) in fixtures.items():
        if not surroundings[part]:
            continue
        aperture = next((o for o in surroundings[part] if source_component(o) == source), None)
        if aperture is None:
            raise ValueError(f"室内日光补层缺少其保存采光口 {source}")
        points = np.asarray([tuple(aperture.matrix_world @ Vector(c)) for c in aperture.bound_box])
        base = (points.min(axis=0) + points.max(axis=0)) * .5
        base[2] = points.min(axis=0)[2]
        for label, offset, size, power, angle in options:
            obj = area(scene, collection, f"{key}/{label}", key, base + offset, None, size, power,
                       "daylight_proxy", source, angle)
            obj["evidence_state"] = "inferred"


def attach(scene, property_value=None):
    if property_value is not None:
        scene[PHASE] = property_value
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    scene.view_layers[0].update()


def apply(scene, part=None):
    """Build the editable indoor rig after the accepted camera and building finishes."""
    group = scene.collection.children.get(GROUP)
    if group is not None:
        if group.get("r16_lighting_revision") != REVISION:
            raise ValueError("已存在另一版的 R16 四栋室内灯组")
        return {"created": False, "light_count": len(group.objects)}
    views, source_lighting, design = read_source_data()
    installed_parts = {str(o.get("part_id") or "")[-6:] for o in scene.objects if o.type == "MESH"}
    active = set(source_lighting) & installed_parts
    if part is not None:
        active &= {part}
    if not active:
        raise ValueError("室内照明需要签版建筑网格")
    expected = [row["name"] for row in views.values() if row["part"] in active]
    absent = [name for name in expected if scene.objects.get(name) is None]
    if absent:
        raise ValueError(f"室内照明缺少已验机位 {absent}")
    scene.view_layers[0].update()
    fixture_rows, surroundings = fixtures_for(scene, active, design)
    for key in ("I10", "H10", "I11", "H11", "I37", "I38"):
        if views[key]["part"] in active and not fixture_rows[key]:
            raise ValueError(f"真实灯面在当前场景缺失 {views[key]['name']}")
    if PHASE not in scene:
        scene[PHASE] = 0
    intensity_prop(scene, MASTER, "整体调整四栋室内实灯和采光补层")
    for key, circuit in CIRCUITS.items():
        code = next(part for part, number in BUILDINGS.items() if number == circuit.building)
        if code in active:
            intensity_prop(scene, circuit.prop, f"调整 {circuit.building} {circuit.label} 分区")
    group = bpy.data.collections.new(GROUP)
    scene.collection.children.link(group)
    practicals(scene, group, fixture_rows, views, surroundings)
    daylight_proxies(scene, group, surroundings)
    materials = install_diffusers(scene, fixture_rows)
    group["r16_lighting_revision"] = REVISION
    group["r16_lighting_parts"] = ",".join(sorted(active))
    attach(scene)
    return {"created": True, "light_count": len(group.objects), "fixture_meshes": materials["fixture_meshes"],
            "diffuser_variants": materials["diffuser_variants"], "checked_cameras": expected,
            "mesh_lamp_faces_by_circuit": {key: len(rows) for key, rows in fixture_rows.items()},
            "analytic_lights_by_role": dict(Counter(o["lighting_role"] for o in group.objects)),
            "time_property": PHASE, "part_codes": sorted(active)}


def diffuser_bindings(scene):
    materials, missing = {}, []
    for obj in (o for o in scene.objects if o.type == "MESH"):
        candidates = {i: slot.material for i, slot in enumerate(obj.material_slots)
                      if slot.material and slot.material.get("r16_diffuser_groups")}
        if not candidates:
            continue
        mesh = obj.data
        attr = mesh.attributes.get(FACE_CIRCUIT)
        counts = np.zeros(len(mesh.polygons), dtype=np.float32)
        if attr is not None and attr.domain == "FACE" and attr.data_type == "FLOAT":
            attr.data.foreach_get("value", counts)
        slots = np.empty(len(mesh.polygons), dtype=np.int32)
        mesh.polygons.foreach_get("material_index", slots)
        for index, material in candidates.items():
            options = json.loads(material["r16_diffuser_groups"])
            materials[material] = options
            used = set(counts[slots == index])
            selected = {row["code"] for row in options}
            if used != selected:
                missing.append({"component": source_component(obj), "slot": index,
                                "expected_codes": sorted(selected), "observed_codes": sorted(map(float, used))})
    return materials, missing


def review(scene):
    """Read all three driven lighting states from evaluated lamps and diffuser materials."""
    group = scene.collection.children.get(GROUP)
    if not group:
        return {"passed": False, "lighting_collection_found": False}
    lights = list(group.objects)
    owned, unbound = diffuser_bindings(scene)
    all_rows, mismatches = [], []
    saved_phase = scene[PHASE]
    try:
        for phase in (0, 1, 2):
            attach(scene, phase)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            lit = Counter()
            emissions = Counter()
            for obj in lights:
                circuit = CIRCUITS[obj["lighting_circuit"]]
                expected = scene[MASTER] * scene[circuit.prop] * obj["phase_energy_w"][phase]
                actual = obj.evaluated_get(depsgraph).data.energy
                if abs(expected - actual) > .002:
                    mismatches.append({"phase": phase, "light": obj.name, "expected": expected, "actual": actual})
                if actual > .001:
                    lit[obj["lighting_circuit"]] += 1
            emitting_count = 0
            for material, zones in owned.items():
                tree = material.evaluated_get(depsgraph).node_tree
                emitting = False
                for zone in zones:
                    key = zone["circuit"]
                    expected = scene[MASTER] * scene[CIRCUITS[key].prop] * zone["phase_emission"][phase]
                    actual = tree.nodes[zone["value_node"]].outputs[0].default_value
                    if abs(expected - actual) > .002:
                        mismatches.append({"phase": phase, "material": material.name, "circuit": key,
                                           "expected": expected, "actual": actual})
                    if actual > .001:
                        emissions[key] += 1
                        emitting = True
                emitting_count += emitting
            all_rows.append({"phase": phase, "lit_objects": sum(lit.values()), "lights_by_circuit": dict(lit),
                             "emitting_materials": emitting_count, "diffusers_by_circuit": dict(emissions)})
    finally:
        attach(scene, saved_phase)
    active = set(group["r16_lighting_parts"].split(","))
    views = json.loads((HERE / "室内机位.json").read_text(encoding="utf-8"))["views"]
    missing = [row["name"] for row in views if row["part"] in active and not scene.objects.get(row["name"])]
    placement = []
    for lamp in lights:
        if lamp["lighting_role"] == "practical":
            expected = Vector(lamp["source_fixture_xyz_m"])
            delta = expected - lamp.matrix_world.translation
            if abs(delta.z - .083) > .01 or delta.xy.length > .01:
                placement.append({"light": lamp.name, "position_offset_m": list(delta)})
    return {
        "passed": bool(lights) and bool(owned) and not mismatches and not missing and not placement and not unbound,
        "phase_property": PHASE, "restored_phase": saved_phase, "phase_readback": all_rows,
        "light_count": len(lights), "diffuser_variant_count": len(owned),
        "driver_mismatches": mismatches, "missing_cameras": missing, "displaced_fixtures": placement,
        "unbound_diffuser_faces": unbound,
        "practical_anchors": [{"light": o.name, "source_component_id": o["source_component_id"],
                               "source_emitting_polygon": o["source_emitting_polygon"],
                               "source_world_xyz_m": list(o["source_fixture_xyz_m"]),
                               "energy_w_by_phase": list(o["phase_energy_w"])}
                              for o in lights if o["lighting_role"] == "practical"],
    }
