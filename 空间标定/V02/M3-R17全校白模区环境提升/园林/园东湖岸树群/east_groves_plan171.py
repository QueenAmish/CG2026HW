"""Locate the documented pond groves on the signed East Lake ground in V01 metres."""

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import sys

sys.dont_write_bytecode = True

import numpy as np
from shapely.geometry import Point, Polygon, box, mapping, shape
from shapely.ops import transform
from pyproj import Transformer
import shapely


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V02 = ROOT.parent
sys.path.insert(0, str(ROOT))
from walk171 import Walk
from east_rail_view171 import project, RECORD as RAIL_VIEW


BASE = ROOT / '工作/精修/两湖与校道.blend'
GROUND_FILE = ROOT / '工作/精修/显示计算/东湖园林周边地表.json'
LAYOUT = HERE / '园东湖上木落位R3.json'
MASKS = HERE / '园东湖上木与岸边约束R3.geojson'
WATER = ROOT / '道路/道路与水面避让.geojson'
CONFIRMED = V02 / 'M2-B3-B1.2/Confirmed_Building_Mask.geojson'
ORIGIN = (734809.8384190148, 2556389.1946327644)
CAPTURE = box(435., -153., 630., -36.)

GROUPS = (
    ('西岸球场前既有林缘', Polygon([(467.2, -105.5), (482.5, -105.5), (489.5, -67.0), (479.0, -65.5), (467.0, -73.0)]),
     'tree', 12, (7.0, 12.2), (2.1, 4.35), ('rounded_broadleaf', 'tall_broadleaf', 'fig_forked', 'open_canopy', 'rounded_broadleaf')),
    ('西岸疏枝下断续灌丛', Polygon([(468.7, -105.6), (483.6, -105.6), (488.8, -71.8), (479.9, -64.7), (467.8, -80.4)]),
     'shrub', 19, (1.12, 2.47), (.65, 1.44), ('shore',)),
    ('西北拐角宽冠乔木', Polygon([(477., -74.), (500., -71.), (523., -62.), (518., -46.5), (484., -51.), (477., -62.)]),
     'tree', 8, (6.9, 12.3), (2.2, 4.4), ('rounded_broadleaf', 'fig_forked', 'open_canopy', 'small_dappled')),
    ('北岸转折及后林', Polygon([(496.0, -63.0), (544.3, -60.5), (551.8, -48.), (538.4, -38.), (516.2, -42.), (496., -48.)]),
     'tree', 14, (6.12, 11.6), (2.31, 4.37), ('rounded_broadleaf', 'fig_forked', 'tall_broadleaf', 'small_dappled', 'open_canopy')),
    ('北岸水边上木下层', Polygon([(493.0, -62.0), (526.8, -63.3), (548.0, -59.1), (550.6, -46.0), (525.0, -44.1), (496., -46.)]),
     'shrub', 25, (1.05, 2.34), (.69, 1.55), ('shore',)),
    ('北岸转折航拍羽冠', Polygon([(503., -60.5), (543.5, -57.7), (542.5, -46.5), (507., -49.)]),
     'palm', 3, (9.3, 12.3), (2.45, 3.28), ('pinnate',)),
    ('西南水弯后的连续阔叶', Polygon([(501., -130.), (525., -130.), (543., -122.), (535., -114.5), (503., -116.2)]),
     'tree', 7, (7.5, 11.3), (2.2, 4.05), ('fig_forked', 'open_canopy', 'small_dappled', 'rounded_broadleaf')),
    ('西南水弯后的断续灌层', Polygon([(499., -126.), (530., -123.), (537., -116.), (519., -113.6), (498., -116.7)]),
     'shrub', 10, (1.28, 2.46), (.78, 1.53), ('shore',)),
    ('石栏对面西南弯羽冠', Polygon([(495., -127.5), (525., -127.5), (535.5, -120.), (529., -115.), (495., -116.)]),
     'palm', 4, (13.1, 16.1), (2.5, 3.34), ('pinnate',)),
    ('石栏对面西岸阔叶后的羽冠', Polygon([(469.9, -113.), (481.8, -113.), (484.7, -102.), (481.5, -87.), (469., -84.)]),
     'palm', 3, (14.25, 17.2), (2.65, 3.50), ('pinnate',)),
    ('南岸近侧高干羽叶小群', Polygon([(548., -129.), (572.5, -127.), (575.4, -119.), (561.4, -116.2), (549.0, -119.)]),
     'palm', 4, (11.8, 16.4), (2.65, 3.60), ('pinnate',)),
    ('东南段原林冠缺口', Polygon([(548., -133.), (577.5, -134.0), (587.0, -116.5), (572.3, -114.), (550., -119.)]),
     'tree', 5, (8.3, 13.1), (2.83, 4.63), ('fig_forked', 'rounded_broadleaf', 'open_canopy')),
    ('东南林缘较大灌层', Polygon([(542.8, -132.), (578., -133.), (585.9, -118.), (573., -115.), (547.8, -119.)]),
     'shrub', 14, (.81, 1.72), (.57, 1.23), ('shore',)),
    ('石栏对面西岸与西南弯的地形后排', Polygon([(469.8, -121.5), (479.8, -123.8), (498.6, -123.0), (507.1, -117.3),
                                                        (496.9, -111.8), (482.4, -103.0), (475.5, -101.2), (469.2, -108.)]),
     'tree', 12, (9.1, 13.6), (3.1, 4.75), ('rounded_broadleaf', 'fig_forked', 'rounded_broadleaf', 'open_canopy', 'small_dappled')),
    ('石栏对面石边后的断续中层', Polygon([(470.4, -121.9), (487.5, -124.), (503.4, -120.4), (506.8, -116.3),
                                           (483., -105.6), (475.2, -104.2), (469.9, -108.6)]),
     'shrub', 12, (1.40, 2.78), (.97, 1.70), ('shore',)),
    ('E07对岸旧场边冠层后带', Polygon([(468.9, -88.1), (476.0, -94.1), (482.5, -88.), (481.7, -75.1),
                                        (492.1, -69.1), (493.5, -60.2), (478.4, -65.1), (469.1, -74.5)]),
     'tree', 6, (7.75, 11.9), (2.75, 4.2), ('rounded_broadleaf', 'fig_forked', 'tall_broadleaf', 'small_dappled')),
)

PHOTO_BANDS = {'石栏对面西南弯羽冠': (405., 635.), '石栏对面西岸阔叶后的羽冠': (629., 798.),
               '南岸近侧高干羽叶小群': (55., 242.)}
FOREGROUND = (('石栏南端原片近冠', (585.75, -99.82), 9.85, 4.65, 1, -.78),
              ('石栏北端原片近冠', (590., -90.75), 8.75, 5.10, 3, 1.95))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def classification(material, entry):
    key = ' '.join([str(material), *(str(v) for v in entry[:3])]).lower()
    if any(s in key for s in ('运动场', 'sport/', '球场', '篮球', 'coated_steel', 'court_')):
        return 'sports'
    if ('园东湖' in key and any(k in key for k in ('路水 · 园东湖', '水面', 'lake water'))) or '水面参考' in key:
        return 'water'
    if 'building_massing' in key or '白模体量' in key or '白模屋面' in key:
        return 'building'
    if any(s in key for s in ('道路与广场', '车行', '临水石面', '花岗岩', '路面', '支路与步行硬地', '路缘', '石栏', '铺装', '板缝', '压脚')):
        return 'path'
    if any(s in str(material) for s in ('校园土草过渡', '草坪和绿地', '湿土', '加宽泥肩')):
        return 'soil'
    return 'unknown'


def classify_walk(store):
    # Work at the material/key table level, not once per triangle.
    result = np.empty(len(store.obj), dtype='U8')
    for owner in np.unique(store.obj):
        indices = np.flatnonzero(store.obj == owner)
        for mat in np.unique(store.mat[indices]):
            rows = indices[store.mat[indices] == mat]
            result[rows] = classification(store.describe(rows[0]), store.entries[owner])
    return result


def known_buildings():
    calibrate = Transformer.from_crs(4326, 32649, always_xy=True)

    def f(x, y, z=None):
        a, b = calibrate.transform(x, y)
        return a - ORIGIN[0], b - ORIGIN[1]

    geoms = []
    for record in read(CONFIRMED)['features']:
        g = shape(record['geometry'])
        if g.bounds[0] > 50:
            g = transform(f, g)
        if not g.disjoint(CAPTURE):
            geoms.append(g)
    return shapely.union_all(geoms)


def crop(mask, walk):
    return shapely.union_all(walk.geom[mask], grid_size=.010).intersection(CAPTURE)


def age_factor(group, seed):
    return .86 + .21 * seed.random() if group == 'shrub' else 1.


def select(walk, materials, prior, restrictions, rng):
    plants = []
    q_directions = np.vstack((np.zeros((1, 2)), np.c_[np.cos(np.arange(6) * math.pi / 3.), np.sin(np.arange(6) * math.pi / 3.)]))
    footprints = restrictions['buildings']
    sports = restrictions['courts']
    paved = restrictions['paving']
    water = restrictions['water']
    view = read(RAIL_VIEW)['recommended']
    camera_parameters = [*view['eye'], math.radians(view['bearing_west_toward_north_deg']), math.radians(view['pitch_deg']),
                         math.radians(view['roll_deg']), view['lens'] * 1080. / 36.]
    for name, sector, group, limit, heights, widths, choices in GROUPS:
        left, bottom, right, top = sector.bounds
        points = rng.uniform((left, bottom), (right, top), (3800, 2))
        points = points[shapely.intersects_xy(sector, points[:, 0], points[:, 1])]
        floor_z, face = walk.sample(points)
        could = (face >= 0) & (materials[face] == 'soil') & np.isfinite(floor_z)
        if name in PHOTO_BANDS:
            line, _ = project(np.column_stack((points, floor_z + np.mean(heights) * .85)), camera_parameters)
            low, high = PHOTO_BANDS[name]
            could &= (line[:, 0] > low) & (line[:, 0] < high)
        selected = 0
        for at in np.flatnonzero(could):
            if selected == limit:
                break
            x, y = points[at]; site = Point(float(x), float(y)); size = float(rng.uniform(*widths))
            h = float(rng.uniform(*heights)) * age_factor(group, rng)
            water_up = .72 if group == 'shrub' else .66
            road_up = .18 + size if group == 'shrub' else .68
            court_up = size + .74 if group != 'shrub' else size + .43
            body_up = size * (1.12 if group == 'tree' else 1.02 if group == 'shrub' else 1.06) + .24
            guarded = {'paving_m': float(paved.distance(site)), 'water_m': float(water.distance(site)),
                       'games_m': float(sports.distance(site)), 'building_m': float(footprints.distance(site))}
            if (guarded['paving_m'] < road_up or guarded['water_m'] < water_up or guarded['games_m'] < court_up
                    or guarded['building_m'] < body_up):
                continue
            if group == 'tree' and guarded['paving_m'] < size + .65:
                h = max(h, 7.55)
            separation = float(np.linalg.norm(prior - points[at], axis=1).min())
            if separation < {'tree': 3.15, 'palm': 2.35, 'shrub': .68}[group]:
                continue
            if any(math.hypot(p['xy_ground_m'][0] - x, p['xy_ground_m'][1] - y)
                   < ((size + p['crown_radius_m']) * .57 if p['group'] == group else 1.4 if group != 'shrub' and p['group'] != 'shrub' else .66)
                   for p in plants):
                continue
            local = q_directions * (.285 if group != 'shrub' else .23) + points[at]
            ring_z, ring_faces = walk.sample(local)
            if (np.any(ring_faces < 0) or np.ptp(ring_z) > .45 or not all(materials[f] == 'soil' for f in ring_faces)):
                continue
            selected += 1
            form = rng.choice(choices)
            expected_screen = None
            if name in PHOTO_BANDS:
                predicted, _ = project(np.array([[x, y, floor_z[at] + h * .85]]), camera_parameters)
                if not low < predicted[0, 0] < high:
                    selected -= 1
                    continue
                expected_screen = predicted[0].tolist()
            plants.append({'id': f'YD17-GROVE-{len(plants)+1:03d}', 'group': group, 'zone': name,
                           'xy_ground_m': [float(x), float(y)], 'ground_z_m': float(floor_z[at]),
                           'contact_material': walk.describe(int(face[at])), 'contact_object': walk.entries[walk.obj[face[at]]][0],
                           'footprint_relief_m': float(np.ptp(ring_z)), 'clearance_m': guarded,
                           'crown_type': str(form), 'variant': int(rng.integers(0, 4)), 'crown_radius_m': size,
                           'relative_crown_cross_fraction': float(rng.uniform(.78, .99)),
                           'height_estimate_m': h, 'yaw_rad': float(rng.uniform(-math.pi, math.pi)),
                           'photo_group_approximate_screen_xy_px': expected_screen,
                           'root_location_status': 'inferred individual stance on saved physical soil'})
        print(name, selected, '/', limit, flush=True)
    return plants


def add_railside_overhang(walk, treatments, plants, prior, restrictions):
    for name, xy, height, radius, variant, yaw in FOREGROUND:
        surface, faces = walk.sample(np.asarray([xy, (xy[0] + .21, xy[1]), (xy[0] - .21, xy[1]),
                                                (xy[0], xy[1] + .21), (xy[0], xy[1] - .21)]))
        if min(faces) < 0 or np.ptp(surface) > .22 or not all(treatments[i] == 'soil' for i in faces):
            raise ValueError((name, 'The photograph-supported overhang does not have a soil foothold'))
        site = Point(xy)
        guarded = {key: float(restrictions[mask].distance(site)) for key, mask in
                   [('paving_m', 'paving'), ('water_m', 'water'), ('games_m', 'courts'), ('building_m', 'buildings')]}
        if not (guarded['paving_m'] > 1.05 and guarded['water_m'] > 1.0 and guarded['building_m'] > radius + .25
                and np.linalg.norm(prior - np.asarray(xy), axis=1).min() > 3.
                and all(np.linalg.norm(np.asarray(row['xy_ground_m']) - xy) > 2.8 for row in plants)):
            raise ValueError((name, 'Preserve full lawn foothold and nearby paver and building clearances'))
        plants.append({'id': f'YD17-GROVE-{len(plants)+1:03d}', 'group': 'tree', 'zone': name,
                       'xy_ground_m': xy, 'ground_z_m': float(surface[0]), 'contact_material': walk.describe(int(faces[0])),
                       'contact_object': walk.entries[walk.obj[faces[0]]][0], 'footprint_relief_m': float(np.ptp(surface)),
                       'clearance_m': guarded, 'crown_type': 'fig_forked', 'variant': variant, 'crown_radius_m': radius,
                       'relative_crown_cross_fraction': .89, 'height_estimate_m': height, 'yaw_rad': yaw,
                       'photo_group_approximate_screen_xy_px': None,
                       'root_location_status': 'inferred same-site overhang with measured physical soil foothold'})


def item(name, geometry, **props):
    return {'type': 'Feature', 'id': name, 'geometry': mapping(geometry), 'properties': props}


def main():
    walk = Walk('东湖园林')
    signature = sha(BASE)
    if signature != walk.p['source']:
        raise ValueError('East Lake planning sample no longer corresponds to the signed environment')
    kind = classify_walk(walk)
    all_buildings = known_buildings().union(crop(kind == 'building', walk))
    water = next(shape(f['geometry']) for f in read(WATER)['features'] if f['properties'].get('id') == 'way/262345157')
    restrictions = {'buildings': all_buildings, 'water': water, 'courts': crop(kind == 'sports', walk), 'paving': crop(kind == 'path', walk)}
    old = np.array([v[3][:2] for v in walk.p['trees'] if not v[4]])
    result = select(walk, kind, old, restrictions, np.random.default_rng(265170301))
    add_railside_overhang(walk, kind, result, old, restrictions)
    assert sum(p['group'] == 'tree' for p in result) >= 18
    assert sum(p['group'] == 'shrub' for p in result) >= 22
    assert sum(p['group'] == 'palm' for p in result) >= 7
    write(LAYOUT, {'reference': 'EPSG:32649 origin V01, horizontal metre, display Z EGM2008', 'source_scene_sha256': signature,
                   'source_saved_surface_sha256': walk.signature, 'observed_previous_tree_points': len(old),
                   'planting': result, 'totals': dict(Counter(row['group'] for row in result)),
                   'photo_bearing_control_sha256': sha(RAIL_VIEW),
                   'photo_direction_evidence': ['2026 official clip 00:35–00:46 title and same balustrade transition',
                                                '2024 aerial 02:43–02:48 thorn profiles at the East Pond bend',
                                                '2021 aerial 02:11–02:14 and 2014 campus aerial 301 axis and north forest']})
    layers = [item(name, area, kind=group, clearance='signed saved physical soil, group evidence photo-estimated') for name, area, group, *_ in GROUPS]
    layers.extend(item(name, Point(xy).buffer(.24), kind='tree', clearance='photograph-supported near canopy, stance inferred')
                  for name, xy, *_ in FOREGROUND)
    layers.extend(item(key, p, kind='hard_exclusion') for key, p in restrictions.items())
    layers.extend(item(row['id'], Point(*row['xy_ground_m'], row['ground_z_m']), kind=row['group'], source=row['root_location_status'],
                       crown_radius_m=row['crown_radius_m'], height_m=row['height_estimate_m']) for row in result)
    write(MASKS, {'type': 'FeatureCollection', 'coordinates': 'V01 metres', 'features': layers})
    print('East lake', Counter(row['group'] for row in result), 'existing trees', len(old), flush=True)


if __name__ == '__main__':
    main()
