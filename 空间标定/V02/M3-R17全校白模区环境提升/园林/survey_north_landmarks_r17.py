"""Read the joined North Lake white model before placing or lifting any vegetation."""

from collections import Counter, defaultdict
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
OUT = HERE / '北湖标志群落'
WHITE = ROOT / '预审/北湖接合白模.blend'
MASK_PATH = OUT / '北湖标志种植排让.geojson'
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from survey_candidates import cast, classification, read, root_trials, source_grid


ARCHIVED_SOIL = {
    'R10-T-AH-02': ('CAMPUS/TERRAIN/1/1/0', '全校 · site', 9.932200, 453096, 13),
    'R10-T-AH-04': ('CAMPUS/TERRAIN/1/1/0', '全校 · site', 9.921903, 453040, 13),
    'R16/TREES/T-FS-S-02': ('CAMPUS/TERRAIN/0/1/0', '全校 · grade', 9.615257, 463538, 16),
}


def archived_soil_at_root(row, hit, x, y):
    evidence = ARCHIVED_SOIL.get(row['id'])
    if not evidence or not hit or math.dist((x, y), row['source_root_m'][:2]) > .001:
        return None
    feature, material, z, face, code = evidence
    if (hit['feature_id'] != feature or hit['material'] != material or abs(hit['z_m'] - z) > .002
            or not hit['baseline_triangle_layer'] or hit['normal_z'] < .85
            or hit['saved_surface_kind'] is not None or hit['source_surface_code'] not in {None, code}):
        return None
    return dict(baseline_surface=feature, frozen_tin_face=face, frozen_tin_code=code, frozen_tin_z_m=z,
                basis='Frozen R09 face and matching saved surface, with same-root R11 or R16 soil evidence')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def contains(points, polygon):
    """Array containment for the simple geometric plan, with independent saved-surface checks later."""
    a = np.asarray(points, dtype=float)

    def ring(coords):
        out = np.zeros(len(a), dtype=bool)
        for (x0, y0), (x1, y1) in zip(coords, coords[1:]):
            if abs(y1 - y0) < 1e-13:
                continue
            on = ((y0 > a[:, 1]) != (y1 > a[:, 1]))
            line = (a[:, 1] - y0) * (x1 - x0) / (y1 - y0) + x0
            out ^= on & (a[:, 0] < line)
        return out

    kind, coords = polygon['type'], polygon.get('coordinates', ())
    if not coords:
        return np.zeros(len(a), dtype=bool)
    if kind == 'Polygon':
        result = ring(coords[0])
        for hole in coords[1:]:
            result &= ~ring(hole)
        return result
    if kind == 'MultiPolygon':
        result = np.zeros(len(a), dtype=bool)
        for shape in coords:
            result |= contains(a, {'type': 'Polygon', 'coordinates': shape})
        return result
    return np.zeros(len(a), dtype=bool)


def geographic_shapes():
    a = read(MASK_PATH)
    b = read(HERE / '布局草案/layout_masks.geojson')
    return {f['properties']['id']: f['geometry'] for f in a['features'] + b['features']}


def revised_components(scene):
    patched = {}
    for o in scene.objects:
        tag = o.get('r17_bank_surface')
        if not tag or o.type != 'MESH' or o.hide_render:
            continue
        key = str(o.get('component_id') or o.get('feature_id') or o.name)
        m = o.matrix_world
        corners = np.array([list(m @ Vector(p)) for p in o.bound_box])
        if key in patched:
            raise ValueError(f'Duplicate saved bank component {key}')
        points = np.empty((len(o.data.vertices), 3), dtype=np.float32)
        o.data.vertices.foreach_get('co', points.ravel())
        global_points = points @ np.array(m.to_3x3(), dtype=np.float64).T + np.array(m.translation)
        coordinate_bins = np.rint(global_points * 10000.).astype('<i8')
        loops = np.empty(len(o.data.loops), dtype='<i4')
        polygon_sizes = np.empty(len(o.data.polygons), dtype='<i4')
        o.data.loops.foreach_get('vertex_index', loops)
        o.data.polygons.foreach_get('loop_total', polygon_sizes)
        mesh = hashlib.sha256(coordinate_bins.tobytes())
        mesh.update(loops.tobytes())
        mesh.update(polygon_sizes.tobytes())
        patched[key] = dict(role=str(tag), bounds_m=[corners.min(axis=0).tolist(), corners.max(axis=0).tolist()],
                            vertices=len(points), faces=len(polygon_sizes), world_mesh_sha256=mesh.hexdigest())
    if not {'soil', 'water', 'stone', 'paving'}.issubset({p['role'] for p in patched.values()}):
        if not {'soil', 'water', 'stone'}.issubset({p['role'] for p in patched.values()}):
            raise ValueError('Saved North Lake scene did not expose the authored soil, water and stone components')
    return patched


def north_zone(plan_shapes, candidates):
    xy = np.asarray(candidates)
    y = xy[:, 1]
    # The saved 12-28 m grade transitions are inside this conservative screen, including the south approach.
    return ((xy[:, 0] > 86.) & (xy[:, 0] < 229.) & (y >= 449.) & (y <= 640.)
            & contains(xy, plan_shapes['campus']))


def original_group(data):
    r = [o for o in data['proposed'] if o['xy_z_m'][1] <= 640.]
    table = read(HERE / '接地复筛/保存环境试算.json')
    checked = read(HERE / '接地复筛/建筑场地树脚复核.json')
    supported = {x['id']: x for x in table['points'] if x['state'] == 'soil_candidate'}
    held = {x['id'] for x in checked['matches_and_exceptions'] if x['state'] != 'soil_candidate'}
    return [{**row, 'old_root_m': supported[row['id']]['resolved_xyz_m']} for row in r
            if row['id'] in supported and row['id'] not in held]


def fit_landmark(row, probe, use, shapes):
    raw = np.asarray(row['source_root_m'], dtype=float)
    x, y, z = raw
    low = row['role'] == 'low_palm'
    tall = row['role'] == 'tall_palm'
    lake = row['group'] in {'west_palms', 'east_palms', 'shore_low_palms'}
    limit = .70 if low else 1.42 if tall else .87
    axis_x = 142.6193732681 + (y - 486.4369897562) * .20074
    outward = -1.0 if x < axis_x else 1.0
    if lake:
        sites = [(x, y)] + [(x + outward * s, y + t) for t in (0., .22, -.22)
                            for s in (.21, .40, .62, .83, 1.04, 1.24, 1.42) if math.hypot(s, t) <= limit]
    else:
        sites = [(x, y)] + [(x + d * math.cos(k * math.pi / 4), y + d * math.sin(k * math.pi / 4))
                            for d in (.31, .58, limit) for k in range(8)]
    sites = sorted(set(sites), key=lambda p: (math.dist((x, y), p), p[0], p[1]))
    clipped = contains(sites, shapes['R15.2_wet_edge']) if lake else np.zeros(len(sites), dtype=bool)
    clipped |= contains(sites, shapes['scholar_house_entry'])
    inside = contains(sites, shapes['campus'])
    for i, (px, py) in enumerate(sites):
        if clipped[i] or not inside[i] or py > 640:
            continue
        hit = probe(px, py, z)
        state = classification(hit, use, woody=True)
        archived = archived_soil_at_root(row, hit, px, py)
        if (state != 'soil_candidate' and archived is None) or hit['normal_z'] < (.68 if low else .61):
            continue
        if lake and hit['z_m'] < 2.5348899364471436 + .014:
            continue
        seated = [px, py, hit['z_m']]
        return {**row, 'xyz_m': seated, 'normal_xyz': hit['normal_xyz'], 'support_id': hit['feature_id'],
                'support_kind': 'archived_registered_soil' if archived else hit['saved_surface_kind'], 'support_archive': archived,
                'root_xy_adjustment_m': round(math.dist((x, y), (px, py)), 4)}
    return None


def new_ground(rows, probe, use, shapes):
    xy = np.array([r['xy'] for r in rows])
    clipped = contains(xy, shapes['R15.2_dry_edge'])
    landing = contains(xy, shapes['scholar_house_entry'])
    cases = Counter()
    seated = []
    for i, (r, (x, y)) in enumerate(zip(rows, xy)):
        if landing[i]:
            cases['scholar_house_entry'] += 1
            continue
        if clipped[i]:
            cases['water_or_cap'] += 1
            continue
        hit = probe(x, y, 3.35)
        state = classification(hit, use)
        if state != 'soil_candidate':
            cases[state] += 1
            continue
        if hit['z_m'] < 2.551 or hit['normal_z'] < .65:
            cases['wet_or_steep'] += 1
            continue
        cases['accepted'] += 1
        seated.append({**r, 'xyz_m': [x, y, hit['z_m'] - .0065], 'normal_xyz': hit['normal_xyz'],
                       'support_id': hit['feature_id']})
    return seated, dict(cases)


def prepare_fans(row, probe, use):
    root = row['xyz_m']
    old = row['role'] == 'fig_buttressed' or row.get('visual_band') == 'hero'
    anchors = {'id': row['id'], 'form': row['role'], 'candidate_origin': 'photo_site' if old else 'archived_site',
               'diameter_m': row['width_m'], 'xy_z_m': root, **row}
    return root_trials(anchors, probe, use)


def changes_to_old(plan, plants, probe, use, shapes):
    old_trees = original_group(read(HERE / '接地复筛/tree_candidates.json'))
    authorized = [r for r in plants if r['role'] != 'low_palm']
    woody = np.asarray([r['xyz_m'][:2] for r in authorized])
    signals = np.asarray([r['role'] in {'tall_palm', 'fan_palm'} for r in authorized])
    if len(woody) == 0:
        raise ValueError('No source-backed landmark trees obtained supported roots')
    height = np.asarray([r['height_m'] for r in authorized])
    blocked_old = {r['id']: r for r in plan['original_crown_review']}
    changes = []
    tests = np.array([r['old_root_m'] for r in old_trees])
    locations = north_zone(shapes, tests[:, :2])
    dry = contains(tests[:, :2], shapes['R15.2_dry_edge'])
    entry = contains(tests[:, :2], shapes['scholar_house_entry'])
    for row, current, relevant, newly_wet, landing in zip(old_trees, tests, locations, dry, entry):
        if landing:
            changes.append(dict(id=row['id'], action='hide', reason='scholar_house_entry'))
            continue
        d = np.linalg.norm(woody - current[:2], axis=1)
        score = np.where(signals, 2.3, np.where(height > 9., 2.45, 1.48))
        nearest = np.argmin(d / score)
        if d[nearest] < score[nearest]:
            changes.append(dict(id=row['id'], action='hide', reason='restored_archived_stem',
                                superseded_with=authorized[nearest]['id']))
            continue
        review = blocked_old.get(row['id'])
        if review and review['reason'] == 'palm_row_competition' and any(r['id'] == review['archetypal_id'] for r in plants):
            changes.append(dict(id=row['id'], action='hide', reason='existing_generic_crown_in_royal_palm_row'))
            continue
        if not relevant:
            continue
        x, y, z = current
        hit = probe(x, y, z)
        state = 'restored_water_or_stone' if newly_wet else classification(hit, use, woody=True)
        if state != 'soil_candidate':
            changes.append(dict(id=row['id'], action='hide', reason=state))
            continue
        if abs(hit['z_m'] - z) > .003 or hit['saved_surface_kind'] == 'soil':
            recovery = {'id': row['id'], 'action': 'reseat', 'old_xyz_m': current.tolist(), 'xyz_m': [x, y, hit['z_m']],
                        'normal_xyz': hit['normal_xyz'], 'reason': 'north_context_grade'}
            if row['visual_band'] in {'hero', 'near'} and row['form'] not in {'palm_upright', 'palm_leaning'}:
                shape = {**row, 'xy_z_m': recovery['xyz_m']}
                recovery['fans'] = root_trials(shape, probe, use)
                recovery['profile'] = shape
            changes.append(recovery)
    return changes


def existing_ground(new_lower, probe, use, shapes):
    folder = HERE / '接地复筛'
    with np.load(folder / 'ground_surface_eligibility.npz', allow_pickle=False) as f, np.load(
        folder / 'ground_building_eligibility.npz', allow_pickle=False
    ) as jobs, np.load(folder / 'ground_candidates.npz', allow_pickle=False) as original:
        use_ids = f['valid'] & jobs['valid']
        xyz = f['xyz'][use_ids]
        normals = f['normal'][use_ids]
        yaw = original['rotation_z'][use_ids]
    local = north_zone(shapes, xyz[:, :2])
    wet = contains(xyz[:, :2], shapes['R15.2_dry_edge'])
    landing = contains(xyz[:, :2], shapes['scholar_house_entry'])
    lower = np.asarray([r['xyz_m'][:2] for r in new_lower])
    candidates = np.flatnonzero(local)
    rows = []
    tile = defaultdict(list)
    for x, y in lower:
        tile[(math.floor(x * 2), math.floor(y * 2))].append((x, y))
    for i in candidates:
        x, y, z = map(float, xyz[i])
        if landing[i]:
            rows.append(dict(xy=[x, y], action='hide', reason='scholar_house_entry'))
            continue
        if wet[i]:
            rows.append(dict(xy=[x, y], action='hide', reason='restored_water_or_stone'))
            continue
        hit = probe(x, y, z + .0048)
        state = classification(hit, use)
        if state != 'soil_candidate':
            rows.append(dict(xy=[x, y], action='hide', reason=state))
            continue
        a, b = math.floor(x * 2), math.floor(y * 2)
        dense = any(math.hypot(x - u, y - v) < .158
                    for m in range(a-1, a+2) for n in range(b-1, b+2) for u, v in tile[(m, n)])
        if dense:
            rows.append(dict(xy=[x, y], action='hide', reason='restored_shore_low_growth'))
            continue
        delta = abs(hit['z_m'] - z - .0048)
        alignment = np.dot(hit['normal_xyz'], normals[i])
        if delta > .002 or alignment < .998:
            rows.append(dict(xy=[x, y], action='reseat', z=hit['z_m']-.0048, normal=hit['normal_xyz'],
                             yaw=float(yaw[i]), reason='north_context_grade', support_id=hit['feature_id']))
    return rows


def f01_view_clues(plan, restored):
    source = plan['registrations']['gate_axis']
    eye = np.asarray(source['eye_xyz'])
    target = np.asarray(source['aim_xyz'])
    optical = target[:2] - eye[:2]
    optical /= np.linalg.norm(optical)
    right = np.array([optical[1], -optical[0]])
    selected = [r for r in restored if r['group'] in {'west_palms', 'east_palms', 'shore_low_palms',
                                                       'north_lake_backing', 'inner_east_gate'}]
    axes = []
    for r in selected:
        p = np.asarray(r['xyz_m'][:2])
        ahead = float((p - eye[:2]) @ optical)
        if 17. <= ahead <= 170.:
            offset = abs(float((p - eye[:2]) @ right))
            margin = offset - max(r['radii_m'])
            axes.append({'id': r['id'], 'minimum_axis_clear_m': round(margin, 3)})
    # Derive a façade probe band between the two plan corners of the saved podium glass cladding.
    west_face_ends = np.asarray([[109.98, 508.4], [128.42, 617.2]])
    envelope = [r for r in selected if r['xyz_m'][0] < 156. and r['xyz_m'][1] > eye[1]]
    fractions = []
    for y in (526., 537., 550., 563., 578., 594.):
        x = np.interp(y, west_face_ends[:, 1], west_face_ends[:, 0])
        vanishing = (np.array([x, y]) - eye[:2]) @ optical
        side = (np.array([x, y]) - eye[:2]) @ right
        if vanishing < 0. or abs(side) > vanishing * 18.5 / source['lens_36mm_sensor_mm']:
            continue
        for z in (8.8, 13.8, 18.2):
            p = np.array([x, y, z])
            ray = p - eye
            protected = False
            for r in envelope:
                a = np.asarray(r['xyz_m'])
                h = r['height_m']
                b = a + np.array([0., 0., h * .76])
                sizes = np.array([*r['radii_m'], max(.17, h * .22)])
                start, travel = (eye - b) / sizes, ray / sizes
                f = -(start @ travel) / (travel @ travel)
                crown = .02 < f < .94 and np.linalg.norm(start + f * travel) < 1.
                stem_at = ((a - eye)[:2] @ ray[:2]) / (ray[:2] @ ray[:2])
                at = eye + stem_at * ray
                stem = (.02 < stem_at < .97 and np.linalg.norm((at - a)[:2]) < r['width_m'] * .48
                        and a[2] < at[2] < a[2] + h * .75)
                if crown or stem:
                    protected = True
                    break
            fractions.append({'target_m': p.tolist(), 'conservative_crown_test_occlusion': protected})
    return dict(reference_camera='F01 same northward alignment', inside_axis_controls=len(axes),
                canopy_axis_minimum_clear_m=min((p['minimum_axis_clear_m'] for p in axes), default=None),
                stems_near_center_sightline=[r for r in axes if r['minimum_axis_clear_m'] < 2.7],
                facade_samples=fractions, facade_unobstructed=sum(not r['conservative_crown_test_occlusion'] for r in fractions))


def main():
    opened = Path(bpy.data.filepath).resolve()
    if not WHITE.is_file() or opened != WHITE.resolve():
        raise ValueError('Open the published 北湖接合白模.blend; original grove bases remain read-only.')
    signature = sha(opened)
    released = read(ROOT / '预审/北湖/岸石与水面白模复验.json')
    if not released['checks']['passed'] or released['sha256'] != signature:
        raise ValueError('The opened North Lake white model does not match its independent signed receipt.')
    plan_path = OUT / '北湖树位与岸边低植依据.json'
    plan = read(plan_path)
    scene = bpy.context.scene
    physical = revised_components(scene)
    g = source_grid(scene)
    deps = bpy.context.evaluated_depsgraph_get()
    probe = lambda x, y, z: cast(x, y, z, g, deps, above=6.2, below=7.4)
    use = set(read(HERE / 'layout_controls.json')['soft_terrain_codes'])
    shapes = geographic_shapes()
    trees, held = [], []
    for row in plan['trees']:
        answer = fit_landmark(row, probe, use, shapes)
        if answer is None:
            held.append({'id': row['id'], 'group': row['group'], 'from_xyz_m': row['source_root_m'],
                         'reason': 'No dry, stable support in the existing location and the allowed neighbourhood'})
            continue
        if answer['role'] == 'fig_buttressed':
            answer['fans'] = prepare_fans(answer, probe, use)
        trees.append(answer)
    ground, ground_summary = new_ground(plan['ground_cover'], probe, use, shapes)
    tree_changes = changes_to_old(plan, trees, probe, use, shapes)
    ground_changes = existing_ground(ground, probe, use, shapes)
    result = dict(passed=True, support_blend_sha256=signature, plan_sha256=sha(plan_path), planting_mask_sha256=sha(MASK_PATH),
                  bank_components=physical,
                  trees=trees, plant_holds=held, ground=ground, old_tree_changes=tree_changes,
                  old_ground_changes=ground_changes, source_group_counts=plan['counts'],
                  summary=dict(Counter(r['group'] for r in trees)),
                  new_ground_summary=ground_summary, old_tree_summary=dict(Counter(r['action'] for r in tree_changes)),
                  old_ground_summary=dict(Counter(r['action'] for r in ground_changes)), view_f01=f01_view_clues(plan, trees))
    with gzip.open(OUT / '北湖落位与旧植被修整.json.gz', 'wt', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, separators=(',', ':'))
    print('R17 north planted support', result['summary'], ground_summary, result['old_tree_summary'],
          result['old_ground_summary'], 'held', len(held), flush=True)


if __name__ == '__main__':
    main()
