"""Independent lakeside shrubs, understory and seated root litter around building 609."""

from collections import Counter
import math
from pathlib import Path
import random
import sys

sys.dont_write_bytecode = True

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(GARDEN / '乔木实景质感'), str(GARDEN / '实体花池')]

from w01_source171 import face_rows, ground_name, read, sha, write


GROUP = 'R17.1 · 西区餐厅林缘'
LIBRARY = HERE / 'R17.1西区餐厅林缘.blend'
PLAN = HERE / '餐厅林缘种植定位.json'
LIB_REPORT = HERE / '林缘依赖指纹.json'
ROLE = 'r171_w01_role'
STAMP = 'r171_w01_plan_sha256'
COLLAR = 'R17.1 · 609根际落叶'
TAGS = {'herbs': 'R17.1 · 609林下落位', 'shrubs': 'R17.1 · 609灌层落位'}
SHRUB_FORMS = ('lake_rounded', 'wood_edge', 'road_low')


def read_plan():
    return read(PLAN)


def unique_scenes_collection(scene):
    related = {col for col in scene.collection.children_recursive if col.get(STAMP)}
    if len(related) > 1:
        raise ValueError('More than one 609 active planting package is present')
    return next(iter(related), None)


def apply(scene):
    record = read(LIB_REPORT)
    sign = sha(PLAN)
    present = unique_scenes_collection(scene)
    if present is not None:
        return {'passed': present.get(STAMP) == sign, 'reused': True, 'collection': present.name}
    if not any(obj.get('feature_id') == 'CAMPUS/TERRAIN/-2/-2/0' or obj.name.startswith('E-02 N-02 · 接地与绿地')
               for obj in scene.objects):
        return {'passed': False, 'reason': 'the signed 609 environment tile is not active in this scene'}
    if sha(LIBRARY) != record['sha256'] or sign != record['plan_sha256']:
        return {'passed': False, 'reason': '609 library and placement files have different receipts'}
    col = bpy.data.collections.get(GROUP)
    if not col or col.get(STAMP) != sign or col.library:
        with bpy.data.libraries.load(str(LIBRARY), link=False) as (catalog, selected):
            if GROUP not in catalog.collections:
                raise ValueError('The independent 609 collection is missing from the asset')
            selected.collections = [GROUP]
        col = selected.collections[0]
    if not col or col.get(STAMP) != sign or col.library:
        raise ValueError('609 planting collection must be appended locally from the verified asset')
    scene.collection.children.link(col)
    return {'passed': True, 'reused': False, 'collection': col.name, **record['counts']}


def revert(scene):
    layer = next((col for col in scene.collection.children if col.get(STAMP)), None)
    if layer is None:
        return {'passed': unique_scenes_collection(scene) is None, 'removed': False}
    scene.collection.children.unlink(layer)
    return {'passed': True, 'removed': True}


def vertices(obj):
    value = np.empty((len(obj.data.vertices), 3), np.float32)
    obj.data.vertices.foreach_get('co', value.ravel())
    matrix = np.asarray(obj.matrix_world, dtype=float)
    return value @ matrix[:3, :3].T + matrix[:3, 3]


def fields(mesh, name, kind, values):
    attr = mesh.attributes.new(name, kind, 'POINT')
    attr.data.foreach_set('value' if kind == 'INT' else 'vector', np.asarray(values).ravel())


def instance_graph(bank):
    graph = bpy.data.node_groups.new('R17.1 · 609共享常绿与林下实体', 'GeometryNodeTree')
    for direction in ('INPUT', 'OUTPUT'):
        graph.interface.new_socket(name='Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    nodes, connect = graph.nodes, graph.links.new
    src = nodes.new('NodeGroupInput'); src.location = (-520., 200.)
    end = nodes.new('NodeGroupOutput'); end.location = (410., 200.)
    collection = nodes.new('GeometryNodeCollectionInfo'); collection.location = (-470., 15.)
    collection.inputs['Collection'].default_value = bank
    collection.inputs['Separate Children'].default_value = True
    collection.inputs['Reset Children'].default_value = True
    place = nodes.new('GeometryNodeInstanceOnPoints'); place.location = (150., 200.)
    place.inputs['Pick Instance'].default_value = True
    connect(src.outputs[0], place.inputs['Points'])
    connect(collection.outputs['Instances'], place.inputs['Instance'])
    connect(place.outputs['Instances'], end.inputs[0])
    for i, (name, kind, pin) in enumerate((('stock', 'INT', 'Instance Index'), ('size', 'FLOAT_VECTOR', 'Scale'),
                                            ('turn', 'FLOAT_VECTOR', 'Rotation'))):
        n = nodes.new('GeometryNodeInputNamedAttribute')
        n.location = (-475., -210 - i * 155)
        n.data_type = kind
        n.inputs['Name'].default_value = 'r171_w01_' + name
        value = n.outputs['Attribute']
        if pin == 'Rotation':
            turn = nodes.new('FunctionNodeEulerToRotation'); turn.location = (-120., -225.)
            connect(value, turn.inputs[0]); value = turn.outputs[0]
        connect(value, place.inputs[pin])
    graph['r171_w01_native'] = True
    return graph


def shrub_asset(form, variant):
    from tree_forms_r17 import Wood, UP, flat, arc, along, GOLDEN, shoots_on_points
    from tree_materials171 import bark
    from tree_prototypes171 import shoot_graph

    name = f'609 · {form} · {variant:02d}'
    branch_rng = random.Random(882447 + variant * 9769 + sum(map(ord, form)))
    detail_rng = random.Random(32978 + variant * 44130 + sum(map(ord, form)))
    outer_axis = .92 if form == 'lake_rounded' else .80 if form == 'wood_edge' else .76
    tree_leaf = {'lake_rounded': 'small_dappled', 'wood_edge': 'open_canopy', 'road_low': 'fig_forked'}[form]
    graph = shoot_graph(tree_leaf, 'near')
    branch = Wood()
    stems = []
    turn = branch_rng.uniform(0., 2. * math.pi)
    count = 9 + variant
    for j in range(count):
        direction = flat(turn + j * GOLDEN + branch_rng.uniform(-.30, .27))
        cross = UP.cross(direction)
        foot = direction * branch_rng.uniform(.021, .118) + UP * -.028
        rise = branch_rng.uniform(.19, .77) if j < 6 else branch_rng.uniform(.47, .88)
        reach = branch_rng.uniform(.12, .76) * outer_axis * (1.07 - rise * .25)
        top = direction * reach + cross * branch_rng.uniform(-.10, .08) + UP * rise
        spine = arc(foot, top, cross, branch_rng.uniform(-.12, .11), .05, 7)
        width = branch_rng.uniform(.015, .033)
        branch.tube(spine, [width * t for t in (1., .91, .75, .60, .43, .27, .10)], 7, detail_rng, ridges=.09)
        for j2 in range(6):
            t = .24 + .72 * (j2 + branch_rng.uniform(.31, .81)) / 6.
            fork = along(spine, t)
            heading = (direction * branch_rng.uniform(.47, .81) + cross * (-1 if j2 % 2 else 1) * .70).normalized()
            tip = fork + heading * branch_rng.uniform(.105, .260) + UP * branch_rng.uniform(.032, .175)
            if tip.xy.length > outer_axis:
                limiter = outer_axis / tip.xy.length
                tip.x *= limiter
                tip.y *= limiter
            bow = fork.lerp(tip, .61) + UP * branch_rng.uniform(-.051, .039)
            branch.tube((fork, bow, tip), (width * .31, width * .17, .0010), 5, detail_rng)
            for position, weight in ((bow, .74), (tip, 1.)):
                growth = branch_rng.uniform(.24, .47) * weight * (.84 if form == 'road_low' else 1.)
                axis = (heading + cross * branch_rng.uniform(-.47, .43) + UP * branch_rng.uniform(-.38, .83)).normalized()
                stems.append((position, branch_rng.randrange(5), (growth, growth * branch_rng.uniform(.84, 1.16), growth),
                              axis.to_track_quat('X', 'Z').to_euler()))
    shell = branch.bark_mesh(name + ' · 肩枝及根颈', [bark('stem')])
    col = bpy.data.collections.new(name)
    col.objects.link(bpy.data.objects.new(shell.name, shell))
    col.objects.link(shoots_on_points(name + ' · 末端叶枝', stems, graph))
    kin = next(n.inputs['Collection'].default_value for n in graph.nodes if n.bl_idname == 'GeometryNodeCollectionInfo')
    variants = [vertices(o) for o in sorted(kin.objects, key=lambda x: x.name)]
    maximum_xy = max(math.hypot(v.co.x, v.co.y) for v in shell.vertices)
    maximum_z = max(v.co.z for v in shell.vertices)
    for point, kind, sizes, rotates in stems:
        transformed = (variants[kind] * sizes) @ np.asarray(rotates.to_matrix()).T + np.asarray(point)
        maximum_xy = max(maximum_xy, float(np.linalg.norm(transformed[:, :2], axis=1).max()))
        maximum_z = max(maximum_z, float(transformed[:, 2].max()))
    col['r171_w01_dimensions'] = [maximum_xy, maximum_z]
    col['r171_w01_shoot_sites'] = len(stems)
    return col


def shrub_bank():
    collection = bpy.data.collections.new('R17.1 · 609九款实枝灌株')
    info = {}
    for form_at, form in enumerate(SHRUB_FORMS):
        for variant in range(3):
            prototype = shrub_asset(form, variant)
            index = form_at * 3 + variant
            obj = bpy.data.objects.new(f'609灌株 {index:02d}', None)
            obj.instance_type = 'COLLECTION'
            obj.instance_collection = prototype
            obj['r171_w01_variant'] = index
            dims = tuple(prototype['r171_w01_dimensions'])
            obj['r171_w01_dimensions'] = dims
            collection.objects.link(obj)
            info[index] = dims
    return collection, info


def emit(root, name, role, rows, graph, stock_index, measures):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([p['xyz'] for p in rows], [], [])
    chosen = [stock_index(p) for p in rows]
    scales = [(p['radius'] / measures[i][0], p['radius'] / measures[i][0], p['height'] / measures[i][1])
              for p, i in zip(rows, chosen)]
    fields(mesh, 'r171_w01_stock', 'INT', chosen)
    fields(mesh, 'r171_w01_size', 'FLOAT_VECTOR', scales)
    fields(mesh, 'r171_w01_turn', 'FLOAT_VECTOR', [(0., 0., p['yaw']) for p in rows])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj[ROLE] = role
    obj['r171_w01_ids'] = [p['id'] for p in rows]
    root.objects.link(obj)
    obj.modifiers.new('609实体实根和共享叶枝', 'NODES').node_group = graph


def litter_bark(age):
    ochre = ((.109, .059, .028, 1.), (.165, .073, .022, 1.), (.235, .118, .037, 1.),
             (.279, .180, .073, 1.), (.066, .046, .023, 1.))
    base = ochre[age]
    mat = bpy.data.materials.new(f'609 · 土表湿枯叶 {age + 1}')
    mat.use_nodes = True
    mat.diffuse_color = base
    tree = mat.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .83 + age * .02
    shader.inputs['Specular IOR Level'].default_value = .21
    note = tree.nodes.new('ShaderNodeTexNoise')
    note.inputs['Scale'].default_value = 230.
    loc = tree.nodes.new('ShaderNodeNewGeometry')
    tree.links.new(loc.outputs['Position'], note.inputs['Vector'])
    shade = tree.nodes.new('ShaderNodeValToRGB')
    shade.color_ramp.elements[0].color = (*[v * .57 for v in base[:3]], 1.)
    shade.color_ramp.elements[1].color = (*[v * 1.2 for v in base[:3]], 1.)
    tree.links.new(note.outputs['Fac'], shade.inputs['Fac'])
    tree.links.new(shade.outputs['Color'], shader.inputs['Base Color'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .00060
    bump.inputs['Strength'].default_value = .24
    tree.links.new(note.outputs['Fac'], bump.inputs['Height'])
    tree.links.new(bump.outputs[0], shader.inputs['Normal'])
    return mat


def dry_ground(root, positions):
    from tree_forms_r17 import Geometry

    rng = random.Random(31306802)
    geom = Geometry()
    for row in positions:
        normal = Vector(row['normal'])
        direction = Vector((math.cos(row['heading']), math.sin(row['heading']), 0.))
        direction = (direction - normal * direction.dot(normal) + normal * rng.uniform(.003, .09)).normalized()
        point = Vector(row['xyz'])
        length = row['length']
        material = min(4, int(row['hue'] * 5))
        if rng.random() < .073:
            end = point + direction * length
            geom.tube((point, point.lerp(end, .52) + normal * .002, end), (.0019, .0015, .00085), 5, rng, slot=4)
        else:
            geom.blade(point, direction, length, length * rng.uniform(.29, .53), rng, row['hue'],
                       upper=material, lower=material, roll=.26)
    mesh = geom.mesh(COLLAR, [litter_bark(i) for i in range(5)], with_tone=True)
    obj = bpy.data.objects.new(COLLAR, mesh)
    obj[ROLE] = 'litter'
    obj['r171_w01_litter_count'] = len(positions)
    root.objects.link(obj)


def build():
    from planter_stock17 import FORMS, stock

    plan = read_plan()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 3
    root = bpy.data.collections.new(GROUP)
    root[STAMP] = sha(PLAN)
    shrubs, qualities = shrub_bank()
    herbs = stock()
    herb_dims = {obj['r17_planter_stock_index']: (1., 1.) for obj in herbs.objects}
    low = [r for r in plan['planting'] if r['id'].startswith('LOW-')]
    high = [r for r in plan['planting'] if r['id'].startswith('SHRUB-')]
    emit(root, TAGS['shrubs'], 'shrubs', high, instance_graph(shrubs),
         lambda r: SHRUB_FORMS.index(r['kind']) * 3 + r['variant'], qualities)
    emit(root, TAGS['herbs'], 'herbs', low, instance_graph(herbs),
         lambda r: FORMS.index(r['kind']) * 3 + r['variant'], herb_dims)
    dry_ground(root, plan['litter'])
    bpy.data.libraries.write(str(LIBRARY), {root}, fake_user=True, compress=True)
    details = {'sha256': sha(LIBRARY), 'bytes': LIBRARY.stat().st_size, 'plan_sha256': sha(PLAN),
               'signed_support_source_sha256': plan['source_sha256'],
               'counts': {'shrubs': len(high), 'herbs': len(low), 'litter': len(plan['litter']), 'existing_root_areas': len(plan['root_patches'])},
               'editable_native_lamina_and_stems': True, 'external_bitmaps_required': 0}
    write(LIB_REPORT, details)
    print('609 package', details, flush=True)


def bvh(triangles):
    flat = triangles.reshape(-1, 3)
    return BVHTree.FromPolygons(flat.tolist(), np.arange(len(flat)).reshape(-1, 3).tolist(), all_triangles=True)


def review(scene):
    """Reopen the normal scene assets and measure actual roots over the live site triangles."""
    attached = unique_scenes_collection(scene)
    if attached is None:
        return {'passed': False, 'reason': '609 local layer is absent'}
    plan = read_plan()
    if attached.get(STAMP) != sha(PLAN):
        return {'passed': False, 'reason': '609 placement receipt does not match the active data'}
    scene.view_layers[0].update()
    soil_triangles, lookup, labels = face_rows([obj for obj in scene.objects if ground_name(obj.name)])
    soft = np.asarray([q['kind'] == 'soil' for q in labels])[lookup]
    bad = ~soft
    soil = bvh(soil_triangles[soft])
    other = bvh(soil_triangles[bad])
    issued = {p['id']: p for p in plan['planting']}
    found, issues, counts = set(), [], Counter()
    biggest = 0.

    def check(anchor, old, identity, planted=True):
        nonlocal biggest
        high = (float(anchor[0]), float(anchor[1]), float(anchor[2] + .40))
        probe = soil.ray_cast(high, (0., 0., -1.), .85)[0]
        roof = other.ray_cast(high, (0., 0., -1.), .85)[0]
        error = abs(probe.z - old) if probe else None
        if error is not None:
            biggest = max(biggest, error)
        if error is None or error > .021 or (roof and probe and roof.z > probe.z - .007):
            issues.append((identity, 'soil support replaced or moved', error))
        if planted and np.linalg.norm(anchor - np.asarray(issued[identity]['xyz'])) > .00012:
            issues.append((identity, 'saved anchor no longer agrees with the approved plan'))

    for obj in attached.all_objects:
        role = obj.get(ROLE)
        if role == 'litter':
            counts[role] += obj['r171_w01_litter_count']
            for i, leaf in enumerate(plan['litter']):
                check(np.array(leaf['xyz']), leaf['xyz'][2] - .0034, f'litter seed {i}', planted=False)
            continue
        if role not in ('herbs', 'shrubs'):
            continue
        group = obj.modifiers[0].node_group if obj.modifiers else None
        if not group or not group.get('r171_w01_native') or group.library != obj.library:
            issues.append((obj.name, 'local native instance graph unavailable'))
            continue
        ids = obj['r171_w01_ids']
        xyz = vertices(obj)
        if len(ids) != len(xyz):
            issues.append((obj.name, 'saved anchor metadata length'))
        for key, anchor in zip(ids, xyz):
            if key not in issued or key in found:
                issues.append((key, 'unexpected or duplicate anchor'))
                continue
            found.add(key)
            counts[role] += 1
            check(anchor, issued[key]['terrain_z'], key)
    if set(issued) != found or counts['litter'] != len(plan['litter']):
        issues.append(('coverage', len(found), len(issued), counts['litter']))
    return {'passed': not issues, 'issues': issues, 'counts': dict(counts),
            'maximum_soil_support_delta_m': biggest, 'terrain_triangle_count': len(soil_triangles),
            'source_plan_sha256': sha(PLAN)}


if __name__ == '__main__':
    build()
