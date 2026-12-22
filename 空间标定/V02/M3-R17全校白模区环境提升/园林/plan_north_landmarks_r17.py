"""Coordinate the northern landmark vegetation from the archived R15-R16 surveys."""

from collections import Counter
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from scipy.spatial import cKDTree

from layout_r17 import HERE, V02, digest, load, write


OUT = HERE / '北湖标志群落'
R151 = V02 / 'M3-R15.1北湖北门实景修正'
R152 = V02 / 'M3-R15.2北湖岸线与草地精修'
R162 = V02 / 'M3-R16.2连片景观精修'
R16 = V02 / 'M3-R16北湖西岸岭南学院连续景观'
ARCHIVE_TREES = R162 / '工作/乔木索引.json'
SOUTH_WALK = R16 / '园林/乔木根位与冠幅R16.json'
ROWS = R151 / '场地数据/树木显示位置与冠幅.json'
LOW = R152 / '场地数据/岸边矮棕榈与地被.json'
EDGE = R152 / '场地数据/北湖岸线版本.geojson'
SECTIONS = R152 / '场地数据/湖岸显示装配.npz'
CAMERA = R152 / '场地数据/校方北湖照片机位.json'
BASE_TREES = HERE / '接地复筛/tree_candidates.json'
BASE_GROUND = HERE / '接地复筛/ground_surface_eligibility.npz'
BASE_APPROACH = HERE / '接地复筛/ground_building_eligibility.npz'
BASE_MASK = HERE / '布局草案/layout_masks.geojson'
Y_LIMIT = 640.
SCHOLAR_HOUSE_ENTRY = [(125.07, 579.54), (134.53, 577.98), (132.77, 567.33), (123.31, 568.90)]


def extent_radii(row):
    x0, y0, _ = row['bounds'][0]
    x1, y1, _ = row['bounds'][1]
    return [round((x1 - x0) / 2., 3), round((y1 - y0) / 2., 3)]


def include(campus, p):
    return p[1] <= Y_LIMIT and campus.covers(Point(*p[:2]))


def entry(raw, group, form, *, h=None, radii=None, yaw=None, width=None, evidence=None, source=None):
    p = raw['profile']
    h = h or p.get('height_m') or p.get('r152_display_height_m') or p.get('display_height_m')
    radii = radii or p.get('crown_radii_m') or p.get('target_crown_radii_m') or extent_radii(raw)
    width = width or p.get('dbh_m') or max(.11, min(.95, h * .040))
    return dict(id=raw['id'], group=group, role=form, source_root_m=raw['root'], height_m=round(h, 3),
                radii_m=radii, width_m=round(width, 3), yaw_rad=yaw or 0., original_archive=source,
                evidence=evidence or p.get('evidence') or p.get('source_record_id') or p.get('source_ids'),
                source_state=p.get('evidence_state', p.get('position_status', 'inferred')),
                note='R16.2 保存读取位置与形态保留，根脚由新场地可见上表面复核')


def plants(campus):
    archive = {a['id']: a for a in load(ARCHIVE_TREES)}
    lows = {a['id']: a for a in load(LOW)['palms']}
    north = load(ROWS)['trees']
    lingnan = load(SOUTH_WALK)
    r16 = lingnan['trees']
    retired = {row['id'] for row in lingnan['suppressed_legacy_trees']}
    prepared = []
    for row in north:
        saved = archive.get(row['id'])
        if not saved or row['id'] in retired or not include(campus, saved['root']):
            continue
        if row['habit'] == 'palm':
            prepared.append(entry(saved, 'west_palms' if row['group'] == '北湖西岸' else 'east_palms', 'tall_palm',
                                  h=row['height_m'], radii=[r * 1.075 for r in row['radii_m']],
                                  yaw=np.radians(row['bearing_deg']), width=row['height_m'] * .032,
                                  evidence=row['visual_sources'], source='R15.1+R16.2'))
            continue
        x, y, z = saved['root']
        label = row['group']
        lake_support = label in {'北湖东岸', '北湖西岸'} and y >= 532.
        plaza = label == '北门校内东湾'
        west_bank_frame = label == '北湖南端' and 103 < x < 147 and y > 464.
        if plaza or lake_support or west_bank_frame:
            # Restore the actual paired high palms first; set the surviving older woodland behind them.
            zone = 'inner_east_gate' if plaza else 'north_lake_backing'
            form = 'open_canopy' if west_bank_frame or row['height_m'] / max(row['radii_m']) > 3.3 else 'rounded_broadleaf'
            prepared.append(entry(saved, zone, form, h=row['height_m'], radii=row['radii_m'],
                                  yaw=np.radians(row['bearing_deg']), evidence=row['visual_sources'], source='R15.1+R16.2'))
    for key, row in archive.items():
        if not include(campus, row['root']):
            continue
        if key.startswith('R151/LANDSCAPE/SHORE-PALM/') or key in lows:
            source = lows.get(key)
            props = dict(h=source['height'], radii=[source['radius']] * 2,
                         yaw=source['bearing']) if source else {}
            prepared.append(entry(row, 'shore_low_palms', 'low_palm', width=.19,
                                  evidence='管理学院北湖同向原照与后续保存版种植带', source='R15.2+R16.2', **props))
            continue
        p = row['profile']
        if not key.startswith('R10-T-') or not (p.get('feature') or p.get('form') == 'fan'):
            continue
        if p.get('form') in {'hedge', 'dark_hedge'}:
            continue
        form = {'fan': 'fan_palm', 'fig': 'fig_buttressed', 'camphor': 'rounded_broadleaf',
                'open': 'open_canopy', 'small': 'small_dappled', 'smooth': 'tall_broadleaf',
                'tiered': 'rounded_broadleaf'}[p['form']]
        prepared.append(entry(row, 'songyuan_landmarks', form, source='R10+R16.2'))
    for row in r16:
        key = row['id']
        saved = archive.get(key)
        if not saved or not include(campus, saved['root']):
            continue
        form = row['habit']
        if form == 'palm':
            group, shape_id = 'lingnan_court_palms', 'tall_palm'
        elif (row['feature_tree'] or row['zone'] in {'JT-SW-ISLAND', 'JT-NE-COURT', 'LN-GATE-TREES'}):
            group = 'lingnan_established_trees'
            shape_id = {'camphor': 'rounded_broadleaf', 'broadleaf': 'rounded_broadleaf', 'airy': 'open_canopy',
                        'fig': 'fig_buttressed'}[form]
        else:
            continue
        prepared.append(entry(saved, group, shape_id, radii=row['crown_radii_m'],
                              yaw=np.radians(row['crown_bearing_deg']), evidence=row['evidence'], source='R16+R16.2'))
    assert len({r['id'] for r in prepared}) == len(prepared)
    return prepared


def main():
    OUT.mkdir(exist_ok=True)
    features = {f['properties']['id']: shape(f['geometry']) for f in load(BASE_MASK)['features']
                if f['properties']['kind'] == 'layout_mask'}
    campus = features['campus']
    read_edge = {f['properties']['id']: shape(f['geometry']) for f in load(EDGE)['features']}
    wet = read_edge['R15.2_wet_edge']
    dry = read_edge['R15.2_dry_edge']
    rim = dry.difference(wet)
    trees = plants(campus)
    palm = [r for r in trees if r['group'] in {'west_palms', 'east_palms'}]
    positions = np.asarray([r['source_root_m'][:2] for r in palm])
    camera = load(CAMERA)
    optical = LineString([camera['eye_xyz'][:2], camera['aim_xyz'][:2]])
    probes = cKDTree(positions)
    undergrowth = [r for r in load(LOW)['understory'] if include(campus, r['xy'])]
    for i, row in enumerate(undergrowth):
        row['source_id'] = f'R152/NORTH/UNDERSTORY/{i+1:06d}'
    old = load(BASE_TREES)['proposed']
    old_local = [r for r in old if r['district'] == 'north_lakes' and r['xy_z_m'][1] <= Y_LIMIT]
    old_crown_scope = []
    for row in old_local:
        point = Point(*row['xy_z_m'][:2])
        d, k = probes.query(row['xy_z_m'][:2])
        in_new_water = dry.covers(point)
        shadows_palm = d < 3.2 or (d < 4.15 and row['height_m'] > 10.)
        if in_new_water or shadows_palm:
            old_crown_scope.append(dict(id=row['id'], old_xy=row['xy_z_m'][:2],
                                        reason='R15.2_wet_or_cap' if in_new_water else 'palm_row_competition',
                                        archetypal_id=palm[k]['id'] if shadows_palm else None))
    with np.load(BASE_GROUND, allow_pickle=False) as data, np.load(BASE_APPROACH, allow_pickle=False) as arch:
        ground = data['xyz'][data['valid'] & arch['valid']]
    old_cover_scope = shapely.intersects_xy(dry, ground[:, 0], ground[:, 1]) & (ground[:, 1] <= Y_LIMIT)
    geo = dict(type='FeatureCollection', features=[
        dict(type='Feature', properties={'id': 'R15.2_wet_edge'}, geometry=mapping(wet)),
        dict(type='Feature', properties={'id': 'R15.2_dry_edge'}, geometry=mapping(dry)),
        dict(type='Feature', properties={'id': 'R15.2_stone_rim'}, geometry=mapping(rim)),
        dict(type='Feature', properties={'id': 'scholar_house_entry', 'source': 'R17 北湖白模 N08 独立入口石板', 'keep_clear': True},
             geometry=mapping(Polygon(SCHOLAR_HOUSE_ENTRY))),
        dict(type='Feature', properties={'id': 'F01_inside_axis', 'keep_clear': True}, geometry=mapping(optical.buffer(7.8)))])
    with np.load(SECTIONS, allow_pickle=False) as d:
        stations = len(d['rim_center'])
    fingerprints = {p.relative_to(V02).as_posix(): digest(p) for p in
                    (ARCHIVE_TREES, SOUTH_WALK, ROWS, LOW, EDGE, SECTIONS, CAMERA, BASE_TREES, BASE_GROUND)}
    report = dict(status='evidence_plan_pending_regraded_north_land', source_sha256=fingerprints, y_limit_m=Y_LIMIT,
                  trees=trees, ground_cover=undergrowth, original_crown_review=old_crown_scope,
                  registrations={'wet_area_m2': wet.area, 'rim_stations': stations, 'gate_axis': camera,
                                 'scholar_house_entry_xy_m': SCHOLAR_HOUSE_ENTRY},
                  counts=dict(Counter(r['group'] for r in trees)), preliminary_old_grass_in_restored_wet_or_cap=int(old_cover_scope.sum()),
                  source_scope='R09 校园冻线内且 Y≤640m；原滨江市政段出界不进入任务')
    write(OUT / '北湖树位与岸边低植依据.json', report)
    write(OUT / '北湖标志种植排让.geojson', geo)
    print('Landmark candidates', report['counts'], 'understory', len(undergrowth),
          'existing crowns to reassess', len(old_crown_scope), 'existing herb roots in new wet zone', int(old_cover_scope.sum()),
          flush=True)


if __name__ == '__main__':
    main()
