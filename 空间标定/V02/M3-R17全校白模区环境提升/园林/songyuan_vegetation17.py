"""Reconcile saved R17 grass and root points after the Songyuan Lake site is restored."""

from collections import Counter
import gzip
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
ROADS = ROOT / '道路/松园湖接回'
OUT = HERE / '松园湖树草接地'
GARDEN = 'R17 · 全校园林'
ARCHIVED = 'R17 · 北湖及岭南松园湖标志群落'
DONORS = 'R17 · 松园湖及松涛园广场接回'
EXCLUSIONS = ROADS / '松园湖硬面与树草排让.geojson'
ROAD_CANDIDATES = ROADS / '园林排让候选与实际源索引.json'
RECORD = 'r17_song_vegetation_receipt'
FACE_TAG = 'r17_song_connected_surface_override'
LAKE_HEIGHT = 8.63832
MASK = 'r17_song_vegetation_omit'
MASK_NODE = 'R17 · 松园湖树草避让'
REBUILT_ROOTS = 'R17 · 松园湖调整树根'
RECT = (246., 327., 473., 407.)
SOFT_NAMES = ('草坡', '草地', '草毯', '草坪', '湿土', 'green verge', 'grass', 'lawn', 'earth', 'soil')
sys.path.insert(0, str(HERE))
from garden_instances_r17 import root_batches
from north_landmarks_r17 import attribute, group, mask_before_instances, read_attr, reseat_anchor, rotation, token
from survey_candidates import cast, classification, root_trials, source_grid
from survey_north_landmarks_r17 import contains


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def mask_group():
    existing = bpy.data.node_groups.get(MASK_NODE)
    if existing:
        return existing
    graph = bpy.data.node_groups.new(MASK_NODE, 'GeometryNodeTree')
    for mode in ('INPUT', 'OUTPUT'):
        graph.interface.new_socket(name='Geometry', socket_type='NodeSocketGeometry', in_out=mode)
    nodes = graph.nodes
    start = nodes.new('NodeGroupInput')
    finish = nodes.new('NodeGroupOutput')
    cut = nodes.new('GeometryNodeDeleteGeometry')
    cut.domain = 'POINT'
    graph.links.new(start.outputs[0], cut.inputs['Geometry'])
    graph.links.new(read_attr(nodes, MASK, 'BOOLEAN'), cut.inputs['Selection'])
    graph.links.new(cut.outputs[0], finish.inputs[0])
    return graph


def mask_values(data, name):
    flags = np.zeros(len(data.vertices), dtype=bool)
    present = data.attributes.get(name)
    if present:
        present.data.foreach_get('value', flags)
    return flags


def hide_points(obj, selected):
    if not selected.any():
        return
    attribute(obj.data, MASK, 'BOOLEAN', selected)
    modifier = obj.modifiers.new('松园湖保留通行净边', 'NODES')
    modifier.node_group = mask_group()
    obj.modifiers.move(len(obj.modifiers) - 1, 0)


def footprint(plan, points, classes):
    if not len(points):
        return np.zeros(0, dtype=bool)
    inside = np.zeros(len(points), dtype=bool)
    for shape in plan:
        if shape['properties']['kind'] in classes:
            inside |= contains(points, shape['geometry'])
    return inside


def common_class(obj, index, original, material):
    flags = obj.data.attributes.get(FACE_TAG)
    if flags and flags.domain == 'FACE':
        role = flags.data[index].value
        if role in (1, 4):
            return 'paving'
        if role == 2:
            return 'soil'
    if obj.get('r17_song_source'):
        label = str(obj.get('component_id') or obj.get('feature_id') or obj.name)
        if label == 'R10/LAKE/BED':
            return 'water'
        if label == 'R11.SHORE.soft.closed-banks':
            return 'bank'
        descriptor = material.name.lower() if material else ''
        if any(term in descriptor for term in SOFT_NAMES):
            return 'soil'
        return 'paving'
    return original


def active_donors(scene):
    original = scene.collection.children.get(DONORS)
    display = scene.collection.children.get('R17 · 松园湖就地拼合的场地显示')
    if not original or not display:
        raise ValueError('Apply the verified Songyuan Lake road and plaza assembly first.')
    return original


def surface_reader(scene):
    active_donors(scene)
    scene.view_layers[0].update()
    grid = source_grid(scene, additional_collections=(DONORS,))
    deps = bpy.context.evaluated_depsgraph_get()

    def probe(x, y, z):
        return cast(x, y, z, grid, deps, above=3.8, below=4.7, surface_kind_for_face=common_class)

    return probe


def inside_area(points, margin=0.):
    left, bottom, right, top = RECT
    return ((points[:, 0] >= left - margin) & (points[:, 0] <= right + margin)
            & (points[:, 1] >= bottom - margin) & (points[:, 1] <= top + margin))


def xyz_world(obj):
    a = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
    obj.data.vertices.foreach_get('co', a.ravel())
    m = obj.matrix_world
    return a @ np.asarray(m.to_3x3(), dtype=np.float64).T + np.asarray(m.translation)


def suitable_leaf(hit, soft_codes, above_lake):
    return (classification(hit, soft_codes) == 'soil_candidate' and hit['normal_z'] >= .58
            and (not above_lake or hit['z_m'] >= LAKE_HEIGHT + .008))


def reachable_bank_leaf(x, y, z, plan, probe, soft_codes):
    trials = [(x + d * math.cos(a), y + d * math.sin(a)) for d in (.14, .25, .37, .49)
              for a in np.linspace(0., math.tau, 12, endpoint=False)]
    inside = footprint(plan, trials, {'soft'})
    for i, (a, b) in enumerate(trials):
        if inside[i]:
            hit = probe(a, b, z + .0048)
            if suitable_leaf(hit, soft_codes, True):
                return float(a), float(b), hit
    return None


def update_grass(objects, plan, probe, soft_codes, seeds):
    decisions = []
    inherited = set()
    for obj in objects:
        if obj.get('r17_garden_role') != 'ground_point_instances':
            continue
        positions = xyz_world(obj)
        old_omissions = mask_values(obj.data, 'r17_landmark_omit')
        selected = np.flatnonzero(inside_area(positions) & ~old_omissions)
        if not len(selected):
            continue
        xy = positions[selected, :2]
        hard = footprint(plan, xy, {'paving', 'threshold', 'water'})
        tolerant = footprint(plan, xy, {'soft'})
        prior_tilt = obj.data.attributes.get('ground_rotation')
        culled = np.zeros(len(positions), dtype=bool)
        local = obj.matrix_world.inverted()
        for n, i in enumerate(selected):
            x, y, z = positions[i]
            seed = seeds.get(token(x, y))
            if not (hard[n] or tolerant[n] or seed):
                continue
            if seed:
                inherited.add(seed['candidate_index_zero_based'])
            hit = probe(x, y, z + .0048)
            entry = dict(object=obj.name, vertex=int(i), source_index=seed['candidate_index_zero_based'] if seed else None,
                         old_xyz_m=[float(x), float(y), float(z)], initial_surface=hit)
            sealed = (hard[n] and not tolerant[n]) or bool(seed and seed['decision'] == 'send_to_garden_hard_cut')
            good = suitable_leaf(hit, soft_codes, tolerant[n])
            if tolerant[n] and not sealed and not good:
                revised = reachable_bank_leaf(x, y, z, plan, probe, soft_codes)
                if revised:
                    x, y, hit = revised
                    good = True
            if sealed or not good:
                culled[i] = True
                decisions.append({**entry, 'action': 'hide', 'reason': 'hard_or_water' if sealed else 'dry_bank_support_absent'})
            else:
                target = [float(x), float(y), hit['z_m'] - .0048]
                if abs(target[2] - z) <= .001 and not seed:
                    continue
                obj.data.vertices[i].co = local @ Vector(target)
                if prior_tilt:
                    yaw = prior_tilt.data[i].vector.z
                    prior_tilt.data[i].vector = rotation(hit['normal_xyz'], yaw)
                decisions.append({**entry, 'action': 'reseat', 'xyz_m': target, 'surface': hit})
        obj.data.update()
        hide_points(obj, culled)
    return decisions, inherited


def profiles():
    base = read(HERE / '接地复筛/tree_candidates.json')
    rows = {r['id']: r for r in base['proposed']}
    archive = HERE / '北湖标志群落/北湖落位与旧植被修整.json.gz'
    with gzip.open(archive, 'rt', encoding='utf-8') as source:
        linked = json.load(source)['trees']
    for r in linked:
        rows[r['id']] = {**r, 'form': r['role'], 'diameter_m': r['width_m'], 'candidate_origin': 'archived_site',
                         'visual_band': 'hero' if r['role'] == 'fig_buttressed' else 'middle', 'district': r['group']}
    return rows


def tree_locations(objects):
    result = []
    for obj in objects:
        if obj.hide_render:
            continue
        role = obj.get('r17_garden_role')
        if role == 'hero_tree_instance':
            p = tuple(obj.matrix_world.translation)
            if inside_area(np.asarray([p]), margin=2.)[0]:
                result.append((obj, None, obj['r17_tree_id'], p))
        elif role == 'tree_point_instances' or obj.get('r17_north_role') == 'palms':
            coords = xyz_world(obj)
            ids = obj.get('r17_tree_ids') or obj.get('r17_north_ids', ())
            if len(coords) != len(ids):
                raise ValueError(f'R17 tree positions and IDs differ for {obj.name}')
            earlier = mask_values(obj.data, 'r17_landmark_omit')
            for i in np.flatnonzero(inside_area(coords, margin=2.) & ~earlier):
                result.append((obj, int(i), ids[i], tuple(float(p) for p in coords[i])))
    return result


def choose_footing(x, y, z, radius, occupied, plan, probe, soft_codes):
    shifts = (.27, .44, .65, .84, 1.04, 1.24, 1.45)
    directions = np.linspace(0., math.tau, 14, endpoint=False)
    proposed = np.asarray([(x, y)] + [(x + d * math.cos(a), y + d * math.sin(a)) for d in shifts for a in directions])
    circle = np.asarray([(0., 0.), (radius, 0.), (-radius, 0.), (0., radius), (0., -radius),
                         (radius * .71, radius * .71), (-radius * .71, radius * .71),
                         (radius * .71, -radius * .71), (-radius * .71, -radius * .71)])
    ring = proposed[:, None, :] + circle[None, :, :]
    boundary_hit = footprint(plan, ring.reshape((-1, 2)), {'paving', 'threshold', 'water'}).reshape(ring.shape[:2])
    for i, (site, touches_road) in enumerate(zip(proposed, boundary_hit)):
        if touches_road.any() or (i > 0 and any(math.dist(site, other) < 1.80 for other in occupied)):
            continue
        a, b = map(float, site)
        hit = probe(a, b, z)
        if classification(hit, soft_codes, woody=True) != 'soil_candidate' or hit['normal_z'] < .64:
            continue
        return [a, b, hit['z_m']], hit
    return None


def update_trees(objects, plan, probe, soft_codes, legacy_rows, tree_seeds):
    trees = tree_locations(objects)
    occupied = {identifier: p[:2] for _, _, identifier, p in trees}
    groups = {}
    decisions = []
    for obj, i, identifier, p in trees:
        if identifier not in legacy_rows:
            continue
        profile = legacy_rows[identifier]
        radius = min(.80, max(.25, profile['diameter_m'] * .54 + .12))
        x, y, z = p
        near = [(x, y), (x + radius, y), (x - radius, y), (x, y + radius), (x, y - radius)]
        if identifier not in tree_seeds and not any(footprint(plan, near, {'paving', 'threshold', 'soft', 'water'})):
            continue
        occupied.pop(identifier)
        target = choose_footing(x, y, z, radius, list(occupied.values()), plan, probe, soft_codes)
        entry = dict(object=obj.name, vertex=i, id=identifier, old_xyz_m=list(p))
        if obj.type == 'MESH' and obj.name not in groups:
            groups[obj.name] = np.zeros(len(obj.data.vertices), dtype=bool)
        if not target:
            if i is None:
                obj.hide_render = obj.hide_viewport = True
            else:
                groups[obj.name][i] = True
            decisions.append({**entry, 'action': 'hide', 'reason': 'no_safe_root_site_in_local_neighbourhood'})
            continue
        xyz, hit = target
        occupied[identifier] = xyz[:2]
        if math.dist(p, xyz) <= .001 and identifier not in tree_seeds:
            continue
        if i is None:
            reseat_anchor(obj, xyz)
        else:
            obj.data.vertices[i].co = obj.matrix_world.inverted() @ Vector(xyz)
        decisions.append({**entry, 'action': 'reseat', 'xyz_m': xyz, 'surface': hit,
                          'horizontal_move_m': math.dist(p[:2], xyz[:2])})
    for name, flags in groups.items():
        obj = bpy.data.objects.get(name)
        obj.data.update()
        hide_points(obj, flags)
    return decisions


def replace_spurs(scene, objects, changes, legacy_rows, probe, soft_codes):
    retired = []
    reroot = set()
    moved = {r['id']: r for r in changes if r['action'] == 'hide' or math.dist(r['old_xyz_m'], r['xyz_m']) > .003}
    if not moved:
        return retired, 0
    for obj in objects:
        if obj.get('r17_garden_role') != 'seated_wood_roots' or not obj.get('r17_root_support_controls'):
            continue
        start = 0
        flags = np.zeros(len(obj.data.vertices), dtype=bool)
        for row in json.loads(obj['r17_root_support_controls']):
            end = row['tip_ring_start'] + row['tip_ring_vertices']
            if row['tree'] in moved:
                flags[start:end] = True
                retired.append(dict(object=obj.name, source_tree=row['tree'], vertices=[start, end]))
                if moved[row['tree']]['action'] == 'reseat':
                    reroot.add(row['tree'])
            start = end
        hide_points(obj, flags)
    root_journal = {}
    new_sites = []
    for identifier in sorted(reroot):
        row = {**legacy_rows[identifier], 'xy_z_m': moved[identifier]['xyz_m']}
        trials = root_trials(row, probe, soft_codes)
        if trials:
            new_sites.append(row)
            root_journal[identifier] = {'root_trials': trials}
    total = 0
    if new_sites:
        home = group(scene.collection, REBUILT_ROOTS)
        for obj, controls in root_batches(home, new_sites, root_journal):
            obj['r17_root_support_controls'] = json.dumps(controls, ensure_ascii=False, separators=(',', ':'))
            total += len(controls)
    return retired, total


def garden_objects(scene):
    groups = [scene.collection.children.get(label) for label in (GARDEN, ARCHIVED)]
    if not all(groups):
        raise ValueError('Open the R17 R3 garden environment or an assembly based on it.')
    return list(dict.fromkeys(o for g in groups for o in g.all_objects))


def apply(scene):
    donors = active_donors(scene)
    mask_stamp = sha(EXCLUSIONS)
    present = scene.get(RECORD)
    if present:
        saved = json.loads(present)
        if saved['mask_sha256'] != mask_stamp or saved['road_stage'] != donors.get('r17_song_stage'):
            raise ValueError('Reopen the earlier R3 garden to apply this Songyuan road revision.')
        return saved['summary']
    records = read(ROAD_CANDIDATES)
    seeds = {token(*r['current_xyz_m'][:2]): r for r in records['leaf_rows'] if r['active']}
    tree_seeds = {r['id'] for r in records['tree_rows']}
    plan = read(EXCLUSIONS)['features']
    reader = surface_reader(scene)
    soft_codes = set(read(HERE / 'layout_controls.json')['soft_terrain_codes'])
    snapshot = garden_objects(scene)
    tree_profiles = profiles()
    grass, inherited = update_grass(snapshot, plan, reader, soft_codes, seeds)
    trees = update_trees(snapshot, plan, reader, soft_codes, tree_profiles, tree_seeds)
    retired, spurs = replace_spurs(scene, snapshot, trees, tree_profiles, reader, soft_codes)
    summary = dict(passed=True, grass=dict(Counter(r['action'] for r in grass)),
                   roadway_candidate_points_found=len(inherited),
                   missing_roadway_candidate_points=sorted({r['candidate_index_zero_based'] for r in seeds.values()} - inherited),
                   tree_adjustments=trees, retired_root_spurs=len(retired), rebuilt_root_spurs=spurs)
    soft_indices = {r['candidate_index_zero_based'] for r in seeds.values() if r['decision'] == 'survey_reseat_on_soft_contact'}
    summary['soft_shore_followup'] = [r for r in grass if r['source_index'] in soft_indices]
    state = dict(mask_sha256=mask_stamp, road_stage=donors.get('r17_song_stage'),
                 grass=grass, trees=trees, retired_roots=retired, summary=summary)
    scene[RECORD] = json.dumps(state, ensure_ascii=False, separators=(',', ':'))
    return summary


def review(scene):
    raw = scene.get(RECORD)
    if not raw or not scene.collection.children.get(DONORS):
        return {'passed': False, 'reason': 'Missing Songyuan road or vegetation receipt'}
    receipt = json.loads(raw)
    if receipt['mask_sha256'] != sha(EXCLUSIONS):
        return {'passed': False, 'reason': 'Current planting is based on an earlier projection'}
    probe = surface_reader(scene)
    objects = {o.name: o for o in garden_objects(scene)}
    soft_codes = set(read(HERE / 'layout_controls.json')['soft_terrain_codes'])
    shape_keys = {'tree': receipt['trees'], 'grass': receipt['grass']}
    seen_masks = {}
    issues, rechecked, largest = [], Counter(), 0.

    def saved_mask(obj):
        if obj.name not in seen_masks:
            if not mask_before_instances(obj, MASK_NODE):
                issues.append({'object': obj.name, 'reason': 'mask_missing_before_instancing'})
            seen_masks[obj.name] = mask_values(obj.data, MASK)
        return seen_masks[obj.name]

    for role, rows in shape_keys.items():
        for row in rows:
            obj = objects.get(row['object'])
            i = row['vertex']
            if not obj or i is not None and i >= len(obj.data.vertices):
                issues.append({'object': row['object'], 'vertex': i, 'reason': 'missing_saved_plant_anchor'})
                continue
            if row['action'] == 'hide':
                hidden = obj.hide_render and obj.hide_viewport if i is None else bool(saved_mask(obj)[i])
                if not hidden:
                    issues.append({'object': obj.name, 'vertex': i, 'reason': 'hard_surface_plant_still_visible'})
                rechecked['hidden_' + role] += int(hidden)
                continue
            p = obj.matrix_world.translation if i is None else obj.matrix_world @ obj.data.vertices[i].co
            position_error = (p - Vector(row['xyz_m'])).length
            z = p.z + (.0048 if role == 'grass' else 0.)
            floor = probe(p.x, p.y, z)
            state = classification(floor, soft_codes, woody=role == 'tree')
            gap = abs(floor['z_m'] - z) if floor else None
            if state != 'soil_candidate' or gap is None or gap > .03 or position_error > .01:
                issues.append({'object': obj.name, 'vertex': i, 'reason': state, 'support_error_m': gap,
                               'placement_error_m': position_error})
            else:
                largest = max(largest, gap)
                rechecked['reseated_' + role] += 1
    for row in receipt['retired_roots']:
        obj = objects.get(row['object'])
        a, b = row['vertices']
        if not obj or not saved_mask(obj)[a:b].all():
            issues.append({'object': row['object'], 'root': row['source_tree'], 'reason': 'retired_spur_visible'})
    rebuilt = scene.collection.children.get(REBUILT_ROOTS)
    if rebuilt:
        for obj in rebuilt.all_objects:
            for row in json.loads(obj.get('r17_root_support_controls', '[]')):
                x, y, z = row['tip']
                hit = probe(x, y, z)
                if classification(hit, soft_codes, woody=True) != 'soil_candidate' or abs(hit['z_m'] - z) > .03:
                    issues.append({'root': row['tree'], 'reason': 'unsupported_rebuilt_spur', 'tip': row['tip']})
                rechecked['rebuilt_root_spurs'] += 1
    missing = receipt['summary']['missing_roadway_candidate_points']
    handoff = read(ROAD_CANDIDATES)
    expected_hidden = {r['candidate_index_zero_based'] for r in handoff['leaf_rows']
                       if r['active'] and r['decision'] == 'send_to_garden_hard_cut'}
    hidden = {row['source_index'] for row in receipt['grass'] if row['action'] == 'hide'}
    in_road = sorted(expected_hidden - hidden)
    return dict(passed=not issues and not missing and not in_road, checked=dict(rechecked), errors=issues,
                missing_referenced_leaves=missing, active_hard_candidate_indices=in_road, max_reseating_gap_m=largest)


def main():
    scene = bpy.context.scene
    if not scene.get('r17_landmark_planting'):
        raise ValueError('Open the R3 garden environment for the saved Songyuan Lake vegetation check.')
    origin = Path(bpy.data.filepath)
    original = sha(origin)
    sys.path.insert(0, str(ROADS))
    from north_landmarks_r17 import review as review_north
    from songyuan17 import apply as bring_road
    finish = '--white' not in sys.argv
    activated = bring_road(scene, finish=finish)
    planted = apply(scene)
    checked = review(scene)
    libraries = [dict(path=lib.filepath, linked_id_count=len(lib.users_id)) for lib in bpy.data.libraries]
    retained_north = review_north(scene)
    repeated = apply(scene) == planted
    OUT.mkdir(exist_ok=True)
    path = OUT / ('松园湖材质树草接地回读.json' if finish else '松园湖白模树草接地回读.json')
    result = dict(passed=checked['passed'] and retained_north.get('passed') and original == sha(origin) and repeated,
                  source_sha256=original, road_attachment=activated, installed=planted,
                  repeated_apply_identical=repeated, checked=checked, north_garden_after_south_lake=retained_north,
                  append_library_records=libraries)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Songyuan vegetation:', checked, 'North Lake retained:', retained_north.get('passed'), flush=True)
    if not result['passed']:
        raise ValueError('Songyuan R3 planting checks did not pass; inspect the vegetation receipt.')


if __name__ == '__main__':
    main()
