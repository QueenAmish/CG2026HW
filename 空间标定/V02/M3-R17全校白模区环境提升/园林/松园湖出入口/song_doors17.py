"""Splice the four measured entrance contacts into the current public terrain."""

import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PLAN = HERE / '门阶接合候选.json'
GEOMETRY = HERE / '门阶接合候选.npz'
RECEIVER = 'CAMPUS/TERRAIN/1/1/0'
ROAD_TILE = 'CAMPUS/TERRAIN/1/1/1'
RECEIPT = 'r17_song_door_contacts'
CONTEXT = ((417.792, 391.611), (402., 374.3), (306.56, 371.50), (401., 298.5), (348.2, 366.28),
           (404., 296.5), (404., 297.7), (404., 299.20))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / '道路/松园湖接回'))
from inspect_song_doors17 import active_ground, file_sha, world_triangles
from songyuan17 import canonical, rewrite_surface


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def packed(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'))


def stable(obj):
    return str(obj.get('component_id') or obj.get('feature_id') or obj.name)


def terrain_objects(scene):
    found = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render and stable(o) in {RECEIVER, ROAD_TILE}]
    hosts = [o for o in found if stable(o) == RECEIVER]
    if len(hosts) != 1:
        raise ValueError('The current scene must expose one local terrain owner for the entrance splice.')
    return hosts[0], found


def ray_reader(scene, objects):
    scene.view_layers[0].update()
    deps = bpy.context.evaluated_depsgraph_get()
    records = [(obj, obj.matrix_world.copy(), obj.matrix_world.inverted()) for obj in objects]

    def top(x, y):
        sky = Vector((x, y, 35.))
        hits = []
        for obj, world, inverse in records:
            direction = (inverse.to_3x3() @ Vector((0., 0., -1.))).normalized()
            found, point, _, _ = obj.ray_cast(inverse @ sky, direction, distance=35., depsgraph=deps)
            if found:
                hits.append((world @ point).z)
        return max(hits) if hits else None

    return top


def shape_contains(points, geometry):
    if not len(points):
        return np.zeros(0, dtype=bool)
    if geometry['type'] == 'MultiPolygon':
        result = np.zeros(len(points), dtype=bool)
        for polygon in geometry['coordinates']:
            result |= shape_contains(points, {'type': 'Polygon', 'coordinates': polygon})
        return result
    if geometry['type'] != 'Polygon':
        return np.zeros(len(points), dtype=bool)

    def simple_ring(corners):
        a = np.asarray(corners)
        q = ((points[:, 0] >= a[:, 0].min()) & (points[:, 0] <= a[:, 0].max()) &
             (points[:, 1] >= a[:, 1].min()) & (points[:, 1] <= a[:, 1].max()))
        result = np.zeros(len(points), dtype=bool)
        x, y = points[q, :2].T
        value = np.zeros(len(x), dtype=bool)
        for (ax, ay), (bx, by) in zip(a, a[1:]):
            if abs(ay - by) > 1.e-12:
                value ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
        result[q] = value
        return result

    outer, *holes = geometry['coordinates']
    result = simple_ring(outer)
    for hole in holes:
        result &= ~simple_ring(hole)
    return result


def vegetation_points(scene, footprints):
    checks = {'ground_points': 0, 'tree_points': 0, 'root_vertices': 0, 'checked_geometry_hosts': 0}
    for obj in scene.objects:
        if obj.hide_render:
            continue
        role = obj.get('r17_garden_role')
        role2 = obj.get('r17_north_role')
        if role == 'hero_tree_instance':
            p = np.asarray([obj.matrix_world.translation], dtype=np.float64)
            checks['tree_points'] += sum(int(shape_contains(p, f['geometry'])[0]) for f in footprints)
        elif obj.type == 'MESH' and (role in ('ground_point_instances', 'tree_point_instances', 'seated_wood_roots')
                                      or role2 in ('palms', 'shore_planting', 'archived_broadleaf', 'root_spurs')):
            data = obj.data
            points = np.empty((len(data.vertices), 3), dtype=np.float32)
            data.vertices.foreach_get('co', points.ravel())
            transform = np.asarray(obj.matrix_world, dtype=np.float64)
            world = points @ transform[:3, :3].T + transform[:3, 3]
            available = np.ones(len(world), dtype=bool)
            for attr in (data.attributes.get(name) for name in ('r17_landmark_omit', 'r17_song_vegetation_omit')):
                if attr:
                    hidden = np.empty(len(world), dtype=bool)
                    attr.data.foreach_get('value', hidden)
                    available &= ~hidden
            key = 'root_vertices' if role == 'seated_wood_roots' or role2 == 'root_spurs' else (
                'ground_points' if role == 'ground_point_instances' or role2 == 'shore_planting' else 'tree_points')
            checks[key] += sum(int(np.count_nonzero(shape_contains(world, f['geometry']) & available)) for f in footprints)
            checks['checked_geometry_hosts'] += 1
    return checks


def occurrence_hash(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def prepare_host(host, prefix, archive, group):
    original = host.data
    before, original_faces = world_triangles(host)
    planned_keys = {key.tobytes() for key in archive[prefix + '_keys']}
    keep = np.asarray([key.tobytes() not in planned_keys for key in canonical(before)])
    if np.count_nonzero(~keep) != len(planned_keys):
        raise ValueError(f'The current terrain has a competing change inside an entrance polygon on {stable(host)}.')
    prepared = rewrite_surface(host, {'clip_token': prefix}, archive, {}, group)
    result, result_faces = world_triangles(prepared)
    retained = int(keep.sum())
    if not np.array_equal(before[keep], result[:retained]):
        raise ValueError('The splice changed previously retained terrain geometry.')
    for i, j in zip(original_faces[keep], result_faces[:retained]):
        if original.polygons[int(i)].material_index != prepared.data.polygons[int(j)].material_index:
            raise ValueError('The splice changed a retained road or soil material assignment.')
    bindings = [(slot.link, slot.material) for slot in host.material_slots]
    record = dict(retained_world_triangles=retained, retained_world_sha256=occurrence_hash(canonical(before[keep])),
                  replacement_world_triangles=len(result)-retained)
    return prepared, bindings, record


def apply(scene):
    manifest = read(PLAN)
    file_stamp = file_sha(GEOMETRY)
    if not manifest['pass_local_preview'] or manifest['candidate_mesh_sha256'] != file_stamp:
        raise ValueError('The local splice must match the accepted entrance contact geometry.')
    _, context = terrain_objects(scene)
    owners = {stable(obj): obj for obj in context}
    if manifest['receivers'].keys() - owners.keys():
        raise ValueError('The original public terrain and the west-side road edge must both be present.')
    already = scene.get(RECEIPT)
    if already:
        record = json.loads(already)
        if record['mesh_sha256'] != file_stamp or any(o.get(RECEIPT) != file_stamp for o in owners.values()):
            raise ValueError('This scene uses a different entrance revision.')
        return record
    vegetation = vegetation_points(scene, manifest['features']['features'])
    if any(vegetation[k] for k in ('ground_points', 'tree_points', 'root_vertices')):
        raise ValueError(f'New active plants entered this localized contact area since the R3 check: {vegetation}')
    scanner = ray_reader(scene, context)
    untouched_controls = [{'xy': list(pos), 'z_m': scanner(*pos)} for pos in CONTEXT]
    group = bpy.data.collections.new('松园湖门阶修形 · 临时准备')
    scene.collection.children.link(group)
    checks = {}
    try:
        with np.load(GEOMETRY, allow_pickle=False) as archive:
            staged = {key: prepare_host(owners[key], prefix, archive, group) for key,prefix in manifest['receivers'].items()}
        for key,(prepared, bindings, proof) in staged.items():
            host = owners[key]
            host.data = prepared.data
            for i, (mode, material) in enumerate(bindings):
                slot = host.material_slots[i]
                slot.link = mode
                slot.material = material
            host[RECEIPT] = file_stamp
            checks[key] = proof
    finally:
        for obj in list(group.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(group)
    record = dict(passed=True, mesh_sha256=file_stamp, current_receivers=checks,
                  retained_world_triangles=sum(v['retained_world_triangles'] for v in checks.values()),
                  replacement_world_triangles=sum(v['replacement_world_triangles'] for v in checks.values()),
                  context_controls=untouched_controls, vegetation_at_application=vegetation)
    scene[RECEIPT] = packed(record)
    return record


def review(scene):
    current = scene.get(RECEIPT)
    if not current:
        return {'passed': False, 'reason': 'The local entrance splice is missing.'}
    receipt = json.loads(current)
    plan = read(PLAN)
    if file_sha(GEOMETRY) != receipt['mesh_sha256']:
        return {'passed': False, 'reason': 'The entrance geometry recipe has changed.'}
    _, objects = terrain_objects(scene)
    reader = ray_reader(scene, objects)
    tested = {}
    failures = []
    for key, row in plan['preview'].items():
        route_errors, edge_errors, crest = [], [], []
        for control in row['routes']:
            hit = reader(*control['xy'])
            if hit is None:
                failures.append({'site': key, 'reason': 'missing_entrance_support', 'xy': control['xy']})
                continue
            route_errors.append(abs(hit - control['final_ground_z_m']))
            crest.append(hit - control['tread_z_m'])
        for control in row['retained_boundary']:
            hit = reader(*control['xy'])
            if hit is None:
                failures.append({'site': key, 'reason': 'local_seam_has_no_surface', 'xy': control['xy']})
                continue
            edge_errors.append(abs(hit - control['public_z_m']))
        level = max(route_errors, default=1.)
        edge = max(edge_errors, default=1.)
        top = max(crest, default=1.)
        if level > .01 or edge > .01 or top > .018:
            failures.append({'site': key, 'local_readback_error_m': level, 'border_error_m': edge,
                             'maximum_ground_above_step_m': top})
        tested[key] = dict(controls=len(route_errors), border_controls=len(edge_errors), profile_error_m=level,
                           border_error_m=edge, largest_ground_minus_tread_m=top)
    kept = []
    for record in receipt['context_controls']:
        hit = reader(*record['xy'])
        expected = record['z_m']
        if (hit is None) != (expected is None) or hit is not None and abs(hit - expected) > .003:
            failures.append({'site': 'unchanged_road_or_lake', 'expected': expected, 'actual': hit, 'xy': record['xy']})
        else:
            kept.append({'xy': record['xy'], 'z_m': hit})
    a = np.array([474.4123, 445.2958])
    b = np.array([474.6506, 448.587])
    outward = np.array([.9974, -.072])
    toe = []
    for t in (.23, .50, .77):
        p = a + t * (b - a) + outward * .075
        hit = reader(*p)
        toe.append(dict(xy=p.tolist(), ground_z_m=hit, ramp_toe_z_m=8.487449,
                        delta_m=None if hit is None else abs(hit - 8.487449)))
    if any(p['delta_m'] is None or p['delta_m'] > .030 for p in toe):
        failures.append({'site': 'gym_east_toe', 'reason': 'ramp_and_approach_exceed_30mm', 'stations': toe})
    plants = vegetation_points(scene, plan['features']['features'])
    source_identity = (set(receipt['current_receivers']) == {stable(o) for o in objects}
                       and all(o.get(RECEIPT) == receipt['mesh_sha256'] for o in objects))
    ys = np.arange(296.5, 299.45, .060)
    route_levels = [reader(404., float(y)) for y in ys]
    if any(z is None for z in route_levels):
        failures.append({'site': 'songtao_central_approach', 'reason': 'missing_public_walk_surface'})
    central_grade = max((abs(b-a) / .06 for a,b in zip(route_levels, route_levels[1:]) if a is not None and b is not None),
                        default=None)
    return dict(passed=not failures and source_identity and not any(plants[k] for k in ('ground_points', 'tree_points', 'root_vertices')),
                reviewed_surfaces=tested, fixed_road_and_lake_controls=kept, east_ramp_toe=toe,
                songtao_central_approach_maximum_grade=central_grade,
                plant_clearance=plants, failed=failures, receiver_stamp_preserved=source_identity)


def local_plant_controls(scene, ground_file):
    with bpy.data.libraries.load(str(ground_file), link=False) as (available, loaded):
        targets = []
        for name in available.meshes:
            if ('草叶和林下地被' in name or '连续根际低植' in name or '与地形相接的根' in name
                    or name.startswith(('R17 · north_lakes · ', 'R17 · songyuan_landmarks · ')) and name.endswith(' 株')):
                targets.append(name)
        loaded.meshes = targets
    witnesses = bpy.data.collections.new('保存环境中的植物脚点抽取')
    scene.collection.children.link(witnesses)
    for mesh in loaded.meshes:
        name = mesh.name
        if '与地形相接的根' in name:
            role = 'seated_wood_roots'
        elif '草叶和林下地被' in name or '连续根际低植' in name:
            role = 'ground_point_instances'
        else:
            role = 'tree_point_instances'
        obj = bpy.data.objects.new('树草脚点 · ' + name, mesh)
        obj['r17_garden_role'] = role
        witnesses.objects.link(obj)
    return len(targets)


def main():
    ground = ROOT / '装配/校园连续地表.blend'
    root_stamp = file_sha(ground)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    active_ground(scene)
    hosts = local_plant_controls(scene, ground)
    installed = apply(scene)
    initial = review(scene)
    path = HERE / '松园湖门阶小场回读.blend'
    if initial['passed']:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
        scene = bpy.context.scene
        verified = review(scene)
        repeated = apply(scene) == installed
    else:
        verified = initial
        repeated = False
    complete = verified['passed'] and repeated and root_stamp == file_sha(ground)
    journal = dict(passed=complete, ground_source_sha256=root_stamp, actual_plant_meshes_read=hosts,
                   installed=installed, reopened=verified, repeated_apply_identical=repeated,
                   saved_review_sha256=file_sha(path) if path.is_file() else None)
    (HERE / '门阶公共地表保存回读.json').write_text(json.dumps(journal, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Songyuan entrance contacts', verified['passed'], verified['reviewed_surfaces'], verified['east_ramp_toe'],
          verified['plant_clearance'], verified['failed'], flush=True)
    if not complete:
        raise ValueError('One of the small saved entrance controls is outside its accepted range.')


if __name__ == '__main__':
    main()
