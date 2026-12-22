"""Fit site-specific shrubs and root litter to the actual 609 soil triangles."""

from collections import Counter
import math
import random
import sys

sys.dont_write_bytecode = True

from shapely.geometry import Point, Polygon, box, shape
import shapely

from w01_plan171 import (CAMPUS, CONFIRMED, HERE, MEASURE, OVERTURE, POLYGONS, REGISTRATION, Support,
                         feature, read, registry, sha, write)


PLANTING = HERE / '餐厅林缘种植定位.json'
EXCLUSION = HERE / '餐厅林缘草皮避让.geojson'
SECTORS = (
    ('餐厅湖侧石岸后缘 · 北群', Polygon([(-450.8, -380.4), (-450.8, -374.6), (-440.1, -372.1), (-436.7, -382.6)]),
     'lake_rounded', 7, (.74, 1.31), (.49, .84), 1.02),
    ('餐厅湖面树冠开口西边 · 中群', Polygon([(-447., -392.), (-446.6, -383.0), (-438.1, -381.5), (-432.6, -390.8), (-436.3, -395.5)]),
     'wood_edge', 8, (.56, 1.10), (.39, .73), .89),
    ('石桥南侧实土根际 · 低群', Polygon([(-474.65, -406.), (-474.48, -397.9), (-470.8, -398.5), (-464.3, -404.5), (-468.4, -407.1)]),
     'wood_edge', 5, (.44, .86), (.39, .74), 1.04),
    ('园南路侧已见树带 · 矮叶', Polygon([(-396.48, -416.7), (-395.0, -405.7), (-388.9, -405.1), (-387.9, -414.4)]),
     'road_low', 6, (.32, .57), (.29, .49), 1.10),
)
TREE_IDS = {'R17_CHM_FILL_1236_0435', 'R17_CHM_FILL_1266_0510', 'R17_CHM_FILL_1245_0528', 'R17_CHM_FILL_1251_0528'}


def bounded_soil(mesh):
    references = read(POLYGONS)['features']
    origin = read(CAMPUS)['coordinates']['origin_v01']
    buildings = [ground for _, ground in registry(CONFIRMED, origin)]
    buildings.extend(ground for _, ground in registry(OVERTURE, origin))
    reserved = [shape(row['geometry']) for row in references if row['properties']['kind'] == 'potential_roof_keep_clear']
    lost = shapely.union_all([*buildings, *reserved, mesh.projected('hard'), mesh.projected('water'),
                              mesh.projected('unknown')])
    return mesh.projected('soil').difference(lost.buffer(.11))


def draw_shrubs(mesh, support, rng):
    settled = []
    for name, sector, kind, count, height, width, pitch in SECTORS:
        fit = support.intersection(sector)
        xa, ya, xb, yb = fit.bounds if not fit.is_empty else sector.bounds
        accepted = 0
        for _ in range(4200):
            if accepted == count:
                break
            x, y = rng.uniform(xa, xb), rng.uniform(ya, yb)
            point = Point(x, y)
            if not fit.contains(point):
                continue
            spread = rng.uniform(*width)
            chosen = mesh.hit((x, y))
            if chosen is None or chosen['kind'] != 'soil' or chosen['z'] < 12.926 or chosen['normal'][2] < .77:
                continue
            canopy = point.buffer(spread + .092, quad_segs=10)
            if not support.covers(canopy):
                continue
            if any(math.dist((x, y), p['xyz'][:2]) < pitch * (.34 + .47 * (p['radius'] + spread)) for p in settled):
                continue
            settled.append({'id': f'SHRUB-{len(settled) + 1:03d}', 'site': name, 'kind': kind,
                            'xyz': [x, y, chosen['z'] - .006], 'terrain_z': chosen['z'],
                            'surface': chosen['component'], 'source_code': chosen['source_code'],
                            'radius': spread, 'height': rng.uniform(*height), 'variant': rng.randrange(3),
                            'yaw': rng.uniform(0., math.tau), 'ground_reserved_radius': spread * .72})
            accepted += 1
        if accepted < 2:
            raise RuntimeError(('Insufficient photo-supported live soil', name, accepted, round(fit.area, 2)))
    return settled


def undertree(mesh, safe, rng):
    out = []
    for row in mesh.record['original_plant_points']:
        if row.get('id') not in TREE_IDS:
            continue
        x, y, z = row['xyz']
        core = Point(x, y)
        if not safe.covers(core.buffer(.24)):
            continue
        ground = mesh.hit((x, y))
        if ground is None or ground['kind'] != 'soil' or abs(ground['z'] - z) > .045:
            continue
        if row['id'] == 'R17_CHM_FILL_1266_0510':
            continue
        shape_scale = rng.uniform(.76, 1.18)
        origin = rng.uniform(0., math.tau)
        outline = []
        for i in range(20):
            angle = i * math.tau / 20
            radius = shape_scale * (1.48 + .48 * math.sin(angle + origin) + .22 * math.sin(angle * 3 + origin))
            outline.append((x + radius * math.cos(angle), y + radius * math.sin(angle)))
        allowed = Polygon(outline).intersection(safe)
        if allowed.area < .8:
            continue
        out.append({'tree_id': row['id'], 'frozen_xyz': row['xyz'], 'litter_region': shape_geo(allowed),
                    'physical_surface': ground['component'], 'source_code': ground['source_code'],
                    'coverage_wear_hint': shape_geo(core.buffer(.64).intersection(safe))})
    return out


def shape_geo(poly):
    from shapely.geometry import mapping
    return mapping(poly)


def make_small_ground(mesh, safe, shrubs, root_patches, rng):
    herbs, scatter = [], []
    for shrub in shrubs:
        x, y, _ = shrub['xyz']
        for i in range(rng.randint(3, 7)):
            direction = rng.uniform(0., math.tau)
            radius = rng.uniform(.58, 1.54) * shrub['radius']
            p = (x + radius * math.cos(direction), y + radius * math.sin(direction))
            g = mesh.hit(p)
            spread = rng.uniform(.11, .26)
            if g is None or g['kind'] != 'soil' or not safe.covers(Point(p).buffer(spread + .03)):
                continue
            herbs.append({'id': f'LOW-{len(herbs) + 1:03d}', 'site': shrub['site'],
                          'kind': rng.choice(('runner', 'runner', 'strap', 'fern')),
                          'height': rng.uniform(.11, .31), 'radius': spread, 'variant': rng.randrange(3),
                          'yaw': rng.uniform(0., math.tau), 'terrain_z': g['z'], 'surface': g['component'],
                          'source_code': g['source_code'], 'xyz': [*p, g['z'] - .003]})
    for root in root_patches:
        region = shape(root['litter_region'])
        left, bot, right, top = region.bounds
        tree_x, tree_y, _ = root['frozen_xyz']
        for _ in range(round(region.area * 105.)):
            x, y = rng.uniform(left, right), rng.uniform(bot, top)
            if math.hypot(x - tree_x, y - tree_y) < .17 or not region.covers(Point(x, y).buffer(.062)):
                continue
            g = mesh.hit((x, y))
            if g is None or g['kind'] != 'soil':
                continue
            length = rng.uniform(.017, .089)
            if rng.random() < .13:
                length *= 1.34
            scatter.append({'tree': root['tree_id'], 'xyz': [x, y, g['z'] + .0034], 'normal': g['normal'],
                            'heading': rng.uniform(0., math.tau), 'length': length, 'hue': rng.random(),
                            'source': g['component']})
    return herbs, scatter


def main():
    mesh = Support()
    safe = bounded_soil(mesh)
    rng = random.Random(609171)
    shrubs = draw_shrubs(mesh, safe, rng)
    root_patches = undertree(mesh, safe, rng)
    herbs, scatter = make_small_ground(mesh, safe, shrubs, root_patches, rng)
    data = {'source': mesh.record['source'], 'source_sha256': mesh.record['source_sha256'],
            'soil_sha256': sha(MEASURE), 'camera_record_sha256': sha(REGISTRATION),
            'real_scale_origin': 'EPSG:32649 offset V01', 'planting_evidence': ['2026 lake ground stills 16-19 and 49-52 seconds',
                '2024 flight 03:22 to 03:26 and V01-registered Esri/Google roof controls'],
            'planting': shrubs + herbs, 'root_patches': root_patches, 'litter': scatter}
    write(PLANTING, data)
    features = [feature('shrub_ground_only', Point(row['xyz']).buffer(row['ground_reserved_radius']), id=row['id'],
                        note='Optional low-sward exclusion beneath this new physical shrub, inside signed soil only') for row in shrubs]
    features.extend(feature('root_collar_only', shape(r['coverage_wear_hint']), id=r['tree_id'],
                            note='Small near-root short-grass clearance, leave old mulch, taller herbs and root wood active') for r in root_patches)
    write(EXCLUSION, {'type': 'FeatureCollection', 'coordinate_basis': 'V01 horizontal metre', 'features': features})
    print('609 planned', len(shrubs), 'shrubs', len(herbs), 'lower plants', len(scatter), 'dry leaf/fragments',
          len(root_patches), 'measured roots', Counter(row['site'] for row in shrubs), flush=True)


if __name__ == '__main__':
    main()
