"""Remask the existing vegetation for the latest authored contact surfaces, without opening Blender."""

from collections import Counter
from pathlib import Path
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, mapping, shape

from layout_r17 import HERE, SUPPORT, TerrainSupport, digest, load, root_allowance, write


ROOT = HERE.parent
ROAD = ROOT / '道路'
PRE = ROOT / '预审'
BASE = HERE / '布局草案'
OUTPUT = HERE / '接地复筛'
EXTRA_PACKAGE = ROAD / 'R17道路片区补件.json.gz'
EXTRA_MASK = ROAD / 'R17片区道路与岸缘避让.geojson'
BRIDGE_MASK = ROAD / '园西湖桥避让.geojson'
TEACHING_CONTROL = ROOT / 'contact_grid17.py'
TEACHING_PRESSURE = PRE / '一教压边避让.geojson'
TEACHING_GEOMETRY = PRE / '一教坡面与压边.json.gz'
TEACHING_DRY_ID = 'R17/BANK/000291/WEST/RESEATED_TIN'
TEACHING_SURFACE = 'CAMPUS/TERRAIN/0/1/0'
HIDDEN_BUILDING_SURFACES = {'000218': {'site-local-display-patch-native-fit'}}
SOFT_OWNERS = {'L06': '000043', 'N01': '000011', 'E03-E04': '000295'}
HARD_ROLES = {'hard', 'paving', 'bank_stone', 'bridge', 'contact_hard'}
SOFT_ROLES = {'soft', 'bank', 'contact_soft', 'bank_shoulder'}
GROUND_CANDIDATE_KINDS = {'mown': 0, 'shade': 1, 'edge': 2, 'wet': 3, 'creeper': 4, 'litter': 5}
SPARSE_VIEWS = {'L06', 'E06', 'D02', 'D05', 'C01', 'W01', 'W03', 'S04', 'S05'}


class PatchTop:
    """Use only upward candidate faces from the exact road authoring package."""

    def __init__(self, row):
        v = np.asarray(row['vertices'], dtype=float)
        indices = np.asarray([(face[0], face[i], face[i + 1]) for face in row['faces']
                              for i in range(1, len(face) - 1)], dtype=int)
        abc = v[indices]
        normal = np.cross(abc[:, 1] - abc[:, 0], abc[:, 2] - abc[:, 0])
        visible = normal[:, 2] > 1e-10
        self.tris = abc[visible]
        self.normals = normal[visible]
        self.lo = self.tris[:, :, :2].min(axis=1) - 1e-5
        self.hi = self.tris[:, :, :2].max(axis=1) + 1e-5

    def sample(self, x, y):
        nearby = np.flatnonzero((self.lo[:, 0] <= x) & (self.hi[:, 0] >= x)
                               & (self.lo[:, 1] <= y) & (self.hi[:, 1] >= y))
        if not len(nearby):
            return None
        a, b, c = self.tris[nearby].transpose(1, 0, 2)
        ab, ac = b - a, c - a
        normal = self.normals[nearby]
        dx, dy = x - a[:, 0], y - a[:, 1]
        u = (dx * ac[:, 1] - dy * ac[:, 0]) / normal[:, 2]
        v = (ab[:, 0] * dy - ab[:, 1] * dx) / normal[:, 2]
        inside = (u >= -1e-5) & (v >= -1e-5) & (u + v <= 1.00001)
        if not inside.any():
            return None
        z = a[:, 2] + u * ab[:, 2] + v * ac[:, 2]
        index = np.argmax(np.where(inside, z, -np.inf))
        return float(z[index]), normal[index] / np.linalg.norm(normal[index])


def teaching_domains():
    """Derive the changed faces from the patched V01 vertices and exact cap footprint."""
    if TEACHING_PRESSURE.is_file() and TEACHING_GEOMETRY.is_file():
        saved = load(TEACHING_GEOMETRY)
        if saved['source_tin'] != digest(SUPPORT):
            raise ValueError('The teaching-building slope uses a different R09 support mesh')
        border = shape(load(TEACHING_PRESSURE)['geometry'])
        edits = np.asarray(saved['edits'], dtype=float)
        edit_ids = edits[:, 0].astype(np.int64)
        with np.load(SUPPORT) as data:
            v = data['vertices']
            if np.max(np.abs(v[edit_ids] - edits[:, 1:4])) > .00001:
                raise ValueError('The teaching-building elevation edits do not match their saved vertex IDs')
            triangles = data['faces'][:, :3]
            used = triangles[np.isin(triangles, edit_ids).any(axis=1)]
            nearby, flat = np.unique(used, return_inverse=True)
            coords = v[nearby].copy()
        coords[np.searchsorted(nearby, edit_ids), 2] = edits[:, 4]
        indices = flat.reshape(-1, 3)
        top = PatchTop(dict(vertices=coords, faces=indices))
        planar = shapely.union_all(shapely.polygons(coords[indices, :2]))
        return [(saved['key'], 'contact_hard', border, '000291', None),
                (TEACHING_DRY_ID, 'contact_soft', planar.difference(border), '000291', top)]
    sys.path.insert(0, str(ROOT))
    from contact_grid17 import p

    def section(s0, s1):
        return Polygon(p(np.array([s0, s1, s1, s0]), np.array([-.8, -.8, 10.2, 10.2])))

    return [('000291-provisional-edge', 'contact_hard', section(1.45, 1.98), '000291', None),
            ('000291-provisional-slope', 'contact_soft', section(1.98, 3.40), '000291', None)]


def road_domains():
    package = load(EXTRA_PACKAGE)
    shapes = {f['properties']['id']: f for f in load(EXTRA_MASK)['features']}
    domains = {}
    for row in package['geometry']:
        key = row['component_id']
        area = shapely.make_valid(shape(shapes[key]['geometry']))
        spec_area = shapely.make_valid(shape(row['geometry']))
        if area.symmetric_difference(spec_area).area > 0.001:
            raise ValueError(f'Road mesh and mask disagree for {key}')
        part = SOFT_OWNERS.get(key.split('/')[3])
        role = row['role']
        domains[key] = (role, area, part, PatchTop(row) if role in SOFT_ROLES else None)
    for f in load(BRIDGE_MASK)['features']:
        domains[f['properties']['id']] = ('bridge', shape(f['geometry']), None, None)
    for name, role, area, part, patch in teaching_domains():
        domains[name] = (role, area, part, patch)
    water_z = float(package['east_lake']['water_display_level_m'])
    return domains, water_z


def as_xy(geom, coords):
    return shapely.intersects_xy(geom, coords[:, 0], coords[:, 1])


def planned_trees(domains, masks):
    original = load(BASE / 'tree_candidates.json')
    hard = shapely.union_all([area for role, area, _, _ in domains.values() if role in HARD_ROLES])
    bank = shapely.union_all([area for role, area, _, _ in domains.values() if role == 'bank'])
    ramp = shapely.union_all([area for role, area, _, _ in domains.values() if role == 'contact_soft'])
    old_hard = masks['hard'].union(masks['nominal_road_context']).union(masks['water'])
    protected = hard.union(bank.buffer(.80)).union(ramp.buffer(.48))
    roots = old_hard.union(protected)
    preferred = [r for r in original['proposed']]
    xs = np.asarray([r['xy_z_m'][:2] for r in preferred])
    contacts = Counter()
    new_checks = []
    removed = []
    near = as_xy(protected.buffer(4.0), xs)
    for i, row in enumerate(preferred):
        pt = Point(*xs[i])
        clearance = max(.37, float(row.get('diameter_m', .32)) * .59)
        reason = None
        if near[i]:
            if hard.distance(pt) <= clearance:
                reason = 'new_road_bridge_or_provisional_pressure_edge'
            elif bank.distance(pt) <= .82:
                reason = 'soft_shore_reserved_for_low_growth'
            elif ramp.distance(pt) <= .48:
                reason = 'one_teaching_entrance_wood_clearance'
        if reason:
            contacts[reason] += 1
            if original_id := row.get('source_tree_id'):
                removed.append(dict(id=original_id, reason=reason, source_xy_z_m=row['xy_z_m'],
                                    nearest_building_part=row['nearest_building_part']))
            new_checks.append(dict(id=row['id'], action='hold', reason=reason, xy_z_m=row['xy_z_m']))
            continue
        row['r17_contact_source'] = None
        for key, (role, area, part, top) in domains.items():
            if role != 'soft' or not area.covers(pt):
                continue
            planned = top.sample(pt.x, pt.y)
            if not planned:
                continue
            if key.endswith('/EAST-FOOTING'):
                reason = 'n01_footing_reserved_for_low_growth'
                break
            row['r17_contact_source'] = key
            row['r17_contact_design_top_z_m'] = round(planned[0], 6)
            if part:
                row['r17_contact_owner'] = part
            contacts['tree_top_requires_saved_surface'] += 1
            new_checks.append(dict(id=row['id'], action='reseat_after_saved_hit', component=key,
                                   xy_z_m=row['xy_z_m'], design_top_z_m=row['r17_contact_design_top_z_m']))
            break
        if reason:
            contacts[reason] += 1
            if original_id := row.get('source_tree_id'):
                removed.append(dict(id=original_id, reason=reason, source_xy_z_m=row['xy_z_m'],
                                    nearest_building_part=row['nearest_building_part']))
            new_checks.append(dict(id=row['id'], action='hold', reason=reason, xy_z_m=row['xy_z_m']))
            continue
        if near[i] and 'root_sector_allowance_m' in row:
            limit = root_allowance(row, roots)
            old = row['root_sector_allowance_m']
            clipped = [min(a, b) for a, b in zip(old, limit, strict=True)]
            row['root_sector_allowance_m'] = clipped
            contacts['root_sectors_clipped'] += sum(a > b + .0005 for a, b in zip(old, clipped))
        yield row, None, None
    yield None, removed, (dict(contacts), new_checks)


def supplemental_sites(domains, masks, existing, water_z):
    r09 = TerrainSupport(SUPPORT)
    p = load(HERE / 'layout_controls.json')
    district_for_part = {code: k for k, v in p['regions'].items() for code in v['parts']}
    hard = shapely.union_all([g for role, g, _, _ in domains.values() if role in HARD_ROLES])
    valid_ground = masks['building_footprints'].buffer(.24)
    occupied = {tuple(a) for a in np.floor(existing['xyz'][:, :2] / .20).astype(int)}
    ds = list(p['focus_order'])
    part_ids = existing['part_ids'].tolist()
    rng = np.random.default_rng(703171)
    for key, (role, geom, part, top) in domains.items():
        if role not in SOFT_ROLES:
            continue
        area = geom.difference(hard.buffer(.24 if role != 'contact_soft' else .18)).difference(valid_ground)
        if area.is_empty:
            continue
        if role == 'bank_shoulder':
            area = area.difference(masks['water'].buffer(.20))
        if area.is_empty:
            continue
        low_x, low_y, high_x, high_y = area.bounds
        ix, iy = np.meshgrid(np.arange(low_x, high_x + .22, .22), np.arange(low_y, high_y + .22, .22))
        xx = ix.ravel() + rng.uniform(-.103, .103, size=ix.size)
        yy = iy.ravel() + rng.uniform(-.103, .103, size=iy.size)
        selection = shapely.contains_xy(area, xx, yy)
        owner, zone = part_ids.index(part) + 1, ds.index(district_for_part[part])
        for x, y in zip(xx[selection], yy[selection]):
            cell = tuple(np.floor(np.array([x, y]) / .20).astype(int))
            if cell in occupied:
                continue
            baseline = r09.sample(x, y)
            if not baseline:
                continue
            estimate = top.sample(x, y) if top is not None else None
            if top and not estimate:
                continue
            z1, n1 = estimate or (baseline['z_m'], baseline['normal'])
            if n1[2] < .68 or role in ('bank', 'bank_shoulder') and z1 < water_z + (.021 if role == 'bank' else .044):
                continue
            wet_edge = role in ('bank', 'bank_shoulder')
            leaf_group = 'wet' if wet_edge and rng.random() < .46 else 'creeper' if wet_edge else 'edge'
            if role == 'soft' and rng.random() < (.26 if key.endswith('/VERGE') else .15):
                leaf_group = 'shade'
            if role == 'contact_soft':
                variation = .51 + .33 * np.sin(x * 3.1 + np.cos(y * 2.0))
                leaf_group = rng.choice(['edge', 'mown', 'creeper', 'litter'], p=[.34, .43 - .24 * variation, .15 + .24 * variation, .08])
            if rng.random() < (.56 if role == 'bank_shoulder' else .18 if wet_edge else .09):
                continue
            occupied.add(cell)
            yield dict(xyz=[x, y, baseline['z_m'] - .0048], rotation_z=rng.uniform(0, np.pi * 2),
                       scale=[rng.uniform(.66, .89), rng.uniform(.56, .87) if wet_edge or role == 'contact_soft' else rng.uniform(.70, 1.07)],
                       asset=4 * GROUND_CANDIDATE_KINDS[leaf_group] + int(rng.integers(0, 4)), district=zone,
                       surface_code=baseline['source_surface_code'], part_owner=owner, normal=baseline['normal'],
                       contact_seed=key, design_z_m=z1, new_instance=True, plan_eligible=True)


def eye_level_cover(domains, masks, existing, drafted):
    path = ROOT / '台账/现场复查机位.json'
    if path.is_file():
        views = load(path)
    else:
        sys.path.insert(0, str(ROOT))
        from views17 import steps
        views = steps()
    p = load(HERE / 'layout_controls.json')
    districts = p['focus_order']
    terrain = TerrainSupport(SUPPORT)
    permitted = set(p['confirmed_ground_material_candidates'])
    blocked = shapely.union_all([masks[k] for k in ('hard', 'nominal_road_context', 'water', 'building_footprints')]
                                + [area for role, area, _, _ in domains.values() if role in HARD_ROLES]).buffer(.32)
    shapely.prepare(blocked)
    occupied = {tuple(ij) for ij in np.floor(existing['xyz'][:, :2] / .20).astype(int)}
    occupied.update(tuple(np.floor(np.asarray(r['xyz'][:2]) / .20).astype(int)) for r in drafted)
    with np.load(BASE / 'layout_fields.npz', allow_pickle=False) as f:
        area = f['area']
        shade = f['shade'] / 255.
        grass = f['short_grass'] / 255.
        damp = f['moisture'] / 255.
        owners = f['part_owner']
        x0, top = f['upper_left_xy_m']
        pitch = float(f['pixel_m'])
    rng = np.random.default_rng(173889)
    for key in sorted(SPARSE_VIEWS):
        view = views[key]
        here = np.asarray(view['eye'][:2], dtype=float)
        aim = np.asarray(view['aim'][:2]) - here
        direction = aim / np.linalg.norm(aim)
        window = LineString([here - direction * 2, here + direction * min(19., np.linalg.norm(aim))]).buffer(10.)
        lowx, lowy, hix, hiy = window.bounds
        x, y = np.meshgrid(np.arange(lowx, hix, .28), np.arange(lowy, hiy, .28))
        u = x.ravel() + rng.uniform(-.125, .125, x.size)
        v = y.ravel() + rng.uniform(-.125, .125, y.size)
        candidate = shapely.contains_xy(window, u, v) & ~shapely.intersects_xy(blocked, u, v)
        for a, b in zip(u[candidate], v[candidate]):
            j, i = int((top - b) / pitch), int((a - x0) / pitch)
            if not (0 <= j < area.shape[0] and 0 <= i < area.shape[1] and area[j, i]):
                continue
            cell = tuple(np.floor(np.array([a, b]) / .20).astype(int))
            if cell in occupied:
                continue
            j0 = max(.11, .26 + .55 * grass[j, i] - .13 * shade[j, i])
            if rng.random() > min(.79, j0):
                continue
            sample = terrain.sample(a, b)
            if not sample or sample['source_surface_code'] not in permitted or sample['slope'] > .66:
                continue
            if shade[j, i] > .48:
                cat = rng.choice(['shade', 'creeper', 'litter', 'mown'], p=[.45, .22, .12, .21])
            elif damp[j, i] > .64 and rng.random() < .25:
                cat = 'wet'
            else:
                cat = rng.choice(['mown', 'edge', 'creeper'], p=[.61, .27, .12])
            occupied.add(cell)
            yield dict(xyz=[a, b, sample['z_m'] - .0048], normal=sample['normal'], rotation_z=rng.uniform(0., np.pi * 2),
                       scale=[rng.uniform(.74, 1.12), rng.uniform(.67, 1.18)], source_surface=key,
                       asset=4 * GROUND_CANDIDATE_KINDS[cat] + int(rng.integers(0, 4)),
                       district=districts.index(view['group']), surface_code=sample['source_surface_code'],
                       part_owner=owners[j, i], contact_seed='', design_z_m=np.nan,
                       new_instance=True, plan_eligible=True)


def planned_ground(domains, masks, water_z):
    with np.load(BASE / 'ground_candidates.npz', allow_pickle=False) as file:
        table = {k: file[k] for k in file.files}
    n = len(table['xyz'])
    table['contact_seed'] = np.full(n, '', dtype='U56')
    table['design_z_m'] = np.full(n, np.nan, dtype='f4')
    table['new_instance'] = np.zeros(n, dtype=bool)
    table['plan_eligible'] = np.ones(n, dtype=bool)
    table['source_surface'] = np.full(n, '', dtype='U4')
    coords = table['xyz'][:, :2]
    cases = {}
    for name, (role, geom, _, top) in domains.items():
        target = geom.buffer(.23 if role in HARD_ROLES else 0.)
        ids = np.flatnonzero(as_xy(target, coords))
        if role in HARD_ROLES:
            table['plan_eligible'][ids] = False
        elif role != 'bank_shoulder':
            table['contact_seed'][ids] = name
            for i in ids:
                sample = top.sample(*coords[i]) if top else None
                if sample is not None:
                    table['design_z_m'][i] = sample[0]
                    if role == 'bank' and (sample[0] < water_z + .021 or sample[1][2] < .68):
                        table['plan_eligible'][i] = False
        cases[name] = dict(role=role, baseline_in_mask=int(len(ids)), baseline_excluded=int((~table['plan_eligible'][ids]).sum()))
    additions = [{**row, 'source_surface': ''} for row in supplemental_sites(domains, masks, table, water_z)]
    additions.extend(eye_level_cover(domains, masks, table, additions))
    if additions:
        for name in additions[0]:
            extra = np.asarray([r[name] for r in additions], dtype=table[name].dtype)
            table[name] = np.concatenate((table[name], extra), axis=0)
    c = Counter(r['contact_seed'] for r in additions)
    for key, total in c.items():
        if not key:
            continue
        cases[key]['new_layer_sites'] = total
    return table, cases, Counter(row['source_surface'] for row in additions if row['source_surface'])


def main():
    OUTPUT.mkdir(exist_ok=True)
    domains, water_z = road_domains()
    baseline = load(BASE / 'layout_masks.geojson')
    masks = {f['properties']['id']: shape(f['geometry']) for f in baseline['features']
             if f['properties']['kind'] == 'layout_mask'}
    bank = next(area for role, area, _, _ in domains.values() if role == 'bank')
    inland = bank.buffer(.93).difference(bank).difference(masks['water'].buffer(.23))
    domains['R17/EASTLAKE/DRY-EDGE-GROUNDCOVER'] = ('bank_shoulder', inland, '000295', None)
    trees = []
    for row, held, stats in planned_trees(domains, masks):
        if row is not None:
            trees.append(row)
    tree_data = load(BASE / 'tree_candidates.json')
    tree_data['proposed'] = trees
    tree_data['excluded_r09_proxies'].extend(held)
    tree_data['contact_warnings'] = stats[1]
    tree_data['status'] = 'R17_contact_design_waiting_saved_surface'
    write(OUTPUT / 'tree_candidates.json', tree_data)
    ground, details, eye_patch_counts = planned_ground(domains, masks, water_z)
    np.savez_compressed(OUTPUT / 'ground_candidates.npz', **ground)
    geo = {'type': 'FeatureCollection', 'coordinate_system': 'V01_XY_METRES', 'features': [
        {'type': 'Feature', 'id': key, 'geometry': mapping(area),
         'properties': dict(id=key, role=role, owner=part, inferred=role.startswith('contact_'))}
        for key, (role, area, part, top) in domains.items()]}
    write(OUTPUT / '最新接地排让.geojson', geo)
    view_path = ROOT / '台账/现场复查机位.json'
    if not view_path.is_file():
        view_path = ROOT / 'views17.py'
    inputs = [EXTRA_PACKAGE, EXTRA_MASK, BRIDGE_MASK, TEACHING_CONTROL, view_path,
              BASE / 'tree_candidates.json', BASE / 'ground_candidates.npz']
    if TEACHING_DRY_ID in domains:
        inputs.extend([TEACHING_PRESSURE, TEACHING_GEOMETRY])
    fingerprints = {f.relative_to(ROOT).as_posix(): digest(f) for f in inputs}
    extra_ids = [key for key, (role, area, part, top) in domains.items() if key.startswith('CAMPUS/R17/EXTRA/')]
    plan = dict(state='preparation_waiting_saved_ground', input_sha256=fingerprints,
                extra_components=extra_ids, expected_green_components=[k for k in extra_ids if domains[k][0] in SOFT_ROLES],
                contact_owners={k: part for k, (role, area, part, top) in domains.items() if part},
                teaching_base_feature=TEACHING_SURFACE if TEACHING_DRY_ID in domains else None,
                omitted_legacy_surfaces={k: sorted(v) for k, v in HIDDEN_BUILDING_SURFACES.items()},
                wet_bank_display_water_z_m=water_z, ground_patches=details, trees=len(trees),
                tree_actions=stats[0], held_tree_records=len(stats[1]), ground_candidates=len(ground['xyz']),
                preliminary_ground_eligible=int(ground['plan_eligible'].sum()),
                prepared_tree_sha256=digest(OUTPUT / 'tree_candidates.json'),
                prepared_ground_sha256=digest(OUTPUT / 'ground_candidates.npz'),
                seating_for_sparse_eye_views=dict(eye_patch_counts))
    write(OUTPUT / '接地材料及脚点计划.json', plan)
    print('Preliminary R17 contacts:', plan['tree_actions'], details, flush=True)


if __name__ == '__main__':
    main()
