"""Record the two photograph-supported crown masses independently of the existing tree points."""

import math
import sys

sys.dont_write_bytecode = True

from shapely.geometry import Point

from w01_planting_plan171 import bounded_soil
from w01_plan171 import HERE, MEASURE, Support, sha, write


PLAN = HERE / '609临湖两处阔叶冠定位.json'
CROWNS = (
    ('609-LAKE-CROWN-01', (-439.60, -380.40), 11.75, (4.12, 3.58), 'fig_forked', 2, -.52,
     '偏北侧的较厚阔叶冠。航片与正射支持绿层，2026 湖边片可辨高树冠。树种和精确根位推定。'),
    ('609-LAKE-CROWN-02', (-438.35, -389.40), 10.40, (3.68, 3.05), 'rounded_broadleaf', 1, .64,
     '靠中段的阔叶冠。保留两冠之间及西侧看水缺口。树种、高度和精确根位推定。'),
)


def main():
    site = Support()
    safe = bounded_soil(site)
    items = []
    for ident, xy, height, radii, form, variant, yaw, evidence in CROWNS:
        hit = site.hit(xy)
        if hit is None or hit['kind'] != 'soil' or not safe.covers(Point(xy).buffer(.57)):
            raise ValueError((ident, 'no verified dry root support'))
        separation = [math.dist(xy, p['xyz'][:2]) for p in site.record['original_plant_points'] if p['role'] == 'tree_point_instances']
        if min(separation) < 4.7:
            raise ValueError((ident, 'already occupied tree habitat'))
        items.append({'id': ident, 'xyz_m': [*xy, round(hit['z'], 7)], 'terrain_component': hit['component'],
                      'terrain_source_code': hit['source_code'], 'height_estimate_m': height, 'crown_radii_estimate_m': radii,
                      'shape_model': form, 'variant': variant, 'yaw_rad': yaw, 'evidence': evidence,
                      'geometry_state': 'photo_estimated crown envelope with inferred trunk stance',
                      'distance_to_nearest_r17_tree_m': min(separation), 'buffer_in_confirmed_soil_m': .57})
    write(PLAN, {'reference_frame': 'metre in V01', 'support_sha256': sha(MEASURE),
                 'source_scene_sha256': site.record['source_sha256'], 'counts': len(items), 'trees': items,
                 'source_links': ['https://n.oeeee.com/nvideo/BAAFRD0000202608031637727',
                                  'https://www.bilibili.com/video/BV12mydYWE2o/?t=204']})


if __name__ == '__main__':
    main()
