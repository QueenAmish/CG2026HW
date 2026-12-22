"""Check proposed tree roots against independently exported building approaches."""

from collections import Counter, defaultdict
import json

import numpy as np
from scipy.spatial import cKDTree
import shapely

from layout_r17 import HERE, digest, geo_feature, load, write


WORK = HERE.parent / '工作'
BUILT_INDEX = WORK / '外观构件索引.json.gz'
HARD_ROLES = {'step', 'stair', 'steps', 'foundation', 'column', 'paving', 'gate', 'site_path', 'threshold',
              'site_stair', 'bench', 'bollard', 'rail', 'railing', 'ramp', 'stair_nosing', 'stair_structure'}
HARD_WORDS = ('apron', 'stair', 'pavement', 'paving', 'paver', 'stonework', 'porch', 'plinth', 'threshold',
              'concrete', 'landing', '硬地', '石板', '铺砖', '铺地', '门槛', '台阶', '踏步', '压边')
SOFT_WORDS = ('lawn', 'grass', 'soil', 'earth', 'dry_swale', 'garden', '绿地', '草坡', '草地', '种植', '土面')
CONFIRMED_HARD = {
    '000051': {'site.cafe_support'},
    '000091': {'BS-P-10'},
    '000114': {'site.east_steps.stone'},
    '000282': {'SITE-PLINTH'},
    '000283': {'161-SITE-STRUCTURAL-PLINTH'},
    '000284': {'SITE.NORTH_FRONT_CROSS'},
}


def support_z(tris, loc):
    a, b, c = tris.transpose(1, 0, 2)
    ab, ac = b - a, c - a
    dx, dy = loc[0] - a[:, 0], loc[1] - a[:, 1]
    cross = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
    safe = cross > 1.0e-8
    divisor = np.where(safe, cross, 1)
    u = (dx * ac[:, 1] - dy * ac[:, 0]) / divisor
    v = (ab[:, 0] * dy - ab[:, 1] * dx) / divisor
    valid = safe & (u >= -5e-6) & (v >= -5e-6) & (u + v < 1.000005)
    if not valid.any():
        return None
    z = a[:, 2] + u * ab[:, 2] + v * ac[:, 2]
    return round(float(z[valid].max()), 6)


def approach_kind(record, known_hard):
    desc = (record['id'] + ' ' + record['name']).lower()
    return ('hard_form' if known_hard else 'soft_site' if any(word in desc for word in SOFT_WORDS) else
            'hard_form' if record['role'] in HARD_ROLES or any(word in desc for word in HARD_WORDS) else
            'surface_role_unclassified')


def ground_eligibility(result_dir, source, hidden, reseated_file=None):
    file = result_dir / 'ground_candidates.npz'
    if not file.is_file():
        return
    expected = digest(file)
    with np.load(file, allow_pickle=False) as data:
        points = data['xyz'].astype(np.float64)
        planned = data['plan_eligible'] if 'plan_eligible' in data else np.ones(len(points), dtype=bool)
    if reseated_file and reseated_file.is_file():
        with np.load(reseated_file, allow_pickle=False) as data:
            if data['input_sha256'].item() != expected:
                raise ValueError('The contact-ground reading uses a different candidate list')
            points = data['xyz'].astype(np.float64)
            planned &= data['valid']
    points[:, 2] += .0048
    valid = planned.copy()
    examples = []
    blockers = Counter()
    tree = cKDTree(points[:, :2])
    for file in sorted((WORK / '场地与脚点').glob('*.npz')):
        part = file.stem
        index = source[part]
        with np.load(file, allow_pickle=False) as data:
            for key in data.files:
                record = index[int(key)]
                if record['id'] in hidden.get(part, ()) or record['hidden']:
                    continue
                kind = approach_kind(record, record['id'] in CONFIRMED_HARD.get(part, ()))
                if kind == 'surface_role_unclassified':
                    continue
                lo, hi = np.asarray(record['bounds'])
                if lo[2] > hi[2] or hi[2] - lo[2] > 12.0:
                    continue
                close = tree.query_ball_point((lo[:2] + hi[:2]) / 2, np.linalg.norm(hi[:2] - lo[:2]) / 2 + .01)
                possible = [i for i in close if valid[i] and np.all(lo[:2] - .004 <= points[i, :2])
                            and np.all(hi[:2] + .004 >= points[i, :2])
                            and lo[2] - 2 < points[i, 2] < hi[2] + .04]
                if not possible:
                    continue
                tris = data[key]
                for i in possible:
                    saved_z = support_z(tris, points[i])
                    if saved_z is None:
                        continue
                    dz = saved_z - points[i, 2]
                    if dz < -.033 or dz > 2.0 or kind == 'soft_site' and dz <= .032:
                        continue
                    valid[i] = False
                    blockers[kind] += 1
                    if len(examples) < 42:
                        examples.append(dict(candidate=i, part_id=part, component_id=record['id'],
                                             source_type=kind, xyz_m=points[i].tolist(), upper_surface_z_m=saved_z))
    np.savez_compressed(result_dir / 'ground_building_eligibility.npz', valid=valid, input_sha256=expected)
    write(result_dir / '地被建筑脚点复核.json', dict(status='layout_review_only', candidate_count=len(points),
          candidate_digest=expected, building_index_sha256=digest(BUILT_INDEX), groups=dict(blockers), examples=examples,
          omitted_legacy_surfaces={part: sorted(items) for part, items in hidden.items()},
          after_saved_top_recheck=bool(reseated_file)))
    print('R17 ground approaches:', dict(blockers), flush=True)


def compare(result_dir, hidden=None):
    hidden = hidden or {}
    plan = load(result_dir / 'tree_candidates.json')
    env = load(result_dir / '保存环境试算.json')
    reference = {r['id']: r for r in env['points']}
    targets = plan['proposed']
    coords = np.array([reference[row['id']].get('resolved_xyz_m', row['xy_z_m']) for row in targets])
    site_tree = cKDTree(coords[:, :2])
    hits = defaultdict(list)
    tested = Counter()
    exclusion_features = []
    source = load(BUILT_INDEX)
    for file in sorted((WORK / '场地与脚点').glob('*.npz')):
        part = file.stem
        index = source[part]
        with np.load(file, allow_pickle=False) as data:
            for key in data.files:
                record = index[int(key)]
                if record['id'] in hidden.get(part, ()) or record['hidden']:
                    continue
                known_hard = record['id'] in CONFIRMED_HARD.get(part, ())
                if known_hard:
                    triangles = data[key][:, :, :2]
                    area = shapely.area(shapely.polygons(triangles)) > 1e-8
                    geom = shapely.union_all(shapely.polygons(triangles[area]), grid_size=.001)
                    exclusion_features.append(geo_feature(record['id'], geom, kind='paving',
                                                          building=part, source_component=record['id']))
                lo, hi = np.asarray(record['bounds'])
                candidates = site_tree.query_ball_point((lo[:2] + hi[:2]) / 2,
                                                        np.linalg.norm(hi[:2] - lo[:2]) / 2 + .008)
                candidates = [i for i in candidates if np.all(coords[i, :2] > lo[:2] - .006)
                              and np.all(coords[i, :2] < hi[:2] + .006)
                              and lo[2] - 3.0 < coords[i, 2] < hi[2] + .1]
                if not candidates:
                    continue
                status = approach_kind(record, known_hard)
                tris = data[key]
                for i in candidates:
                    tested[part] += 1
                    z = support_z(tris, coords[i])
                    if z is None or not -0.045 < z - coords[i, 2] < min(4, targets[i]['clear_bole_m']):
                        continue
                    hits[targets[i]['id']].append({'part_id': part, 'component_id': record['id'],
                        'role': record['role'], 'classification': status, 'z_m': z,
                        'offset_m': round(float(z - coords[i, 2]), 6)})
    rows = []
    summary = Counter()
    for target in targets:
        key = target['id']
        existing = reference[key]
        matches = hits[key]
        actual = max(matches, key=lambda row: row['z_m'], default=None)
        if existing['state'] == 'blocked_by_saved_hard_surface':
            state = 'blocked_environment'
        elif actual is None:
            state = existing['state']
        elif actual['classification'] == 'hard_form':
            state = 'blocked_building_approach'
        elif actual['classification'] == 'soft_site':
            state = 'soil_on_building_approach'
        elif actual['offset_m'] > .031:
            state = 'source_site_need_surface_class'
        else:
            state = existing['state']
        summary[state] += 1
        if matches or state != 'soil_candidate' or target['visual_band'] == 'hero':
            rows.append({'id': key, 'state': state, 'section': target['district'], 'xy_z_m': target['xy_z_m'],
                         'visible_environment_surface': existing['saved_surface'],
                         'building_surfaces': sorted(matches, key=lambda r: -r['z_m'])})
    write(result_dir / '建筑场地树脚复核.json', {'status': 'layout_review_only', 'building_index_sha256': digest(BUILT_INDEX),
           'saved_environment_sha256': env['sha256'], 'checked_candidate_count': len(targets),
           'checked_building_count': len(source), 'used_building_parts': dict(tested),
           'summary': dict(summary), 'matches_and_exceptions': rows})
    for line in env.get('independent_hard_elements', ()):
        triangles = np.asarray(line['triangles_xy'])
        geom = shapely.union_all(shapely.polygons(triangles), grid_size=.001)
        exclusion_features.append(geo_feature(line['feature_id'], geom, kind='paving',
                                             source_component=line['feature_id']))
    write(result_dir / '保存版继承硬面.geojson', {'type': 'FeatureCollection', 'coordinate_system': 'V01_XY_METRES',
                                             'features': exclusion_features})
    print(json.dumps(dict(summary), ensure_ascii=False))
    reseated = result_dir / 'ground_surface_eligibility.npz' if result_dir.name == '接地复筛' else None
    ground_eligibility(result_dir, source, hidden, reseated)


def main():
    import argparse
    from pathlib import Path
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--folder', type=Path, default=HERE / '布局草案')
    args = cli.parse_args()
    plan = args.folder / '接地材料及脚点计划.json'
    hidden = load(plan)['omitted_legacy_surfaces'] if plan.is_file() else {}
    compare(args.folder, hidden)


if __name__ == '__main__':
    main()
