"""Verify current route sections and identify zero-area fragments in the design coordinates."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import numpy as np
import shapely as sh
from shapely.geometry import LineString

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import plan_ground162171 as plan

CURRENT = HERE / '162当前三角面选读.npz'
META = HERE / '162当前三角面选读.json'
CONTROL = HERE / '162原零面积片控制.npz'
RECORD = HERE / '162连续信号横纵复核.json'
CROSS = HERE.parents[2] / '实景精修/复核/现行路线连续公共面交叉筛查.json'
SOIL_REJOIN = 'R171/162/SITE/SOIL-REJOIN'
ROUTE_IDS = ('B1-CAR-WEST', 'B1-CAR-EAST', 'L1-SOUTH-ARCADE-WALK',
             'L1-WEST-STAIR-FROM-ARCADE', 'ST-CENTRAL-B1-L1', 'B1-CENTRAL-PEDESTRIAN')


def normal(triangles):
    return np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])


def planar_width(triangles):
    xy = triangles[:, :, :2]
    longest = np.linalg.norm(xy - np.roll(xy, 1, axis=1), axis=-1).max(axis=1)
    return np.divide(np.abs(normal(triangles)[:, 2]), longest,
                     out=np.zeros_like(longest), where=longest > 0)


def finite(values):
    return [float(v) if np.isfinite(v) else None for v in values]


def read(name):
    return json.loads(Path(name).read_text(encoding='utf-8'))


def write(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def route_support(floor, uv, levels):
    p, t = floor.tree.query(sh.points(uv), predicate='intersects')
    a = floor.xyz[t, 0]
    z = a[:, 2] + np.einsum('ij,ij->i', uv[p] - a[:, :2], floor.gradient[t])
    distance = np.abs(z - levels[p])
    # Choose the foot-side tread or slab when both floors share the same XY.
    valid = distance <= .201
    p, z, distance = p[valid], z[valid], distance[valid]
    order = np.lexsort((-z, distance, p))
    samples, first = np.unique(p[order], return_index=True)
    support = np.full(len(uv), -np.inf)
    support[samples] = z[order[first]]
    return support


def profile(sets, floor, uv, label, route_z=None):
    soil = sets[plan.SOIL].sample(uv)[0]
    hard = sets[plan.ROAD].sample(uv)[0]
    rejoin = sets[SOIL_REJOIN].sample(uv)[0]
    elevated = np.maximum.reduce((soil, hard, rejoin))
    actual = floor.sample(uv)[0] if route_z is None else route_support(floor, uv, route_z)
    okay = np.isfinite(actual)
    delta = np.full(len(actual), -np.inf)
    delta[okay] = elevated[okay] - actual[okay]
    hits = (delta > .018) & (delta < 2.40)
    return {
        'section': label, 'samples': len(uv), 'native_walking_support_samples': int(okay.sum()),
        'public_above_native_floor_in_clearance_samples': int(hits.sum()),
        'public_within_18mm_of_native_floor_samples': int((np.abs(delta) <= .018).sum()),
        'public_over_2p4m_above_floor_samples': int((delta >= 2.4).sum()),
        'maximum_public_height_in_clearance_m': float(delta[hits].max()) if hits.any() else None,
        'measurements': [finite(row) for row in np.c_[uv, actual, soil, rejoin, hard]],
    }


def planar_crossings(ground, route):
    """Continuous centre lines use only positive-width intersections of actual triangles."""
    nodes = plan.local(np.asarray(route['points']))
    rows = []
    for step, (start, end) in enumerate(zip(nodes, nodes[1:])):
        direction = end[:2] - start[:2]
        length = float(np.linalg.norm(direction))
        if length < 1.e-6:
            continue
        straight = LineString([start[:2], end[:2]])
        for local_face in ground.tree.query(straight, predicate='intersects'):
            intersect = ground.polys[local_face].intersection(straight)
            if intersect.length <= 1.e-8:
                continue
            # For a line clipped by a triangle, both clipped endpoints are sufficient.
            p = sh.get_coordinates(intersect)
            fraction = ((p - start[:2]) @ direction) / length**2
            foot = start[2] + fraction * (end[2] - start[2])
            a = ground.xyz[local_face, 0]
            surface = a[2] + (p - a[:2]) @ ground.gradient[local_face]
            rise = surface - foot
            slope_rise = np.interp([fraction.min(), fraction.max()], fraction[np.argsort(fraction)],
                                   rise[np.argsort(fraction)])
            low_t, high_t = fraction.min(), fraction.max()
            dr = slope_rise[1] - slope_rise[0]
            if abs(dr) < 1.e-12:
                occupied = high_t - low_t if .21 <= slope_rise[0] <= 1.83 else 0.
            else:
                band = np.sort((np.array([.21, 1.83]) - slope_rise[0]) / dr)
                occupied = (high_t-low_t)*max(0., min(1., band[1])-max(0., band[0]))
            if occupied * length > 1.e-6:
                rows.append({'segment': step, 'span_in_route_band_m': float(occupied*length),
                             'relative_z_extent_m': [float(rise.min()), float(rise.max())],
                             'filtered_array_face': int(ground.indices[local_face])})
    return rows


def main():
    readback = read(META)
    assert plan.sha(CURRENT) == readback['extract_sha256']
    route_index = {r['id']: r for r in read(plan.SOURCE / 'model.json')['paths']}
    routes = [route_index.get(route_id) for route_id in ROUTE_IDS]
    assert all(routes)
    with np.load(CURRENT) as live, np.load(plan.OUTPUT) as raw:
        packet = {r['component']: live[r['key']] for r in readback['native_face_packets']}
        ids = next(r['key'] for r in readback['native_face_packets'] if r['component'] == SOIL_REJOIN)
        ordinal = live[ids + '_ordinal']
        authored = np.concatenate((raw['outside'], raw['mouths']))
    actual = packet[SOIL_REJOIN]
    tolerance = np.max(np.abs(actual - authored[ordinal]))
    assert np.array_equal(np.sort(ordinal), np.arange(len(authored))) and tolerance < .000040
    area = np.linalg.norm(normal(authored[ordinal]), axis=1) * .5
    assert float(area[area < 5.e-11].max()) < 3.e-13
    discard = area < 5.e-11
    assert int(discard.sum()) == 666 and planar_width(actual[discard]).max() < .000040
    np.savez_compressed(CONTROL, native_triangles=actual, discard=discard,
                        authored_ordinals=ordinal, environment_sha256=readback['environment_sha256'])
    exact = {int(ref): (float(measured), float(wide)) for ref, measured, wide
             in zip(ordinal[discard], area[discard], planar_width(actual[discard]))}
    continuous_hits = []
    for row in read(CROSS)['cases']:
        if row.get('building') != '000282' or row['route'] not in {'B1-CAR-EAST',
                'L1-SOUTH-ARCADE-WALK', 'L1-WEST-STAIR-FROM-ARCADE'}:
            continue
        details = []
        for seg, _, lo, hi, span, component, face, point in row['nearest_positions']:
            assert SOIL_REJOIN == component and face in exact
            authored_area, saved_width = exact[face]
            details.append({'segment': seg, 'original_face': face, 'point_world_m': point,
                            'scanner_signed_length_m': span, 'original_triangle_area_m2': authored_area,
                            'saved_planar_width_m': saved_width, 'scanner_relative_z_m': [lo, hi]})
        continuous_hits.append({'route': row['route'], 'scanner_length_m': row['total_intersect_length_m'],
                                'confirmed_design_zero_area': details})
    assert len(continuous_hits) == 3
    packet[SOIL_REJOIN] = actual[~discard]
    ground = {host: plan.Surface(plan.local(tri)) for host, tri in packet.items()}
    native_meta, geometry, component_map = plan.read_components()
    solids = {component: plan.local(geometry[row['mesh_key']]) for (part, component), row
              in component_map.items() if part != '000283'}
    sections = []
    for side, center in zip(('WEST', 'EAST'), plan.SPEC['north_ramp_u_m']):
        floor = plan.path(solids['B1-DRIVE-' + side])
        sections.append(profile(ground, floor, np.array([(center, v) for v
                                                         in np.arange(-18.50, 22.77, .05)]), side + ' centre'))
        sections.append(profile(ground, floor, np.array([(center + u, v)
            for v in np.arange(-12.0, 22.76, .20) for u in np.linspace(-2.30, 2.30, 47)]), side + ' full 4.60 m'))
        at_signal = [1.3196, 1.4625, 3.83, 5.4085] if side == 'EAST' else []
        for v in (-18.0, -12.2, -12.0, 0.0, 5.0, 7.0, 9.0, 12.0, 18.0, 22.74, *at_signal):
            sections.append(profile(ground, floor, np.array([(center + u, v) for u
                in np.linspace(-2.46, 2.46, 100)]), f'{side} transverse v={v}'))

    rid = {route['id']: route for route in routes}
    along_south = np.concatenate([plan.local(np.asarray(rid[r]['points'])) for r in
                                 ('L1-SOUTH-ARCADE-WALK', 'L1-WEST-STAIR-FROM-ARCADE')])
    xyz = plan.local(np.asarray(rid['ST-CENTRAL-B1-L1']['points']))
    for title, line, floor, offsets in (
        ('south arcade', along_south[:3], plan.Surface(solids['L1-FLOOR-PLATE']), np.linspace(-.38, .38, 11)),
        ('south arcade west return', along_south[3:], plan.Surface(solids['L1-FLOOR-PLATE']), np.linspace(-.38, .38, 11)),
        ('B1 central stair', xyz, plan.Surface(np.concatenate([solids[k] for k in
                              ('ST-CENTRAL-B1-L1-TREADS', 'B1-FLOOR', 'L1-FLOOR-PLATE')])), np.linspace(-.34, .34, 11)),
    ):
        strip, strip_z = [], []
        for a, b in zip(line, line[1:]):
            delta = b[:2] - a[:2]
            length = np.linalg.norm(delta)
            if length < 1.e-6:
                continue
            normal_to_line = np.array([-delta[1], delta[0]])/length
            for t in np.linspace(0., 1., max(2, int(length/.10)+1)):
                strip.extend(a[:2] + t * delta + d * normal_to_line for d in offsets)
                strip_z.extend([a[2] + t * (b[2] - a[2])] * len(offsets))
        sections.append(profile(ground, floor, np.asarray(strip), title, np.asarray(strip_z)))

    report = {'environment_sha256': readback['environment_sha256'], 'public_native_capture_sha256': plan.sha(CURRENT),
              'original_building_extract_sha256': native_meta['its_sha256'],
              'original_controls_sha256': plan.sha(plan.OUTPUT), 'cleanup_control_sha256': plan.sha(CONTROL),
              'route_report_sha256': plan.sha(CROSS), 'source_component': SOIL_REJOIN, 'original_faces': len(actual),
              'design_zero_area_faces': int(discard.sum()), 'valid_retained_faces': int((~discard).sum()),
              'maximum_world_vertex_quantization_m': float(tolerance),
              'maximum_design_3d_area_m2': float(area[discard].max()),
              'maximum_quantized_width_m': float(planar_width(actual[discard]).max()),
              'reported_signals': continuous_hits,
              'section_columns': ['signed building u_m', 'signed building v_m', 'native support z_m',
                                  'public soil z_m', 'local join z_m', 'public road z_m'],
              'continuous_path_band_m_above_route': [.21, 1.83],
              'true_continuous_path_intersections_after_exact_zero_exclusion': {
                  r['id']: {host: planar_crossings(g, r) for host, g in ground.items()} for r in routes
              },
              'section_profiles_m': sections}
    write(RECORD, report)
    for row in sections:
        print(row['section'], row['native_walking_support_samples'], row['public_above_native_floor_in_clearance_samples'],
              row['maximum_public_height_in_clearance_m'])
    print('Continuous', {r: {c: len(v) for c, v in spans.items()} for r, spans
                         in report['true_continuous_path_intersections_after_exact_zero_exclusion'].items()})
    print('Zero-area review', report['original_faces'], report['design_zero_area_faces'], plan.sha(CONTROL))


if __name__ == '__main__':
    main()
