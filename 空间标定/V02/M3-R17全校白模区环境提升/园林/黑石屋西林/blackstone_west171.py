"""Reversible Blackstone root collars, with a face filter for the identified long old flanges."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
LICENSED_LIBRARY = HERE / 'R17.1黑石屋西林根盘R2.blend'
IDENTITY = HERE / '西林根盘R2小库指纹.json'
SCHEDULE = HERE / '西林根盘与植株控制R2.json'
OLD_SCHEDULE = HERE / '西林根盘与植株控制.json'
AVOIDANCE = HERE / '黑石屋西林草皮避让R2.geojson'
GROUP = 'R17.1 · 黑石屋西林 · 根颈与附生 · 木质接续'
TAG = 'r171_blackstone_layer_sha'
FILTER = 'r171_blackstone_root_visibility_filter'

from survey_blackstone171 import RECEIPT, is_ground, read, relevant_meshes, sha, write


def active(scene):
    options = {collection for collection in scene.collection.children_recursive if collection.get(TAG)}
    if len(options) > 1:
        raise ValueError('Duplicate Blackstone root overlays in the active scene')
    return next(iter(options), None)


def mask_faces(scene, scheduled):
    by_source = defaultdict(list)
    targets = {r['tree'] for r in scheduled}
    for obj in scene.objects:
        raw = obj.get('r17_root_support_controls')
        if not raw or obj.type != 'MESH' or obj.hide_render:
            continue
        start = 0
        for row in json.loads(raw):
            stop = row['tip_ring_start'] + row['tip_ring_vertices']
            if row['tree'] in targets:
                by_source[row['tree']].append((obj, start, stop, np.asarray(row['tip'][:2])))
            start = stop
    selected = defaultdict(set)
    failures = []
    for row in scheduled:
        before = np.asarray(row['tip'][:2])
        fits = [(obj, start, stop) for obj, start, stop, xy in by_source[row['tree']] if np.linalg.norm(before - xy) < .026]
        if len(fits) != 1:
            failures.append({'tree': row['tree'], 'root': row['key'], 'matched': len(fits)})
            continue
        obj, start, stop = fits[0]
        whole = [poly.index for poly in obj.data.polygons if all(start <= index < stop for index in poly.vertices)]
        if not whole:
            failures.append({'tree': row['tree'], 'root': row['key'], 'issue': 'cached root span has no original faces'})
            continue
        selected[obj].update(whole)
    return selected, failures


def integer_compare(nodes, link, indices, comparison, value):
    switch = nodes.new('FunctionNodeCompare')
    switch.data_type = 'INT'
    switch.operation = comparison
    pins = [p for p in switch.inputs if p.bl_idname == 'NodeSocketInt' and p.enabled]
    link(indices, pins[0]); pins[1].default_value = value
    return switch.outputs['Result']


def boolean(nodes, link, operation, a, b):
    gate = nodes.new('FunctionNodeBooleanMath')
    gate.operation = operation
    link(a, gate.inputs[0]); link(b, gate.inputs[1])
    return gate.outputs[0]


def filter_graph(obj, faces):
    label = '黑石屋西林 · 对应旧根外观的可撤滤镜'
    tree = bpy.data.node_groups.new(f'{label} · {obj.name}', 'GeometryNodeTree')
    tree[FILTER] = len(faces)
    tree['ancestor_mesh'] = obj.data.name
    tree.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    values = sorted(faces)
    ranges = []
    first = last = values[0]
    for n in values[1:]:
        if n > last + 1:
            ranges.append((first, last))
            first = n
        last = n
    ranges.append((first, last))
    nodes, link = tree.nodes, tree.links.new
    src = nodes.new('NodeGroupInput'); src.location = (-650., 250.)
    dst = nodes.new('NodeGroupOutput'); dst.location = (370., 250.)
    indices = nodes.new('GeometryNodeInputIndex'); indices.location = (-650., 10.)
    cut = nodes.new('GeometryNodeDeleteGeometry'); cut.domain = 'FACE'; cut.location = (130., 250.)
    toggles = []
    for a, b in ranges:
        start = integer_compare(nodes, link, indices.outputs[0], 'GREATER_EQUAL', a)
        end = integer_compare(nodes, link, indices.outputs[0], 'LESS_EQUAL', b)
        toggles.append(boolean(nodes, link, 'AND', start, end))
    on = toggles[0]
    for more in toggles[1:]:
        on = boolean(nodes, link, 'OR', on, more)
    link(src.outputs[0], cut.inputs[0]); link(on, cut.inputs['Selection']); link(cut.outputs[0], dst.inputs[0])
    for index, node in enumerate(n for n in nodes if n.bl_idname in ('FunctionNodeCompare', 'FunctionNodeBooleanMath')):
        node.location = (-430. + (index % 3) * 160., -(index // 3) * 216.)
    mod = obj.modifiers.new(label, 'NODES')
    mod.node_group = tree
    return mod


def apply(scene):
    plan = read(SCHEDULE)
    sign = sha(SCHEDULE)
    layer = active(scene)
    cuts, invalid = mask_faces(scene, plan['evaluated_visibility_masks'])
    if invalid:
        return {'passed': False, 'unresolved_old_segments': invalid}
    replacing = False
    existing_filters = all(any(m.node_group.get(FILTER) == len(indices)
                               for m in obj.modifiers if getattr(m, 'node_group', None)) for obj, indices in cuts.items())
    if layer is not None:
        if layer.get(TAG) == sign:
            return {'passed': existing_filters, 'reused': True, 'masked_original_faces': sum(map(len, cuts.values()))}
        if layer.get(TAG) != sha(OLD_SCHEDULE) or layer.name not in scene.collection.children or not existing_filters:
            return {'passed': False, 'reason': 'Replace the previous trial only at the editable environment stage'}
        replacing = True
    if any(obj.library for obj in cuts):
        return {'passed': False, 'reason': 'Install the reversible face filter on the writable environment stage before linking'}
    if sha(LICENSED_LIBRARY) != read(IDENTITY)['sha256']:
        return {'passed': False, 'reason': 'Blackstone root package differs from its approved receipt'}
    version = bpy.data.collections.get(GROUP)
    if not version:
        with bpy.data.libraries.load(str(LICENSED_LIBRARY), link=False) as (catalog, chosen):
            if GROUP not in catalog.collections:
                raise ValueError('Missing Blackstone supplemental roots')
            chosen.collections = [GROUP]
        version = chosen.collections[0]
    if not version or version.get(TAG) != sign or version.library:
        return {'passed': False, 'reason': 'The Blackstone root asset does not match the approved local plan'}
    scene.collection.children.link(version)
    if replacing:
        scene.collection.children.unlink(layer)
    else:
        for obj, choices in cuts.items():
            filter_graph(obj, choices)
    scene.view_layers[0].update()
    return {'passed': True, 'reused': False, 'masked_original_faces': sum(map(len, cuts.values())),
            'reevaluated_objects': len(cuts), 'added_objects': len(version.objects), 'replaced_trial': replacing}


def revert(scene):
    ghost = active(scene)
    candidates = [(obj, m) for obj in scene.objects for m in obj.modifiers if getattr(m, 'node_group', None) and m.node_group.get(FILTER)]
    if any(obj.library for obj, _ in candidates) or (ghost and ghost.name not in scene.collection.children):
        return {'passed': False, 'reason': 'Remove the layer from the local writable stage'}
    for obj, mod in candidates:
        obj.modifiers.remove(mod)
    if ghost:
        scene.collection.children.unlink(ghost)
    scene.view_layers[0].update()
    return {'passed': True, 'restored_root_objects': len(candidates), 'overlay_detached': ghost is not None}


def review(scene):
    from blackstone_root_shapes171 import Land

    layer = active(scene)
    if not layer or layer.get(TAG) != sha(SCHEDULE):
        return {'passed': False, 'reason': 'No matching Blackstone supplemental root layer'}
    plan = read(SCHEDULE)
    mesh, classes, table = relevant_meshes([obj for obj in scene.objects if is_ground(obj.name)])
    ground = Land(mesh, classes, table)
    faces, issues = mask_faces(scene, plan['evaluated_visibility_masks'])
    parts = Counter(obj.get('r171_blackstone_layer') for obj in layer.all_objects if obj.get('r171_blackstone_layer'))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj, selected in faces.items():
        current = [m.node_group for m in obj.modifiers if getattr(m, 'node_group', None) and m.node_group.get(FILTER)]
        if len(current) != 1 or current[0][FILTER] != len(selected):
            issues.append({'object': obj.name, 'issue': 'original selected root shell visibility filter missing'})
        actual = len(obj.evaluated_get(depsgraph).data.polygons)
        if actual != len(obj.data.polygons) - len(selected):
            issues.append({'object': obj.name, 'claimed_hidden': len(selected), 'evaluated_count': actual})
    worst = 0.
    soil_checks = 0
    for tree, marks in plan['new_tree_attachments'].items():
        for summary in marks['roots'] + marks['aerial_root_tips']:
            support = ground.at(summary['xy'])
            if support is None or summary['source_z'] is None:
                issues.append({'tree': tree, 'issue': 'new root toe lacks measured support'})
                continue
            error = abs(support['z'] - summary['source_z'])
            worst = max(worst, error)
            soil_checks += 1
            if error > .028 or support['category'] in ('hard', 'water'):
                issues.append({'tree': tree, 'issue': 'root terrain changed', 'error_m': error, 'xy': summary['xy']})
        for row in marks['understory']:
            support = ground.at(row['xyz'][:2])
            if support is None or support['category'] != 'soil' or abs(support['z'] - row['xyz'][2] - .005) > .028:
                issues.append({'tree': tree, 'issue': 'understory recheck'})
    return {'passed': not issues and parts['collar_roots'] == 4, 'issues': issues, 'actual_root_parts': dict(parts),
            'old_faces_hidden_reversibly': sum(map(len, faces.values())), 'new_root_toe_controls': soil_checks,
            'maximum_reopened_terrain_delta_m': worst, 'still_original_root_geometries': [obj.data.name for obj in faces]}


def build():
    from blackstone_root_shapes171 import SOUTH, approved_land, stage_tree

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    record, ground, aged = approved_land()
    group = bpy.data.collections.new(GROUP)
    result = {identity: stage_tree(group, identity, record, ground, aged) for identity in record['tree_poses']}
    mask = [part for part in record['root_segments'] if part['tree'] == SOUTH]
    plan = {'source_scene_sha256': record['source_sha256'], 'actual_survey_sha256': sha(RECEIPT),
            'evaluated_visibility_masks': mask, 'new_tree_attachments': result,
            'support_evidence': 'New closed toe sections seated by per-edge samples from saved world triangles; existing crown poses untouched'}
    write(SCHEDULE, plan)
    group[TAG] = sha(SCHEDULE)
    bpy.data.libraries.write(str(LICENSED_LIBRARY), {group}, fake_user=True, compress=True)
    summary = {'sha256': sha(LICENSED_LIBRARY), 'bytes': LICENSED_LIBRARY.stat().st_size, 'schedule_sha256': sha(SCHEDULE),
               'source_stage_sha256': record['source_sha256'], 'asset_components': len(group.objects),
               'new_closed_root_spokes': sum(len(row['roots']) for row in result.values()),
               'old_affected_spokes': len(mask), 'wood_scan_attribution': 'Poly Haven, CC0, R16.2 packaged source'}
    write(IDENTITY, summary)
    avoidance = []
    for tree, sample in result.items():
        for order, rec in enumerate(sample['roots']):
            x, y = sample['xyz'][:2]
            a, b = rec['xy']
            vx, vy = a - x, b - y
            mag = max(.012, (vx*vx + vy*vy)**.5)
            radius = .095 if 'CHM' in tree else .155
            sx, sy = -vy / mag * radius, vx / mag * radius
            quad = [[x + sx, y + sy], [a + sx*.55, b + sy*.55], [a - sx*.55, b - sy*.55], [x - sx, y - sy], [x + sx, y + sy]]
            avoidance.append({'type': 'Feature', 'id': f'{tree}/{order}', 'geometry': {'type': 'Polygon', 'coordinates': [quad]},
                              'properties': {'kind': 'root_sward_review', 'tree': tree, 'source': 'optional short-grass suppression within the seated root trace'}})
    write(AVOIDANCE, {'type': 'FeatureCollection', 'coordinate_basis': 'V01 metres, EPSG:32649 offset', 'features': avoidance})
    print('Blackstone root body', summary, {name: len(row['roots']) for name,row in result.items()}, flush=True)


if __name__ == '__main__':
    build()
