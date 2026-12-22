"""Portable R17.1 planter layers, with geometry-based opening and railing checks."""

from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
OLD = HERE.parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(OLD)]

import planter17 as previous


PLAN = previous.PLAN
SOIL = previous.GEOMETRY
POOL_TRIANGLES = OLD / '候选池体实际三角.npz'
GROWTH = HERE / '成株种植定位.json'
PACKAGE = HERE / 'R17.1实体花池独立小库.blend'
MANIFEST = HERE / '成株库指纹.json'
OLD_SHA = '09aa6fec983be57278f21bf86334aa2e42dfef8aef4c3be3d72228989a17c930'
PREFIX = 'R17.1 · 实体花池 · '
PART = 'r171_planter_part'
TAG = 'r171_planter_placement'
ROLE = 'r171_planter_role'
BED = previous.BED
read, sha = previous.read, previous.sha


def approved_plan():
    growth, measured = read(GROWTH), read(PLAN)
    if growth['base_plan_sha256'] != sha(PLAN) or growth['soil_sha256'] != sha(SOIL):
        raise ValueError('Current planter growth plan does not match the signed soil and root inputs')
    if growth['source_triangles_sha256'] != sha(POOL_TRIANGLES):
        raise ValueError('Current planter growth plan does not match the signed source triangles')
    return growth, measured


def descendants(root):
    for collection in root.children:
        yield collection
        yield from descendants(collection)


def visible_parts(scene, field):
    return {c[field]: c for c in descendants(scene.collection) if c.get(field)}


def append_required(scene, codes, measured):
    current_soil = visible_parts(scene, 'r17_planter_part')
    current_tops = visible_parts(scene, PART)
    expected = {previous.PREFIX + c: (c, 'base') for c in codes if c not in current_soil}
    expected.update({PREFIX + c: (c, 'growth') for c in codes if c not in current_tops})
    for code in codes:
        if code in current_soil and current_soil[code].get(previous.STAMP) != sha(PLAN):
            raise ValueError(f'Cannot attach the visible growth layer to an unsigned copy of bed {code}')
        if code in current_tops and current_tops[code].get(TAG) != sha(GROWTH):
            raise ValueError(f'Existing visible growth layer differs from the signed plan for {code}')
    loaded = {}
    for name, (code, kind) in expected.items():
        collection = bpy.data.collections.get(name)
        stamp, file = (previous.STAMP, PLAN) if kind == 'base' else (TAG, GROWTH)
        if collection and collection.get(stamp) == sha(file):
            loaded[name] = collection
    need = sorted(set(expected) - set(loaded))
    if need:
        package = read(MANIFEST)
        if package['sha256'] != sha(PACKAGE):
            raise ValueError('Saved planter library differs from its release fingerprint')
        with bpy.data.libraries.load(str(PACKAGE), link=False) as (catalog, selected):
            if set(need) - set(catalog.collections):
                raise ValueError('Planter library is missing an active physical planter group')
            selected.collections = list(need)
        loaded.update(zip(need, selected.collections))
    for name, collection in loaded.items():
        _, kind = expected[name]
        stamp, file = (previous.STAMP, PLAN) if kind == 'base' else (TAG, GROWTH)
        if collection is None or collection.get(stamp) != sha(file):
            raise ValueError(f'Invalid saved collection {name}')
    for collection in loaded.values():
        scene.collection.children.link(collection)
    return {'passed': True, 'active': sorted(codes), 'beds': sum(measured['counts'][c] for c in codes),
            'added_soil_groups': sorted(expected[k][0] for k in loaded if expected[k][1] == 'base'),
            'added_growth_groups': sorted(expected[k][0] for k in loaded if expected[k][1] == 'growth')}


def apply(scene):
    """Activate the signed soil and both plant heights for building bodies already in the scene."""
    growth, measured = approved_plan()
    codes = previous.candidates_in(scene, set(measured['counts']))
    result = append_required(scene, codes, measured)
    result['grown_plants'] = sum(len(b['new']) for b in growth['beds'] if b['part'] in codes)
    return result


def revert(scene):
    removed = []
    for collection in list(scene.collection.children):
        if collection.get(PART) and collection.get(TAG) == sha(GROWTH):
            removed.append(collection[PART])
            scene.collection.children.unlink(collection)
    return {'passed': True, 'removed_growth_groups': sorted(removed)}


def source_fit(scene):
    packed = {o.name.split('.')[0]: o for o in scene.objects if o.name.startswith('R17_Out_') and o.type == 'MESH' and not o.hide_render}
    cache = {}

    def read_part(part):
        if part not in cache:
            path = ROOT / '实景精修/装配/构件定位' / (part + '.json.gz')
            owning_library = next((obj.library for name, obj in packed.items() if name.startswith('R17_Out_' + part)), None)
            if owning_library is not None and '实景精修' not in bpy.path.abspath(owning_library.filepath):
                path = ROOT / '装配/构件定位' / (part + '.json.gz')
            if not path.is_file():
                path = ROOT / '装配/构件定位' / (part + '.json.gz')
            with gzip.open(path, 'rt', encoding='utf-8') as stream:
                layout = json.load(stream)['parts']['R17_Out_' + part]
            by_object = defaultdict(list)
            for item in layout:
                by_object[item[2]].append(item)
            arrays = []
            for name, entries in by_object.items():
                if name not in packed:
                    continue
                world, face_idx = previous.geometry(packed[name])[:2]
                for entry in entries:
                    start, count = entry[5:7]
                    extract = (face_idx >= start) & (face_idx < start + count)
                    if extract.any():
                        arrays.append((entry[0], world[extract]))
            if not arrays:
                for obj in scene.objects:
                    if obj.type == 'MESH' and not obj.hide_render and previous.name_part(obj) == part:
                        arrays.append((str(obj.get('component_id', obj.name)), previous.geometry(obj)[0]))
            cache[part] = arrays
        return cache[part]

    return read_part


def triangle_tree(triangles):
    points = np.asarray(triangles).reshape(-1, 3)
    faces = np.arange(len(points)).reshape(-1, 3)
    return BVHTree.FromPolygons(points.tolist(), faces.tolist(), all_triangles=True)


def prototype_meshes(shoot):
    node = shoot.modifiers[0].node_group
    collection = next((n.inputs['Collection'].default_value for n in node.nodes if n.bl_idname == 'GeometryNodeCollectionInfo'), None)
    found = {}
    if collection is not None:
        for obj in collection.objects:
            mesh = obj.data
            mesh.calc_loop_triangles()
            vertices = previous.world_coords(obj)
            faces = np.asarray([tuple(f.vertices) for f in mesh.loop_triangles], dtype=np.int32)
            found[int(obj['r17_planter_stock_index'])] = (vertices, faces)
    return found


def values(shoot, name, size, dtype, channel):
    data = shoot.data.attributes.get('planter_' + name)
    if data is None:
        raise ValueError(f'{shoot.name} lacks planter_{name}')
    out = np.empty((len(data.data), size), dtype=dtype)
    data.data.foreach_get(channel, out.ravel())
    return out


def local_obstacles(source, base, floor, ceiling):
    x0, y0, x1, y1 = base['original_bounds']
    obstacles, tags = [], []
    for identity, triangles in source(base['part']):
        if identity == base['soil_owner']:
            continue
        a, b = triangles.min(axis=1), triangles.max(axis=1)
        keep = ((b[:, 0] >= x0 - .043) & (a[:, 0] <= x1 + .043) & (b[:, 1] >= y0 - .043)
                & (a[:, 1] <= y1 + .043) & (b[:, 2] >= floor) & (a[:, 2] <= ceiling))
        if keep.any():
            obstacles.extend(triangles[keep])
            tags.extend([identity] * int(keep.sum()))
    return obstacles, tags


def world_plant(local, dims, yaw, anchor):
    cosine, sine = np.cos(yaw), np.sin(yaw)
    rotation = np.array(((cosine, sine, 0.), (-sine, cosine, 0.), (0., 0., 1.)))
    return (local * dims) @ rotation + anchor


def audit_one(growth, base, shoot, soil, source):
    failures, collisions, maximum, exposure = [], [], 0., []
    if shoot is None or soil is None:
        return {'passed': False, 'issues': ['missing original soil or mature foliage emitter']}
    stock = prototype_meshes(shoot)
    if len(stock) != 12:
        return {'passed': False, 'issues': ['stored instances have no editable native foliage library']}
    anchors = previous.world_coords(shoot)
    identities = list(shoot.get('r171_planter_ids', ()))
    if len(anchors) != len(growth['new']) or identities != [p['id'] for p in growth['new']]:
        return {'passed': False, 'issues': ['saved world anchor identities differ from growth plan']}
    xyz = previous.world_coords(soil)
    top = soil['r17_planter_top_face_count']
    skin = BVHTree.FromPolygons(xyz.tolist(), [tuple(face.vertices) for face in list(soil.data.polygons)[:top]], all_triangles=True)
    dims = values(shoot, 'size', 3, np.float32, 'vector')
    turn = values(shoot, 'turn', 3, np.float32, 'vector')
    picks = values(shoot, 'stock', 1, np.int32, 'value')[:, 0]
    floor = anchors[:, 2].min() + .005
    ceiling = (anchors[:, 2] + dims[:, 2]).max() + .034
    obstacles, components = local_obstacles(source, base, floor, ceiling)
    if not obstacles:
        return {'passed': False, 'issues': ['actual coping and approach faces unavailable']}
    hard_mesh = triangle_tree(obstacles)
    maximum_clearance = []
    for i, p in enumerate(growth['new']):
        measured_xyz = anchors[i]
        root = skin.ray_cast(tuple(measured_xyz + (0., 0., 1.)), (0., 0., -1.), 2.)[0]
        anchor_delta = float(np.linalg.norm(measured_xyz - p['xyz_m']))
        maximum = max(maximum, anchor_delta)
        if root is None or (abs(root.z - measured_xyz[2] - .0018) > .00008) or anchor_delta > .00008:
            failures.append([p['id'], 'soil root', anchor_delta])
        if not np.allclose(p['size_m'], dims[i], atol=.00001, rtol=0.) or abs(turn[i, 2] - p['yaw_rad']) > .00001:
            failures.append([p['id'], 'saved growth size or turn'])
        choice = previous.FORMS.index(p['form']) * 3 + p['variant']
        if picks[i] != choice:
            failures.append([p['id'], 'native foliage variant'])
            continue
        local, face = stock[choice]
        verts = world_plant(local, dims[i], float(turn[i, 2]), measured_xyz)
        if not previous.contains(verts[:, :2], base['planting_domain']).all():
            failures.append([p['id'], 'mature crown crosses open soil projection'])
        clearance = p['opening_clearance_m'] - float(np.linalg.norm(verts[:, :2] - measured_xyz[:2], axis=1).max())
        maximum_clearance.append(clearance)
        above = float(verts[:, 2].max() - p['coping_z_m'])
        exposure.append(above)
        if above < .032 or abs(above - p['visible_above_coping_m']) > .00009:
            failures.append([p['id'], 'visible height beyond actual coping', above])
        overlaps = triangle_tree(verts[face]).overlap(hard_mesh)
        if overlaps:
            collisions.append({'plant': p['id'], 'intersections': len(overlaps),
                               'components': dict(Counter(components[face] for _, face in overlaps))})
    return {'passed': not failures and not collisions, 'plants': len(anchors), 'issues': failures,
            'real_visible_height_m': [round(min(exposure), 4), round(max(exposure), 4)],
            'min_crown_to_domain_m': round(min(maximum_clearance), 5), 'largest_saved_anchor_delta_m': maximum,
            'actual_obstacle_triangles': len(obstacles), 'hard_geometry_intersections': collisions}


def review(scene):
    """Check saved native foliage meshes against actual windows, coping, rails and approach faces."""
    growth, measured = approved_plan()
    active = previous.candidates_in(scene, set(measured['counts']))
    source = source_fit(scene)
    anchors = {p['id']: p for p in measured['planting']}
    groups = visible_parts(scene, 'r17_planter_part')
    stored = defaultdict(dict)
    for group in groups.values():
        for obj in group.all_objects:
            if obj.get(BED) and obj.get(previous.ROLE):
                stored[obj[BED]][obj[previous.ROLE]] = obj

    def from_active_source(part, key):
        tris = [data for name, data in source(part) if name == key]
        return triangle_tree(np.concatenate(tris)) if tris else None

    retained = {row['id']: previous.check_one(row, stored[row['id']], anchors, from_active_source)
                for row in measured['beds'] if row['part'] in active}
    baseline = {'passed': all(value['passed'] for value in retained.values()) and set(active) == set(groups),
                'roots': sum(v.get('roots', 0) for v in retained.values()),
                'fragments': sum(v.get('loose_fragments', 0) for v in retained.values()),
                'soil_crumbs': sum(v.get('soil_crumbs', 0) for v in retained.values()),
                'activated_area_m2': sum(v.get('activated_area_m2', 0.) for v in retained.values()), 'beds': retained}
    lookup = {obj[BED]: obj for obj in scene.objects if obj.get(BED) and obj.get(ROLE) == 'mature_foliage'}
    earth = {obj[BED]: obj for obj in scene.objects if obj.get(BED) and obj.get(previous.ROLE) == 'soil'}
    seen = {p['id']: p for p in measured['beds']}
    proof = {row['id']: audit_one(row, seen[row['id']], lookup.get(row['id']), earth.get(row['id']), source)
             for row in growth['beds'] if row['part'] in active}
    return {'passed': baseline.get('passed', False) and all(row['passed'] for row in proof.values()),
            'active_building_parts': sorted(active), 'beds': len(proof), 'plants': sum(p.get('plants', 0) for p in proof.values()),
            'retained_original_layer': baseline, 'growth_check': proof}


def emit(scene_collection, batch, graph):
    name = batch['id'] + ' · 成株实根'
    mesh = bpy.data.meshes.new(name)
    rows = batch['new']
    mesh.from_pydata([p['xyz_m'] for p in rows], [], [])
    previous.attribute(mesh, 'planter_stock', 'INT', [previous.FORMS.index(p['form']) * 3 + p['variant'] for p in rows], 'value')
    previous.attribute(mesh, 'planter_size', 'FLOAT_VECTOR', [p['size_m'] for p in rows], 'vector')
    previous.attribute(mesh, 'planter_turn', 'FLOAT_VECTOR', [(0., 0., p['yaw_rad']) for p in rows], 'vector')
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj[ROLE], obj[BED] = 'mature_foliage', batch['id']
    obj['r171_planter_ids'] = [p['id'] for p in rows]
    scene_collection.objects.link(obj)
    modifier = obj.modifiers.new('真实根位与成株实例', 'NODES')
    modifier.node_group = graph


def build():
    growth, measured = approved_plan()
    if sha(previous.LIBRARY) != OLD_SHA:
        raise ValueError('Original approved microground library has changed')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(previous.LIBRARY), link=False) as (catalog, local):
        local.collections = [previous.PREFIX + code for code in sorted(measured['counts'])]
    existing = {c['r17_planter_part']: c for c in local.collections}
    emitted = next(o for o in existing['000289'].objects if o.get(previous.ROLE) == 'seed_points')
    graph = emitted.modifiers[0].node_group
    saved = bpy.data.collections.new(PREFIX + '独立装配')
    for code in sorted(existing):
        saved.children.link(existing[code])
        c = bpy.data.collections.new(PREFIX + code)
        c[PART], c[TAG] = code, sha(GROWTH)
        saved.children.link(c)
        for bed in growth['beds']:
            if bed['part'] == code:
                emit(c, bed, graph)
    bpy.data.libraries.write(str(PACKAGE), {saved}, compress=True, fake_user=True)
    record = {'package': PACKAGE.name, 'sha256': sha(PACKAGE), 'bytes': PACKAGE.stat().st_size,
              'preserved_source': previous.LIBRARY.name, 'preserved_source_sha256': OLD_SHA,
              'placement_sha256': sha(GROWTH), 'beds': len(growth['beds']), 'visible_plants': growth['count']}
    MANIFEST.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('VISIBLE PLANTERS', record, flush=True)


if __name__ == '__main__':
    build()
