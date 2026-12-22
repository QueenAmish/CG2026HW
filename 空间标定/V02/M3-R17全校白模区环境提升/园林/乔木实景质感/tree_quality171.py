"""Reversible R17.1 tree styling on an assembled, editable environment scene."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / '装配/校园连续地表.blend'
R3 = HERE.parent / '北湖标志群落/北湖标志群落_园林环境R3.blend'
LIBRARY = HERE / 'R17.1乔木独立原型.blend'
MANIFEST = HERE / '原型和资源指纹.json'
PREFIX = 'R17.1 · 乔木 · '
STATE = 'r171_tree_revision'
SCENE_STATE = 'r171_tree_review'
OLD_TREE = re.compile(r'^R17 · (\w+) · (near|middle|context) · 树组(?:\.\d+)?$')
HERO_FORMS = {'BLACKSTONE_W_N', 'BLACKSTONE_W_S'}


def collect_key(form, tier):
    return PREFIX + f'{form} · {tier} · 共享树组'


def shape(collection):
    return str(collection.get('r17_form', '')) if collection is not None else ''


def roles(obj):
    return obj.get('r17_garden_role', ''), obj.get('r17_north_role', '')


def palm(obj):
    garden_role, north_role = roles(obj)
    if north_role == 'palms':
        return True
    if garden_role == 'hero_tree_instance':
        return shape(obj.instance_collection).startswith('palm')
    return garden_role == 'tree_point_instances' and obj.get('r17_tree_form', '').startswith('palm')


def material_kind(slot):
    mat = slot.material
    if mat is None:
        return None
    match = re.fullmatch(r'R17 · CC0 扫描树皮 · (fig|rough|pale|scar)(?:\.\d+)?', mat.name)
    return match.group(1) if match else None


def old_banks(group):
    result = {}
    for node in group.nodes:
        if node.bl_idname != 'GeometryNodeCollectionInfo':
            continue
        collection = node.inputs['Collection'].default_value
        if collection is not None and (match := OLD_TREE.fullmatch(collection.name)) and not match.group(1).startswith('palm'):
            result[node.name] = collect_key(*match.groups())
    return result


def point_tasks(obj):
    for modifier in obj.modifiers:
        group = getattr(modifier, 'node_group', None)
        if group is not None and (translations := old_banks(group)):
            yield modifier, translations


def recorded_state(obj):
    value = obj.get(STATE)
    return json.loads(value) if value else None


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def bytes_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def checksum_objects(objects, *, palm_forms=False):
    """Hash positions, tree IDs, stable pose attributes and omission masks in saved local space."""
    digest = hashlib.sha256()
    for obj in sorted(objects, key=lambda row: row.name):
        digest.update(obj.name.encode('utf-8'))
        transform = np.asarray(obj.matrix_world, dtype='<f8')
        digest.update(transform.tobytes())
        digest.update(bytes((obj.hide_render, obj.hide_viewport)))
        for prop in ('r17_tree_ids', 'r17_tree_id', 'r17_north_ids', 'r17_tree_form'):
            value = obj.get(prop)
            if value is not None:
                digest.update(encode((prop, value)).encode('utf-8'))
        record = recorded_state(obj)
        for mod in obj.modifiers:
            group = getattr(mod, 'node_group', None)
            if group is not None and record and record['kind'] == 'points':
                old = record['groups'].get(mod.name)
                name = old['source'] if old else group.name
            else:
                name = group.name if group else None
            digest.update(encode((mod.name, mod.type, name, mod.show_viewport, mod.show_render)).encode('utf-8'))
        if palm_forms and obj.instance_collection is not None:
            digest.update(obj.instance_collection.name.encode('utf-8'))
        if obj.type != 'MESH':
            continue
        coords = np.empty(len(obj.data.vertices) * 3, dtype='<f4')
        obj.data.vertices.foreach_get('co', coords)
        digest.update(coords.tobytes())
        for attr in sorted(obj.data.attributes, key=lambda value: value.name):
            if attr.domain != 'POINT' or attr.name == 'position':
                continue
            if attr.data_type in ('BOOLEAN', 'INT', 'FLOAT'):
                kind = {'BOOLEAN': '?', 'INT': '<i4', 'FLOAT': '<f4'}[attr.data_type]
                values = np.empty(len(attr.data), dtype=kind)
                attr.data.foreach_get('value', values)
            elif attr.data_type == 'FLOAT_VECTOR':
                values = np.empty(len(attr.data) * 3, dtype='<f4')
                attr.data.foreach_get('vector', values)
            else:
                continue
            digest.update(encode((attr.name, attr.data_type, len(attr.data))).encode('utf-8'))
            digest.update(values.tobytes())
    return digest.hexdigest()


def protected(scene):
    return [obj for obj in scene.objects if palm(obj)]


def list_tasks(scene):
    pending, unsupported, linked = [], [], []
    for obj in scene.objects:
        if palm(obj):
            continue
        role, north_role = roles(obj)
        if role not in ('tree_point_instances', 'hero_tree_instance', 'seated_wood_roots') and north_role != 'root_spurs':
            continue
        if obj.get(STATE):
            if obj.library:
                continue
            pending.append((obj, 'attached', None))
            continue
        if role == 'tree_point_instances':
            mods = list(point_tasks(obj))
            if not mods:
                unsupported.append(obj.name)
                continue
            kind, args = 'points', mods
        elif role == 'hero_tree_instance':
            identifier = obj.get('r17_tree_id', '')
            if identifier not in HERO_FORMS or obj.instance_collection is None:
                unsupported.append(obj.name)
                continue
            kind, args = 'hero', PREFIX + f'{identifier} · 实位个体'
        else:
            slots = {i: PREFIX + f'{which} · 伏根' for i, slot in enumerate(obj.material_slots) if (which := material_kind(slot))}
            if not slots:
                continue
            kind, args = 'roots', slots
        if obj.library or obj.override_library:
            linked.append(obj.name)
            continue
        pending.append((obj, kind, args))
    return pending, unsupported, linked


def assets(tasks):
    collections, materials = set(), set()
    for _, kind, options in tasks:
        if kind == 'points':
            for _, names in options:
                collections.update(names.values())
        elif kind == 'hero':
            collections.add(options)
        elif kind == 'roots':
            materials.update(options.values())
    return collections, materials


def import_assets(collections, materials):
    need_collections = sorted(name for name in collections if bpy.data.collections.get(name) is None)
    need_materials = sorted(name for name in materials if bpy.data.materials.get(name) is None)
    if need_collections or need_materials:
        with bpy.data.libraries.load(str(LIBRARY), link=False) as (archive, selected):
            missing = (set(need_collections) - set(archive.collections)) | (set(need_materials) - set(archive.materials))
            if missing:
                raise ValueError(('R17.1 missing published tree dependencies', sorted(missing)))
            selected.collections = need_collections.copy()
            selected.materials = need_materials.copy()
    native_collections = {name: bpy.data.collections[name] for name in collections}
    native_materials = {name: bpy.data.materials[name] for name in materials}
    if any(dep.library for dep in (*native_collections.values(), *native_materials.values())):
        raise ValueError('R17.1 prototype references must be appended locally')
    return native_collections, native_materials


def reuse_resident_scans():
    resident = {}
    for image in sorted(bpy.data.images, key=lambda item: item.name):
        signature = image.get('r161_source_sha256')
        if signature and image.packed_file and not image.library:
            resident.setdefault((signature, image.colorspace_settings.name), image)
    exchanged = 0
    for material in bpy.data.materials:
        if not material.name.startswith(PREFIX) or material.library or not material.node_tree:
            continue
        for node in material.node_tree.nodes:
            image = node.image if node.bl_idname == 'ShaderNodeTexImage' else None
            if image is None:
                continue
            candidate = resident.get((image.get('r161_source_sha256'), image.colorspace_settings.name))
            if candidate and candidate != image:
                node.image = candidate
                exchanged += 1
    return exchanged


def wrap_group(original, replacements, collections, palm_records):
    group = original.copy()
    group.name = PREFIX + f'树档 · {original.name}'
    group['r171_original_group'] = original.name
    group['r171_verified_palms'] = encode(palm_records)
    for node, key in replacements.items():
        group.nodes[node].inputs['Collection'].default_value = collections[key]
    return group


def apply(scene):
    """Append only tree banks and wood materials. Call after final terrain and planting offsets."""
    scene.view_layers[0].update()
    pending, unsupported, linked = list_tasks(scene)
    if linked:
        return {'passed': False, 'reason': 'apply before linking the continuous environment', 'linked_candidates': linked}
    if unsupported:
        return {'passed': False, 'reason': 'tree hosts with unrecognised prototype bindings', 'unsupported': unsupported}
    if scene.get(SCENE_STATE) and all(kind == 'attached' for _, kind, _ in pending):
        result = review(scene)
        result['reused'] = True
        return result
    if not pending:
        return {'passed': False, 'reason': 'no compatible editable R17 tree hosts', 'unsupported': unsupported}
    signed = json.loads(MANIFEST.read_text(encoding='utf-8'))
    if bytes_hash(LIBRARY) != signed['sha256']:
        return {'passed': False, 'reason': 'tree library hash differs from the build receipt'}
    collections, materials = import_assets(*assets(pending))
    same_scan_count = reuse_resident_scans()
    targets = [item[0] for item in pending]
    palm_objects = protected(scene)
    plant_hash = checksum_objects(targets)
    palm_hash = checksum_objects(palm_objects, palm_forms=True)
    palm_records = {obj.name: checksum_objects([obj], palm_forms=True) for obj in palm_objects}
    groups = {}
    for obj, kind, options in pending:
        if kind == 'attached':
            continue
        record = {'kind': kind, 'source_pose': checksum_objects([obj]), 'library_sha256': signed['sha256']}
        if kind == 'points':
            bindings = {}
            for modifier, node_keys in options:
                original = modifier.node_group
                if original.name not in groups:
                    groups[original.name] = wrap_group(original, node_keys, collections, palm_records)
                modifier.node_group = groups[original.name]
                bindings[modifier.name] = {'source': original.name, 'revision': modifier.node_group.name,
                                           'banks': node_keys}
            record['groups'] = bindings
        elif kind == 'hero':
            record['source'] = obj.instance_collection.name
            record['collection'] = options
            assert shape(obj.instance_collection) == shape(collections[options]), obj.name
            obj.instance_collection = collections[options]
        else:
            record['slots'] = {}
            for index, key in options.items():
                slot = obj.material_slots[index]
                record['slots'][str(index)] = {'link': slot.link, 'source': slot.material.name, 'material': key}
                slot.link = 'OBJECT'
                slot.material = materials[key]
        obj[STATE] = encode(record)
    scene[SCENE_STATE] = encode({'library_sha256': signed['sha256'], 'positions_masks': plant_hash,
                                 'protected_palms': palm_hash, 'pending_before': len(targets),
                                 'palm_objects': len(palm_objects), 'unsupported': sorted(unsupported),
                                 'scan_texture_reuses': same_scan_count})
    scene.update_tag()
    scene.view_layers[0].update()
    return review(scene)


def review(scene):
    """Inspect the applied bindings and immutable source poses from the saved scene."""
    targets = [obj for obj in scene.objects if obj.get(STATE)]
    if not targets:
        return {'passed': False, 'reason': 'no R17.1 tree revision recorded'}
    receipt = json.loads(scene.get(SCENE_STATE, '{}'))
    counts, forms, failures = Counter(), Counter(), []
    palm_records = {}
    signed = set()
    for obj in targets:
        record = recorded_state(obj)
        kind = record['kind']
        counts[kind] += 1
        if record.get('library_sha256'):
            signed.add(record['library_sha256'])
        if record.get('source_pose') and checksum_objects([obj]) != record['source_pose']:
            failures.append([obj.name, 'source pose or original mask changed'])
        if kind == 'points':
            forms[obj.get('r17_tree_form', 'unknown')] += len(obj.data.vertices)
            for name, bindings in record['groups'].items():
                mod = obj.modifiers.get(name)
                group = getattr(mod, 'node_group', None)
                if not group or group.name != bindings['revision'] or group.library != obj.library or group.get('r171_original_group') != bindings['source']:
                    failures.append([obj.name, name, 'tree graph'])
                    continue
                palm_records.update(json.loads(group.get('r171_verified_palms', '{}')))
                for node_name, expected in bindings['banks'].items():
                    node = group.nodes.get(node_name)
                    collection = node.inputs['Collection'].default_value if node else None
                    if collection is None or collection.name != expected or collection.library != obj.library or len(collection.objects) != 4:
                        failures.append([obj.name, node_name, 'tree bank'])
        elif kind == 'hero':
            collection = obj.instance_collection
            if collection is None or collection.name != record['collection'] or collection.library != obj.library:
                failures.append([obj.name, 'hero geometry'])
            else:
                forms[shape(collection)] += 1
        else:
            for index, info in record['slots'].items():
                slot = obj.material_slots[int(index)]
                if slot.link != 'OBJECT' or slot.material is None or slot.material.name != info['material'] or slot.material.library != obj.library:
                    failures.append([obj.name, index, 'root material'])
    palm_objects = protected(scene)
    if receipt:
        remaining = checksum_objects(targets) == receipt['positions_masks']
        palms_same = checksum_objects(palm_objects, palm_forms=True) == receipt['protected_palms']
    else:
        remaining = all(recorded_state(obj).get('source_pose') for obj in targets) and not any(
            row[-1] == 'source pose or original mask changed' for row in failures)
        palms_same = all(palm_records.get(obj.name) == checksum_objects([obj], palm_forms=True) for obj in palm_objects)
    signature = receipt.get('library_sha256', next(iter(signed)) if len(signed) == 1 else '')
    return {'passed': bool(signature) and not failures and remaining and palms_same and not receipt.get('unsupported'),
            'library_sha256': signature, 'objects': dict(counts), 'tree_forms': dict(sorted(forms.items())),
            'tree_anchors': sum(forms.values()), 'palm_objects': len(palm_objects),
            'palm_anchors': sum(len(obj.data.vertices) if obj.type == 'MESH' else 1 for obj in palm_objects),
            'positions_and_omissions_unchanged': remaining, 'palm_bindings_unchanged': palms_same,
            'scan_texture_reuses': receipt.get('scan_texture_reuses', 0),
            'review_scope': 'environment' if receipt else 'linked object scope',
            'unsupported': receipt.get('unsupported', []), 'binding_failures': failures}


def load_originals(groups, collections, materials, sources):
    missing_groups = {g for g in groups if bpy.data.node_groups.get(g) is None}
    missing_collections = {c for c in collections if bpy.data.collections.get(c) is None}
    missing_materials = {m for m in materials if bpy.data.materials.get(m) is None}
    for source in sources:
        source = Path(source)
        if not source.is_file() or not (missing_groups or missing_collections or missing_materials):
            continue
        with bpy.data.libraries.load(str(source), link=False) as (archive, selected):
            found_groups = missing_groups.intersection(archive.node_groups)
            found_collections = missing_collections.intersection(archive.collections)
            found_materials = missing_materials.intersection(archive.materials)
            selected.node_groups = sorted(found_groups)
            selected.collections = sorted(found_collections)
            selected.materials = sorted(found_materials)
        missing_groups.difference_update(found_groups)
        missing_collections.difference_update(found_collections)
        missing_materials.difference_update(found_materials)
    return sorted(missing_groups | missing_collections | missing_materials)


def revert(scene, sources=(SOURCE, R3)):
    """Restore the prior renderer bindings. Source positions and current masks stay in place."""
    targets = {obj: recorded_state(obj) for obj in scene.objects if obj.get(STATE)}
    if any(obj.library or obj.override_library for obj in targets):
        return {'passed': False, 'reason': 'revert on the editable environment before linking'}
    groups, collections, materials = set(), set(), set()
    for record in targets.values():
        if record['kind'] == 'points':
            groups.update(row['source'] for row in record['groups'].values())
        elif record['kind'] == 'hero':
            collections.add(record['source'])
        elif record['kind'] == 'roots':
            materials.update(row['source'] for row in record['slots'].values() if row['link'] == 'OBJECT')
    if missing := load_originals(groups, collections, materials, sources):
        return {'passed': False, 'reason': 'source prototype dependencies are unavailable', 'missing': missing}
    for obj, record in targets.items():
        if record['kind'] == 'points':
            for name, row in record['groups'].items():
                obj.modifiers[name].node_group = bpy.data.node_groups[row['source']]
        elif record['kind'] == 'hero':
            obj.instance_collection = bpy.data.collections[record['source']]
        else:
            for index, row in record['slots'].items():
                slot = obj.material_slots[int(index)]
                slot.link = row['link']
                if row['link'] == 'OBJECT':
                    slot.material = bpy.data.materials[row['source']]
        del obj[STATE]
    if scene.get(SCENE_STATE):
        del scene[SCENE_STATE]
    scene.update_tag()
    scene.view_layers[0].update()
    return {'passed': True, 'restored_objects': len(targets)}
