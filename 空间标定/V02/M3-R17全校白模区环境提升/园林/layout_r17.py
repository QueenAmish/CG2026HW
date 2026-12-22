"""Build read-only vegetation placement and ground fields from the R09 survey exports."""

import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path
import random
import zipfile

import numpy as np
from rasterio.features import rasterize
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree
import shapely
from shapely.geometry import LineString, Point, box, mapping, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R09 = V02 / 'M3-核心区步行接合R09'
R16 = V02 / 'M3-R16.2连片景观精修'
M3_INTEGRATED = V02 / 'M3-全校园环境集成'
SUPPORT = R09 / '接地网格/精修后连续地表.npz'
ARCHIVE = V02.parent.parent / '资料/南校园_空间标定补充数据.zip'
ORIGIN = (734809.8384190148, 2556389.1946327644)


def load(path):
    with (gzip.open if path.suffix == '.gz' else open)(path, 'rt', encoding='utf-8-sig') as stream:
        return json.load(stream)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def seed_from(key):
    return int.from_bytes(hashlib.sha256(key.encode('utf-8')).digest()[:4], 'little')


class TerrainSupport:
    """Find the uppermost triangle under each XY position without resampling Z."""

    def __init__(self, path, cell=20.0):
        with np.load(path) as saved:
            self.vertices = saved['vertices']
            self.indices = saved['faces'].astype(np.int32)
        self.cell = cell
        coords = self.vertices[self.indices[:, :3], :2]
        lo = np.floor(coords.min(axis=1) / cell).astype(np.int32)
        hi = np.floor(coords.max(axis=1) / cell).astype(np.int32)
        keys = lo[:, 0] * 10000 + lo[:, 1]
        self.order = order = keys.argsort(kind='stable').astype(np.int32)
        group, starts = np.unique(keys[order], return_index=True)
        self.groups = dict(zip(group.tolist(), zip(starts.tolist(), np.r_[starts[1:], len(order)].tolist())))
        crossings = defaultdict(list)
        for row in np.flatnonzero(np.any(lo != hi, axis=1)):
            lx, ly = lo[row]
            hx, hy = hi[row]
            for x in range(lx, hx + 1):
                for y in range(ly, hy + 1):
                    if x != lx or y != ly:
                        crossings[x * 10000 + y].append(row)
        self.crossings = {int(key): np.asarray(rows, np.int32) for key, rows in crossings.items()}

    def sample(self, x, y):
        key = math.floor(x / self.cell) * 10000 + math.floor(y / self.cell)
        start, end = self.groups.get(key, (0, 0))
        nearby = self.order[start:end]
        if key in self.crossings:
            nearby = np.concatenate((nearby, self.crossings[key]))
        if not nearby.size:
            return None
        index = self.indices[nearby]
        a, b, c = self.vertices[index[:, :3]].transpose(1, 0, 2)
        ab, ac = b - a, c - a
        dx, dy = x - a[:, 0], y - a[:, 1]
        det = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
        safe = np.abs(det) > 1e-10
        denom = np.where(safe, det, 1)
        u = (dx * ac[:, 1] - dy * ac[:, 0]) / denom
        v = (ab[:, 0] * dy - ab[:, 1] * dx) / denom
        valid = safe & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.000001)
        if not valid.any():
            return None
        z = a[:, 2] + u * ab[:, 2] + v * ac[:, 2]
        j = np.argmax(np.where(valid, z, -np.inf))
        normal = np.cross(ab[j], ac[j])
        slope = math.hypot(*normal[:2]) / abs(normal[2])
        if normal[2] < 0:
            normal = -normal
        return {'z_m': float(z[j]), 'source_surface_code': int(index[j, 3]), 'slope': slope,
                'normal': normal / np.linalg.norm(normal)}


def region_inputs(config, frozen, detailed):
    ids = {d['part_id'][-6:] for d in detailed}
    owned = [p for region in config['regions'].values() for p in region['parts']]
    if len(owned) != len(set(owned)) or set(owned) != ids:
        raise ValueError(f'R09 detailed scope mismatch: missing {sorted(ids - set(owned))}, extra {sorted(set(owned) - ids)}')
    owners = {p: key for key, region in config['regions'].items() for p in region['parts']}
    footprint = {r['part_id'][-6:]: shapely.make_valid(shape(r['shape'])) for r in frozen['mass_outlines']}
    grouped = {key: unary_union([footprint[p] for p in row['parts']])
               for key, row in config['regions'].items()}
    return {code: (owners[code], footprint[code]) for code in ids}, footprint, grouped


def exclusion_inputs(config, frozen, all_footprints, overlay_paths):
    canvas = shape(frozen['terrain_clip_local_xy'])
    waters = {f['osm_id']: shape(f['geometry_local']) for f in frozen['water']}
    sports = {'pitch', 'stadium', 'sports_centre', 'swimming_pool', 'track', 'square'}
    hard_areas = unary_union([shape(f['geometry_local']) for f in frozen['open_areas'] if f['kind'] in sports])
    verified_lines = [LineString([row[:2] for row in f['points']]).buffer(.77)
                      for f in load(R09 / '步行路线.json')]
    axis = load(R09 / '中轴主线.json')['sections']
    verified_lines += [LineString([row[:2] for row in f['points']]).buffer(.77)
                      for f in axis if f['id'] in {'library', 'street', 'west_gate'}]
    approximations = [LineString(row['xy']).buffer(row['half_width_m']) for row in config['studied_paths']]
    routes = {'paving': [], 'water': [], 'threshold': [], 'stair': []}
    for path in overlay_paths:
        for feature in load(path)['features']:
            kind = feature['properties']['kind']
            polygon = shapely.make_valid(shape(feature['geometry']))
            if kind in routes and polygon.geom_type in {'Polygon', 'MultiPolygon'} and not polygon.is_empty:
                if kind == 'water':
                    waters[feature['properties']['id']] = polygon
                else:
                    routes[kind].append(polygon)
    extra_hard = sum([routes['paving'], routes['threshold'], routes['stair']], [])
    water = unary_union(list(waters.values()))
    walk = unary_union(verified_lines + approximations)
    wet_margin = config['paving_clearances_m']['water_min']
    lawn = unary_union([shape(f['geometry_local']) for f in frozen['open_areas'] if f['osm_id'] in config['explicit_lawn_ids']])
    lawn_centre = lawn.buffer(-config['lawn_tree_edge_margin_m'])
    buildings = unary_union(list(all_footprints.values()))
    hard = unary_union([buildings, hard_areas, walk] + extra_hard)
    nominal_roads = road_context(frozen)
    return dict(campus=canvas, water=water, sports_or_plaza=hard_areas, route_and_entry=walk,
                nominal_road_context=nominal_roads,
                protected_lawn=lawn_centre, full_lawn=lawn, building_footprints=buildings,
                hard=hard, root_exclusion=unary_union([hard, water.buffer(wet_margin), lawn_centre]))


def road_context(frozen):
    records = load(M3_INTEGRATED / '全校园空间要素.json')['roads']
    by_id = {r['osm_id']: r['source_tags'] for r in records}
    official = load(M3_INTEGRATED / '环境配置.json')['road_widths_documented_m']
    axes = {'way/1554389150': 4., 'way/300917758': 4.}
    defaults = load(V02 / 'M2-全校园体量/体量参数.json')['nominal_road_widths_m']
    strips = []
    for row in frozen['roads']:
        key = row['osm_id']
        tags = by_id.get(key, {})
        if tags.get('area') == 'yes' or tags.get('tunnel') == 'yes' or tags.get('layer', '0') not in {'0', 0}:
            continue
        g = shape(row['geometry_local'])
        if g.geom_type not in {'LineString', 'MultiLineString'}:
            continue
        try:
            tagged_width = float(str(tags.get('width', '')).removesuffix(' m'))
        except ValueError:
            tagged_width = 0.
        if not (1.1 < tagged_width < 14.0):
            tagged_width = 0.
        width = (official.get(key) or axes.get(key) or tagged_width or defaults.get(tags.get('highway'), 1.8))
        strips.append(g.buffer(width / 2, cap_style='flat'))
    return unary_union(strips)


def corridor_inputs(config, frozen):
    roads = {r['osm_id']: shape(r['geometry_local']) for r in frozen['roads']}
    result = []
    for row in config['canopy_corridors']:
        site = box(*row['bounds_xy'])
        if 'road' in row:
            lo, hi = row['range_m']
            axis = roads[row['road']]
            site = site.intersection(axis.buffer(hi).difference(axis.buffer(lo)))
        result.append((row, site))
    return result


def placement(point, terrain, areas, soft_codes, clearance, search_m, crown_condition=None):
    if areas['protected_lawn'].covers(point):
        return None, 'open_lawn'
    if areas['water'].covers(point) or areas['sports_or_plaza'].covers(point):
        return None, 'water_or_open_paving'
    if areas['building_footprints'].covers(point):
        return None, 'building'
    probes = [point]
    for r in (.35 * search_m, .70 * search_m, search_m):
        if r > 0:
            probes.extend(Point(point.x + r * math.cos(a), point.y + r * math.sin(a))
                          for a in np.linspace(0, math.tau, 12, endpoint=False))
    failure = 'outside_site'
    for p in probes:
        if not areas['campus'].contains(p):
            continue
        if crown_condition and not crown_condition(p):
            continue
        if areas['root_exclusion'].covers(p) or areas['hard'].distance(p) < clearance:
            failure = 'route_or_hard_edge'
            continue
        hit = terrain.sample(p.x, p.y)
        if hit is None:
            failure = 'missing_support'
            continue
        if hit['source_surface_code'] not in soft_codes:
            failure = 'saved_surface_hard_or_unresolved'
            continue
        if hit['slope'] > 1.1:
            failure = 'steep_support_pending'
            continue
        return (p, hit), None
    return None, failure


def source_trees(config, areas, terrain, grouped, source, corridors):
    points = [s['xy_z_m'][:2] for s in source['points']]
    tree_index = cKDTree(points)
    suppress_for_hero = set()
    planned = []
    exclusions = []
    references = []
    for hero in config['hero_sites']:
        p = Point(*hero['xy'])
        hit, why = placement(p, terrain, areas, config['soft_terrain_codes'],
                              max(.7, hero['diameter_m'] * .72), hero['proximity_m'])
        row = {**hero, 'display_state': 'site_candidate', 'result': 'candidate' if hit else 'held', 'reason': why}
        if hit:
            chosen, floor = hit
            distance, j = tree_index.query([chosen.x, chosen.y])
            source_id = None
            if distance <= 2.8 and source['points'][j]['id'] not in suppress_for_hero:
                source_id = source['points'][j]['id']
                suppress_for_hero.add(source_id)
            planned.append({**row, 'source_tree_id': source_id, 'xy_z_m': [chosen.x, chosen.y, floor['z_m']],
                            'terrain_code': floor['source_surface_code'], 'original_rotation_rad': 0.0,
                            'candidate_origin': 'photo_site', 'height_state': 'photo_estimated',
                            'search_offset_m': chosen.distance(p)})
        references.append(row)

    for row in source['points']:
        tree_id = row['id']
        if tree_id in suppress_for_hero:
            continue
        p = Point(*row['xy_z_m'][:2])
        r = random.Random(seed_from(tree_id))
        h = row['height_m']
        diameter = max(.10, min(1.12, h * r.uniform(.022, .049)))
        ground, why = placement(p, terrain, areas, config['soft_terrain_codes'],
                                 max(config['paving_clearances_m']['trunk_min'], diameter * .8), 1.55)
        if ground is None:
            exclusions.append({'id': tree_id, 'reason': why, 'source_xy_z_m': row['xy_z_m']})
            continue
        chosen, floor = ground
        district = min(grouped, key=lambda key: grouped[key].distance(chosen))
        dist = grouped[district].distance(chosen)
        if tree_id.startswith('OSM') or 'ROW' in tree_id.upper():
            form = 'upright_row'
        elif h > 11 and r.random() < (.44 if district == 'heritage_axis' else .24):
            form = 'fig_forked'
        elif h < 6.9:
            form = 'small_dappled'
        else:
            form = r.choices(('rounded_broadleaf', 'open_canopy', 'tall_broadleaf'), (.50, .32, .18))[0]
        source_ids = ['R09', 'CHM', 'WC-21']
        corridor_id = None
        for corridor, polygon in corridors:
            if h >= corridor['min_height_m'] and polygon.covers(chosen) and r.random() < corridor['fraction']:
                form = corridor['form']
                source_ids.extend(corridor['source_ids'])
                corridor_id = corridor['id']
                break
        group = config['regions'][district]
        clear = h * r.uniform(.26, .44)
        if areas['route_and_entry'].distance(chosen) < row['radius_m'] * 1.4:
            clear = max(clear, min(h * .78, config['paving_clearances_m']['pedestrian_vertical'] + .50))
        indicative = crown_radius(h, form, r)
        radius = max(row['radius_m'] * group['canopy_radius_factor'], indicative)
        planned.append({'id': f'R17_{tree_id}', 'source_tree_id': tree_id, 'candidate_origin': 'r09_proxy',
                        'form': form, 'xy_z_m': [chosen.x, chosen.y, floor['z_m']],
                        'source_xy_z_m': row['xy_z_m'], 'search_offset_m': chosen.distance(p),
                        'terrain_code': floor['source_surface_code'], 'position_state': 'inferred',
                        'height_state': 'inferred', 'source_ids': source_ids, 'canopy_corridor': corridor_id,
                        'district': district, 'distance_from_building_m': dist,
                        'height_m': h, 'diameter_m': diameter, 'clear_bole_m': clear,
                        'crown_radius_m': radius,
                        'candidate_only': True, 'original_rotation_rad': row['rotation_z_rad']})
    return planned, exclusions, references


def crown_radius(height, form, rng):
    fraction = {'fig_forked': (.39, .52), 'fig_buttressed': (.42, .54), 'rounded_broadleaf': (.34, .48),
                'open_canopy': (.30, .41), 'tall_broadleaf': (.24, .35), 'upright_row': (.24, .36),
                'small_dappled': (.28, .43), 'palm_leaning': (.24, .37), 'palm_upright': (.22, .31)}
    return min(8.8, height * rng.uniform(*fraction[form]))


def plant_high_canopy_gaps(config, areas, grouped, terrain, trees, grid):
    rules = config['canopy_gap_candidates']
    chm, cover = grid['chm'], grid['cover']
    field = grid['campus'] & ~grid['hard'] & ~grid['water'] & ~grid['lawn_core']
    typical = chm >= rules['minimum_height_m']
    dominant = chm >= rules['dominant_height_m']
    canopy = field & typical & ((cover == 10) | dominant)
    allowance = distance_transform_edt(canopy, sampling=grid['pitch'])
    line, col = np.where(canopy[::3, ::3] & (allowance[::3, ::3] >= 1.1))
    line *= 3
    col *= 3
    rad = rules['root_spacing_m']
    rng = np.random.default_rng(170312)
    cx = (col + .5 + rng.uniform(-1.02, 1.02, size=len(col))) * grid['pitch'] + grid['x0']
    cy = grid['y1'] - (line + .5 + rng.uniform(-1.02, 1.02, size=len(line))) * grid['pitch']
    coords = np.column_stack((cx, cy))
    old = np.asarray([row['xy_z_m'][:2] for row in trees])
    neighbors = cKDTree(old)
    distance, near = neighbors.query(coords, k=4)
    spread = np.asarray([row['crown_radius_m'] for row in trees])
    gap = (distance - spread[near] * .91).min(axis=1)
    supported = gap >= rules['gap_clearance_m']
    order = np.flatnonzero(supported)
    site = shapely.union_all(list(grouped.values())).buffer(config['layout_detail_reach_m'])
    focus = shapely.contains_xy(site, coords[:, 0], coords[:, 1])
    score = (chm[line, col] * .20 + np.minimum(allowance[line, col], 8) * .41 + focus * 1.55
             + (cover[line,col] == 10) * .64 + np.minimum(gap, 8.0) * .20 + rng.uniform(0, 2, len(line)))
    order = order[np.argsort(-score[order], kind='stable')]
    taken = defaultdict(list)
    planted = []
    rejected = Counter()
    for i in order:
        loc = coords[i]
        cell = tuple(np.floor(loc / (rad * 1.17)).astype(int))
        road = areas['nominal_road_context']
        p = Point(*loc)
        spacing = rad * (1.0 if focus[i] else 1.17)
        next_to = any(np.linalg.norm(loc - other) < spacing
                      for u in range(cell[0] - 1, cell[0] + 2) for v in range(cell[1] - 1, cell[1] + 2)
                      for other in taken[(u, v)])
        if next_to or road.distance(p) < .72:
            continue
        picked, reason = placement(p, terrain, areas, config['soft_terrain_codes'], .68, search_m=0)
        if not picked:
            rejected[reason] += 1
            continue
        spot, support = picked
        taken[cell].append(loc)
        key = f'R17_CHM_FILL_{line[i]:04d}_{col[i]:04d}'
        r = random.Random(seed_from(key))
        h = float(np.clip(chm[line[i], col[i]] * r.uniform(.75, .94), 4.15, 19.0))
        district = min(grouped, key=lambda name: grouped[name].distance(spot))
        form = ('small_dappled' if h < 7.2 else
                r.choices(('fig_forked', 'rounded_broadleaf', 'open_canopy', 'tall_broadleaf'), (.17, .45, .25, .13))[0])
        zone = config['regions'][district]
        radius = crown_radius(h, form, r) * (1 + (zone['canopy_radius_factor'] - 1) * .40)
        bole = max(2.7 if areas['route_and_entry'].distance(spot) < radius else 1.6, h * r.uniform(.24, .44))
        planted.append(dict(id=key, source_tree_id=None, candidate_origin='canopy_gap_inferred',
                           form=form, xy_z_m=[spot.x, spot.y, support['z_m']], terrain_code=support['source_surface_code'],
                           source_ids=['CHM', 'WC-21', 'R09'], position_state='inferred', height_state='inferred',
                           source_chm_window_m=round(float(chm[line[i], col[i]]), 3), source_worldcover_class=int(cover[line[i], col[i]]),
                           district=district, distance_from_building_m=grouped[district].distance(spot), height_m=h,
                           diameter_m=max(.10, h * r.uniform(.021, .041)), clear_bole_m=bole, crown_radius_m=radius,
                           search_offset_m=0., candidate_only=True, original_rotation_rad=r.uniform(0, math.tau)))
        if len(planted) >= rules['maximum']:
            break
    return planted, dict(proposed=len(planted), rejected_by_surface=dict(rejected))


def crown_layout(config, areas, grouped, trees):
    xy = np.asarray([t['xy_z_m'][:2] for t in trees])
    index = cKDTree(xy)
    radius = np.asarray([t['crown_radius_m'] for t in trees])
    tops = np.asarray([t['xy_z_m'][2] + t['height_m'] for t in trees])
    dirs = np.column_stack([np.cos(ang := np.arange(12) * math.tau / 12), np.sin(ang)])
    sunward = np.asarray([.30, -.95])
    root_barriers = areas['hard'].union(areas['water']).union(areas['nominal_road_context'])
    for i, row in enumerate(trees):
        loc = xy[i]
        p = Point(*loc)
        neighbors = np.asarray([j for j in index.query_ball_point(loc, 13.0) if j != i], dtype=np.int32)
        if not neighbors.size:
            reaction = np.zeros(2)
        else:
            delta = xy[neighbors] - loc
            d = np.linalg.norm(delta, axis=1)
            competition = np.clip((radius[i] + radius[neighbors] - d) / np.maximum(radius[i] + radius[neighbors], .03), 0, .80)
            competition *= np.clip(1 + (tops[neighbors] - tops[i]) / 10, .15, 1.65)
            reaction = -np.sum(delta / np.maximum(d[:, None], .1) * competition[:, None], axis=0)
        response = .31 * sunward + reaction
        norm = np.linalg.norm(response)
        shift = response / max(norm, .85) * min(radius[i] * .25, radius[i] * .18 * norm)
        sample_xy = loc + shift + dirs * radius[i]
        hit = shapely.contains_xy(areas['building_footprints'], sample_xy[:, 0], sample_xy[:, 1])
        scales = np.where(hit, .48, 1.0)
        if areas['full_lawn'].distance(p) < 6.0:
            hit = shapely.contains_xy(areas['protected_lawn'], sample_xy[:, 0], sample_xy[:, 1])
            scales = np.minimum(scales, np.where(hit, .72, 1.0))
        row['crown_offset_xy_m'] = shift.tolist()
        row['crown_sector_scales'] = scales.tolist()
        row['neighbors_13m'] = len(neighbors)
        near_walk = areas['route_and_entry'].distance(p)
        if 'district' not in row:
            row['district'] = min(grouped, key=lambda key: grouped[key].distance(p))
            row['distance_from_building_m'] = grouped[row['district']].distance(p)
        row['visual_band'] = ('hero' if row['candidate_origin'] == 'photo_site' else
                              'near' if near_walk < config['proximity_to_r09_pedestrian_checks_m'] or row['distance_from_building_m'] < 11 else
                              'middle' if row['distance_from_building_m'] < config['layout_detail_reach_m'] else 'context')
        row['distance_from_r09_walk_m'] = near_walk
        row['r09_root_surface'] = 'saved_r09_terrain_triangle'
        for key in ('xy_z_m', 'crown_offset_xy_m', 'crown_sector_scales'):
            row[key] = [round(float(x), 4) for x in row[key]]
        for key in ('diameter_m', 'crown_radius_m', 'clear_bole_m', 'height_m', 'search_offset_m',
                    'distance_from_building_m', 'distance_from_r09_walk_m'):
            row[key] = round(float(row[key]), 4)
        if row['visual_band'] in ('hero', 'near'):
            row['root_sector_allowance_m'] = root_allowance(row, root_barriers)


def root_allowance(row, barriers):
    max_length = max(.3, min(2.12, row['diameter_m'] * (1.40 if 'fig' in row['form'] else .93)))
    old_heritage = row['candidate_origin'] == 'photo_site' and row['form'] == 'fig_buttressed'
    if old_heritage:
        max_length = min(3.48, row['diameter_m'] * 2.20)
    if row['form'].startswith('palm'):
        max_length = min(max_length, .32)
    x, y = row['xy_z_m'][:2]
    skew = (int.from_bytes(hashlib.sha256(row['id'].encode('utf-8')).digest()[:2], 'little') / 65536) * .6
    allowances = []
    for branch in range(8):
        bearing = branch * math.tau / 8 + skew
        choice = 0.
        cross_clearance = .10 if old_heritage else .035
        for fraction in (.23, .45, .67, .85, 1.0):
            length = fraction * max_length
            tip = (x + math.cos(bearing) * length, y + math.sin(bearing) * length)
            radial = LineString([(x, y), tip])
            if radial.distance(barriers) < cross_clearance:
                break
            choice = length
        allowances.append(round(choice, 4))
    return allowances


def raster_context(areas):
    x0, y0, x1, y1 = areas['campus'].bounds
    pitch = 0.85
    x0, y0, x1, y1 = math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1)
    nx, ny = math.ceil((x1 - x0) / pitch), math.ceil((y1 - y0) / pitch)
    affine = from_origin(x0, y1, pitch, pitch)

    def mask(g):
        return rasterize(((g, 1),), out_shape=(ny, nx), transform=affine, dtype='uint8').astype(bool)

    campus = mask(areas['campus'])
    hard = mask(areas['hard'].union(areas['nominal_road_context']))
    water = mask(areas['water'])
    lawn = mask(areas['full_lawn'])
    chm = np.zeros((ny, nx), 'f4')
    cover = np.zeros((ny, nx), 'uint8')
    with zipfile.ZipFile(ARCHIVE) as archive:
        destination = from_origin(x0 + ORIGIN[0], y1 + ORIGIN[1], pitch, pitch)
        for name, band, method in [('south-campus-meta-wri-canopy-height.tif', chm, Resampling.bilinear),
                                   ('south-campus-esa-worldcover-2021.tif', cover, Resampling.nearest)]:
            with MemoryFile(archive.read(name)) as memory, memory.open() as raster:
                reproject(raster.read(1), band, src_transform=raster.transform, src_crs=raster.crs,
                          dst_transform=destination, dst_crs='EPSG:32649', resampling=method)
    return dict(campus=campus, hard=hard, water=water, lawn=lawn, lawn_core=mask(areas['protected_lawn']),
                pitch=pitch, x0=x0, y1=y1, affine=affine, chm=chm, cover=cover)


def ground_fields(grid, trees, detailed, output):
    campus, hard, water, lawn = (grid[k] for k in ('campus', 'hard', 'water', 'lawn'))
    chm, cover = grid['chm'], grid['cover']
    pitch, x0, y1 = grid['pitch'], grid['x0'], grid['y1']
    ny, nx = campus.shape
    nearwater = distance_transform_edt(~water, sampling=pitch).astype('f4')
    nearhard = distance_transform_edt(~hard, sampling=pitch).astype('f4')
    tree_density = np.zeros((ny, nx), 'f4')
    collars = np.zeros((ny, nx), 'f4')
    yy, xx = np.ogrid[:ny, :nx]
    for tree in trees:
        x, y, z = tree['xy_z_m']
        px = (x - x0) / pitch - .5
        py = (y1 - y) / pitch - .5
        rx, ry = tree['crown_offset_xy_m']
        radius = tree['crown_radius_m']
        width = round(max(5.0, radius * 2 + 1) / pitch)
        ys = slice(max(0, round(py) - width), min(ny, round(py) + width + 1))
        xs = slice(max(0, round(px) - width), min(nx, round(px) + width + 1))
        dx, dy = (xx[:, xs] - px) * pitch, (yy[ys] - py) * pitch
        h = max(.67, radius * .73)
        shade = np.exp(-.65 * (((dx - rx) / h) ** 2 + ((dy + ry) / h) ** 2))
        tree_density[ys, xs] += shade * (.44 + min(.25, tree['height_m'] * .02))
        scale = max(.55, tree['diameter_m'] * 1.5)
        roots = np.exp(-1.00 * ((dx / scale) ** 2 + (dy / scale) ** 2))
        collars[ys, xs] = np.maximum(collars[ys, xs], roots)
    chm_confidence = np.clip((gaussian_filter(chm, 1.45) - 2.5) / 16, 0, .67)
    shade = np.maximum(1 - np.exp(-tree_density), chm_confidence * .68)
    shade[lawn] *= .31
    field = np.random.default_rng(170207).random((ny, nx), dtype=np.float32) - .5
    patch = gaussian_filter(field, 2.9)
    patch *= 6.9
    moisture = np.clip(.25 + .38 * np.exp(-nearwater / 8.0) + .26 * shade + patch * .24, 0, 1)
    pressure = .32 * np.exp(-nearhard / .65)
    soil = np.clip(.09 + .56 * shade + .54 * collars + pressure + patch, 0, 1)
    soil[lawn] *= .34
    short_grass = np.clip(1 - soil - .21 * shade, 0, 1)
    understory = np.clip(1.10 * shade - .24 + .26 * moisture - .37 * pressure - .32 * collars, 0, 1)
    understory[lawn] *= .10
    low_clearance = campus & ~hard & ~water
    names = {'shade': shade, 'soil': soil, 'short_grass': short_grass, 'moisture': moisture,
             'understory': understory, 'pressure': pressure, 'root_collars': collars}
    for key, band in names.items():
        band[~low_clearance] = 0
    part_keys = sorted(detailed)
    labelled = rasterize(((detailed[key][1], i + 1) for i, key in enumerate(part_keys)),
                         out_shape=(ny, nx), transform=grid['affine'], dtype='uint8')
    y_index, x_index = distance_transform_edt(labelled == 0, return_distances=False, return_indices=True)
    owner = labelled[y_index, x_index]
    np.savez_compressed(output / 'layout_fields.npz', **{k: np.round(v * 255).astype('uint8') for k, v in names.items()},
                        area=low_clearance, lawns=lawn, water=water, hard=hard, chm_height_m=np.round(chm).astype('uint8'),
                        esa_worldcover_class=cover, upper_left_xy_m=[x0, y1], pixel_m=pitch,
                        part_owner=owner, part_ids=np.asarray(part_keys, dtype='U6'))
    return dict(pixel_m=pitch, north_up=True, shape=[ny, nx], local_upper_left_m=[x0, y1],
                visible_land_m2=round(float(low_clearance.sum()) * pitch ** 2, 2),
                canopy_evidence=canopy_extent(trees, grid, low_clearance))


def canopy_extent(trees, grid, low_clearance):
    angles = np.arange(12) * math.tau / 12
    dirs = np.column_stack((np.cos(angles), np.sin(angles)))
    point = np.asarray([row['xy_z_m'][:2] for row in trees]) + np.asarray([row['crown_offset_xy_m'] for row in trees])
    radii = np.asarray([row['crown_radius_m'] for row in trees])
    sectors = np.asarray([row['crown_sector_scales'] for row in trees])
    approx = shapely.union_all(shapely.polygons(point[:, None, :] + dirs[None, :, :] * radii[:, None, None] * sectors[:, :, None]))
    covered = rasterize(((approx, 1),), out_shape=low_clearance.shape, transform=grid['affine'], dtype='uint8').astype(bool)
    proxy_high = grid['chm'] >= 5.0
    pixel_area = grid['pitch'] ** 2
    values = {
        'chm_high_on_open_land_m2': proxy_high & low_clearance,
        'worldcover_tree_and_chm_high_m2': proxy_high & low_clearance & (grid['cover'] == 10),
        'candidate_crown_union_on_open_land_m2': covered & low_clearance,
        'candidate_crown_edge_over_lawn_core_m2': covered & grid['lawn_core'],
    }
    return {k: round(float(v.sum()) * pixel_area, 2) for k, v in values.items()}


def geo_feature(feature_id, geometry, **properties):
    return {'type': 'Feature', 'properties': {'id': feature_id, **properties}, 'geometry': mapping(geometry)}


def run(output, routes_path, site_path, additional_paths, fields):
    output.mkdir(parents=True, exist_ok=True)
    config = load(HERE / 'layout_controls.json')
    frozen_path = R09 / '冻结空间索引.json'
    source_path = R09 / '树冠试配点位与来源.json'
    detailed_path = R09 / '建筑装配清单.json'
    north_reference = R16 / '参数/连片保护线.geojson'
    frozen = load(frozen_path)
    detailed, footprint, grouped = region_inputs(config, frozen, load(detailed_path)['detailed'])
    paths = [path for path in (routes_path, site_path) if path] + additional_paths
    areas = exclusion_inputs(config, frozen, footprint, paths)
    terrain = TerrainSupport(SUPPORT)
    corridors = corridor_inputs(config, frozen)
    trees, excluded, hero = source_trees(config, areas, terrain, grouped, load(source_path), corridors)
    grid = raster_context(areas)
    planted, remote_replay = plant_high_canopy_gaps(config, areas, grouped, terrain, trees, grid)
    trees.extend(planted)
    crown_layout(config, areas, grouped, trees)
    part_keys = sorted(detailed)
    building_tree = STRtree([detailed[key][1] for key in part_keys])
    positions = np.asarray([row['xy_z_m'][:2] for row in trees])
    nearest = building_tree.nearest(shapely.points(positions[:, 0], positions[:, 1]))
    for row, part_index in zip(trees, nearest):
        row['nearest_building_part'] = part_keys[int(part_index)]
    removed_positions = np.asarray([row['source_xy_z_m'][:2] for row in excluded])
    if removed_positions.size:
        nearest = building_tree.nearest(shapely.points(removed_positions[:, 0], removed_positions[:, 1]))
        for row, part_index in zip(excluded, nearest):
            row['nearest_building_part'] = part_keys[int(part_index)]
    layers = [geo_feature(key, value, kind='layout_mask') for key, value in areas.items() if key != 'root_exclusion']
    layers.append(geo_feature('R16.2', shape(load(north_reference)), kind='scene_reference_only'))
    layers.extend(geo_feature(r['id'], g, kind='documented_tree_group_area', source_ids=r['source_ids'])
                  for r, g in corridors)
    for key, district in config['regions'].items():
        halo = grouped[key].buffer(config['layout_detail_reach_m']).intersection(areas['campus'])
        layers.append(geo_feature(key, halo, name=district['name'], kind='building_vegetation_review_area',
                                 source_ids=district['source_ids'], parts=district['parts']))
    for code, (district, geom) in sorted(detailed.items()):
        layers.append(geo_feature(code, geom, kind='r09_detailed_building', part_id=f'SYSU-SC-DRAFT-PART-{code}', district=district))
    write(output / 'layout_masks.geojson', {'type': 'FeatureCollection', 'coordinate_system': 'V01_XY_METRES', 'features': layers})
    write(output / 'tree_candidates.json', {'status': 'layout_review_only', 'coordinates': 'V01_XYZ_METRES',
           'proposed': trees, 'excluded_r09_proxies': excluded, 'photo_sites': hero})
    summary = dict(status='layout_review_only', inputs={p.relative_to(V02).as_posix(): digest(p)
                   for p in (frozen_path, source_path, detailed_path, SUPPORT, north_reference)},
                   route_overlay=routes_path.name if routes_path else None,
                   route_overlay_sha256=digest(routes_path) if routes_path else None,
                   inherited_site_overlay=site_path.name if site_path else None,
                   inherited_site_overlay_sha256=digest(site_path) if site_path else None,
                   additional_overlays={path.name: digest(path) for path in additional_paths},
                   building_count=len(detailed), tree_candidates=len(trees),
                   visual_bands=dict(Counter(r['visual_band'] for r in trees)),
                   candidate_origins=dict(Counter(r['candidate_origin'] for r in trees)),
                   high_canopy_gap_inference=remote_replay,
                   tree_group_overrides=dict(Counter(r['canopy_corridor'] for r in trees if r.get('canopy_corridor'))),
                   exclusions_by_reason=dict(Counter(r['reason'] for r in excluded)),
                   regions={key: dict(buildings=len(d['parts']), canopy_points=sum(t['district'] == key for t in trees))
                            for key, d in config['regions'].items()},
                   lawn_centre_m2=round(areas['protected_lawn'].area, 2),
                   hero_sites={r['id']: r['result'] for r in hero})
    if fields:
        summary['ground_fields'] = ground_fields(grid, trees, detailed, output)
    write(output / 'layout_readback.json', summary)
    print(json.dumps({k: v for k, v in summary.items() if k != 'inputs'}, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=HERE / '布局草案')
    parser.add_argument('--route-overlay', type=Path)
    parser.add_argument('--site-overlay', type=Path)
    parser.add_argument('--additional-overlay', type=Path, action='append', default=[])
    parser.add_argument('--fields', action='store_true')
    args = parser.parse_args()
    run(args.output, args.route_overlay, args.site_overlay, args.additional_overlay, args.fields)


if __name__ == '__main__':
    main()
