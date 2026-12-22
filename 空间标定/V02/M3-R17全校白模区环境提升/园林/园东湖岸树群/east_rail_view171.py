"""Estimate a reachable comparison view from the archived East Lake balustrade and the source image."""

from pathlib import Path
import json
import math

import numpy as np
from scipy.optimize import least_squares


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = ROOT / '工作/精修/显示计算/东湖园林周边地表.json'
RECORD = HERE / '园东湖石栏取景推定.json'
# Approximate centers of the three main posts in local east-lake 044 at 1080 by 1920.
SOURCE_IMAGE_CENTERS = np.array([(31., 1368.), (15., 1661.), (389., 1387.), (376., 1698.),
                                 (756., 1394.), (745., 1730.)])
FAR_WEST_WATER_LINE = (481.6, -103.4, 16.06)


def project(xyz, params):
    x, y, z, bearing, pitch, roll, focal = params
    horizontal = np.array((-math.cos(bearing), math.sin(bearing), 0.))
    forward = math.cos(pitch) * horizontal + (0., 0., math.sin(pitch))
    right = np.array((math.sin(bearing), math.cos(bearing), 0.))
    up = np.cross(right, forward)
    u = math.cos(roll) * right + math.sin(roll) * up
    v = math.cos(roll) * up - math.sin(roll) * right
    delta = xyz - (x, y, z)
    z_forward = delta @ forward
    pixels = np.column_stack((540. + focal * (delta @ u) / z_forward, 960. - focal * (delta @ v) / z_forward))
    return pixels, forward


def main():
    fixed = json.loads(ARCHIVE.read_text(encoding='utf-8'))
    surfaces = np.load(ARCHIVE.with_suffix('.npz'))
    by_id = {row[0]: i for i, row in enumerate(fixed['objects'])}

    def controls(posts):
        rows = []
        for idx in posts:
            for part in ('cap-6', 'base'):
                i = by_id[f'SYSU-SC/B3A-01/EASTBANK-R01/pier-{idx}-{part}']
                coords = surfaces[f'p{i}'].reshape(-1, 3)
                midpoint = .5 * (coords.min(0) + coords.max(0))
                if part == 'base':
                    midpoint[2] = coords[:, 2].min()
                rows.append(midpoint)
        return np.asarray(rows)

    possibilities = []
    for posts in [(1, 2, 3), (2, 3, 4), (3, 4, 5)]:
        xyz = controls(posts)

        def solve(params):
            pixels, _ = project(xyz, params)
            far_mark, _ = project(np.asarray([FAR_WEST_WATER_LINE]), params)
            anchor = np.array([(params[0] - 587.8) * 2., (params[1] - np.median(xyz[:, 1])) * 1.1,
                               (params[2] - 17.80) * 14., params[5] * 24., (far_mark[0, 1] - 1077.) * 2.8])
            # Rail trim heights changed considerably between sources. The repeated pier centers
            # constrain the bearing, while the flat far shoreline limits image tilt.
            return np.r_[((pixels - SOURCE_IMAGE_CENTERS) * (1., .30)).ravel(), anchor]

        initial = [587.8, np.median(xyz[:, 1]), 17.75, .14, .24, 0., 800.]
        lo, hi = ([586., -98.5, 17.5, -.40, -.10, -.032, 510.], [588.4, -90.80, 18.55, .65, .70, .032, 1270.])
        fit = least_squares(solve, initial, bounds=(lo, hi))
        image, direction = project(xyz, fit.x)
        far, _ = project(np.asarray([FAR_WEST_WATER_LINE]), fit.x)
        error = float(np.sqrt(np.mean(np.square(image - SOURCE_IMAGE_CENTERS))))
        options = dict(posts=posts, eye=fit.x[:3].tolist(), aim=(fit.x[:3] + direction * 50.).tolist(),
                       unit_direction=direction.tolist(), bearing_west_toward_north_deg=math.degrees(fit.x[3]),
                       pitch_deg=math.degrees(fit.x[4]), roll_deg=math.degrees(fit.x[5]),
                       lens=round(float(fit.x[6]) * 36. / 1080., 5), per_axis_visual_rms_px=error,
                       visual_far_waterline_y_px=far[0, 1],
                       control_xyz_v01=xyz.tolist(), fitted_centers_px=image.tolist())
        possibilities.append(options)
    possibilities.sort(key=lambda r: r['per_axis_visual_rms_px'])
    data = {'provenance': 'Estimated orientation from same-site balustrade and measured scene. The source frame crop, railing age and visible pier identities are uncertain.',
            'source_frame': 'Official 2026 video, quoted East Lake title and approximately 00:44, private locally numbered 044',
            'image_size': [1080, 1920], 'source_image_centers_px': SOURCE_IMAGE_CENTERS.tolist(),
            'waterline_y_px_estimate': 1077., 'waterline_direction_check_v01': FAR_WEST_WATER_LINE,
            'options': possibilities, 'recommended': possibilities[0]}
    RECORD.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    for case in possibilities:
        print({k: v for k, v in case.items() if k not in ('fitted_centers_px', 'control_xyz_v01')})


if __name__ == '__main__':
    main()
