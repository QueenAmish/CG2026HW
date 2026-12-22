"""Register the published 2020 L1 guide against V01, without old door geometry."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from pyproj import Transformer
from scipy.optimize import least_squares


HERE = Path(__file__).resolve().parent
GUIDE = HERE / '私有取证' / 'plan-1f-refresh.jpg'
SOURCE = HERE.parents[1] / 'campus_input.json'

# The 780 by 502 source depicts wall rims in oblique projection. Coordinates
# represent the visible rim at bends. Neither portal nor any red marker is a control.
CONTROLS = [
    ('north-wing-northwest', 0, 4, (13, 353)),
    ('north-wing-northeast', 0, 5, (90, 188)),
    ('north-wing-east-notch', 0, 6, (133, 188)),
    ('north-wing-west-return', 0, 3, (147, 353)),
    ('indentation-north-turn', 0, 0, (174, 250)),
    ('indentation-east-turn', 0, 43, (325, 251)),
    ('western-block-north-recess', 0, 29, (376, 330)),
    ('western-block-northwest', 0, 28, (377, 445)),
    ('western-block-southwest', 0, 23, (767, 447)),
    ('southern-gable-recess', 0, 22, (724, 322)),
    ('southern-gable-recess-return', 0, 21, (669, 322)),
    ('southern-wing-southeast', 0, 20, (612, 149)),
    ('court-northeast', 1, 4, (439, 162)),
    ('court-southeast', 1, 3, (560, 162)),
    ('court-notch-east', 1, 5, (440, 231)),
    ('court-notch-north', 1, 6, (489, 231)),
    ('court-northwest', 1, 7, (498, 321)),
    ('court-southwestern-return', 1, 0, (581, 321)),
]

# Approximate image points at the actual drawn wall gaps, with nearby red
# markers separately retained. West and east are the centre of the outer rim.
OBSERVATIONS = {
    'W': {'opening_px': (669, 446), 'outward_local_normal': (-1, 0)},
    'E': {'opening_px': (381, 136), 'outward_local_normal': (1, 0)},
    'X01': {'opening_px': (143, 185), 'marker_px': (122, 172), 'outward_local_normal': (1, 0)},
    'X02': {'opening_px': (174, 269), 'marker_px': (191, 276), 'outward_local_normal': (0, -1)},
    'X03': {'opening_px': (363, 328), 'marker_px': (365, 339), 'outward_local_normal': (-1, 0)},
    'X04': {'opening_px': (541, 143), 'marker_px': (541, 128), 'outward_local_normal': (1, 0)},
}

CAMERAS = {
    'W26a': (113.293717, 23.100247, 97.423080468246),
    'W26b': (113.293861, 23.100211, 97.897377938517),
    'W21': (113.294219, 23.100308, None),
    'E21': (113.294960, 23.100458, None),
    'P40_P41': (113.294862, 23.100572, None),
    'P42': (113.294882, 23.100555, None),
    'P47_P48': (113.294979, 23.100568, None),
}


def project(matrix, pixels):
    points = np.atleast_2d(pixels)
    projected = np.c_[points, np.ones(len(points))] @ matrix.T
    return projected[:, :2] / projected[:, 2, None]


def fit_model(pixels, reference):
    def difference(coefficients):
        matrix = np.r_[coefficients, 1].reshape(3, 3)
        return (project(matrix, pixels) - reference).ravel()

    initial = (0, -.23, 100, -.22, 0, 150, 0, 0)
    values = least_squares(difference, initial, loss='soft_l1', f_scale=1.5).x
    return np.r_[values, 1].reshape(3, 3)


def nearest_edge(location, outline):
    starts, ends = outline[:-1], outline[1:]
    vectors = ends - starts
    fractions = np.sum((location - starts) * vectors, axis=1) / np.sum(vectors * vectors, axis=1)
    feet = starts + np.clip(fractions, 0, 1)[:, None] * vectors
    distances = np.linalg.norm(location - feet, axis=1)
    nearest = int(np.argmin(distances))
    return nearest, feet[nearest], float(distances[nearest])


def main(source, output, guide):
    campus = json.loads(source.read_text(encoding='utf-8'))
    rings = campus['frozen_plan']['coordinates']
    base = np.array(rings[0][23])
    east = np.array(rings[0][22]) - base
    east /= np.linalg.norm(east)
    axes = np.array([east, (-east[1], east[0])])
    uv = lambda xy: (np.asarray(xy) - base) @ axes.T
    local_rings = [uv(ring) for ring in rings]
    reference = np.array([local_rings[ring][i] for _, ring, i, _ in CONTROLS])
    pixels = np.array([pixel for _, _, _, pixel in CONTROLS])
    matrix = fit_model(pixels, reference)
    residual = np.linalg.norm(project(matrix, pixels) - reference, axis=1)
    from_wgs = Transformer.from_crs(4326, 32649, always_xy=True)
    from_utm = Transformer.from_crs(32649, 4326, always_xy=True)
    origin = campus['coordinates']['origin_v01']
    offset = np.array([origin['easting_m'], origin['northing_m']])

    def coordinate(location):
        xy = base + location @ axes
        utm = xy + offset
        return {'uv_m': location.tolist(), 'world_xy_m': xy.tolist(), 'epsg32649_m': utm.tolist(),
                'wgs84_lon_lat': list(from_utm.transform(*utm)), 'egm2008_z_m': None}

    camera_values = {}
    for name, (lon, lat, heading) in CAMERAS.items():
        point = uv(np.array(from_wgs.transform(lon, lat)) - offset)
        camera_values[name] = {**coordinate(point), 'reported_heading_deg': heading}
    wfar, wnear = [np.array(camera_values[name]['uv_m']) for name in ('W26a', 'W26b')]
    slope = (wnear[1] - wfar[1]) / (wnear[0] - wfar[0])

    points = {}
    for name, record in OBSERVATIONS.items():
        loc = project(matrix, record['opening_px'])[0]
        index, foot, distance = nearest_edge(loc, local_rings[0])
        normal = np.array(record['outward_local_normal']) @ axes
        local_bearing = (math.degrees(math.atan2(*normal)) + 360) % 360
        points[name] = {**record, **coordinate(loc), 'outward_v01_grid_bearing_deg': local_bearing,
                        'nearest_frozen_outer_segment': [index, index+1],
                        'nearest_frozen_point': coordinate(foot), 'distance_to_frozen_outline_m': distance}
        if 'marker_px' in record:
            points[name]['red_marker_approx_position'] = coordinate(project(matrix, record['marker_px'])[0])

    result = {
        'method': 'Projective fit of 18 hand-read wall-rim corners from 2020 1F guide to V01 frozen contour, solely for finding candidate wall runs.',
        'source_part_id': campus['part_id'], 'source_geometry_revision': campus['geometry_revision'],
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'guide_sha256': hashlib.sha256(guide.read_bytes()).hexdigest() if guide.is_file() else None,
        'guide_dimensions_px': [780, 502], 'guide_url': 'https://library.sysu.edu.cn/sites/default/files/inline-images/1F-2020.jpg',
        'origin_uv_xy_m': base.tolist(), 'uv_axis_rows': axes.tolist(), 'v01_origin': origin,
        'ground_axis_error_m': {'median': float(np.median(residual)), 'rms': float(np.sqrt(np.mean(residual**2))), 'max': float(residual.max())},
        'controls': [{'name': name, 'ring': ring, 'point': n, 'uv': ref.tolist(), 'px': px, 'residual_m': float(err)}
                     for (name, ring, n, px), ref, err in zip(CONTROLS, reference, residual)],
        'matrix_guide_px_to_uv': matrix.tolist(),
        'observations': points, 'camera_metadata': camera_values,
        'camera_motion_line_v_at_u0_m': float(wnear[1] - wnear[0]*slope),
        'limitations': [
            'V01 simplified plan and stylized 3D wall rims have different origins and variable offsets. RMS is not a geodetic survey uncertainty.',
            'Nearest frozen edge is only a reproducible comparison. It may be a roof/column line or a different return, and is not a confirmed threshold.',
            'A photograph GPS pin records the device location. No altitude is accepted from EXIF. The two W26 GPS fixes only check camera motion.',
        ],
    }
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({'fit': result['ground_axis_error_m'], 'west_camera_motion_v': result['camera_motion_line_v_at_u0_m'],
                      'points': {n: {'uv': np.round(p['uv_m'], 2).tolist(), 'world': np.round(p['world_xy_m'], 2).tolist(),
                                    'bearing': round(p['outward_v01_grid_bearing_deg'], 1), 'snap_seg': p['nearest_frozen_outer_segment'],
                                    'snap_uv': np.round(p['nearest_frozen_point']['uv_m'], 2).tolist(),
                                    'snap_distance': round(p['distance_to_frozen_outline_m'], 2)} for n, p in points.items()}}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--guide', type=Path, default=GUIDE)
    parser.add_argument('--output', type=Path, default=HERE / '门位坐标.json')
    args = parser.parse_args()
    main(args.source, args.output, args.guide)
