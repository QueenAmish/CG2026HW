"""Read the effective shader and undisturbed mesh at the 371 west-approach trees."""

from hashlib import file_digest
import gzip
import json
from math import hypot
from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1]
SOURCE = STAGE / "工作/精修/两湖与校道.blend"
ROOTS = STAGE / "实景精修/复核/旧树与承托近场分辨.json"
ENVIRONMENT = STAGE / "工作/环境构件索引.json.gz"
HOST = "CAMPUS/TERRAIN/1/1/0"
HOST_NAME = "E+01 N+01 · 接地与绿地"
MASK = "R17_ALUMNI_BOUNDARY"
OBS = HERE / "实网保存着色与树脚.json"
BOUNDS = (319.5, 359.5, 340.5, 386.5)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def cid(obj):
    return str(obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name)


def data_load(path):
    return json.loads(path.read_text(encoding="utf8"))


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


def overlaps(a, b):
    return a[0][0] <= b[2] and a[1][0] >= b[0] and a[0][1] <= b[3] and a[1][1] >= b[1]


def scope(scene, exterior=False):
    with gzip.open(ENVIRONMENT, "rt", encoding="utf8") as stream:
        records = json.load(stream)
    audited = {r["name"] for r in records if r.get("visible") and r.get("bounds") and overlaps(r["bounds"], BOUNDS)
               and (r.get("id") == HOST or r.get("id", "").startswith(("CAMPUS/TERRAIN/", "R11/PAVING/", "R10/GARDEN/")))}
    audited.add(HOST_NAME)
    with bpy.data.libraries.load(str(SOURCE), link=False) as (available, selected):
        names = {n for n in available.objects if n in audited or "同舟轩西引道" in n or "同舟轩西入口" in n}
        selected.objects = sorted(names)
    local = bpy.data.collections.new("371 · 已保存局部地表")
    scene.collection.children.link(local)
    for obj in selected.objects:
        if obj is not None:
            local.objects.link(obj)
    if exterior:
        packed = STAGE / "实景精修/装配/实网格/000274.blend"
        with bpy.data.libraries.load(str(packed), link=False) as (available, selected):
            selected.collections = [name for name in available.collections if name == "R17_Out_000274"]
        if not selected.collections:
            raise ValueError("No signed 371 building exterior")
        scene.collection.children.link(selected.collections[0])
    scene.view_layers[0].update()
    return local


def ray(obj, x, y):
    inverse = obj.matrix_world.inverted()
    start = inverse @ Vector((x, y, 10.86))
    direction = (inverse.to_3x3() @ Vector((0., 0., -1.))).normalized()
    hit, point, normal, face = obj.ray_cast(start, direction, distance=6.)
    return ((obj.matrix_world @ point).z, face, list(normal)) if hit else None


def find_tree(mat):
    if mat is None or not mat.use_nodes:
        return None
    return mat.node_tree


def source(socket):
    if socket.is_linked:
        return socket.links[0].from_socket
    return None


def formula(socket, point):
    if socket.is_output:
        node = socket.node
        if node.type == "NEW_GEOMETRY" and socket.name == "Position":
            return point
        a = formula(node.inputs[0], point)
        if node.type == "MATH" and node.operation == "ABSOLUTE":
            return abs(a)
        b = formula(node.inputs[1], point)
        if node.type == "MATH":
            if node.operation == "SUBTRACT":
                return a - b
            if node.operation == "MINIMUM":
                return min(a, b)
            if node.operation == "MULTIPLY":
                return a * b
        if node.type == "VECT_MATH":
            if node.operation == "SUBTRACT":
                return Vector(a) - Vector(b)
            if node.operation == "DOT_PRODUCT":
                return Vector(a).dot(Vector(b))
            if node.operation == "MULTIPLY":
                return Vector(tuple(x * y for x, y in zip(a, b, strict=True)))
            if node.operation == "DISTANCE":
                return (Vector(a) - Vector(b)).length
        if node.type == "MAP_RANGE" and node.interpolation_type in ("LINEAR", "SMOOTHSTEP"):
            c, d, e = (formula(node.inputs[index], point) for index in (2, 3, 4))
            fraction = (a - b) / (c - b)
            if node.clamp:
                fraction = min(1., max(0., fraction))
            if node.interpolation_type == "SMOOTHSTEP":
                fraction = fraction * fraction * (3. - 2. * fraction)
            return d + (e - d) * fraction
        raise ValueError((node.name, node.type))
    other = source(socket)
    return formula(other, point) if other is not None else socket.default_value


def shader_info(socket, depth=0):
    node = socket.node
    report = {"node": node.name, "type": node.type, "label": node.label, "out": socket.name}
    if node.type == "GROUP" and node.node_tree is not None:
        report["node_tree"] = node.node_tree.name
    links = [(item, source(item)) for item in node.inputs if item.enabled and item.name in (
        "Surface", "Shader", "Base Color", "Roughness", "Normal", "Color", "Fac", "Foreground", "Background")]
    if depth <= 4:
        report["inputs"] = [(item.name, shader_info(upstream, depth + 1) if upstream is not None else value(item))
                            for item, upstream in links]
    return report


def value(socket):
    raw = getattr(socket, "default_value", None)
    if raw is None or isinstance(raw, (str, float, int, bool)):
        return raw
    return list(raw)


def socket_data(mat):
    graph = find_tree(mat)
    if graph is None:
        return None, None
    mask = graph.nodes.get(MASK)
    output = next((node for node in graph.nodes if node.type == "OUTPUT_MATERIAL" and node.is_active_output), None)
    if output is None:
        return mask, None
    return mask, source(output.inputs["Surface"])


def material_at(obj, x, y):
    hit = ray(obj, x, y)
    if hit is None:
        return None
    z, face, normal = hit
    slot_index = obj.data.polygons[face].material_index
    mat = obj.material_slots[slot_index].material
    mask, surface = socket_data(mat)
    if mask is None or surface is None:
        factor = None
        selected = shader_info(surface) if surface else None
    else:
        factor = formula(mask.outputs["Result"], Vector((x, y, z)))
        selected = shader_info(source(surface.node.inputs[2 if factor > .5 else 1]))
    attribute = obj.data.attributes.get("source_surface_code")
    return {"hit_z": z, "face": face, "surface_code": None if attribute is None else attribute.data[face].value,
            "slot": slot_index, "name": None if mat is None else mat.name, "stone_factor": factor,
            "effective_branch": selected, "slope_normal": normal}


def report(scene, group):
    host = next(obj for obj in group.objects if cid(obj) == HOST)
    source_rows = [item for item in data_load(ROOTS)["links"] if any("371 ground" in row[2] for row in item["visible"])]
    rows = []
    for item in source_rows:
        x, y, z = item["pt"]
        entry = material_at(host, x, y)
        entry.update({"id": item["k"], "root_xyz": item["pt"], "root_minus_support_m": z - entry["hit_z"]})
        overlays = []
        for obj in group.objects:
            if obj != host and obj.type == "MESH" and not obj.hide_render and (hit := ray(obj, x, y)):
                overlays.append((cid(obj), hit[0], obj.name))
        entry["additional_ground_hits"] = overlays
        rows.append(entry)
    materials = []
    for index, slot in enumerate(host.material_slots):
        if not slot.material:
            continue
        mat = slot.material
        graph = mat.node_tree if mat.use_nodes else None
        mask, terminal = socket_data(mat)
        materials.append({"index": index, "name": mat.name, "link": slot.link, "source": mat.get("source_surface_material"),
                          "shared_grass_or_soil": bool(graph and graph.nodes.get("R17_SURFACE_RUNTIME")),
                          "node_tree": shader_info(terminal) if terminal else None, "mask": mask.name if mask else None})
    support = []
    footprint = []
    visited = {entry["slot"] for entry in rows}
    code = host.data.attributes["source_surface_code"].data
    world = host.matrix_world
    for face in host.data.polygons:
        if face.material_index in visited:
            vertices = [(world @ host.data.vertices[i].co)[:] for i in face.vertices]
            footprint.append({"code": code[face.index].value, "slot": face.material_index, "xyz": vertices})
    routed = (324.95, 366.66)
    vector = (332.88 - routed[0], 369.62 - routed[1])
    length = hypot(*vector)
    unit = vector[0] / length, vector[1] / length
    cross = -unit[1], unit[0]
    for t in (0.39, 1.3, 2.2883, 3.5, 7.8):
        for lateral in (-1.05, -.69, .0, .69, 1.05):
            x, y = (routed[i] + unit[i] * t + cross[i] * lateral for i in range(2))
            support.append({"route_x_y": [x, y], "u_v": [t, lateral], "sample": material_at(host, x, y)})
    return {"host": cid(host), "scene_signature": digest(SOURCE), "root_checks": rows, "crosssections": support,
            "material_slots": materials, "root_slot_footprint_faces": footprint,
            "selected_nearby_meshes": [cid(obj) for obj in group.objects if obj.type == "MESH"]}


def main():
    scene = bpy.context.scene
    group = scope(scene)
    records = report(scene, group)
    save(OBS, records)
    print([(row["id"], row["stone_factor"], row["effective_branch"]["node"], float(row["root_minus_support_m"]))
           for row in records["root_checks"]], flush=True)


if __name__ == "__main__":
    main()
