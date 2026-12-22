"""Small, independently seated stand of North Gate trees for the R17 assembly."""

from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / '北门校外林团'
FORECAST = OUT / '广场林团原位候选.json'
SUPPORT = OUT / '广场林团保存网格根位.json'
LIBRARY = OUT / '北门校外林团.blend'
CITY = ROOT / '道路/北门接回'
CITY_COLLECTION = 'R17 · 北门牌坊及滨江接回'
GROVES = 'R17 · 北门校外两翼林团'
TAG = 'r17_north_gate_groves'
ZONE = (100., 640., 296., 748.)
PLANTABLE_MASK_SURFACES = {'R15/CITY/GROUND/city_ground', 'R15/CITY/GROUND/withheld_planting',
                           'R15/CITY/GROUND/registered_context', 'R15/NORTH/PLAZA-BEARING-DECK',
                           'R15/NORTH/R07-PAVING-UNITS'}
FORECOURT_BEARING_LAYERS = {'R15/NORTH/PLAZA-BEARING-DECK', 'R15/NORTH/R07-PAVING-UNITS'}
sys.path.insert(0, str(HERE))
from garden_instances_r17 import tree_batch
from north_landmarks_r17 import group, low_beds
from survey_north_landmarks_r17 import contains


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def dumped(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')


def key(obj):
    return str(obj.get('component_id') or obj.get('feature_id') or obj.name)


def gate_existing(scene):
    gate = scene.collection.children.get(CITY_COLLECTION)
    if gate is None:
        raise ValueError('Append the verified North Gate road package before the planting layer')
    return {key(o): list(o.matrix_world.translation) for o in gate.all_objects
            if o.type == 'EMPTY' and o.get('r17_north_gate_recovery') == 'planting' and not o.hide_render}


def ground_grid(scene):
    grid = defaultdict(list)
    for obj in scene.objects:
        name = key(obj)
        authored = name.startswith(('R15/CITY/GROUND/', 'R15/CITY/STRUCT/', 'R15/CITY/HARDWARE/',
                                    'R15/NORTH/', 'R15/ROAD/', 'CAMPUS/R07/NORTH/', 'CAMPUS/TERRAIN/', 'CAMPUS/PAVE/'))
        if (obj.type != 'MESH' or obj.hide_render or not obj.data.polygons
                or not (authored or obj.get('r17_bank_surface'))):
            continue
        matrix = obj.matrix_world
        inverse = matrix.inverted()
        corners = np.asarray([matrix @ Vector(p) for p in obj.bound_box], dtype=float)
        left, bottom, min_z = corners.min(axis=0)
        right, top, max_z = corners.max(axis=0)
        x0, y0, x1, y1 = max(left, ZONE[0]), max(bottom, ZONE[1]), min(right, ZONE[2]), min(top, ZONE[3])
        if x0 > x1 or y0 > y1 or min_z > 8. or max_z < 1.4:
            continue
        down = (inverse.to_3x3() @ Vector((0., 0., -1.))).normalized()
        datum = (obj, name, matrix, inverse, down, (left, bottom, right, top))
        for x in range(math.floor(x0 / 8), math.floor(x1 / 8) + 1):
            for y in range(math.floor(y0 / 8), math.floor(y1 / 8) + 1):
                grid[x, y].append(datum)
    if not grid:
        raise ValueError('No actual forecourt terrain or architectural paving is present')
    return grid


def support(grid, deps, x, y):
    top = None
    down_from = Vector((x, y, 11.))
    for obj, name, matrix, inverse, down, limits in grid.get((math.floor(x / 8), math.floor(y / 8)), ()):
        x0, y0, x1, y1 = limits
        if x < x0 - .0003 or x > x1 + .0003 or y < y0 - .0003 or y > y1 + .0003:
            continue
        found, co, front, face = obj.ray_cast(inverse @ down_from, down, distance=13., depsgraph=deps)
        if not found or face < 0 or face >= len(obj.data.polygons):
            continue
        normal = (inverse.transposed().to_3x3() @ front).normalized()
        if normal.z < .50:
            continue
        z = float((matrix @ co).z)
        slot_id = obj.data.polygons[face].material_index
        material = obj.material_slots[slot_id].material if slot_id < len(obj.material_slots) else None
        photo = material.get('r151_mask_source') if material else None
        admits_planting = (name in PLANTABLE_MASK_SURFACES and bool(photo)
                           or obj.get('r17_bank_surface') == 'soil')
        rank = 1 if admits_planting else 2
        if top and (z < top['z_m'] - .00010 or abs(z - top['z_m']) <= .00010 and rank <= top['priority']):
            continue
        top = dict(z_m=round(z, 6), normal=list(normal), component_id=name, face=face, priority=rank,
                   mapped_planting=admits_planting, original_photo_mask=photo,
                   material=material.name if material else None)
    return top


def seats(hit):
    return bool(hit and hit['mapped_planting'] and 2.05 < hit['z_m'] < 5.05 and hit['normal'][2] >= .69)


def mapped_soil(hit, weights):
    return seats(hit) and (hit['component_id'] not in FORECOURT_BEARING_LAYERS or max(weights[:2]) >= .97)


def fit_geo(scene, plan):
    scene.view_layers[0].update()
    existing = gate_existing(scene)
    expected = plan['preserved_city_trees']
    if set(existing) != set(expected) or any(math.dist(p, existing[k]) > .01 for k, p in expected.items()):
        raise ValueError('The six recovered forecourt trees do not match the signed road package.')
    deps = bpy.context.evaluated_depsgraph_get()
    grid = ground_grid(scene)
    placed, held, low = [], [], []
    used = [p[:2] for p in existing.values()]
    for tree in plan['candidates']:
        record = {k: v for k, v in tree.items() if k != 'compatible_trials'}
        found = None
        rejected = Counter()
        for trial in tree['compatible_trials']:
            x, y = trial['xy']
            if min(math.dist((x, y), p) for p in used) < 2.65:
                rejected['near_existing_trunk'] += 1
                continue
            hit = support(grid, deps, x, y)
            if not mapped_soil(hit, trial['weights']):
                rejected[hit['component_id'] if hit else 'no_visible_support'] += 1
                continue
            d = min(.35, tree['diameter_m'] * .60)
            ring = [support(grid, deps, x + u, y + v) for u, v in ((d, 0.), (-d, 0.), (0., d), (0., -d))]
            if any(not seats(h) or abs(h['z_m'] - hit['z_m']) > .20 for h in ring):
                rejected['trunk_neighbourhood'] += 1
                continue
            found = {**record, 'x_y_z_m': [x, y, hit['z_m']], 'support': hit, 'trials_blocked': dict(rejected),
                     'root_adjustment_m': math.dist(trial['xy'], tree['source_root_m'][:2]),
                     'photographic_planting_mask_fraction': max(trial['weights'][:2]),
                     'visual_axis_margin_m': trial['axis_crown_clearance_m']}
            break
        if found:
            used.append(found['x_y_z_m'][:2])
            placed.append(found)
        else:
            held.append({**record, 'reason': 'actual top support or adjacent route', 'trials_blocked': dict(rejected)})
    green_failures = Counter()
    for record in plan['low_cover']:
        x, y = record['xy']
        hit = support(grid, deps, x, y)
        if not mapped_soil(hit, record['mask_weights']):
            green_failures[hit['component_id'] if hit else 'missing_upper_surface'] += 1
            continue
        if min(math.dist((x, y), p) for p in used) < .27:
            green_failures['root_neck'] += 1
            continue
        low.append({**record, 'xyz_m': [x, y, hit['z_m'] - .0065], 'normal_xyz': hit['normal'],
                    'component_id': hit['component_id']})
    return dict(trees=placed, held=held, low_cover=low, preserved_city_trees=existing,
                forecast_sha256=sha(FORECAST), ground_failures=dict(green_failures),
                planting_groups=dict(Counter(r['group'] for r in placed)),
                surfaces=dict(Counter(r['support']['component_id'] for r in placed)))


def receipt():
    data = read(SUPPORT)
    if data['forecast_sha256'] != sha(FORECAST):
        raise ValueError('Re-read the saved North Gate surfaces to match the new planting projection.')
    return data


def check_city_anchors(scene, data):
    found = gate_existing(scene)
    stated = data['preserved_city_trees']
    return set(found) == set(stated) and all(math.dist(p, found[k]) < .01 for k, p in stated.items())


def apply(scene):
    data = receipt()
    if not check_city_anchors(scene, data):
        raise ValueError('The signed six city trees must be present at their retained positions.')
    existing = scene.collection.children.get(GROVES)
    if existing:
        if existing.get(TAG) != sha(SUPPORT):
            raise ValueError('This scene has a different North Gate stand of trees.')
        return {'passed': True, 'previously_installed': True, 'collection': GROVES}
    camera = scene.camera
    if not camera:
        raise ValueError('An active camera is required for the shared North Gate tree levels.')
    home = group(scene.collection, GROVES)
    home[TAG] = sha(SUPPORT)
    positions = defaultdict(list)
    for row in data['trees']:
        rx, ry = row['radii_m']
        outward = {**row, 'xy_z_m': row['x_y_z_m'], 'crown_radius_m': max(rx, ry), 'crown_offset_xy_m': (0., 0.),
                   'crown_sector_scales': [1.] * 12, 'original_rotation_rad': row['yaw_rad']}
        positions[row['group'], row['shape']].append(outward)
    for (name, form), rows in positions.items():
        batch = tree_batch(home, name, form, rows, camera, 'adaptive')
        batch['r17_north_gate_groves_role'] = 'trees'
        batch['r17_north_role'] = 'archived_broadleaf'
        scale = batch.data.attributes['plant_scale']
        for i, row in enumerate(rows):
            rx, ry = row['radii_m']
            scale.data[i].vector = (rx / 4., ry / 4., row['height_m'] / 10.)
        batch.data.update()
    for obj in low_beds(group(home, '广场林下与花带的低植'), data['low_cover'], camera):
        obj['r17_north_gate_groves_role'] = 'low_cover'
    return {'passed': True, 'previously_installed': False, 'collection': GROVES, 'trees': len(data['trees']),
            'understory': len(data['low_cover']), 'preserved_city_trees': len(data['preserved_city_trees'])}


def review(scene):
    data = receipt()
    home = scene.collection.children.get(GROVES)
    if not home or home.get(TAG) != sha(SUPPORT) or not check_city_anchors(scene, data):
        return {'passed': False, 'reason': 'Missing or mismatched grove/retained street trees'}
    scene.view_layers[0].update()
    deps = bpy.context.evaluated_depsgraph_get()
    grid = ground_grid(scene)
    road = read(FORECAST)['pedestrian_plan']
    expected = {r['id']: r for r in data['trees']}
    expected_city = data['preserved_city_trees']
    reached = set()
    failures, checked, counts = [], 0, Counter()
    max_gap = 0.
    for obj in home.all_objects:
        role = obj.get('r17_north_gate_groves_role')
        if role not in {'trees', 'low_cover'}:
            continue
        points = [obj.matrix_world @ v.co for v in obj.data.vertices]
        breach = np.flatnonzero(contains([p[:2] for p in points], road))
        if len(breach):
            failures.append({'object': obj.name, 'public_walkway_hits': breach.tolist()})
        if role == 'trees':
            ids = list(obj.get('r17_tree_ids', ()))
            if len(ids) != len(points):
                return {'passed': False, 'reason': 'Stable tree list and saved root count differ'}
            compare = [(i, site) for i, site in enumerate(ids)]
        else:
            compare = [(int(i), None) for i in np.linspace(0, len(points)-1, min(38, len(points)), dtype=int)]
        counts[role] += len(points)
        for index, identifier in compare:
            p = points[index]
            if identifier:
                duplicate = identifier in reached or identifier in expected_city or identifier not in expected
                if duplicate or (Vector(expected[identifier]['x_y_z_m']) - p).length > .01:
                    failures.append({'tree': identifier, 'reason': 'identity or archived coordinate'})
                    continue
                reached.add(identifier)
            hit = support(grid, deps, p.x, p.y)
            checked += 1
            dz = abs(p.z + (.0065 if role == 'low_cover' else 0.) - hit['z_m']) if hit else float('inf')
            if not seats(hit) or dz > .03 or p.y < ZONE[1]:
                failures.append({'object': obj.name, 'index': index, 'support': hit})
            else:
                max_gap = max(max_gap, dz)
    return dict(passed=not failures and set(expected) == reached and counts['low_cover'] == len(data['low_cover']),
                trees=len(reached), lower_cover=counts['low_cover'], sampled_roots=checked, max_gap_m=max_gap,
                failures=failures, preserved_road_trees=len(expected_city), planting_groups=data['planting_groups'],
                supports=data['surfaces'])


def read_city(scene):
    sys.path.insert(0, str(CITY))
    from north_gate17 import apply as apply_city
    apply_city(scene, finish=True)
    scene.view_layers[0].update()


def main():
    scene = bpy.context.scene
    if not scene.get('r17_landmark_planting'):
        raise ValueError('Open the authorized North Lake garden environment as the outdoor survey base.')
    source = Path(bpy.data.filepath)
    source_finger = sha(source)
    read_city(scene)
    plan = read(FORECAST)
    city_path = CITY / 'R17北门滨江材质.blend'
    city_source_key = city_path.relative_to(ROOT.parent).as_posix()
    if sha(city_path) != plan['source_sha256'][city_source_key]:
        raise ValueError('The gate material package differs from the planting-mask study.')
    fitted = fit_geo(scene, plan)
    dumped(SUPPORT, fitted)
    print('Actual North Gate support:', fitted['planting_groups'], fitted['surfaces'],
          'locations held', len(fitted['held']), 'low cover', len(fitted['low_cover']), flush=True)
    if '--survey' in sys.argv:
        return
    installed = apply(scene)
    active = review(scene)
    if not active['passed']:
        raise ValueError('North Gate planting failed its before-save support checks')
    grove = scene.collection.children[GROVES]
    staging = LIBRARY.with_name('北门校外林团_暂存.blend')
    bpy.data.libraries.write(str(staging), {grove}, fake_user=True, compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    read_city(scene)
    with bpy.data.libraries.load(str(staging), link=False) as (archive, local):
        if GROVES not in archive.collections:
            raise ValueError('The saved library lacks the complete grove collection.')
        local.collections = [GROVES]
    scene.collection.children.link(local.collections[0])
    checked = review(scene)
    stable = sha(source) == source_finger
    dumped(OUT / '北门校外林团保存回读.json', dict(passed=checked['passed'] and stable, installed=installed,
           reopened=checked, source_sha256=source_finger, sha256=sha(staging), bytes=staging.stat().st_size,
           external_linked_libraries=len(bpy.data.libraries)))
    if not checked['passed'] or not stable:
        raise ValueError('Keep the North Gate grove staged until the saved package passes.')
    staging.replace(LIBRARY)
    print('North Gate grove library independently appended:', checked, flush=True)


if __name__ == '__main__':
    main()
