"""Reversible visibility repair for the authored zero-area 162 soil-join triangles."""

from collections import Counter
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
CONTROL = HERE / '162原零面积片控制.npz'
RECEIPT = HERE / '162连续信号横纵复核.json'
COMPONENT = 'R171/162/SITE/SOIL-REJOIN'
MODIFIER = '162 · 显示零面积余片过滤'
ATTRIBUTE = 'r171_ground162_original_zero_area'
OWNER = 'r171_ground162_numeric_sliver_release'


def face_keys(triangles):
    ordered = np.lexsort((triangles[..., 2], triangles[..., 1], triangles[..., 0]), axis=-1)
    canonical = np.take_along_axis(triangles, ordered[..., None], axis=1).reshape((-1, 9))
    canonical[canonical == 0.] = 0.
    return [row.tobytes() for row in canonical.astype('<f8', copy=False)]


def mesh_signature(keys):
    result = hashlib.sha256()
    for key in sorted(keys):
        result.update(key)
    return result.hexdigest()


def surface_keys(obj):
    mesh = obj.data
    verts = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get('co', verts.ravel())
    matrix = np.asarray(obj.matrix_world, dtype=np.float64)
    points = verts @ matrix[:3, :3].T + matrix[:3, 3]
    mesh.calc_loop_triangles()
    if len(mesh.loop_triangles) != len(mesh.polygons):
        raise ValueError('The signed 162 join must contain only triangles')
    indices = np.empty((len(mesh.loop_triangles), 3), np.int32)
    owners = np.empty(len(indices), np.int32)
    mesh.loop_triangles.foreach_get('vertices', indices.ravel())
    mesh.loop_triangles.foreach_get('polygon_index', owners)
    keys = face_keys(points[indices])
    return [keys[i] for i in np.argsort(owners)]


def plan():
    receipt = json.loads(RECEIPT.read_text(encoding='utf-8'))
    with CONTROL.open('rb') as f:
        control_sha = hashlib.file_digest(f, 'sha256').hexdigest()
    if control_sha != receipt['cleanup_control_sha256']:
        raise ValueError('The 162 zero-area control hash differs from the recorded survey')
    with np.load(CONTROL, allow_pickle=False) as data:
        keys = face_keys(data['native_triangles'])
        flags = data['discard']
    removed = {key for key, flag in zip(keys, flags) if flag}
    kept = [key for key, flag in zip(keys, flags) if not flag]
    if removed.intersection(kept) or len(kept) != 2299 or sum(flags) != 666:
        raise ValueError('The 162 design classification does not uniquely identify 666 faces')
    return control_sha, keys, removed, kept


def host(scene):
    targets = [obj for obj in scene.objects if obj.get('component_id') == COMPONENT]
    if len(targets) != 1 or targets[0].type != 'MESH':
        raise ValueError('The original writable 162 SOIL-REJOIN mesh is required once')
    return targets[0]


def prepared(scene):
    obj = host(scene)
    control_sha, reference, removed, kept = plan()
    current = surface_keys(obj)
    if Counter(current) != Counter(reference):
        raise ValueError('The world-coordinate 162 SOIL-REJOIN mesh differs from the signed section')
    selected = np.asarray([key in removed for key in current], dtype=np.bool_)
    return obj, control_sha, current, selected, kept


def node_group(control_sha):
    graph = bpy.data.node_groups.new(MODIFIER, 'GeometryNodeTree')
    graph[OWNER] = control_sha
    graph.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    graph.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    inputs = graph.nodes.new('NodeGroupInput')
    named = graph.nodes.new('GeometryNodeInputNamedAttribute')
    named.data_type = 'BOOLEAN'
    named.inputs['Name'].default_value = ATTRIBUTE
    remove = graph.nodes.new('GeometryNodeDeleteGeometry')
    remove.domain = 'FACE'
    outputs = graph.nodes.new('NodeGroupOutput')
    inputs.location, named.location = (-350, 110), (-350, -80)
    remove.location, outputs.location = (-70, 110), (170, 110)
    graph.links.new(inputs.outputs['Geometry'], remove.inputs['Geometry'])
    graph.links.new(named.outputs['Attribute'], remove.inputs['Selection'])
    graph.links.new(remove.outputs['Geometry'], outputs.inputs['Geometry'])
    return graph


def status(scene, obj, control_sha, current, selected, kept):
    modifier = obj.modifiers.get(MODIFIER)
    attribute = obj.data.attributes.get(ATTRIBUTE)
    if not modifier or not modifier.node_group or modifier.node_group.get(OWNER) != control_sha or not attribute:
        return {'passed': False, 'reason': 'The owned 162 filter and its face attribute are required'}
    actual = np.empty(len(selected), dtype=np.bool_)
    attribute.data.foreach_get('value', actual)
    depsgraph = scene.view_layers[0].depsgraph
    scene.view_layers[0].update()
    visible = surface_keys(obj.evaluated_get(depsgraph))
    same = Counter(visible) == Counter(kept)
    return {'passed': bool(np.array_equal(actual, selected) and same), 'component_id': COMPONENT,
            'original_faces': len(current), 'hidden_authored_zero_area_faces': int(actual.sum()),
            'visible_faces': len(visible), 'valid_visible_triangles_exactly_match': same,
            'original_mesh_sha256': mesh_signature(current), 'visible_mesh_sha256': mesh_signature(visible),
            'control_sha256': control_sha}


def detach(obj, modifier, attribute):
    graph = modifier.node_group if modifier else None
    if modifier:
        obj.modifiers.remove(modifier)
    if attribute:
        obj.data.attributes.remove(attribute)
    if graph and graph.users == 0:
        bpy.data.node_groups.remove(graph)


def apply(scene):
    try:
        obj, control_sha, current, selected, kept = prepared(scene)
        if obj.library or obj.data.library or obj.data.users != 1:
            raise ValueError('Make the sole 162 SOIL-REJOIN object and data local before applying')
        if obj.modifiers.get(MODIFIER) or obj.data.attributes.get(ATTRIBUTE):
            return status(scene, obj, control_sha, current, selected, kept)
        attribute = obj.data.attributes.new(ATTRIBUTE, 'BOOLEAN', 'FACE')
        modifier = None
        try:
            attribute.data.foreach_set('value', selected)
            modifier = obj.modifiers.new(MODIFIER, 'NODES')
            modifier.node_group = node_group(control_sha)
            result = status(scene, obj, control_sha, current, selected, kept)
            if not result['passed']:
                detach(obj, modifier, attribute)
            return result
        except Exception:
            detach(obj, modifier, attribute)
            raise
    except (OSError, ValueError, RuntimeError) as error:
        return {'passed': False, 'reason': str(error)}


def review(scene):
    try:
        return status(scene, *prepared(scene))
    except (OSError, ValueError, RuntimeError) as error:
        return {'passed': False, 'reason': str(error)}


def revert(scene):
    try:
        obj, control_sha, current, _, _ = prepared(scene)
        modifier = obj.modifiers.get(MODIFIER)
        attribute = obj.data.attributes.get(ATTRIBUTE)
        owned = modifier and modifier.node_group and modifier.node_group.get(OWNER) == control_sha
        if not modifier and not attribute:
            return {'passed': True, 'removed': False, 'original_faces': len(current)}
        if not owned or not attribute:
            raise ValueError('The scene does not contain a complete owned 162 filter')
        detach(obj, modifier, attribute)
        scene.view_layers[0].update()
        visible = surface_keys(obj.evaluated_get(scene.view_layers[0].depsgraph))
        return {'passed': Counter(visible) == Counter(current), 'removed': True,
                'original_faces': len(visible), 'original_mesh_sha256': mesh_signature(visible)}
    except (OSError, ValueError, RuntimeError) as error:
        return {'passed': False, 'reason': str(error)}
