"""Install and independently verify the measured attachment of R17's northern landmark groves."""

from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / '北湖标志群落'
WHITE = ROOT / '预审/北湖接合白模.blend'
GARDEN = 'R17 · 全校园林'
COLLECTION = 'R17 · 北湖及岭南松园湖标志群落'
REPORT_KEY = 'r17_landmark_planting'
MASK = 'r17_landmark_omit'
MASK_NODE = 'R17 · 按保存脚点裁去北湖旧植被'
MODEL_LIMIT = 800000
SHAPE_REVISION = 3
sys.path.insert(0, str(HERE))
from garden_instances_r17 import native_view, root_batches, seed_for, tree_batch
from north_plants_r17 import palm_library, shore_stock
from survey_candidates import cast, classification, source_grid
from survey_north_landmarks_r17 import MASK_PATH, archived_soil_at_root, contains, geographic_shapes, revised_components


def file_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def soil_plan():
    plan = OUT / '北湖树位与岸边低植依据.json'
    proof = OUT / '北湖落位与旧植被修整.json.gz'
    with gzip.open(proof, 'rt', encoding='utf-8') as stream:
        result = json.load(stream)
    if (not result.get('passed') or result['support_blend_sha256'] != file_hash(WHITE)
            or result['plan_sha256'] != file_hash(plan) or result.get('planting_mask_sha256') != file_hash(MASK_PATH)):
        raise ValueError('The northern planting receipt does not match the published bank or the planting plan.')
    return result, file_hash(proof)


def group(parent, label):
    new = bpy.data.collections.new(label)
    parent.children.link(new)
    return new


def token(x, y):
    return round(float(x), 4), round(float(y), 4)


def rotation(n, heading):
    up = Vector((0., 0., 1.))
    return tuple((up.rotation_difference(Vector(n)) @ Quaternion(up, heading)).to_euler())


def attribute(mesh, name, shape, values):
    stored = mesh.attributes.get(name) or mesh.attributes.new(name, shape, 'POINT')
    slots = 'vector' if shape == 'FLOAT_VECTOR' else 'value'
    stored.data.foreach_set(slots, np.asarray(values).ravel())
    return stored


def emitter(parent, label, positions, variants, rotations, scales, mask, role):
    geometry = bpy.data.meshes.new(label)
    geometry.from_pydata(positions.tolist(), [], [])
    attribute(geometry, 'landmark_variant', 'INT', np.asarray(variants, dtype=np.int32))
    attribute(geometry, 'landmark_angles', 'FLOAT_VECTOR', np.asarray(rotations, dtype=np.float32))
    attribute(geometry, 'landmark_size', 'FLOAT_VECTOR', np.asarray(scales, dtype=np.float32))
    attribute(geometry, 'landmark_infill', 'BOOLEAN', np.asarray(mask, dtype=bool))
    geometry.update()
    obj = bpy.data.objects.new(label, geometry)
    obj['r17_north_role'] = role
    parent.objects.link(obj)
    return obj


def read_attr(nodes, key, dtype):
    result = nodes.new('GeometryNodeInputNamedAttribute')
    result.data_type = dtype
    result.inputs['Name'].default_value = key
    return result.outputs['Attribute']


def primitive_foreground_stock(kind, detailed):
    tier = 'near' if detailed else 'outer'
    name = f'R17 · 北湖林下 {kind} · {tier}'
    if assets := bpy.data.collections.get(name):
        return assets
    assets = bpy.data.collections.new(name)
    for j in range(2):
        mesh = shore_stock(kind, j, detailed)
        assets.objects.link(bpy.data.objects.new(mesh.name, mesh))
    return assets


def native_layers(name, camera, parts, *, understory=False):
    tree = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    tree['r17_north_camera_layers'] = True
    for mode in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(name='Geometry', socket_type='NodeSocketGeometry', in_out=mode)
    nodes, link = tree.nodes, tree.links.new
    source = nodes.new('NodeGroupInput')
    output = nodes.new('NodeGroupOutput')
    together = nodes.new('GeometryNodeJoinGeometry')
    link(together.outputs[0], output.inputs[0])
    scene_camera = native_view(tree, camera)
    local = nodes.new('GeometryNodeInputPosition')
    distance = nodes.new('ShaderNodeVectorMath')
    distance.operation = 'DISTANCE'
    link(local.outputs['Position'], distance.inputs[0])
    link(scene_camera.outputs['Location'], distance.inputs[1])
    version = read_attr(nodes, 'landmark_variant', 'INT')
    size = read_attr(nodes, 'landmark_size', 'FLOAT_VECTOR')
    euler = nodes.new('FunctionNodeEulerToRotation')
    link(read_attr(nodes, 'landmark_angles', 'FLOAT_VECTOR'), euler.inputs[0])
    inside = read_attr(nodes, 'landmark_infill', 'BOOLEAN') if understory else None

    def test(minimum, maximum, infill):
        joints = []
        for cut, mode in ((minimum, 'GREATER_EQUAL'), (maximum, 'LESS_THAN')):
            if cut is None:
                continue
            node = nodes.new('FunctionNodeCompare')
            node.data_type = 'FLOAT'
            node.operation = mode
            node.inputs[1].default_value = cut
            link(distance.outputs['Value'], node.inputs[0])
            joints.append(node.outputs[0])
        if infill:
            joints.append(inside)
        if not joints:
            return None
        result = joints[0]
        for item in joints[1:]:
            both = nodes.new('FunctionNodeBooleanMath')
            both.operation = 'AND'
            link(result, both.inputs[0])
            link(item, both.inputs[1])
            result = both.outputs[0]
        return result

    for data, minimum, maximum, infill, factor in parts:
        ref = nodes.new('GeometryNodeCollectionInfo')
        ref.inputs['Collection'].default_value = data
        ref.inputs['Separate Children'].default_value = True
        ref.inputs['Reset Children'].default_value = True
        node = nodes.new('GeometryNodeInstanceOnPoints')
        node.inputs['Pick Instance'].default_value = True
        for output_pin, input_name in ((version, 'Instance Index'), (euler.outputs[0], 'Rotation'),
                                       (ref.outputs['Instances'], 'Instance'), (source.outputs[0], 'Points')):
            link(output_pin, node.inputs[input_name])
        if factor != 1.:
            scale = nodes.new('ShaderNodeVectorMath')
            scale.operation = 'MULTIPLY'
            scale.inputs[1].default_value = (factor, factor, min(1.10, factor))
            link(size, scale.inputs[0])
            link(scale.outputs['Vector'], node.inputs['Scale'])
        else:
            link(size, node.inputs['Scale'])
        picked = test(minimum, maximum, infill)
        if picked is not None:
            link(picked, node.inputs['Selection'])
        link(node.outputs[0], together.inputs[0])
    return tree


def palm_batches(parent, rows, camera):
    result = []
    for role in ('tall_palm', 'low_palm', 'fan_palm'):
        items = [r for r in rows if r['role'] == role]
        if not items:
            continue
        dimensions = {'tall_palm': (16., 4.72), 'low_palm': (2.48, 1.72), 'fan_palm': (3.44, 1.76)}
        h, span = dimensions[role]
        poses = []
        for row in items:
            k = seed_for(row['id'])
            rx, ry = row['radii_m']
            incline = (0., 0.)
            if role == 'tall_palm':
                spread = max(3., rx, ry)
                rx, ry = spread, max(spread * .94, ry)
                incline = (math.radians((((k >> 8) % 31) / 30. - .50) * 3.0),
                           math.radians((((k >> 15) % 43) / 42. - .50) * 3.7))
            variants = 4 if role == 'tall_palm' else 2
            poses.append((k % variants, (*incline, row['yaw_rad'] + (k % 103 / 103. - .5) * .31),
                          (rx / span, ry / span, row['height_m'] / h)))
        name = f'R17 北湖 · {role} · {len(poses)} 株'
        obj = emitter(parent, name, np.asarray([r['xyz_m'] for r in items]), [x[0] for x in poses],
                      [x[1] for x in poses], [x[2] for x in poses], [False] * len(items), 'palms')
        obj['r17_north_ids'] = [r['id'] for r in items]
        high, medium = (43., 142.) if role == 'tall_palm' else (22., 67.)
        layers = [(palm_library(role, 'near'), None, high, False, 1.0),
                  (palm_library(role, 'middle'), high, medium, False, 1.0),
                  (palm_library(role, 'context'), medium, None, False, 1.0)]
        obj.modifiers.new('以 Blender 当前相机分配羽片', 'NODES').node_group = native_layers(name, camera, layers)
        result.append(obj)
    return result


def low_beds(parent, rows, camera):
    result = []
    for kind in ('runners', 'forb', 'shrub'):
        samples = [r for r in rows if r['kind'] == kind]
        if not samples:
            continue
        twists = [rotation(r['normal_xyz'], r['bearing']) for r in samples]
        sizes = [(r['scale'], r['scale'] * .93, r['scale']) for r in samples]
        keep = [kind == 'shrub' or seed_for(r['source_id']) % 3 != 0 for r in samples]
        title = f'R17 北湖 · 连续根际低植 · {kind}'
        obj = emitter(parent, title, np.asarray([r['xyz_m'] for r in samples]), [r['variant'] % 2 for r in samples],
                      twists, sizes, keep, 'shore_planting')
        close = primitive_foreground_stock(kind, True)
        far = primitive_foreground_stock(kind, False)
        layers = [(close, None, 21., False, 1.), (far, 21., 48., False, .97),
                  (far, 48., None, True, 1.03 if kind == 'shrub' else 1.21)]
        obj.modifiers.new('近处实叶和两岸连续远层', 'NODES').node_group = native_layers(title, camera, layers, understory=True)
        obj['r17_north_lower_count'] = len(samples)
        result.append(obj)
    return result


def mask_group():
    if g := bpy.data.node_groups.get(MASK_NODE):
        return g
    g = bpy.data.node_groups.new(MASK_NODE, 'GeometryNodeTree')
    for mode in ('INPUT', 'OUTPUT'):
        g.interface.new_socket(name='Geometry', socket_type='NodeSocketGeometry', in_out=mode)
    nodes, link = g.nodes, g.links.new
    origin = nodes.new('NodeGroupInput')
    target = nodes.new('NodeGroupOutput')
    clear = nodes.new('GeometryNodeDeleteGeometry')
    clear.domain = 'POINT'
    link(origin.outputs[0], clear.inputs['Geometry'])
    link(read_attr(nodes, MASK, 'BOOLEAN'), clear.inputs['Selection'])
    link(clear.outputs[0], target.inputs[0])
    return g


def install_mask(obj, exposed):
    if not exposed.any():
        return 0
    attribute(obj.data, MASK, 'BOOLEAN', exposed)
    mod = obj.modifiers.new('北湖新水岸的旧植被裁口', 'NODES')
    mod.node_group = mask_group()
    if len(obj.modifiers) > 1:
        obj.modifiers.move(len(obj.modifiers) - 1, 0)
    return int(exposed.sum())


def mask_before_instances(obj, target):
    point_mask_nodes = {'NodeGroupInput', 'NodeGroupOutput', 'GeometryNodeDeleteGeometry', 'GeometryNodeInputNamedAttribute'}
    for modifier in obj.modifiers:
        if not modifier.show_viewport and not modifier.show_render:
            continue
        tree = modifier.node_group if modifier.type == 'NODES' else None
        if tree is None:
            return False
        if tree.name == target:
            return modifier.show_viewport and modifier.show_render
        if any(node.bl_idname not in point_mask_nodes for node in tree.nodes):
            return False
        if not any(node.bl_idname == 'GeometryNodeDeleteGeometry' and node.domain == 'POINT' for node in tree.nodes):
            return False
    return False


def revise_tree_points(obj, changes, visited):
    values = obj.data.vertices
    inverse = obj.matrix_world.inverted()
    ids = obj.get('r17_tree_ids', ())
    exposed = np.zeros(len(values), dtype=bool)
    for i, key in enumerate(ids):
        if key not in changes:
            continue
        record = changes[key]
        visited.add(key)
        if record['action'] == 'hide':
            exposed[i] = True
        else:
            values[i].co = inverse @ Vector(record['xyz_m'])
    obj.data.update()
    return install_mask(obj, exposed)


def reseat_anchor(obj, xyz):
    pose = obj.matrix_world.copy()
    pose.translation = Vector(xyz)
    obj.matrix_world = pose


def revise_individual_tree(obj, changes, visited):
    key = obj.get('r17_tree_id')
    if key not in changes:
        return 0
    visited.add(key)
    change = changes[key]
    if change['action'] == 'hide':
        obj.hide_render = True
        obj.hide_viewport = True
        return 1
    reseat_anchor(obj, change['xyz_m'])
    return 0


def revise_support_roots(obj, changes):
    exposed = np.zeros(len(obj.data.vertices), dtype=bool)
    old = json.loads(obj['r17_root_support_controls'])
    beginning = 0
    clipped = 0
    for root in old:
        cursor = root['tip_ring_start'] + root['tip_ring_vertices']
        if root['tree'] in changes:
            exposed[beginning:cursor] = True
            clipped += 1
        beginning = cursor
    install_mask(obj, exposed)
    return clipped


def revise_herbs(obj, changes, visited):
    exposed = np.zeros(len(obj.data.vertices), dtype=bool)
    world = obj.matrix_world
    inverse = world.inverted()
    tilt = obj.data.attributes.get('ground_rotation')
    for v in obj.data.vertices:
        p = world @ v.co
        identifier = token(p.x, p.y)
        record = changes.get(identifier)
        if record is None:
            continue
        visited.add(identifier)
        if record['action'] == 'hide':
            exposed[v.index] = True
        else:
            p.z = record['z']
            v.co = inverse @ p
            if tilt:
                tilt.data[v.index].vector = rotation(record['normal'], record['yaw'])
    obj.data.update()
    return install_mask(obj, exposed)


def checked_old_repairs(base, plan):
    expected_trees = {r['id']: r for r in plan['old_tree_changes']}
    expected_ground = {token(*r['xy']): r for r in plan['old_ground_changes']}
    seen_trees, seen_ground = set(), set()
    counters = Counter()
    issues = []
    for obj in base.all_objects:
        role = obj.get('r17_garden_role')
        if role == 'hero_tree_instance':
            key = obj.get('r17_tree_id')
            if key in expected_trees:
                seen_trees.add(key)
                row = expected_trees[key]
                hidden = obj.hide_viewport and obj.hide_render
                if row['action'] == 'hide':
                    counters['old_individual_trees'] += int(hidden)
                    if not hidden:
                        issues.append({'id': key, 'reason': 'superseded_individual_tree_still_visible'})
                else:
                    distance = (obj.matrix_world.translation - Vector(row['xyz_m'])).length
                    if obj.hide_render or obj.hide_viewport or distance > .01:
                        issues.append({'id': key, 'reason': 'individual_tree_reseating_error', 'position_error_m': distance})
            continue
        if obj.type != 'MESH' or role not in {'tree_point_instances', 'ground_point_instances', 'seated_wood_roots'}:
            continue
        world = obj.matrix_world
        mask = obj.data.attributes.get(MASK)
        flags = np.zeros(len(obj.data.vertices), dtype=bool)
        if mask:
            mask.data.foreach_get('value', flags)
            if not mask_before_instances(obj, MASK_NODE):
                issues.append({'object': obj.name, 'reason': 'saved_visibility_filter_missing_before_instancing'})
        if role == 'seated_wood_roots':
            start = 0
            for row in json.loads(obj['r17_root_support_controls']):
                end = row['tip_ring_start'] + row['tip_ring_vertices']
                segment = flags[start:end]
                expected = row['tree'] in expected_trees
                if (expected and not segment.all()) or (not expected and segment.any()):
                    issues.append({'id': row['tree'], 'reason': 'old_root_visibility_mismatch'})
                counters['old_root_spurs'] += int(expected and segment.all())
                start = end
            continue
        trees = role == 'tree_point_instances'
        if trees:
            counters['old_tree_points'] += int(flags.sum())
            probes = zip(obj.get('r17_tree_ids', ()), obj.data.vertices)
        else:
            counters['old_ground_points'] += int(flags.sum())
            world_points = (world @ v.co for v in obj.data.vertices)
            probes = zip((token(p.x, p.y) for p in world_points), obj.data.vertices)
        expected, seen = (expected_trees, seen_trees) if trees else (expected_ground, seen_ground)
        for key, vert in probes:
            if key not in expected:
                if flags[vert.index]:
                    issues.append({'id': key, 'reason': 'unexpected_old_point_removed'})
                continue
            seen.add(key)
            row = expected[key]
            if row['action'] == 'hide':
                if not flags[vert.index]:
                    issues.append({'id': key, 'reason': 'old_point_still_visible'})
                continue
            p = world @ vert.co
            err = (p - Vector(row['xyz_m'])).length if trees else abs(p.z - row['z'])
            if flags[vert.index] or err > .01:
                issues.append({'id': key, 'reason': 'old_point_reseating_error', 'position_error_m': err})
    absent = {'tree': sorted(set(expected_trees) - seen_trees), 'ground_count': len(set(expected_ground) - seen_ground)}
    return counters, issues, absent


def configure_views(scene, source):
    table = json.loads((OUT / '北湖树位与岸边低植依据.json').read_text(encoding='utf-8'))
    refs = table['registrations']['gate_axis']
    collection = group(source, '北湖树冠、根际和门轴检查')
    frames = [
        ('F01', '北湖双列望牌坊', refs['eye_xyz'], refs['aim_xyz'], refs['lens_36mm_sensor_mm']),
        ('F02', '西岸学人馆透见与矮棕', (122.8, 510.5, 5.60), (124.3, 544.3, 5.44), 37.),
        ('F03', '东岸阵列透过树脚看北端', (176.2, 536.6, 4.78), (188.9, 607.7, 4.55), 37.),
        ('N08', '学人馆门坪与岸边植床', (143., 570., 6.1), (108., 573., 6.94), 27.),
        ('LNG', '岭南堂南庭六株棕榈', (120.7, 349.0, 14.87), (125.6, 378., 14.51), 32.),
        ('SWG', '松园湖西南老树林缘', (226.8, 343.2, 11.15), (251.8, 356.2, 11.0), 35.),
    ]
    supports = source_grid(scene)
    deps = bpy.context.evaluated_depsgraph_get()
    for code, title, eye, aim, lens in frames:
        hit = None if code in {'F01', 'N08'} else cast(*eye, supports, deps)
        if hit and hit.get('saved_surface_kind') not in {'water', 'lake'}:
            eye = (*eye[:2], hit['z_m'] + 1.58)
        cam = bpy.data.cameras.new('R17 北湖 · ' + code + ' · ' + title)
        cam.lens = lens
        cam.sensor_width = 36.
        cam.sensor_fit = 'HORIZONTAL'
        cam.clip_start = .045
        cam.clip_end = 1900.
        obj = bpy.data.objects.new(cam.name, cam)
        collection.objects.link(obj)
        obj.location = eye
        obj.rotation_euler = (Vector(aim) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
        obj['r17_north_view'] = code
        obj['r17_view_evidence'] = {'F01': '校方同址 F01 配准', 'N08': '本轮白模门坪复验相机'}.get(
            code, '实景对应地物的独立复查候选')
        if hit:
            obj['r17_eye_support_id'] = hit['feature_id']


def broadleaf_batches(parent, trees, camera):
    grouped = defaultdict(list)
    for row in trees:
        if row['role'] in {'tall_palm', 'low_palm', 'fan_palm'}:
            continue
        grouped[(row['group'], row['role'])].append(row)
    for (subzone, source_form), rows in grouped.items():
        form = 'fig_forked' if source_form == 'fig_buttressed' else source_form
        adapted = [{**r, 'xy_z_m': r['xyz_m'], 'crown_radius_m': max(r['radii_m']), 'crown_offset_xy_m': (0., 0.),
                    'crown_sector_scales': [1.] * 12, 'original_rotation_rad': r['yaw_rad']} for r in rows]
        obj = tree_batch(parent, subzone, form, adapted, camera, 'adaptive')
        obj['r17_north_role'] = 'archived_broadleaf'
        obj['r17_north_ids'] = [r['id'] for r in rows]


def register_roots(parent, rows, prior_shapes):
    affected = []
    journal = {}
    for r in rows:
        if r['role'] != 'fig_buttressed' or not r.get('fans'):
            continue
        affected.append({**r, 'district': r['group'], 'visual_band': 'hero', 'form': r['role'],
                         'diameter_m': r['width_m'], 'xy_z_m': r['xyz_m']})
        journal[r['id']] = {'root_trials': r['fans']}
    for r in prior_shapes:
        if not r.get('fans') or not r.get('profile'):
            continue
        affected.append(r['profile'])
        journal[r['id']] = {'root_trials': r['fans']}
    count = 0
    for obj, anchors in root_batches(parent, affected, journal):
        obj['r17_north_role'] = 'root_spurs'
        obj['r17_root_support_controls'] = json.dumps(anchors, ensure_ascii=False, separators=(',', ':'))
        count += len(anchors)
    return count


def apply(scene):
    plan, finger = soil_plan()
    current = scene.get(REPORT_KEY)
    if current:
        report = json.loads(current)
        if report['receipt_sha256'] != finger or report.get('planting_shape_revision') != SHAPE_REVISION:
            raise ValueError('Current vegetation uses an earlier bank or shape revision. Reopen the authorized material base.')
        return report
    base = scene.collection.children.get(GARDEN)
    if base is None:
        raise ValueError('This is not the intact R17 garden and soil assembly.')
    boundaries = revised_components(scene)
    if set(boundaries) != set(plan['bank_components']):
        raise ValueError('The material scene does not have the same bank objects as the verified white model.')
    for key, row in boundaries.items():
        b = plan['bank_components'][key]
        if b['role'] != row['role'] or b['world_mesh_sha256'] != row['world_mesh_sha256']:
            raise ValueError(f'The material scene changes the saved world geometry for {key}.')
    camera = scene.camera
    if camera is None:
        raise ValueError('An existing scene camera is required for a portable LOD fallback.')
    snapshots = list(base.all_objects)
    prior_geometry = {m.name for m in bpy.data.meshes}
    changed_tree = {r['id']: r for r in plan['old_tree_changes']}
    changed_herb = {token(*r['xy']): r for r in plan['old_ground_changes']}
    seen_trees, seen_herbs = set(), set()
    clipped = Counter()
    for o in snapshots:
        role = o.get('r17_garden_role')
        if role == 'hero_tree_instance':
            clipped['old_individual_trees'] += revise_individual_tree(o, changed_tree, seen_trees)
        elif o.type != 'MESH':
            continue
        elif role == 'tree_point_instances':
            clipped['old_tree_points'] += revise_tree_points(o, changed_tree, seen_trees)
        elif role == 'ground_point_instances':
            clipped['old_ground_points'] += revise_herbs(o, changed_herb, seen_herbs)
        elif role == 'seated_wood_roots':
            clipped['old_root_spurs'] += revise_support_roots(o, changed_tree)
    intended_ids = {r['id'] for r in plan['trees']}
    exact = {}
    for o in list(scene.objects):
        key = str(o.get('component_id') or o.get('feature_id') or '')
        if key in intended_ids and not o.hide_render and not o.hide_viewport:
            if key in exact:
                raise ValueError(f'The source contains two rendered anchors for {key}')
            exact[key] = o
    right = group(scene.collection, COLLECTION)
    right['r17_landmarks_receipt'] = finger
    right['r17_landmark_y_limit_m'] = 640.
    moved = []
    placement = []
    for row in plan['trees']:
        anchor = exact.get(row['id'])
        if anchor is not None:
            reseat_anchor(anchor, row['xyz_m'])
            anchor['r17_landmark_reused'] = row['id']
            moved.append(row['id'])
        else:
            placement.append(row)
    palm_batches(group(right, '北湖与岭南庭院三种棕榈层'), placement, camera)
    broadleaf_batches(group(right, '北门两翼和保留老树'), placement, camera)
    low_beds(group(right, '北湖连续根际低灌和地被'), plan['ground'], camera)
    root_count = register_roots(group(right, '随支承的重点老树伏根'), placement, plan['old_tree_changes'])
    configure_views(scene, right)
    fresh_meshes = [mesh for mesh in bpy.data.meshes if mesh.name not in prior_geometry and mesh.users]
    stock = [mesh for mesh in fresh_meshes if mesh.name.startswith(('R17 · tall_palm', 'R17 · low_palm', 'R17 · fan_palm'))
             or mesh.name.startswith('R17 北湖 ·') and mesh.name.endswith((' · 实叶', ' · 连续远层'))]
    vertices = sum(len(mesh.vertices) for mesh in stock)
    total = sum(len(mesh.vertices) for mesh in fresh_meshes)
    if total > MODEL_LIMIT:
        raise ValueError(f'North Lake introduced {total} saved mesh vertices, above the agreed limit')
    result = dict(passed=True, state='installed_waiting_identical_saved_readback', receipt_sha256=finger,
                  planting_shape_revision=SHAPE_REVISION,
                  white_north_sha256=plan['support_blend_sha256'], adopted=dict(Counter(r['group'] for r in plan['trees'])),
                  original_landmark_ids_reseated=moved, installed_landmark_trees=len(placement), rooted_low_planting=len(plan['ground']),
                  required_holds=len(plan['plant_holds']), original_geometry_clipped=dict(clipped),
                  original_positions_seen={'tree': len(seen_trees), 'ground': len(seen_herbs)},
                  not_in_this_input={'tree': sorted(set(changed_tree) - seen_trees), 'ground': len(set(changed_herb) - seen_herbs)},
                  new_root_spurs=root_count, shared_new_prototype_vertices=vertices, shared_new_prototypes=len(stock),
                  added_mesh_vertices_including_roots_and_emitters=total)
    scene['r17_north_plants_status'] = 'landmark planting installed on the surveyed shoreline'
    scene[REPORT_KEY] = json.dumps(result, ensure_ascii=False)
    return result


def review(scene):
    raw = scene.get(REPORT_KEY)
    envelope = scene.collection.children.get(COLLECTION)
    if not raw or envelope is None:
        return {'passed': False, 'reason': 'Saved northern landmark collection or receipt absent'}
    receipt = json.loads(raw)
    plan, signature = soil_plan()
    if receipt['receipt_sha256'] != signature:
        return {'passed': False, 'reason': 'Saved northern landmark receipt differs from the authorized support'}
    missing = {}
    found = {}
    duplicates = set()
    grass = []
    material_group_names = set()
    samples = []
    spur_checks = []
    approach = geographic_shapes()['scholar_house_entry']
    approach_violations = []
    for obj in envelope.all_objects:
        role = obj.get('r17_north_role')
        if role in {'palms', 'archived_broadleaf'}:
            ids = list(obj.get('r17_north_ids', ()))
            if len(ids) != len(obj.data.vertices):
                return {'passed': False, 'reason': 'A tree point mesh has a mismatched set of stable tree IDs'}
            for key, v in zip(ids, obj.data.vertices):
                if key in found:
                    duplicates.add(key)
                found[key] = obj.matrix_world @ v.co
        elif role == 'shore_planting':
            grass.append(len(obj.data.vertices))
            n = len(obj.data.vertices)
            if n:
                points = np.array([(obj.matrix_world @ v.co)[:2] for v in obj.data.vertices])
                for i in np.flatnonzero(contains(points, approach)):
                    approach_violations.append({'object': obj.name, 'index': int(i)})
                for i in np.linspace(0, n - 1, min(n, 42), dtype=int):
                    samples.append((obj.name, int(i), obj.matrix_world @ obj.data.vertices[i].co))
        elif role == 'root_spurs':
            for row in json.loads(obj['r17_root_support_controls']):
                begin = row['tip_ring_start']
                size = row['tip_ring_vertices']
                centre = sum((obj.matrix_world @ obj.data.vertices[i].co for i in range(begin, begin + size)), Vector()) / size
                spur_checks.append((row, centre))
        if role in {'palms', 'shore_planting'}:
            node = obj.modifiers[0].node_group
            if node.get('r17_lod_source') != 'native_active_camera':
                return {'passed': False, 'reason': 'A grove uses a transient instead of saved native camera dependency'}
            material_group_names.add(node.name)
    for o in scene.objects:
        if key := o.get('r17_landmark_reused'):
            if key in found:
                duplicates.add(key)
            found[key] = o.matrix_world.translation
    deps = bpy.context.evaluated_depsgraph_get()
    grid = source_grid(scene)
    use = set(json.loads((HERE / 'layout_controls.json').read_text(encoding='utf-8'))['soft_terrain_codes'])
    stems, foliage, spurs = [], [], []
    tree_max = 0.
    for row in plan['trees']:
        key, p = row['id'], found.get(row['id'])
        if p is None:
            missing[key] = row['group']
            continue
        if p.y > 640.001:
            stems.append({'id': key, 'reason': 'scope_boundary_exceeded'})
            continue
        if contains([p[:2]], approach)[0]:
            approach_violations.append({'id': key})
        err = (p - Vector(row['xyz_m'])).length
        hit = cast(p.x, p.y, p.z, grid, deps)
        state = classification(hit, use, woody=True)
        if row.get('support_archive') and archived_soil_at_root(row, hit, p.x, p.y) == row['support_archive']:
            state = 'soil_candidate'
        if state != 'soil_candidate' or abs(hit['z_m'] - p.z) > .03 or err > .01:
            stems.append({'id': key, 'hit': hit, 'position_error_m': err, 'state': state})
        else:
            tree_max = max(tree_max, abs(hit['z_m'] - p.z))
    for name, index, p in samples:
        hit = cast(p.x, p.y, p.z, grid, deps)
        state = classification(hit, use)
        if state != 'soil_candidate' or abs(p.z + .0065 - hit['z_m']) > .03:
            foliage.append({'object': name, 'index': index, 'state': state, 'hit': hit})
    for row, actual_end in spur_checks:
        x, y, z = row['tip']
        hit = cast(x, y, z, grid, deps)
        state = classification(hit, use, woody=True)
        displacement = (actual_end - Vector(row['centreline_end'])).length
        if state != 'soil_candidate' or abs(z - hit['z_m']) > .03 or displacement > .017:
            spurs.append({'id': row['tree'], 'position': row['tip'], 'state': state, 'saved_displacement_m': displacement})
    counts = dict(Counter(r['group'] for r in plan['trees'] if r['id'] in found))
    lake_palm_counts = {k: counts.get(k, 0) for k in ('west_palms', 'east_palms', 'shore_low_palms')}
    base = scene.collection.children.get(GARDEN)
    clipped, shift_issues, old_missing = checked_old_repairs(base, plan)
    target = receipt['original_geometry_clipped']
    clips_match = all(target[k] == clipped[k] for k in target)
    external_images = sorted(img.name for img in bpy.data.images if img.users and img.source == 'FILE' and not img.packed_file)
    linked_libraries = [lib.filepath for lib in bpy.data.libraries if lib.users_id]
    passed = (not missing and not duplicates and not stems and not foliage and not spurs and len(found) == len(plan['trees'])
              and len(spur_checks) == receipt['new_root_spurs'] and not external_images and not approach_violations
              and sum(grass) == receipt['rooted_low_planting'] and clips_match
              and not shift_issues and not old_missing['tree'] and old_missing['ground_count'] == 0
              and all(lake_palm_counts.values()) and not linked_libraries)
    return dict(passed=passed, root_count=len(found), crown_groups=counts, lake_palms=lake_palm_counts,
                archived_group_counts=plan['source_group_counts'], held_groups=dict(Counter(r['group'] for r in plan['plant_holds'])),
                lower_cover_count=sum(grass), low_growth_support_samples=len(samples), stem_support_errors=stems,
                lower_cover_errors=foliage, missing=missing, duplicate_anchors=sorted(duplicates), max_stem_support_error_m=tree_max,
                new_root_spur_checks=len(spur_checks), root_spur_errors=spurs, external_texture_images=external_images,
                scholar_house_entry_encroachments=approach_violations,
                old_masks_restored=dict(clipped), old_masks_match=clips_match, known_holds=len(plan['plant_holds']),
                old_point_geometry_errors=shift_issues, missing_old_point_records=old_missing,
                native_camera_graphs=len(material_group_names), external_linked_libraries=len(linked_libraries),
                external_library_paths=linked_libraries, empty_append_records=len(bpy.data.libraries) - len(linked_libraries))


def main():
    from assemble_garden_stage_r17 import memory, pack_textures

    incoming = ROOT / '装配/北湖接入环境.blend'
    origin = Path(bpy.data.filepath).resolve()
    if not incoming.is_file() or origin != incoming.resolve():
        raise ValueError('Open the published 装配/北湖接入环境.blend for staged northern vegetation.')
    original = file_hash(origin)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    installed = apply(scene)
    packed = pack_textures()
    out = OUT / '北湖标志群落_园林环境R3.blend'
    staging = OUT / '北湖标志群落_园林环境R3_暂存.blend'
    if '--F01' in sys.argv:
        scene.camera = next(o for o in scene.objects if o.get('r17_north_view') == 'F01')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(staging), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(staging), load_ui=False, use_scripts=False)
    shape_before = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.node_groups))
    repeated = apply(bpy.context.scene)
    shape_after = (len(bpy.data.objects), len(bpy.data.meshes), len(bpy.data.node_groups))
    idempotent = repeated == installed and shape_before == shape_after
    result = review(bpy.context.scene)
    proof = OUT / '北湖标志群落R3保存回读.json'
    proof.write_text(json.dumps({'released': result['passed'] and idempotent, 'installed': installed, 'reopened': result,
                                 'input_sha256': original, 'saved_sha256': file_hash(staging),
                                 'packed_image_count': len(packed), 'process_memory': memory(),
                                 'reentrant_apply_identical': idempotent,
                                 'external_linked_libraries': len(bpy.data.libraries)},
                                ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if not result['passed'] or not idempotent or original != file_hash(origin):
        raise ValueError('Northern landmark staging remains outside the approved deliverable')
    staging.replace(out)
    print('North landmark garden saved and independently reopened:', result, flush=True)


if __name__ == '__main__':
    main()
