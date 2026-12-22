"""R16.2 building finishes and physically localized traces of use."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from fabric_rules import PARAMETERS, REVISION, choose, eligible, location, part_id
from fabric_shader import coat_material, make_field, primary_pbr
from fabric_water import make_atlas, read_environment, values

RECEIPT_PROPERTY = "r162_architecture_material_receipt"
IDENTITY_FIELDS = ("part_id", "entity_id", "component_id", "geometry_revision",
                   "source_record_id", "evidence_state", "source_part_id", "room_id", "level_id", "level")
LAYER_INPUTS = {"Base Color", "Roughness", "Normal", "Metallic"}


@dataclass
class Record:
    object: bpy.types.Object
    part: str
    cid: str
    role: str
    room: str
    where: str
    bounds: np.ndarray
    span: np.ndarray
    original: tuple


def _source(material):
    if material is None or not material.get("r162_fabric_revision"):
        return material
    return material.get("r162_fabric_source") or bpy.data.materials.get(material.get("r162_fabric_source_name", ""))


def _record_list(scene):
    records = defaultdict(list)
    for o in scene.objects:
        if o.type != "MESH" or o.hide_render or not o.data.polygons:
            continue
        part = part_id(o)
        if part is None:
            continue
        cid = str(o.get("component_id", o.name)).lower()
        role = str(o.get("role", "")).lower()
        collections = tuple(c.name for c in o.users_collection)
        if not eligible(part, cid, role, collections):
            continue
        room = str(o.get("room_id", "")).lower()
        where = location(part, cid, role, room, collections)
        corners = np.array([o.matrix_world @ Vector(corner) for corner in o.bound_box])
        bounds = np.array([corners.min(0), corners.max(0)])
        materials = tuple(_source(slot.material) for slot in o.material_slots)
        records[part].append(Record(o, part, cid, role, room, where, bounds, bounds[1]-bounds[0], materials))
    return {part: sorted(rows, key=lambda r: (r.cid, r.object.name)) for part, rows in records.items()}


def _array_signature(h, rows, prop, count, dtype):
    array = values(rows, prop, count, dtype)
    h.update(array.tobytes())


def _geometry_signature(records):
    digest = sha256()
    per_mesh = {}
    for part in sorted(records):
        for r in records[part]:
            o = r.object
            m = o.data
            ptr = m.as_pointer()
            if ptr not in per_mesh:
                h = sha256()
                _array_signature(h, m.vertices, "co", 3, "<f4")
                _array_signature(h, m.loops, "vertex_index", 1, "<i4")
                _array_signature(h, m.polygons, "material_index", 1, "<i4")
                name_and_counts = (m.name, len(m.vertices), len(m.polygons), len(o.material_slots))
                h.update(json.dumps(name_and_counts, ensure_ascii=False).encode())
                mesh_materials = tuple(material.name if material else "" for material in m.materials)
                h.update(json.dumps(mesh_materials, ensure_ascii=False).encode())
                per_mesh[ptr] = h.digest()
            digest.update(per_mesh[ptr])
            digest.update(np.asarray(o.matrix_world, dtype="<f8").tobytes())
            identity = [o.name, *[str(o.get(prop, "")) for prop in IDENTITY_FIELDS]]
            digest.update(json.dumps(identity, ensure_ascii=False).encode())
    return digest.hexdigest()


def _scope_signatures(scene, records):
    in_scope = {r.object.as_pointer() for rows in records.values() for r in rows}
    outside = sha256()
    for o in sorted(scene.objects, key=lambda obj: obj.name):
        if o.as_pointer() in in_scope:
            continue
        slots = [(s.link, s.material.name if s.material else "") for s in o.material_slots]
        if slots:
            outside.update(json.dumps([o.name, slots], ensure_ascii=False).encode())
    return {"building_geometry_ids_faces": _geometry_signature(records), "out_of_scope_slots": outside.hexdigest()}


def _flat_value(x):
    if hasattr(x, "__len__") and not isinstance(x, (str, bytes)):
        return list(x)
    if isinstance(x, bpy.types.ID):
        return [type(x).__name__, x.name]
    return x


def _pins(node, ignore=()):
    signature = {}
    for pin in node.inputs:
        if not pin.enabled or pin.name in ignore:
            continue
        value = getattr(pin, "default_value", None)
        if pin.is_linked:
            signature[pin.identifier] = sorted([l.from_node.name, l.from_socket.identifier] for l in pin.links)
        else:
            signature[pin.identifier] = _flat_value(value)
    return signature


def _source_signature(materials):
    props = {}
    images = {}
    for material in sorted(materials, key=lambda m: m.name):
        if material.node_tree:
            nodes = [[node.name, node.type, _pins(node)] for node in material.node_tree.nodes]
            for node in material.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None:
                    image = node.image
                    if image.name in images:
                        continue
                    images[image.name] = [image.colorspace_settings.name, list(image.size),
                                          [sha256(f.packed_file.data).hexdigest() for f in image.packed_files]]
        else:
            nodes = []
        custom = {k: _flat_value(material[k]) for k in material.keys() if isinstance(material[k], (str, int, float))}
        props[material.name] = [list(material.diffuse_color), nodes, custom]
    all_signatures = [props, images]
    return {"material_count": len(props), "source_images": images,
            "sha256": sha256(json.dumps(all_signatures, ensure_ascii=False, sort_keys=True).encode()).hexdigest()}


def _plan(records):
    supported_material = {}
    face_counts = {}
    plans = {}
    untouched = Counter()
    for part, recs in records.items():
        rows = []
        for r in recs:
            o = r.object
            ptr = o.data.as_pointer()
            if ptr not in face_counts:
                indices = values(o.data.polygons, "material_index", 1, "i")
                face_counts[ptr] = np.bincount(indices, minlength=len(r.original))
            counts = face_counts[ptr]
            for i, material in enumerate(r.original):
                if material is None or i >= len(counts) or not counts[i]:
                    continue
                if material.name not in supported_material:
                    supported_material[material.name] = primary_pbr(material) is not None
                if not supported_material[material.name]:
                    untouched[part] += 1
                    continue
                surface = choose(part, r.cid, r.role, r.room, r.where, material.name, material, r.span)
                if surface is not None:
                    rows.append((r, i, material, surface, int(counts[i])))
            # Unspecified media, ornamental signs and generic partitions keep their own finishes.
        plans[part] = rows
    return plans, dict(untouched)


def _material_receipt(plans):
    receipt = {}
    for part, rows in plans.items():
        counted = Counter()
        regions = Counter()
        periods = Counter()
        families = Counter()
        affected = set()
        for r, i, original, surface, face_count in rows:
            counted[surface.mode] += 1
            regions[r.where] += face_count
            periods[surface.period] += 1
            families[surface.kind] += 1
            affected.add(r.object.name)
        receipt[part] = {
            "number": PARAMETERS[part]["number"], "name": PARAMETERS[part]["name"],
            "objects": len(affected), "used_slot_bindings": len(rows),
            "faces_by_region": dict(regions), "bindings_by_mode": dict(counted),
            "bindings_by_evidence_period": dict(periods), "bindings_by_physical_material": dict(families),
        }
    return receipt


def _untouched_receipt(records, plans, optical_sources=None):
    receipt = {}
    for part, recs in records.items():
        preserve = sha256()
        count = 0
        planned_keys = {(r.object.name, ix) for r, ix, *_ in plans.get(part, ())}
        for r in recs:
            for index, slot in enumerate(r.object.material_slots):
                if (r.object.name, index) in planned_keys:
                    continue
                name = slot.material.name if slot.material else ""
                link = slot.link
                # A subsequent, separately checked lighting pass can occupy an optical slot.
                # Verify its pre-pass source name and link against the original full fingerprint.
                if optical_sources and (r.object.name,index) in optical_sources:
                    before, after = optical_sources[r.object.name,index]
                    if (slot.link,name) != tuple(after):
                        raise ValueError((r.object.name,index,"material does not match optical pass"))
                    link, name = before
                preserve.update(json.dumps([r.object.name, index, link, name], ensure_ascii=False).encode())
                count += 1
        receipt[part] = {"slots": count, "sha256": preserve.hexdigest()}
    return receipt


def apply(scene):
    """Prepare and bind recoverable object slots. The caller owns the save and render."""
    if RECEIPT_PROPERTY in scene:
        current = json.loads(scene[RECEIPT_PROPERTY])
        result = review(scene)
        if result["passed"]:
            return {**current, "already_applied": True}
        raise RuntimeError(f"现有年代层复核失败，需从原保存版重新制作。{result['faults'][:12]}")
    records = _record_list(scene)
    if not records:
        raise RuntimeError("保存场景缺少设定的建筑部件。")
    required_full_scope = len(scene.objects) >= 8_000
    if required_full_scope and set(records) != set(PARAMETERS):
        raise RuntimeError(f"全景缺少部件 {sorted(set(PARAMETERS)-set(records))}")
    before = _scope_signatures(scene, records)
    plans, preserved = _plan(records)
    if not any(plans.values()):
        raise RuntimeError("目标保存版缺少可用建筑 PBR 表面。")
    materials = {source for rows in plans.values() for _, _, source, _, _ in rows}
    incoming = _source_signature(materials)
    unaffected = _untouched_receipt(records, plans)
    env = read_environment()
    atlases = {}
    fields = {}
    for part, rows in plans.items():
        if not rows:
            continue
        atlas = make_atlas(part, records[part], env)
        atlases[part] = atlas.summary
        fields[part] = make_field(part, atlas)
        print("R16.2 建筑径流场", part, atlas.summary["matched_wall_projections"], flush=True)
    # Prebuild all materials before touching any object binding.
    resources = {}
    bindings = []
    for part, rows in plans.items():
        for r, index, source, surface, _ in rows:
            ref = (part, source.name, surface)
            material = resources.get(ref)
            if material is None:
                material = coat_material(part, source, surface, fields.get(part))
                resources[ref] = material
            bindings.append((r.object, index, material))
    previous = []
    try:
        for o, index, material in bindings:
            slot = o.material_slots[index]
            previous.append((o, index, slot.link, slot.material))
            if slot.link != "OBJECT":
                slot.link = "OBJECT"
            slot.material = material
        after = _scope_signatures(scene, records)
        assert after == before, (before, after)
        assert _source_signature(materials) == incoming
        assert _untouched_receipt(records, plans) == unaffected
    except Exception:
        for o, index, link, material in reversed(previous):
            slot = o.material_slots[index]
            slot.link = link
            if link == "OBJECT":
                slot.material = material
        raise
    receipt = {
        "revision": REVISION, "required_full_scope": required_full_scope,
        "scope_signatures_at_apply": before,
        "preserved_sources": incoming, "retained_optical_bindings": preserved, "unchanged_slots": unaffected,
        "facade_fields": atlases, "buildings": _material_receipt(plans),
        "material_variants": len(resources), "bindings": len(bindings),
    }
    scene[RECEIPT_PROPERTY] = json.dumps(receipt, ensure_ascii=False, sort_keys=True)
    return receipt


def _unchanged_other_pins(variation, source):
    if not variation.node_tree or not source.node_tree:
        return False
    raw_nodes = source.node_tree.nodes
    new_nodes = variation.node_tree.nodes
    for raw in raw_nodes:
        new = new_nodes.get(raw.name)
        if not new or new.type != raw.type:
            return False
        ignore = LAYER_INPUTS if raw.type == "BSDF_PRINCIPLED" else ()
        if _pins(new, ignore) != _pins(raw, ignore):
            return False
    return new_nodes.get("R16.2 PBR surface layer") is not None


def review(scene, optical_sources=None):
    """Read back occupied bindings and original references from an integrated save."""
    if RECEIPT_PROPERTY not in scene:
        return {"passed": False, "faults": ["保存场景未读到建筑年代材质装配记录。"]}
    initial = json.loads(scene[RECEIPT_PROPERTY])
    records = _record_list(scene)
    fault_counts = Counter()
    fault_samples = []
    checked_variants = {}

    def fail(code, detail):
        fault_counts[code] += 1
        if len(fault_samples) < 25:
            fault_samples.append([code, detail])

    if initial.get("revision") != REVISION:
        fail("revision", initial.get("revision"))
    if initial.get("required_full_scope") and set(records) != set(PARAMETERS):
        fail("scope", sorted(set(PARAMETERS)-set(records)))
    # Other R16.2 specialties can subsequently change their own existing slots.
    # This hash therefore gates the in-memory apply, while occupied building slots and original
    # meshes are the stable inputs to the final reopened scene check.
    geometry = _geometry_signature(records)
    if geometry != initial["scope_signatures_at_apply"]["building_geometry_ids_faces"]:
        fail("geometry_and_ids", geometry)
    plans, preserved = _plan(records)
    material_read = _material_receipt(plans)
    if material_read != initial["buildings"]:
        fail("planned_slot_coverage", {p: len(o) for p, o in plans.items()})
    if preserved != initial["retained_optical_bindings"]:
        fail("optical_bindings", preserved)
    if _untouched_receipt(records, plans, optical_sources) != initial.get("unchanged_slots"):
        fail("unchanged_slot_fingerprints", "保存件的玻璃、发光或材质未分配槽出现差异")
    plan_keys = set()
    source_materials = set()
    for part, rows in plans.items():
        for r, index, source, spec, _ in rows:
            o = r.object
            plan_keys.add((o.as_pointer(), index))
            slot = o.material_slots[index]
            m = slot.material
            source_materials.add(source)
            checks = (m and slot.link == "OBJECT" and m.get("r162_fabric_source") == source
                      and m.get("r162_fabric_revision") == REVISION and m.get("r162_fabric_part") == part
                      and m.get("r162_fabric_period") == spec.period and m.get("r162_fabric_surface_group") == spec.mode)
            if not checks:
                fail("missing_material_layer", [part, r.cid, index])
                continue
            if m.name not in checked_variants:
                checked_variants[m.name] = _unchanged_other_pins(m, source)
                if not checked_variants[m.name]:
                    fail("inherited_shader_channel", [m.name, source.name])
    leaked_slots = []
    for o in scene.objects:
        for i, s in enumerate(o.material_slots):
            if s.material is not None and s.material.get("r162_fabric_revision") == REVISION and (o.as_pointer(), i) not in plan_keys:
                leaked_slots.append((o.name, i))
    if leaked_slots:
        fail("layer_bound_outside_scope", leaked_slots[:12])
    source_state = _source_signature(source_materials)
    if source_state != initial["preserved_sources"]:
        fail("source_shader_or_texture_hash", source_state["sha256"])
    for part in initial["facade_fields"]:
        images = [im for im in bpy.data.images if im.get("r162_fabric_part") == part]
        if len(images) != 1 or not images[0].packed_file:
            fail("packed_atlas", part)
        elif sha256(images[0].packed_file.data).hexdigest() != initial["facade_fields"][part]["packed_sha256"]:
            fail("packed_atlas_hash", part)
    return {"passed": not fault_counts, "revision": REVISION, "faults": fault_samples,
            "fault_counts": dict(fault_counts), "geometry_and_ids": geometry,
            "verified_material_variants": len(checked_variants), "verified_slot_bindings": len(plan_keys),
            "buildings": material_read, "field_checks": initial["facade_fields"]}
