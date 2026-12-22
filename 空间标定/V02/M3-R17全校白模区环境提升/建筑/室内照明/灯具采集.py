"""对签名建筑库逐栋独立回读现有灯具、发光面的网格落位及室内楼地面。"""

import argparse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
ROOT = HERE.parents[4]
OUTPUT = HERE / "灯具清单"
LIBRARIES = PARENT / "材质库"
PHYSICAL_NAME = re.compile(r"(?:^|[\s./_\-])(luminaires?|lighting|illumination|lights?|lamps?|pendants?|downlights?|sconce|bulb|"
                           r"led.panel|desk.lamp|ceiling.hardwares?)(?:$|[\s./_\-\d])|筒灯|灯具|灯带|灯槽|吸顶灯|吊灯|壁灯|射灯|顶灯|台灯|照明灯|灯板|灯盘", re.I)
EXCLUDE = re.compile(r"skylight|daylight|sunlight|moonlight|spot camera|light.path|light.switch|light.probe|"
                     r"street.lamp|outdoor.lamp|garden.lamp|traffic.lamp|reference|sample.room.shadow|preview.key|"
                     r"天窗|采光井|取景|诊断|日光|参照|亮度试灯|场地高杆|景观照明", re.I)
LENS = re.compile(r"^(fixture[_ .-]?light|lights?|lamps?|light[_ .-]?(opal|shade|lens|face|emission)|lamp[_ .-]?(lens|glass|diffuser)|"
                  r"bulb|diffuser|opal|emission|luminous|fluorescent|led|led[_ .-]?(strip|panel)|灯面|灯罩|灯管|发光面)$", re.I)
AREA_EXCLUSIONS = re.compile(r"^screen|display|monitor|signage|inscription|exit.sign|emergency.sign|投影|屏幕|标牌|标志", re.I)
EXTERIOR_FIXTURE = re.compile(r"porch|portico|soffit|canopy|entry.outside|ext\.|檐下|门廊|雨篷", re.I)
PHYSICAL_SUPPORT = re.compile(r"floor|slab|ceiling|stair|landing|roof|canopy|paving|terrain|楼板|地坪|吊顶|雨篷|台阶|屋面", re.I)
LIBRARY_LENSES = {
    "W-COFFERED-SOFFIT": "paper", "W-RECESS-SOFFIT": "paper", "E-GRID-UNDERCROFT": "paper",
    "L1-ELECTRONIC-CEILING-LIGHT-VENT": "paper", "L1-REFERENCE-CEILING-LIGHT-VENT": "paper",
    "SCH-CLOSED-SKY": "enamel", "L1-SCH-E-LONG-READING": "enamel", "L1-SCH-W-SALON": "enamel",
}
KNOWN_LENS_SLOTS = {
    "000043": (r"(?:ceiling-strip-lights|corridor-light-strips)$", {"ceramic"}),
    "000067": (r"(?:luminaire|glass-pendant)", {"paper"}),
    "000113": (r"grid-luminaires$", {"white", "tile"}),
    "000138": (r"\.front\.av$", {"soffit"}),
    "000140": (r"\.AV_LAMPS_PROJECTION$", {"hardware"}),
    "000268": (r"-corridor-lights$", {"white"}),
    "000277": (r"^369-(?:lighting-truss|b1-gym-visible-services)$", {"line"}),
    "000283": (r"^L\d+-OVERHEAD-STRIP-LIGHTS$", {"equipment"}),
    "000290": (r"(?:dining_light_strips|porch_soffit_lights)$", {"fixture"}),
}
DORM_ASSEMBLY = re.compile(r"ceiling.fan.and.lights|room.fan.light.and.ac|lighting.fan.and.ac", re.I)
DORM_STRIPS = re.compile(r"(?:corridor|gallery)[ _.-](?:strip[ _.-])?lights$", re.I)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def id_of(obj):
    return str(obj.get("component_id", obj.name))


def objects_in(scene, code):
    pinned = {f"Exterior_{code}", f"Interior_{code}"}
    return {obj.name: obj for obj in scene.objects if str(obj.get("part_id", ""))[-6:] == code or
            any(group.name in pinned for group in obj.users_collection)}


def meters(vector, precision=5):
    return [round(float(x), precision) for x in vector]


def base_material(material):
    return material.get("r17_source_surface") or material


def finish_name(original):
    raw = re.split(r"[/|·]", original.name)[-1].strip().lower()
    raw = re.sub(r"^\d+\s+", "", raw)
    if raw.startswith(("gym369_", "tp_", "wk_")):
        raw = raw.split("_", 1)[-1]
    return raw


def material_kind(material):
    original = base_material(material)
    raw = finish_name(original)
    family = next((str(original[key]).lower() for key in ("r16_finish_family", "r15_surface_family", "r10_finish_family") if key in original), "")
    if AREA_EXCLUSIONS.search(raw) or family in {"screen", "paper", "mirror"}:
        return "display"
    if LENS.search(raw) or family in {"light", "diffuser"}:
        return "lens"
    if original.node_tree:
        for node in original.node_tree.nodes:
            if node.type == "EMISSION" and (node.inputs["Strength"].default_value > .02 or node.inputs["Strength"].is_linked):
                return "emitting"
            if node.type == "BSDF_PRINCIPLED":
                power = node.inputs.get("Emission Strength")
                if power and (power.default_value > .02 or power.is_linked):
                    return "emitting"
    return "other"


def box_points(obj):
    pts = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
    return [[min(x[i] for x in pts) for i in range(3)], [max(x[i] for x in pts) for i in range(3)]]


def source_metadata(obj):
    fields = ("part_id", "entity_id", "geometry_revision", "room_id", "room", "level", "level_id", "role",
              "evidence_state", "source_ids_json", "source_record_id", "source_ids")
    return {key: str(obj[key]) for key in fields if key in obj and obj[key] is not None}


def connected_faces(mesh, faces):
    by_vertex = {}
    for index in faces:
        for key in mesh.polygons[index].vertices:
            by_vertex.setdefault(key, []).append(index)
    rest = set(faces)
    while rest:
        start = min(rest)
        queue = [start]
        rest.remove(start)
        group = []
        while queue:
            index = queue.pop()
            group.append(index)
            for vertex in mesh.polygons[index].vertices:
                for neighbor in by_vertex[vertex]:
                    if neighbor in rest:
                        rest.remove(neighbor)
                        queue.append(neighbor)
        yield sorted(group)


def projected_support(obj, face_ids, radius_cap=2.8):
    """只读灯面的真实面心和边界，输出源面号、宽长和法向。"""
    mesh = obj.data
    transform = obj.matrix_world
    normals = transform.inverted_safe().to_3x3().transposed()
    result = []
    for ids in connected_faces(mesh, face_ids):
        faces = [mesh.polygons[index] for index in ids]
        if sum(face.area for face in faces) < .00022:
            continue
        floor_facing = [(face, (normals @ face.normal).normalized()) for face in faces]
        downward = [(face, normal) for face, normal in floor_facing if normal.z < -.52]
        upward = [(face, normal) for face, normal in floor_facing if normal.z > .52]
        # Lens shells often have their visible face on the low side. Keep the saved normal when it is present.
        pool = downward or upward
        if not pool:
            continue
        lowest = min((transform @ face.center).z for face, _ in pool)
        plane = [(face, normal) for face, normal in pool if (transform @ face.center).z <= lowest + .028]
        area = sum(face.area for face, _ in plane)
        if area <= .00018:
            continue
        face = max(plane, key=lambda datum: datum[0].area)[0]
        center = sum(((transform @ p.center) * p.area for p, _ in plane), Vector()) / area
        vertices = [transform @ mesh.vertices[v].co for v in sorted({v for p, _ in plane for v in p.vertices})]
        width = max(p.x for p in vertices) - min(p.x for p in vertices)
        depth = max(p.y for p in vertices) - min(p.y for p in vertices)
        if max(width, depth) > radius_cap or min(width, depth) > 1.28:
            continue
        if len(vertices) > 1:
            # The lowest connected face can be triangulated. Use its long boundary in XY for a rectangular light.
            edges = [transform @ mesh.vertices[b].co - transform @ mesh.vertices[a].co for p, _ in plane
                     for a, b in p.edge_keys]
            axis = max(edges, key=lambda edge: edge.xy.length)
            axis.z = 0
            if axis.length > .008:
                axis.normalize()
            else:
                axis = Vector((1., 0., 0.))
        else:
            axis = Vector((1., 0., 0.))
        side = Vector((-axis.y, axis.x, 0.))
        a, b = ([v.dot(direction) for v in vertices] for direction in (axis, side))
        size = [max(a) - min(a), max(b) - min(b)]
        result.append({"face": face.index, "source_center_m": meters(center), "face_center_m": meters(transform @ face.center),
                       "surface_normal": meters((normals @ face.normal).normalized()),
                       "downward_face": bool(downward), "area_m2": round(area, 6), "size_m": meters(size),
                       "axis": meters(axis), "face_count": len(ids)})
    return result


def nearby_surface(scene, deps, center, direction, limit, source, offset=.035):
    origin = center + direction * offset
    for _ in range(12):
        hit, loc, normal, _, obj, _ = scene.ray_cast(deps, origin, direction, distance=limit)
        if not hit or (loc - center).length > limit:
            return None
        key = id_of(obj)
        role = str(obj.get("role", "")).lower()
        if key != source and not obj.hide_render and (abs(normal.z) > .50 or direction.z > 0 and abs(normal.z) > .26):
            return {"object": key, "z_m": round(loc.z, 5), "role": role, "normal": meters(normal)}
        origin = loc + direction * .009
    return None


class StructuralProbe:
    """大单栋例外。竖向分层只读取实际结构面，避免把整栋装饰网格构成射线树。"""

    def __init__(self, objects):
        self.candidates = []
        self.trees = {}
        for obj in objects.values():
            if obj.type != "MESH" or obj.hide_render or obj.modifiers or not obj.data.polygons:
                continue
            if PHYSICAL_SUPPORT.search(f"{id_of(obj)} {obj.get('role', '')}"):
                self.candidates.append((obj, *box_points(obj)))

    def ray(self, point, direction, limit, source):
        origin = point + direction * .035
        found = []
        for obj, low, high in self.candidates:
            if id_of(obj) == source or not all(low[i] - .004 <= origin[i] <= high[i] + .004 for i in (0, 1)):
                continue
            if direction.z > 0 and (high[2] < origin.z or low[2] > origin.z + limit):
                continue
            if direction.z < 0 and (low[2] > origin.z or high[2] < origin.z - limit):
                continue
            if obj.name not in self.trees:
                mesh = obj.data
                tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [tuple(p.vertices) for p in mesh.polygons])
                self.trees[obj.name] = tree, obj.matrix_world.inverted_safe()
            tree, inverse = self.trees[obj.name]
            loc, normal, _, _ = tree.ray_cast(inverse @ origin, inverse.to_3x3() @ direction)
            if loc is None:
                continue
            normal = (inverse.to_3x3().transposed() @ normal).normalized()
            world = obj.matrix_world @ loc
            d = (world - point).length
            if d <= limit and abs(normal.z) > .50:
                found.append((d, {"object": id_of(obj), "z_m": round(world.z, 5),
                                  "role": str(obj.get("role", "")), "normal": meters(normal)}))
        return min(found, default=(0., None), key=lambda value: value[0])[1]


def windows_in(objects, code):
    windows = []
    for obj in objects.values():
        role = str(obj.get("role", "")).lower()
        if obj.type != "MESH" or obj.hide_render or role not in {"window", "glazing", "skylight", "window_glazing"}:
            continue
        if not any(c.name == f"Exterior_{code}" for c in obj.users_collection):
            continue
        if not any(slot.material and re.search(r"glass|glaz|玻璃", base_material(slot.material).name, re.I)
                   for slot in obj.material_slots):
            continue
        lo, hi = box_points(obj)
        if hi[2] - lo[2] < .12 and role != "skylight":
            continue
        center = (Vector(lo) + Vector(hi)) * .5
        windows.append((obj, center))
    if not windows:
        return windows, None
    tree = KDTree(len(windows))
    for i, (_, point) in enumerate(windows):
        tree.insert(point, i)
    tree.balance()
    return windows, tree


def opening_evidence(scene, deps, center, windows):
    group, tree = windows
    if not group:
        return None
    origin = center - Vector((0., 0., 1.05))
    candidates = sorted(tree.find_range(origin, 12.5), key=lambda row: row[2])
    for target, i, distance in candidates[:4]:
        window = group[i][0]
        if distance < .2 or abs(target.z - origin.z) > 3.2:
            continue
        along = (target - origin).normalized()
        hit, loc, _, _, obj, _ = scene.ray_cast(deps, origin, along, distance=distance + .35)
        if hit and obj == window and not obj.hide_render:
            return {"component": id_of(window), "distance_m": round((loc - origin).length, 3), "point_m": meters(loc)}
    return None


def fixture(obj, scene, deps, emit_cache, code, windows, lean):
    cid = id_of(obj)
    role = str(obj.get("role", "")).lower()
    name = f"{cid} {obj.name}"
    if EXCLUDE.search(name) or AREA_EXCLUSIONS.search(role) or role in {"window", "glass", "glazing", "door", "door_frame"} or obj.hide_render:
        return None
    physical = bool(PHYSICAL_NAME.search(name)) or role in {"light", "lighting", "luminaire", "light_fixture"}
    if obj.type == "LIGHT":
        return {"component": cid, "object": obj.name, "binding": "existing_light", "kind": obj.data.type,
                "metadata": source_metadata(obj), "world_m": meters(obj.matrix_world.translation), "power_W": obj.data.energy,
                "night_replacement": False}
    if obj.type != "MESH" or not obj.data.polygons:
        return None
    selected, excluded = set(), set()
    library = LIBRARY_LENSES.get(cid) if code == "000288" else None
    protocol = KNOWN_LENS_SLOTS.get(code)
    known_materials = {library} if library else protocol[1] if protocol and re.search(protocol[0], cid, re.I) else set()
    shared_dorm = bool(DORM_ASSEMBLY.search(cid)) or (bool(DORM_STRIPS.search(cid)) and role in {"equipment", "lighting", "fixture", "light_fixture"})
    if shared_dorm:
        known_materials.update({"ceramic"})
    for i, slot in enumerate(obj.material_slots):
        material = slot.material
        if material is None:
            continue
        token = material.name_full
        if token not in emit_cache:
            emit_cache[token] = material_kind(material)
        kind = emit_cache[token]
        if known_materials and finish_name(base_material(material)) in known_materials:
            selected.add(i)
        elif kind == "display":
            excluded.add(i)
        elif kind in {"lens", "emitting"}:
            selected.add(i)
    if not selected and not physical:
        return None
    model_surface = bool(selected)
    if not selected and physical:
        eligible = role in {"fixture", "light", "lighting", "luminaire", "light_fixture", "equipment", "ceiling", ""}
        if eligible and 4 <= len(obj.data.polygons) <= 11000:
            selected = set(range(len(obj.material_slots))) - excluded
    faces = [polygon.index for polygon in obj.data.polygons if polygon.material_index in selected]
    if not faces:
        return {"component": cid, "object": obj.name, "metadata": source_metadata(obj), "binding": "fixture_without_lens", "points": []} if physical else None
    if len(faces) > 22000:
        return {"component": cid, "object": obj.name, "metadata": source_metadata(obj), "binding": "large_mixed_mesh", "points": []} if physical else None
    points = projected_support(obj, faces, radius_cap=4.1 if cid.startswith("atrium-illumination-") else 2.8)
    if shared_dorm:
        top = box_points(obj)[1][2]
        points = [p for p in points if .048 <= min(p["size_m"]) <= .27 and max(p["size_m"]) >= .69 and
                  p["source_center_m"][2] >= top - .29]
    if code == "000140" and cid.endswith(".AV_LAMPS_PROJECTION"):
        points = [p for p in points if 1.25 <= max(p["size_m"]) <= 1.37 and .149 <= min(p["size_m"]) <= .189]
    if not points and not physical:
        return None
    # A real lens in a mixed ceiling/roof mesh is stronger evidence than a tag on an unsegmented body.
    if not physical and role not in {"ceiling", "fixture", "equipment", "roof", "canopy", "trim", "interior_trim", "furniture", ""}:
        return None
    for row in points:
        center = Vector(row["source_center_m"])
        lower = Vector((0, 0, -1))
        upper = Vector((0, 0, 1))
        depth = 29. if cid == "369-lighting-truss" else 14.
        if lean:
            row["below"] = lean.ray(center, lower, depth, cid)
            row["above"] = lean.ray(center, upper, 2., cid)
            row["window_seen"] = None
        else:
            row["below"] = nearby_surface(scene, deps, center, lower, depth, cid)
            row["above"] = nearby_surface(scene, deps, center, upper, 2., cid)
            row["window_seen"] = opening_evidence(scene, deps, center, windows)
    return {"component": cid, "object": obj.name, "metadata": source_metadata(obj), "world_bounds_m": [meters(p) for p in box_points(obj)],
            "binding": "documented_lens_slot" if known_materials and model_surface else "lens_face" if model_surface else "named_fixture_body", "keyword": physical,
            "outside_hint": bool(EXTERIOR_FIXTURE.search(name)), "points": points,
            "materials": [base_material(obj.material_slots[i].material).name for i in sorted(selected) if obj.material_slots[i].material]}


def scan(code, entry, building):
    path = LIBRARIES / f"{code}.blend"
    actual = digest(path)
    if actual != entry["library_sha256"]:
        raise ValueError(f"签名库的实际指纹有变动 {code}")
    if code == "000283":
        # The editable 161 generator specifies corridor strip fixtures and structural decks as independent meshes.
        bpy.ops.wm.read_factory_settings(use_empty=True)
        filter_names = re.compile(r"^(?:L\d+-OVERHEAD-STRIP-LIGHTS|(?:L\d+|RF)-STRUCTURAL-SLAB)$", re.I)
        with bpy.data.libraries.load(str(path), link=False) as (available, selected):
            selected.objects = [name for name in available.objects if filter_names.fullmatch(name)]
        for item in selected.objects:
            bpy.context.scene.collection.objects.link(item)
        bpy.context.view_layer.update()
        if len(selected.objects) < 20:
            raise ValueError("161 栋独立走廊灯列和楼板读数不足")
    else:
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    bpy.context.preferences.edit.use_global_undo = False
    scene = bpy.context.scene
    objects = objects_in(scene, code)
    lean = StructuralProbe(objects) if code == "000283" else None
    updates = None if lean else bpy.context.evaluated_depsgraph_get()
    window_bank = windows_in(objects, code)
    cache = {}
    rows = [row for obj in objects.values() if (row := fixture(obj, scene, updates, cache, code, window_bank, lean)) is not None]
    data = read(ROOT / building["manifest"]) if building.get("manifest") else {}
    room_data = data.get("rooms", ())
    if isinstance(room_data, dict):
        room_data = [dict(value, id=key) if "id" not in value else value for key, value in room_data.items() if isinstance(value, dict)]
    floor_data = data.get("levels", ())
    frames = {key: data[key] for key in ("frame", "basis", "design_representation", "reconstruction_frame", "coordinate_detail") if key in data}
    frames = {k: v.get("basis") if k == "design_representation" and isinstance(v, dict) else v for k, v in frames.items()}
    room_keys = {"id", "name", "label", "use", "state", "level", "level_id", "fixture_ids", "target_uv_m", "bounds_local_m",
                 "local_bounds_m", "local_room_bounds_m", "local_limits_xy_m", "center_xyz", "source_ids", "world_bounds_m"}
    result = {"code": code, "building": building["name"], "source_sha256": actual, "part_id": building["part_id"],
              "geometry_revision": building["geometry_revision"], "rooms": [{k: v for k, v in row.items() if k in room_keys}
                                                                              for row in room_data if isinstance(row, dict)],
              "levels": floor_data, "frames": frames, "groups": entry["groups"], "opening_meshes": len(window_bank[0]),
              "reopened_geometry_scope": "结构面竖向试射" if lean else "房间与开口实网格射线", "records": rows}
    write(OUTPUT / f"{code}.json", result)
    print(f"{code} 灯具件 {len(rows)}，候选面 {sum(len(row.get('points', [])) for row in rows)}，房间 {len(result['rooms'])}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--code", nargs="+")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    entries = read(LIBRARIES / "完整索引.json")["libraries"]
    records = {p["part_id"][-6:]: p for p in read(PARENT / "逐栋资料与母件.json")["parts"]}
    for code in args.code or sorted(entries):
        scan(code, entries[code], records[code])


if __name__ == "__main__":
    main()
