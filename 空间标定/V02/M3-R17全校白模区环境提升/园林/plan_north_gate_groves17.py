"""Reproject the photographed planting beds and archived crowns onto the R17 gate survey."""

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random

import numpy as np
from PIL import Image
import shapely
from shapely.geometry import LineString, Point, box, mapping, shape


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
V02 = ROOT.parent
OUT = HERE / '北门校外林团'
R151 = V02 / 'M3-R15.1北湖北门实景修正/场地数据'
R152 = V02 / 'M3-R15.2北湖岸线与草地精修/场地数据'
R162 = V02 / 'M3-R16.2连片景观精修/工作/乔木索引.json'
GATE = ROOT / '道路/北门接回'
ARCHIVE_REPORT = GATE / '北门材质及外树来源复核.json'
ROAD_SECTIONS = GATE / '北门共边装配与剖面控制.json'
GATE_BLEND = GATE / 'R17北门滨江材质.blend'
GROUPS = {'牌坊广场西林', '牌坊广场东林', '滨江路西片树群', '滨江东回环'}
EXTENT = (-69., 420., 412., 754.)
CAMPUS_EDGE = 640.


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def checksum(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class SoftProjection:
    def __init__(self, path):
        with Image.open(path) as image:
            self.data = np.asarray(image.convert('RGB'), dtype=float)[::-1] / 255.
        x0, y0, x1, y1 = EXTENT
        self.start = np.array([x0, y0])
        height, width, _ = self.data.shape
        self.multipliers = np.array([width / (x1 - x0), height / (y1 - y0)])

    def coverage(self, locations):
        coordinates = (np.asarray(locations) - self.start) * self.multipliers - .5
        cells = np.floor(coordinates).astype(int)
        delta = coordinates - cells
        result = np.zeros((len(cells), 3))
        for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)):
            x, y = (cells + np.array([a, b])).T
            valid = (x >= 0) & (y >= 0) & (x < self.data.shape[1]) & (y < self.data.shape[0])
            weight = (delta[:, 0] if a else 1. - delta[:, 0]) * (delta[:, 1] if b else 1. - delta[:, 1])
            result[valid] += self.data[y[valid], x[valid]] * weight[valid, None]
        return result


def crown_records(saved, old, north, existing):
    edits = {r['id']: r for r in north['crown_edits']}
    records = []
    for row in old['trees']:
        key = row['id']
        if key in existing or key not in saved or row['group'] not in GROUPS:
            continue
        root = saved[key]['root']
        edit = edits.get(key, {})
        h, radii = edit.get('height', row['height_m']), edit.get('radii_m', row['radii_m'])
        records.append(dict(id=key, group=row['group'], source_root_m=root, height_m=h, radii_m=radii,
                            yaw_rad=math.radians(row['bearing_deg']), diameter_m=min(.95, max(.38, .046 * h)),
                            priority='registered_photo_flank' if edit else 'aerial_group', source_ids=row['visual_sources'],
                            source_resolution='整片冠群按航片，株高和树龄推定', shape='rounded_broadleaf'))
    for row in north['low_canopy']:
        key = row['id']
        records.append(dict(id=key, group='北门校内侧低冠过渡', source_root_m=saved[key]['root'], height_m=row['height'],
                            radii_m=[row['radius'], row['radius'] * .87], yaw_rad=.24, diameter_m=.32,
                            priority='registered_lower_crown', source_ids=['R15.2 F01 同向判读'],
                            source_resolution='同向照片的低冠层和台墩位置，单株尺度推定', shape='rounded_broadleaf'))
    order = {'registered_photo_flank': 0, 'registered_lower_crown': 1, 'aerial_group': 2}
    return sorted(records, key=lambda row: (order[row['priority']], row['id']))


def candidates(row, area, hard, projection, axis, fixed):
    source = Point(*row['source_root_m'][:2])
    if area.distance(source) > 2.35:
        return []
    x, y = source.x, source.y
    radius = row['diameter_m'] * .5 + .15
    shifts = [0., .30, .65, 1.0, 1.40, 1.85, 2.28]
    xy = [(x, y)] + [(x + d * math.cos(a), y + d * math.sin(a)) for d in shifts[1:]
                     for a in np.linspace(0., math.tau, 10, endpoint=False)]
    output = []
    for point, colour in zip(xy, projection.coverage(xy)):
        position = Point(*point)
        axis_margin = axis.distance(position) - max(row['radii_m'])
        if (not area.covers(position) or hard.distance(position) < radius or max(colour[:2]) < .68
                or axis_margin < 4.3 or min(position.distance(p) for p in fixed) < 2.65):
            continue
        output.append(dict(xy=point, weights=colour.tolist(), axis_crown_clearance_m=round(axis_margin, 3),
                           planting_edge_clearance_m=round(hard.distance(position), 3)))
    return output


def low_cover(patches, forbidden, projection):
    rng = random.Random(83119)
    sites = []
    for label, area, class_, hedge in patches:
        corner = area.bounds
        pitch = 1.45 if class_ == 1 else 2.18
        xx, yy = np.meshgrid(np.arange(corner[0] + .3, corner[2], pitch), np.arange(corner[1] + .3, corner[3], pitch))
        positions = np.column_stack((xx.ravel(), yy.ravel()))
        positions += np.asarray([(rng.uniform(-.47, .47), rng.uniform(-.47, .47)) for _ in positions]) * pitch
        for point, weight in zip(positions, projection.coverage(positions)):
            p = Point(*point)
            if not area.covers(p) or forbidden.distance(p) < .38 or max(weight[:2]) < .78:
                continue
            soft = rng.random()
            leaf = 'shrub' if hedge and soft < .31 else 'forb' if soft < .53 else 'runners'
            sites.append(dict(source_id=f'R17/NORTH-GATE/UNDERSTORY/{len(sites)+1:05d}', area=label,
                              xy=list(point), kind=leaf, scale=rng.uniform(.60, 1.21), variant=rng.randrange(2),
                              bearing=rng.uniform(0., math.tau), mask_weights=weight.tolist(), state='inferred'))
    return sites


def main():
    OUT.mkdir(exist_ok=True)
    polygons = R151 / '北湖北门地表与冠群.geojson'
    crown_path = R151 / '树木显示位置与冠幅.json'
    sky_path = R152 / '北端近景判读.json'
    raster = R151 / '场地表面PBR分区.png'
    loaded = load(polygons)
    safe_scope = box(103., CAMPUS_EDGE, 293., 747.)
    patches = [(p['id'], shape(row['geometry']).intersection(safe_scope), p['display_class'], p.get('hedge', False))
               for row in loaded['features'] if (p := row['properties']).get('display_class') in (1, 2)]
    patches = [x for x in patches if x[1].area > 2.]
    traffic = load(ROAD_SECTIONS)
    pedestrian = [shape(row['geometry']) for row in loaded['features'] if row['properties'].get('display_class') == 3]
    hard = shapely.union_all([*pedestrian, shape(traffic['open_motor_geometry'])])
    plant = shapely.union_all([r[1] for r in patches]).difference(hard)
    fixed = load(ARCHIVE_REPORT)['outside_tree_geometry']['recovered']
    existing = {r['id']: r['world'] for r in fixed}
    projection = SoftProjection(raster)
    center = LineString([(142.61937, 486.43699), (187.90, 714.65), (194.33, 747.)])
    archive = {r['id']: r for r in load(R162)}
    rows = crown_records(archive, load(crown_path), load(sky_path), existing)
    keep = []
    held = []
    for row in rows:
        tests = candidates(row, plant, hard, projection, center, [Point(*p[:2]) for p in existing.values()])
        target = {**row, 'compatible_trials': tests}
        (keep if tests else held).append(target)
    lower = low_cover(patches, hard, projection)
    data_sources = (polygons, crown_path, sky_path, raster, R162, ROAD_SECTIONS, ARCHIVE_REPORT, GATE_BLEND)
    report = dict(source_sha256={p.relative_to(V02).as_posix(): checksum(p) for p in data_sources},
                  anchor_campus_north_limit_m=CAMPUS_EDGE, preserved_city_trees=existing,
                  candidates=keep, no_projected_trial=held, low_cover=lower,
                  statistics=dict(Counter(r['group'] for r in keep)),
                  pedestrian_plan=mapping(hard), plant_plan=mapping(plant), axis_xy=list(center.coords))
    (OUT / '广场林团原位候选.json').write_text(json.dumps(report, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print('Projected candidates', report['statistics'], 'holds', len(held), 'low cover', len(lower), flush=True)


if __name__ == '__main__':
    main()
