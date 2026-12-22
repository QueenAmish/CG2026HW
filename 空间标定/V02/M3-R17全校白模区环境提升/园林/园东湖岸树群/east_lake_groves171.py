"""Reversible East Lake tree and large-shrub cohorts on the current signed soil."""

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
ROOT = GARDEN.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(GARDEN / '乔木实景质感'), str(GARDEN / '西区餐厅林缘')]


GROUP = 'R17.1 · 园东湖岸上木与灌团 R3'
TAG = 'r171_east_pond_cohort_stamp'
PLAN = HERE / '园东湖上木落位R3.json'
LIBRARY = HERE / 'R17.1园东湖岸树群R3.blend'
RECEIPT = HERE / '园东湖上木原型指纹R3.json'
TREES = GARDEN / '乔木实景质感/R17.1乔木独立原型.blend'
PALMS = GARDEN / '北湖标志群落/北湖标志群落_园林环境R3.blend'
SOURCES = {TREES: '0a261e26e2ebaf35b0bc86788d6f11659ef45f7f6b7b1d34723e3fac19856730',
           PALMS: 'dcc3e50c35b55519157365ccb631c96db41feb73a8a00bd119a0345329a74b81'}
TIERS = ('near', 'middle', 'context')
SOIL_OBJECTS = ('CAMPUS/TERRAIN/1/-1/0', 'CAMPUS/TERRAIN/2/-1/0')
SOIL_NAMES = ('E+01 N-01 · 接地与绿地', 'E+02 N-01 · 接地与绿地')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, record):
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def group_in(scene):
    tags = {g for g in scene.collection.children_recursive if g.get(TAG)}
    if len(tags) > 1:
        raise ValueError('More than one East Lake upper planting layer is active')
    return next(iter(tags), None)


def support_id(obj):
    possible = (obj.get('feature_id'), obj.get('component_id'), obj.get('stable_id'))
    key = next((p for p in possible if p in SOIL_OBJECTS), None)
    if key is not None:
        return key
    return next((p for name, p in zip(SOIL_NAMES, SOIL_OBJECTS) if obj.name.startswith(name)), None)


def apply(scene):
    active = group_in(scene)
    signature = sha(PLAN)
    stamp = read(RECEIPT)
    if active and active.get(TAG) == signature:
        return {'passed': True, 'reused': True, 'total': stamp['total']}
    if active and active.name not in scene.collection.children:
        return {'passed': False, 'reason': 'The older East Lake grove must be detached at its writable stage'}
    if not all(key in {support_id(obj) for obj in scene.objects if obj.type == 'MESH'} for key in SOIL_OBJECTS):
        return {'passed': False, 'reason': 'The retained East Lake soil meshes are not present in the environment'}
    if stamp['sha256'] != sha(LIBRARY) or stamp['plan_sha256'] != signature:
        return {'passed': False, 'reason': 'The East Lake placement plan and native library receipts do not match'}
    chosen = bpy.data.collections.get(GROUP)
    if not chosen:
        with bpy.data.libraries.load(str(LIBRARY), link=False) as (available, appended):
            if GROUP not in available.collections:
                raise ValueError('The signed East Lake collection is unavailable')
            appended.collections = [GROUP]
        chosen = appended.collections[0]
    if not chosen or chosen.get(TAG) != signature or chosen.library:
        return {'passed': False, 'reason': 'The East Lake collection must be the signed editable local group'}
    scene.collection.children.link(chosen)
    if active:
        scene.collection.children.unlink(active)
    scene.view_layers[0].update()
    return {'passed': True, 'reused': False, 'replaced': bool(active), 'total': stamp['total'], 'by_plant_group': stamp['by_plant_group']}


def revert(scene):
    active = group_in(scene)
    if not active:
        return {'passed': True, 'removed': False}
    if active.name not in scene.collection.children:
        return {'passed': False, 'reason': 'Detach at the writable East Lake environment stage'}
    scene.collection.children.unlink(active)
    return {'passed': True, 'removed': True}


def names(tree_forms):
    return {TREES: [f'R17.1 · 乔木 · {name} · {tier} · 共享树组' for name in tree_forms for tier in TIERS],
            PALMS: [f'R17 · 北湖标志群落 · tall_palm · {tier}' for tier in TIERS]}


def native_graph(label, banks, split=(26., 83.)):
    from garden_instances_r17 import link_attribute

    tree = bpy.data.node_groups.new('R17.1 · 园东湖 · ' + label, 'GeometryNodeTree')
    for direction in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(name='Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    nodes, connect = tree.nodes, tree.links.new
    start = nodes.new('NodeGroupInput'); start.location = (-770., 460.)
    end = nodes.new('NodeGroupOutput'); end.location = (715., 460.)
    collect = nodes.new('GeometryNodeJoinGeometry'); collect.location = (520., 460.)
    connect(collect.outputs[0], end.inputs[0])
    if len(banks) > 1:
        eye = nodes.new('GeometryNodeInputActiveCamera'); eye.location = (-760., -55.)
        observed = nodes.new('GeometryNodeObjectInfo'); observed.transform_space = 'RELATIVE'; observed.location = (-565., -55.)
        connect(eye.outputs[0], observed.inputs['Object'])
        position = nodes.new('GeometryNodeInputPosition'); position.location = (-770., -245.)
        distance = nodes.new('ShaderNodeVectorMath'); distance.operation = 'DISTANCE'; distance.location = (-355., -70.)
        connect(position.outputs[0], distance.inputs[0]); connect(observed.outputs['Location'], distance.inputs[1])
        gates = []
        for i, (op, cutoff) in enumerate((('LESS_THAN', split[0]), ('GREATER_EQUAL', split[0]),
                                         ('LESS_THAN', split[1]), ('GREATER_EQUAL', split[1]))):
            gate = nodes.new('FunctionNodeCompare'); gate.operation = op; gate.data_type = 'FLOAT'
            gate.location = (-180., -35. - i * 143.)
            connect(distance.outputs['Value'], gate.inputs[0]); gate.inputs[1].default_value = cutoff
            gates.append(gate.outputs['Result'])
        between = nodes.new('FunctionNodeBooleanMath'); between.operation = 'AND'; between.location = (23., -150.)
        connect(gates[1], between.inputs[0]); connect(gates[2], between.inputs[1])
        native_layer = (gates[0], between.outputs[0], gates[3])
    else:
        native_layer = (None,)
    placed = []
    for i, (collection, choice) in enumerate(zip(banks, native_layer)):
        bank = nodes.new('GeometryNodeCollectionInfo'); bank.location = (-405., 430. - i * 191.)
        bank.inputs['Collection'].default_value = collection
        bank.inputs['Separate Children'].default_value = True
        bank.inputs['Reset Children'].default_value = True
        instance = nodes.new('GeometryNodeInstanceOnPoints'); instance.location = (297., 460. - i * 210.)
        instance.inputs['Pick Instance'].default_value = True
        connect(start.outputs[0], instance.inputs['Points']); connect(bank.outputs['Instances'], instance.inputs['Instance'])
        if choice is not None:
            connect(choice, instance.inputs['Selection'])
        connect(instance.outputs['Instances'], collect.inputs[0]); placed.append(instance)
    for field, type, target in (('plant_variant', 'INT', 'Instance Index'), ('plant_scale', 'FLOAT_VECTOR', 'Scale'),
                                ('plant_rotation', 'FLOAT_VECTOR', 'Rotation')):
        link_attribute(tree, field, type, [obj.inputs[target] for obj in placed])
    tree['r171_east_actual_native_instances'] = True
    tree['tiers'] = len(banks)
    return tree


def make_points(parent, key, rows, graph, nominal):
    title = 'R17.1 · 园东湖 · ' + key
    data = bpy.data.meshes.new(title)
    data.from_pydata([(*r['xy_ground_m'], r['ground_z_m'] - .006) for r in rows], [], [])
    radius, sky = nominal
    values = {'plant_variant': [r['variant'] for r in rows],
              'plant_scale': [(r['crown_radius_m'] / radius,
                               r['crown_radius_m'] * r['relative_crown_cross_fraction'] / radius,
                               r['height_estimate_m'] / sky) for r in rows],
              'plant_rotation': [(0., 0., r['yaw_rad']) for r in rows]}
    for key, parts in values.items():
        scalar = key == 'plant_variant'
        data.attributes.new(key, 'INT' if scalar else 'FLOAT_VECTOR', 'POINT').data.foreach_set(
            'value' if scalar else 'vector', np.asarray(parts, dtype=np.int32 if scalar else np.float32).ravel())
    data.update()
    obj = bpy.data.objects.new(title, data)
    obj['r171_east_spawn_ids'] = [r['id'] for r in rows]
    obj['r171_east_spawn_kind'] = rows[0]['group']
    obj.modifiers.new('原生相机距离与共享实叶', 'NODES').node_group = graph
    parent.objects.link(obj)


def shrub_bank():
    from west_dining171 import shrub_asset

    group = bpy.data.collections.new('R17.1 · 园东湖 · 大灌实叶')
    for i in range(4):
        style = 'lake_rounded' if i % 2 else 'wood_edge'
        base = shrub_asset(style, i % 3)
        xdim, zdim = base['r171_w01_dimensions']
        obj = bpy.data.objects.new(f'东湖灌团 {i:02d}', None)
        obj.instance_type = 'COLLECTION'
        obj.instance_collection = base
        # The per-variant factor is applied to that variant's emitters, so Reset Children can stay native.
        obj['r171_east_dimensions'] = [xdim, zdim]
        group.objects.link(obj)
    return group


def build():
    plan = read(PLAN)
    forms = sorted({r['crown_type'] for r in plan['planting'] if r['group'] == 'tree'})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 2
    dependencies = {}
    for source, bank_names in names(forms).items():
        if sha(source) != SOURCES[source]:
            raise ValueError(f'The reused native tree archive changed: {source.name}')
        with bpy.data.libraries.load(str(source), link=False) as (catalog, appended):
            missing = set(bank_names) - set(catalog.collections)
            if missing:
                raise ValueError(('Missing signed native tree banks', sorted(missing)))
            appended.collections = list(bank_names)
        dependencies.update(zip(bank_names, appended.collections))
    main = bpy.data.collections.new(GROUP)
    main[TAG] = sha(PLAN)
    totals = Counter()
    for name in forms:
        prefix = f'R17.1 · 乔木 · {name} · '
        library = [dependencies[prefix + t + ' · 共享树组'] for t in TIERS]
        points = [r for r in plan['planting'] if r['crown_type'] == name]
        make_points(main, name, points, native_graph(name, library), (4., 10.))
        totals['tree'] += len(points)
    palms = [r for r in plan['planting'] if r['group'] == 'palm']
    palm_col = [dependencies[f'R17 · 北湖标志群落 · tall_palm · {t}'] for t in TIERS]
    make_points(main, '两处羽状棕榈', palms, native_graph('羽叶分层', palm_col, (44., 142.)), (4.72, 16.))
    totals['palm'] += len(palms)
    shrub_col = shrub_bank()
    shrub_shapes = sorted(shrub_col.objects, key=lambda obj: obj.name)
    shrub_graph = native_graph('低于树冠的实叶灌团', [shrub_col])
    for i, stock in enumerate(shrub_shapes):
        shrubby = [r for r in plan['planting'] if r['group'] == 'shrub' and r['variant'] == i]
        if shrubby:
            make_points(main, '较大灌层 %02d' % (i + 1), shrubby, shrub_graph, tuple(stock['r171_east_dimensions']))
            totals['shrub'] += len(shrubby)
    if any(img.source == 'FILE' and img.users and not img.packed_file for img in bpy.data.images):
        raise ValueError('Native grove asset contains an unpacked material texture')
    bpy.data.libraries.write(str(LIBRARY), {main}, fake_user=True, compress=True)
    signature = {'file': LIBRARY.name, 'sha256': sha(LIBRARY), 'bytes': LIBRARY.stat().st_size, 'plan_sha256': sha(PLAN),
                 'total': sum(totals.values()), 'by_plant_group': dict(totals), 'rooted_source_sha256': plan['source_scene_sha256'],
                 'packed_prototype_archive_sha256': {p.name: h for p, h in SOURCES.items()}}
    write(RECEIPT, signature)
    print('EAST LAKE GROVES', signature, flush=True)


def points(obj):
    coords = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get('co', coords.ravel())
    matrix = np.asarray(obj.matrix_world, dtype=float)
    return coords @ matrix[:3, :3].T + matrix[:3, 3]


def live_soil(scene):
    trees = {}
    for obj in scene.objects:
        ident = support_id(obj)
        if obj.type != 'MESH' or ident is None:
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        world = points(obj)
        faces = [tuple(t.vertices) for t in mesh.loop_triangles]
        tree = BVHTree.FromPolygons(world.tolist(), faces, all_triangles=True)
        trees[ident] = tree, np.array([int(t.polygon_index) for t in mesh.loop_triangles]), obj
    return trees


def review(scene):
    col = group_in(scene)
    if not col or col.get(TAG) != sha(PLAN):
        return {'passed': False, 'reason': 'The signed East Lake upper vegetation layer is absent'}
    scene.view_layers[0].update()
    supports = live_soil(scene)
    plan = {r['id']: r for r in read(PLAN)['planting']}
    counts, issues = Counter(), []
    worst, checked = 0., set()
    for obj in col.objects:
        if obj.type != 'MESH' or not obj.get('r171_east_spawn_ids'):
            continue
        graph = obj.modifiers[0].node_group if len(obj.modifiers) else None
        if not graph or not graph.get('r171_east_actual_native_instances') or graph.library != obj.library:
            issues.append([obj.name, 'native active-camera instance graph missing'])
        for identity, xyz in zip(obj['r171_east_spawn_ids'], points(obj)):
            row = plan.get(identity)
            if identity in checked or row is None:
                issues.append([identity, 'duplicate or unplanned grove anchor'])
                continue
            expected = np.asarray([*row['xy_ground_m'], row['ground_z_m'] - .006])
            diff = float(np.linalg.norm(xyz - expected))
            if diff > .0001 or row['contact_object'] not in supports:
                issues.append([identity, 'saved anchor or actual support object differs', diff])
                continue
            as_mesh, polys, obj_source = supports[row['contact_object']]
            found, _, face, _ = as_mesh.ray_cast((*row['xy_ground_m'], row['ground_z_m'] + .40), (0., 0., -1.), .9)
            if found is None or abs(found.z - row['ground_z_m']) > .025:
                issues.append([identity, 'soil surface moved', None if found is None else found.z])
                continue
            material = obj_source.material_slots[obj_source.data.polygons[polys[face]].material_index].material
            if material is None or not any(k in material.name for k in ('校园土草过渡', '草坪和绿地', '湿土', '加宽泥肩')):
                issues.append([identity, 'source vegetation soil replaced by hard or water surface', material.name if material else None])
                continue
            worst = max(worst, abs(found.z - row['ground_z_m']))
            counts[row['group']] += 1
            checked.add(identity)
    return {'passed': not issues and set(plan) == checked, 'issues': issues, 'total': len(checked),
            'by_plant_group': dict(counts), 'largest_vertical_support_delta_m': worst,
            'contact_metre_standard': 'V01 local', 'old_sward_and_tree_hosts': 'not modified by this add-on'}


if __name__ == '__main__':
    build()
