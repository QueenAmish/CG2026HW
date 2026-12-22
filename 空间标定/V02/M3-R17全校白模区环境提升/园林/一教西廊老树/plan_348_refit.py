"""Preserve the source photo fit and record the actual two-building clearance adjustment."""

import sys

sys.dont_write_bytecode = True

from shapely.geometry import Point, box

from plan_348_trees import HERE, PLAN, feature, read, sha, write


CHECK = HERE / '右树调位与邻建筑排让.json'
NEW = HERE / '一教老树两楼联立定位R4.json'
RIGHT = '一教西廊右近景老树'


def main():
    data = read(PLAN)
    sources = read(CHECK)
    assert sources['passed']
    pose, alternate_camera = sources['selected'], sources['approach_camera']
    right = data['root_candidates'][RIGHT]
    right['earlier_photo_root_proposal'] = right['xyz']
    right['xyz'] = pose['anchor']
    right['xy'] = pose['anchor'][:2]
    right['root_r'] = .88
    right['right_rotation_degrees_contour_clearance'] = pose['rotate_degrees']
    right['right_scale_for_contour_clearance'] = pose['scale']
    right['actual_display_support'] = pose['terrain']
    right['new_photo_foot_x_px'] = pose['camera_x_px']
    right['trunk_position_state'] = 'photo-estimated envelope adjusted against 347, 348 and parked cycle mesh clearance'
    right['horizontal_clearance_to_protected_entrance_m'] = Point(right['xy']).buffer(right['root_r']).distance(box(*data['protected_front_entrance_bounds_v01_m']))
    old = dict(data['camera_controls']['photo'])
    data['historical_photo_calibration_in_isolated_348'] = old
    data['camera_controls']['photo'] = {'eye': alternate_camera['eye'], 'aim': alternate_camera['target'],
                                        'lens': alternate_camera['lens'], 'roll_deg': alternate_camera['roll_deg'],
                                        'sensor_width': 36., 'image': [900, 598],
                                        'provenance': 'two-building camera direction that retains 347 and the actual 348 entrance',
                                        '347_wall_off_frame_px': alternate_camera['clearance_px'],
                                        'projection_rmse_in_px': alternate_camera['projection_rmse']}
    data['previous_plan_sha256'] = sha(PLAN)
    data['structural_clearance_search_sha256'] = sha(CHECK)
    write(NEW, data)
    features = [feature(name, Point(row['xy']).buffer(row['root_r'], quad_segs=20), kind='root_clearance', xyz=row['xyz'])
                for name, row in data['root_candidates'].items()]
    features.append(feature('西门入口保护区', box(*data['protected_front_entrance_bounds_v01_m']), kind='entry_prism'))
    write(HERE / '348两楼联立根颈避让R4.geojson', {'type': 'FeatureCollection', 'features': features, 'coordinates': 'V01 metres'})


if __name__ == '__main__':
    main()
