"""Register the W01 photo evidence, road approach and actual vegetation supports in V01 metres."""

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import transform
import shapely


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V02 = ROOT.parent
CAMPUS = V02 / '全校高精度白模/批次16/000218_康乐园餐厅/campus_input.json'
OVERTURE = V02 / 'M2-B3-B1.2/Potential_Building_Mask_Overture.geojson'
CONFIRMED = V02 / 'M2-B3-B1.2/Confirmed_Building_Mask.geojson'
RECORD = HERE / '餐厅已保存支承.json'
MEASURE = HERE / '餐厅已保存支承.npz'
REGISTRATION = HERE / 'W01机位与屋面米制核对.json'
POLYGONS = HERE / '餐厅周边排查与施工避让.geojson'
ROOF_PINS = [(524., 566.), (545., 551.), (577., 540.), (614., 544.), (632., 563.), (631.5, 599.5),
             (561.5, 629.5), (550., 612.5)]
IMG_PINS = {'Esri': [(400, 332), (302, 372), (282, 324), (381, 284), (359, 234), (454, 198), (501, 310), (406, 350)],
            'Google': [(431, 389), (237, 468), (198, 372), (394, 293), (355, 197), (543, 118), (638, 346), (444, 423)]}
ORIGINAL_VIEWS = {'W01': (-398., -438., 14.85), 'T02': (-401.4, -438.04, 13.84),
                  'W07': (-411.08, -421.9, 14.77)}
SCOPE = box(-484., -446., -390., -369.)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


class Support:
    def __init__(self, path=MEASURE, record=RECORD):
        self.record = read(record)
        if self.record['mesh_file_sha256'] != sha(path):
            raise ValueError('Saved support differs from its extraction receipt')
        file = np.load(path, allow_pickle=False)
        self.triangles = file['triangles']
        self.rows = file['owner']
        self.sources = self.record['hard_soft_and_water_from_signed_mesh']
        self.min = self.triangles[:, :, :2].min(axis=1)
        self.max = self.triangles[:, :, :2].max(axis=1)

    def hit(self, xy):
        xy = np.asarray(xy)
        box_fit = ((self.min - 1.e-6 <= xy) & (self.max + 1.e-6 >= xy)).all(axis=1)
        ids = np.flatnonzero(box_fit)
        if not len(ids):
            return None
        triangles = self.triangles[ids]
        a, b, c = triangles.transpose(1, 0, 2)
        ab, ac = b - a, c - a
        m = xy - a[:, :2]
        denominator = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
        nonvertical = np.abs(denominator) > 1.e-9
        span = np.where(nonvertical, denominator, 1.)
        u = (m[:, 0] * ac[:, 1] - m[:, 1] * ac[:, 0]) / span
        v = (ab[:, 0] * m[:, 1] - ab[:, 1] * m[:, 0]) / span
        okay = nonvertical & (u >= -1.e-6) & (v >= -1.e-6) & (u + v <= 1.000001)
        if not okay.any():
            return None
        z = a[:, 2] + u * ab[:, 2] + v * ac[:, 2]
        highest = z[okay].max()
        tied = np.flatnonzero(okay & (z >= highest - .012))
        priority = {'soil': 0, 'unknown': 1, 'water': 2, 'hard': 3}
        best = max(tied, key=lambda i: (priority[self.sources[self.rows[ids[i]]]['kind']], z[i]))
        directions = np.cross(ab[best], ac[best]); directions /= np.linalg.norm(directions)
        return {**self.sources[self.rows[ids[best]]], 'z': float(z[best]),
                'normal': (directions if directions[2] > 0 else -directions).tolist()}

    def projected(self, kind):
        keys = np.asarray([row['kind'] == kind for row in self.sources])
        polygons = shapely.polygons(self.triangles[keys[self.rows], :, :2])
        return shapely.union_all(polygons[shapely.area(polygons) > .000001], grid_size=.001)


def alignment(outline):
    known = np.asarray(outline.exterior.coords[:-1])
    a = np.c_[known, np.ones(len(known))]
    result = {}
    for name, row in IMG_PINS.items():
        coords = np.asarray(row)
        fit = np.linalg.lstsq(a, coords, rcond=None)[0]
        worst = np.linalg.norm(a @ fit - coords, axis=1).max()
        scale = float(np.linalg.norm(fit[0]))
        result[name] = {'pixel_ties': row, 'approx_max_tie_residual_m': worst / scale,
                        'source_px_per_m': scale, 'fit': fit.tolist()}
    m = np.asarray(result['Google']['fit'])
    land = (np.array(ROOF_PINS) - m[2]) @ np.linalg.inv(m[:2, :])
    return result, Polygon(land)


def registry(path, origin):
    trs = Transformer.from_crs(4326, 32649, always_xy=True)

    def project(x, y, z=None):
        east, north = trs.transform(x, y)
        return east - origin['easting_m'], north - origin['northing_m']

    result = []
    for row in read(path)['features']:
        geometry = shape(row['geometry'])
        if geometry.bounds[0] > 50.:
            geometry = transform(project, geometry)
        if geometry.intersects(SCOPE.buffer(24.)):
            result.append((row, geometry))
    return result


def mode(row, geometry, roof):
    return {'id': row.get('id') or row['properties'].get('part_id'),
            'v01_xy_bounds_m': list(geometry.bounds), 'area_m2': float(geometry.area),
            'approx_roof_overlap_m2': float(geometry.intersection(roof).area),
            'distance_to_original_W01_eye_xy_m': float(geometry.distance(Point(ORIGINAL_VIEWS['W01'][:2]))),
            'covers_W01': geometry.covers(Point(ORIGINAL_VIEWS['W01'][:2])),
            'covers_T02': geometry.covers(Point(ORIGINAL_VIEWS['T02'][:2]))}


def feature(key, geometry, **props):
    identity = props.get('id') or props.get('view_id') or key
    if key == 'existing_anchor_review' and not props.get('id'):
        identity = f'{props["obj"]}/{props["index"]}'
    return {'type': 'Feature', 'id': identity, 'geometry': mapping(geometry), 'properties': {'kind': key, **props}}


def cam_candidate(mesh, positions, aim, lens, *, phase):
    attempts = []
    for spot in positions:
        hit = mesh.hit(spot)
        attempts.append([list(spot), hit])
        if hit is None or hit['kind'] != 'hard' or hit['normal'][2] < .65:
            continue
        if phase == 'bridge' and '桥' not in hit['obj'] and 'BRIDGE' not in hit['component']:
            continue
        return {'eye': [*spot, round(hit['z'] + 1.61, 5)], 'aim': list(aim), 'lens': lens,
                'surface': hit, 'tested': attempts, 'kind': phase}
    raise ValueError(('No actual saved hard support at preferred cameras', phase, attempts))


def route_cameras(mesh, road):
    local = [(-421.8, -425.06), (-423.51, -425.38), (-425.91, -425.80), (-418.12, -424.82),
             (-420.21, -423.36), (-424.11, -423.84), (-414.82, -422.38), (-411.08, -421.9)]
    side = [(-411.08, -421.9), (-414.03, -422.05), (-410.35, -422.57), (-408.3, -421.7)]
    bridge = LineString([(-472.67106866, -399.23571770), (-456.14141019, -369.01909203)])
    lake = [tuple(bridge.interpolate(offset, normalized=True).coords[0]) for offset in (.88, .84, .77, .73, .91, .94)]
    cameras = {'W01路侧': cam_candidate(mesh, local, (-408., -409., 15.7), 30., phase='road'),
               'W07侧口': cam_candidate(mesh, side, (-407., -407., 15.32), 32., phase='road'),
               '临湖同向': cam_candidate(mesh, lake, (-438.5, -396.1, 16.09), 35., phase='bridge')}
    for spec in cameras.values():
        spec['distance_to_road_axis_m'] = float(road.distance(Point(spec['eye'][:2])))
    return cameras


def main():
    campus = read(CAMPUS)
    origin = campus['coordinates']['origin_v01']
    outline = shape(campus['frozen_plan'])
    alignments, roof = alignment(outline)
    suspected = registry(OVERTURE, origin)
    known = registry(CONFIRMED, origin)
    w01 = Point(ORIGINAL_VIEWS['W01'][:2])
    named = next(record for record in campus['nearby_roads'] if record['osm_id'] == 'way/301016544')
    axis = shape(named['geometry_local'])
    mesh = Support()
    existing_record = mesh.record
    actual_eyes = route_cameras(mesh, axis)
    affected = []
    no_fill = roof.buffer(.75)
    for anchor in existing_record['original_plant_points']:
        xy = Point(anchor['xyz'][:2])
        if no_fill.covers(xy):
            affected.append(anchor)
    output = {'reference_frame': 'EPSG:32649 with V01 projected origin, X East, Y North, metre, EGM2008 display Z',
              'v01_origin': origin, 'actual_support_source_sha256': existing_record['source_sha256'],
              'aerial_control': {'rounded_eaves_digitized_pixels': ROOF_PINS, 'projected_outline_to_image': alignments,
                                 'photo_estimated_roof_bounds_m': list(roof.bounds), 'roof_area_plan_estimate_m2': roof.area,
                                 'verification_scope_m': [-414., -446., -393., -428.]},
              'original_views': {name: {'eye': xyz, 'inside_photo_roof': roof.covers(Point(xyz[:2])),
                                         'dist_to_road_axis_m': axis.distance(Point(xyz[:2])),
                                         'display_support': mesh.hit(xyz[:2])} for name, xyz in ORIGINAL_VIEWS.items()},
              'source_road': {'osm_id': named['osm_id'], 'name': named['name']},
              'overture_frozen_potential': [mode(row, geo, roof) for row, geo in suspected if geo.distance(w01) <= 30.],
              'confirmed_registry_features_covering_W01': [mode(row, geo, roof) for row, geo in known if geo.covers(w01)],
              'photo_orientation_checks': actual_eyes,
              'old_anchors_to_review': affected,
              'old_anchors_in_roof_buffer_by_role': dict(Counter(row['role'] for row in affected))}
    write(REGISTRATION, output)
    features = [feature('photo_estimated_roof', roof, status='photo_estimated eaves, not an approved building outline'),
                feature('possible_roof_check', box(-414., -446., -393., -428.), status='inspection extent in V01'),
                feature('potential_roof_keep_clear', no_fill, purpose='Keep new plants away from possible roof and old ground-cover anchors'),
                feature('registered_road_axis', axis.intersection(SCOPE), id=named['osm_id'], evidence='OSM frozen V01 and 2024 road drawing')]
    for row, g in suspected:
        if g.distance(w01) <= 30.:
            features.append(feature('reference_overture', g, id=row['id'], sources=row['properties']['sources'], role='potential only'))
    for key, view in actual_eyes.items():
        features.append(feature('control_eye', Point(view['eye']), view_id=key, lens_mm=view['lens'], aim=view['aim']))
    for row in affected:
        features.append(feature('existing_anchor_review', Point(row['xyz']), **row))
    write(POLYGONS, {'type': 'FeatureCollection', 'coordinate_basis': 'V01 metres, source EPSG:32649 offset', 'features': features})
    print('W01 cameras', {name: (q['eye'], q['surface']['component'], q['distance_to_road_axis_m']) for name,q in actual_eyes.items()}, flush=True)
    print('Existing plants', output['old_anchors_in_roof_buffer_by_role'], flush=True)


if __name__ == '__main__':
    main()
