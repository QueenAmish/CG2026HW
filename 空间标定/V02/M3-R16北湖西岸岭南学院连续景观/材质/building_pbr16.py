"""Apply and verify appearance-only R16 finishes for the four signed halls."""

from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import atan2, radians
from pathlib import Path

import bpy
import numpy as np

from building_finish_keys16 import ASSIGN
from building_surfaces16 import Images, REVISION, SURFACES, make_material


HERE = Path(__file__).resolve().parent
EXTRAS = {"R16/ENTRY038/CURVED-LANDING", "R16/ENTRY038/GRADED-COURT"}
PROTECTED = {
    "site-ground", "site/world_display_surface/site", "site-locally-graded", "site.blended_approaches/terrain",
}
PROTECTED_PREFIX = "R16/BUILDING/000011/ENTRY/SUPPORT-"
SLOT_TAG = "r16_building_finish_slots_json"
GEOMETRY_TAG = "r16_building_pbr_geometry_sha256"
DISPLAY_GLASS = "roof/raised_ridge_skylight/glass"

FACE_SPLITS = {
    ("000010", "east/trim_and_entablature/stone"): ("stone", "library_red_stone", "entry_piers"),
    ("000011", "east-rain-portico"): ("stone", "wz_cylinder_stone", "canopy_posts"),
    ("000038", "guardian.east.body/sculpture"): ("sculpture", "ln_lion_base", "east_lion_plinth"),
    ("000038", "lecture.302.visible_fittings/oak"): ("oak", "ln_stage_red", "lecture_stage"),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def subjects(scene):
    reference = read(HERE / "原材质槽与构件回读.json")["parts"]
    parts = {value["signed_source"]["part_id"]: part for part, value in reference.items()}
    indexed = {part: {row["component_id"]: row for row in value["components"]} for part, value in reference.items()}
    objects = {}
    counts = Counter()
    for obj in scene.objects:
        key = obj.get("component_id")
        part = parts.get(obj.get("part_id"))
        if part and obj.type in {"MESH", "FONT", "CURVE"}:
            if key in indexed[part]:
                counts[part] += 1
            elif not str(key).startswith(PROTECTED_PREFIX):
                raise ValueError(f"Unregistered component in the 586 or Lingnan source set: {part}/{key}")
            row = indexed[part].get(key)
        elif key in EXTRAS and obj.get("source_part_id") in parts:
            part, row = "000038", None
        else:
            continue
        lookup = part, key
        if lookup in objects:
            raise ValueError(f"Repeated material assignment identity: {lookup}")
        objects[lookup] = obj, row
    expected = {part: len(entries) for part, entries in indexed.items()}
    if counts != expected:
        raise ValueError(f"Expected the signed four-building scope {expected}; found {dict(counts)}")
    return dict(sorted(objects.items())), counts


def protected(component):
    return component in PROTECTED or component.startswith(PROTECTED_PREFIX)


def geometry_digest(objects):
    digest = sha256()
    for (part, key), (obj, _) in objects.items():
        digest.update(json.dumps((part, key, obj.type, bool(obj.hide_render), bool(obj.hide_viewport))).encode())
        digest.update(np.asarray(obj.matrix_world, dtype="<f8").tobytes())
        if obj.type != "MESH":
            digest.update(str(obj.data.get("geometry_revision", "")).encode())
            if obj.type == "FONT":
                digest.update(obj.data.body.encode("utf-8"))
            continue
        mesh = obj.data
        digest.update(np.asarray((len(mesh.vertices), len(mesh.edges), len(mesh.polygons), len(mesh.loops)), dtype="<i8").tobytes())
        vertices = np.empty(len(mesh.vertices) * 3, dtype="<f4")
        corners = np.empty(len(mesh.loops), dtype="<i4")
        spans = np.empty(len(mesh.polygons), dtype="<i4")
        mesh.vertices.foreach_get("co", vertices)
        mesh.loops.foreach_get("vertex_index", corners)
        mesh.polygons.foreach_get("loop_total", spans)
        digest.update(vertices)
        digest.update(corners)
        digest.update(spans)
    return digest.hexdigest()


def part_angles():
    reg = read(HERE.parent / "建筑" / "完模输入验签.json")
    library = (HERE.parents[1] / reg["000010"]["model_path"]).with_name("campus_input.json")
    points = read(library)["frozen_plan"]["coordinates"][0]
    return {"000010": atan2(points[2][1] - points[1][1], points[2][0] - points[1][0]),
            "000011": radians(-12.686459984123), "000037": radians(-11.10795524202126),
            "000038": atan2(-.18176722704123321, .9833415862119027)}


def saved_keys(part, key, obj, row):
    if key in EXTRAS:
        return [ASSIGN[part](key, obj.get("role", ""), "", "display")]
    source_slots = [slot["material"] for slot in row["slots"]]
    if part == "000010" and key == DISPLAY_GLASS and obj.data.get("r16_576_closed_skylight"):
        source_slots += ["sash"]
    if len(obj.material_slots) != len(source_slots):
        raise ValueError(f"Live slot count does not match the signed {part}/{key}: {len(obj.material_slots)} vs {len(source_slots)}")
    return [ASSIGN[part](key, row["role"], row["room_id"], source) for source in source_slots]


def connected_polygon_groups(mesh, slot):
    touching = defaultdict(list)
    faces = {}
    for face in mesh.polygons:
        if face.material_index == slot:
            indices = list(face.vertices)
            faces[face.index] = indices
            for vertex in indices:
                touching[vertex].append(face.index)
    waiting = set(faces)
    while waiting:
        group = []
        vertices = set()
        stack = [waiting.pop()]
        while stack:
            face = stack.pop()
            group.append(face)
            for index in faces[face]:
                if index in vertices:
                    continue
                vertices.add(index)
                for neighbour in touching[index]:
                    if neighbour in waiting:
                        waiting.remove(neighbour)
                        stack.append(neighbour)
        yield group, vertices


def split_faces(obj, slot, treatment):
    mesh = obj.data
    if treatment == "east_lion_plinth":
        level = min((obj.matrix_world @ vertex.co).z for vertex in mesh.vertices) + .36
        return [face.index for face in mesh.polygons if face.material_index == slot and (obj.matrix_world @ face.center).z < level]
    selected = []
    for group, vertices in connected_polygon_groups(mesh, slot):
        points = [obj.matrix_world @ mesh.vertices[index].co for index in vertices]
        height = max(point.z for point in points) - min(point.z for point in points)
        span_y = max(point.y for point in points) - min(point.y for point in points)
        match = {
            "entry_piers": height > 2.25 and span_y < 1.2,
            "canopy_posts": height > 2.25 and span_y < 1.5,
            "lecture_stage": height < .24 and span_y > 7.5,
        }[treatment]
        if match:
            selected.extend(group)
    return selected


def slot_snapshot(obj):
    return [(slot.link, slot.material.name if slot.material else None) for slot in obj.material_slots]


def material_details(material):
    nodes = material.node_tree.nodes
    kinds = Counter(node.type for node in nodes)
    textures = [node.image.name for node in nodes if node.type == "TEX_IMAGE" and node.image]
    family = material.get("r16_finish_family")
    outputs = [node for node in nodes if node.type == "OUTPUT_MATERIAL" and node.is_active_output]
    linked = bool(outputs and outputs[0].inputs["Surface"].is_linked)
    if family == "glass":
        linked &= kinds["BSDF_TRANSPARENT"] == 2 and kinds["FRESNEL"] == 1 and kinds["MIX_SHADER"] == 2
        linked &= any(node.type in {"BSDF_ANISOTROPIC", "BSDF_GLOSSY"} for node in nodes)
    else:
        principal = next((node for node in nodes if node.type == "BSDF_PRINCIPLED"), None)
        linked &= principal is not None and all(principal.inputs[slot].is_linked for slot in ("Base Color", "Roughness", "Normal"))
    if family in {"floor_tile", "tile"}:
        brick = next((node for node in nodes if node.type == "TEX_BRICK"), None)
        pitch = material.get("r16_joint_pitch_m", ())
        linked &= brick is not None and len(pitch) == 3 and all(
            abs(brick.inputs[label].default_value - value) < .000005
            for label, value in zip(("Brick Width", "Row Height", "Mortar Size"), pitch, strict=True)
        )
    return {"name": material.name, "family": material.get("r16_finish_family"), "key": material.get("r16_finish_key"),
            "node_types": dict(kinds), "textures": sorted(textures),
            "roughness": round(float(material.roughness), 5), "seam_pitch_m": list(material.get("r16_joint_pitch_m", ())),
            "meter_repeat": float(material.get("r16_metres_per_asset_repeat", 0.)),
            "front_reflection_bias": material.get("r16_reflection_bias"), "source_basis": material.get("r16_source_basis"),
            "shader_chain_passed": linked}


def review(scene):
    objects, counts = subjects(scene)
    families = defaultdict(Counter)
    records = defaultdict(list)
    materials = {}
    skipped = []
    missing = []
    invalid_images = []
    covered = Counter()
    for (part, key), (obj, _) in objects.items():
        if protected(key):
            skipped.append([part, key])
            continue
        expected = json.loads(obj.get(SLOT_TAG, "[]"))
        actual = []
        for index, slot in enumerate(obj.material_slots):
            material = slot.material
            if material is None or material.get("r16_building_finish") != REVISION:
                actual.append(None)
                missing.append([part, key, index])
                continue
            finish = material["r16_finish_key"]
            actual.append(finish)
            families[part][material["r16_finish_family"]] += 1
            materials[material.name] = material
        if not expected or actual != expected:
            if not any(row[:2] == [part, key] for row in missing):
                missing.append([part, key, "slot audit"])
            continue
        covered[part] += 1
        records[part].append([key, actual])
    material_rows = {}
    assets = {}
    for name, material in sorted(materials.items()):
        material_rows[name] = material_details(material)
        for node in material.node_tree.nodes:
            if node.type != "TEX_IMAGE" or node.image is None or node.image.name in assets:
                continue
            image = node.image
            packed = image.packed_file
            expected = image.get("r16_asset_sha256")
            actual = sha256(packed.data).hexdigest() if packed else None
            if expected is None or actual != expected:
                invalid_images.append(image.name)
            assets[image.name] = {"sha256": actual, "source": image.get("r16_asset_source"),
                                  "license": image.get("r16_asset_license"), "color_space": image.colorspace_settings.name}
    geometry = geometry_digest(objects)
    stored_geometry = scene.get(GEOMETRY_TAG)
    bad_shaders = [name for name, row in material_rows.items() if not row["shader_chain_passed"]]
    return {"passed": not missing and not invalid_images and not bad_shaders and bool(stored_geometry) and stored_geometry == geometry,
            "version": REVISION, "signed_scope_components": dict(counts), "assigned_components": dict(covered),
            "protected_components": skipped, "unassigned_or_changed_slots": missing,
            "geometry_visibility_unchanged": stored_geometry == geometry,
            "geometry_and_visibility_sha256": geometry, "families_by_part": {part: dict(values) for part, values in families.items()},
            "slot_assignment_sha256": sha256(json.dumps(records, ensure_ascii=True, sort_keys=True).encode()).hexdigest(),
            "materials": material_rows, "packed_cc0_maps": assets, "invalid_packed_maps": invalid_images,
            "invalid_shader_chains": bad_shaders}


def apply(scene):
    if scene.get(GEOMETRY_TAG):
        result = review(scene)
        if not result["passed"]:
            raise ValueError("Previously applied R16 building PBR failed readback")
        return {**result, "changed": False}
    objects, _ = subjects(scene)
    before = geometry_digest(objects)
    protected_slots = {lookup: slot_snapshot(obj) for lookup, (obj, _) in objects.items() if protected(lookup[1])}
    angles = part_angles()
    catalogue = Images()
    cache = {}
    work = []
    for (part, key), (obj, row) in objects.items():
        if protected(key):
            continue
        finishes = saved_keys(part, key, obj, row)
        special = FACE_SPLITS.get((part, key))
        selected = []
        if special:
            original, alternate, treatment = special
            slot = next(index for index, record in enumerate(row["slots"]) if record["material"] == original)
            selected = split_faces(obj, slot, treatment)
            if not selected:
                raise ValueError(f"No supported faces matched {part}/{key}  {treatment}")
            finishes.append(alternate)
        for finish in finishes:
            ref = part, finish
            if ref not in cache:
                if finish not in SURFACES:
                    raise ValueError(f"Undefined R16 finish {finish}")
                cache[ref] = make_material(part, finish, angles[part], catalogue)
        work.append((part, obj, finishes, selected))

    for part, obj, finishes, selected in work:
        if selected:
            if obj.data.users > 1:
                obj.data = obj.data.copy()
            obj.data.materials.append(cache[part, finishes[-1]])
            last = len(finishes) - 1
            for index in selected:
                obj.data.polygons[index].material_index = last
            obj["r16_finish_split_polygon_count"] = len(selected)
        for index, finish in enumerate(finishes):
            slot = obj.material_slots[index]
            slot.link = "OBJECT"
            slot.material = cache[part, finish]
        obj[SLOT_TAG] = json.dumps(finishes)
    if any(slot_snapshot(objects[key][0]) != prior for key, prior in protected_slots.items()):
        raise RuntimeError("Protected R16 site slots were changed")
    scene[GEOMETRY_TAG] = before
    scene["r16_building_pbr_revision"] = REVISION
    result = review(scene)
    if not result["passed"]:
        raise RuntimeError(f"R16 appearance proof failed for {result['unassigned_or_changed_slots'][:4]}, "
                           f"shader chains {result['invalid_shader_chains'][:4]}, geometry {result['geometry_visibility_unchanged']}")
    return {**result, "changed": True, "appearance_only_face_splits": {obj.get("component_id"): len(selected) for _, obj, _, selected in work if selected}}
