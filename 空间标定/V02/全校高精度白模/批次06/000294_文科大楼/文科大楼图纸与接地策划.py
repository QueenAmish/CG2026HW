"""Read the 2022 drawing, compare both courtyards and inspect the real 274 seam."""

from hashlib import file_digest
import gzip
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Polygon as PolygonPatch
import numpy as np
from shapely import get_parts, union_all
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.strtree import STRtree


ROOT = Path(__file__).resolve().parent
CAD_ORIGIN = (725.0, 245.0)
PIXELS_PER_PT = 4.0
CAD_PAGE_SHA = 'aa7314d84348d8aa08101a79120f0dc8ac93fe0d607d8dc620c1d00f52512a3b'
OUTER = [(265.92, 410.4), (266.4, 415.2), (268.32, 418.56), (270.24, 420.96),
         (339.84, 434.88), (400.8, 448.32), (470.4, 462.72), (474.72, 460.8),
         (478.08, 457.44), (479.52, 454.56), (528.96, 465.12), (533.28, 465.12),
         (537.6, 464.64), (542.4, 463.68), (544.8, 461.76), (547.68, 458.88),
         (550.56, 455.52), (552.96, 450.72), (563.52, 402.72), (583.2, 406.56),
         (619.68, 382.56), (629.76, 335.04), (605.76, 298.56), (597.6, 297.12),
         (605.28, 261.12), (607.2, 252.48), (608.16, 247.2), (607.68, 240.0),
         (606.72, 233.76), (604.32, 228.48), (601.44, 224.16), (598.56, 220.32),
         (595.68, 217.92), (590.4, 214.56), (584.16, 212.16), (578.4, 211.68),
         (574.56, 212.16), (570.72, 212.64), (564., 215.04), (560.16, 216.96),
         (556.32, 219.84), (542.4, 217.44), (262.56, 158.4), (253.92, 158.88),
         (249.12, 161.76), (245.28, 166.56), (240.96, 175.68), (231.36, 221.28),
         (224.64, 223.2), (214.08, 227.52), (207.84, 231.84), (204.48, 234.24),
         (189.6, 307.68), (192.48, 314.4), (196.8, 319.68), (201.6, 324.),
         (209.28, 328.8), (198.72, 379.68), (199.2, 385.44), (202.08, 390.72),
         (205.44, 395.04), (210.24, 397.92), (215.52, 399.84)]
COURT_W = [(374.88, 250.56), (302.4, 234.72), (294.72, 270.72), (322.56, 276.48),
           (326.4, 277.92), (332.16, 282.72), (334.56, 287.52), (336.0, 293.76),
           (335.52, 298.56), (334.08, 303.36), (331.68, 307.68), (327.36, 311.52),
           (321.6, 314.88), (313.92, 314.88), (287.04, 308.64), (279.36, 344.16),
           (352.32, 359.52)]
COURT_W_UPPER = [(374.88, 250.56), (302.4, 234.72), (279.36, 344.16), (352.32, 359.52)]
COURT_E = [(416.64, 372.96), (439.68, 264.48), (515.52, 280.32), (493.44, 387.84)]
A2 = [(515.52, 280.32), (546.72, 286.56), (605.76, 298.56), (629.76, 335.04),
      (619.68, 382.56), (583.2, 406.56), (563.52, 402.72), (493.44, 387.84)]
WEST_LOW = [(231.36, 221.28), (245.28, 224.16), (222.72, 331.2), (209.28, 328.8),
            (201.6, 324.), (196.8, 319.68), (192.48, 314.4), (189.6, 307.68),
            (204.48, 234.24), (207.84, 231.84), (214.08, 227.52), (224.64, 223.2)]
SOUTH_LOW = [(268.32, 397.44), (481.44, 443.04), (479.52, 454.56), (478.08, 457.44),
             (474.72, 460.8), (470.4, 462.72), (400.8, 448.32), (339.84, 434.88),
             (270.24, 420.96), (268.32, 418.56), (266.4, 415.2), (265.92, 410.4)]
HIGH_N = [(287.04, 176.64), (555.36, 232.8), (546.72, 274.08), (542.4, 286.08),
          (515.52, 280.32), (439.68, 264.48), (387.36, 252.96), (374.88, 250.56),
          (302.4, 234.72), (292.32, 221.28), (278.4, 217.44)]
HIGH_C = [(374.88, 250.56), (439.68, 264.48), (416.64, 372.96), (352.32, 359.52)]
HIGH_S = [(251.52, 349.92), (264.48, 353.76), (279.36, 344.16), (352.32, 359.52),
          (416.64, 372.96), (493.44, 387.84), (521.76, 394.08), (510.24, 448.8),
          (481.44, 443.04), (268.32, 397.44), (241.92, 392.64)]
ENTRY_SOUTH = [(337.44, 445.92), (398.88, 459.36), (398.4, 462.24), (336.96, 448.8)]
ENTRY_WEST = [(203.4, 252.0), (195.3, 291.8)]
LEVELS = {'L1': 18.10, 'L2': 22.00, 'L3': 25.74, 'L4': 29.12, 'L5': 32.47,
          'L6': 35.82, 'L7': 39.14, 'L8': 42.46}
ROOFS = {'A8_plate_z_m': 45.90, 'A8_parapet_z_m': 46.61, 'A8_core_max_z_m': 48.48,
         'A6_plate_z_m': 38.91, 'A2_plate_z_m': 25.53, 'A_low_plate_z_m': 21.96}


def read(name):
    with (ROOT / name).open(encoding='utf-8-sig') as stream:
        return json.load(stream)


def read_gzip(name):
    with gzip.open(ROOT / name, 'rt', encoding='utf-8') as stream:
        return json.load(stream)


def hash_file(name):
    with (ROOT / name).open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def registration(frozen):
    # The arc inside the west court is plan-only. Register the original rectangular
    # wall intersections on both courts. The road and 274 are excluded as controls.
    rings = [g for g in frozen.interiors]
    west, east = sorted(rings, key=lambda g: Polygon(g).centroid.x)
    pixels = np.array([(302.4, 234.72), (374.88, 250.56), (352.32, 359.52), (279.36, 344.16),
                       (439.68, 264.48), (515.52, 280.32), (493.44, 387.84), (416.64, 372.96)])
    direction = np.array((.979, -.203))
    normal = np.array((.203, .979))
    reference = []
    for ring in (west, east):
        pts = np.array(ring.coords[:-1])
        rear, front = np.split(pts[np.argsort(pts @ normal)[::-1]], 2)
        reference.extend(list(rear[np.argsort(rear @ direction)]) + list(front[np.argsort(front @ direction)[::-1]]))
    reference = np.asarray(reference)
    ref_complex = reference[:, 0] + 1j * reference[:, 1]
    source_complex = pixels[:, 0] - 1j * pixels[:, 1]
    u, v = source_complex - source_complex.mean(), ref_complex - ref_complex.mean()
    matrix = np.vdot(u, v) / np.vdot(u, u)
    offset = ref_complex.mean() - matrix * source_complex.mean()

    def xy(p):
        xx, yy = np.asarray(p).T
        z = offset + matrix * (xx - 1j * yy)
        return np.stack((z.real, z.imag), axis=-1)

    error = np.linalg.norm(xy(pixels) - reference, axis=1)
    return xy, {'method': 'similarity with y flipped and both CAD courtyard wall rectangles',
               'pixels_per_pt': PIXELS_PER_PT, 'rotated_pdf_clip_origin_pt': CAD_ORIGIN,
               'pdf_sha256': CAD_PAGE_SHA, 'basis': 'image px x-right y-down',
               'scale_m_per_px': abs(matrix), 'rotation_deg': np.angle(matrix, deg=True),
               'translation_xy_m': [offset.real, offset.imag],
               'rms_m': float(np.sqrt(np.mean(error ** 2))), 'max_m': float(error.max()),
               'controls': [{'cad_px': row.tolist(), 'r001_xy_m': true.tolist(), 'residual_m': float(e)}
                            for row, true, e in zip(pixels, reference, error, strict=True)]}


def elevation_sampler(terrain):
    points = np.asarray(terrain['vertices'])
    xyz = points[np.asarray(terrain['faces'], dtype=int)]
    polygons = [Polygon(t[:, :2]) for t in xyz]
    rows = [i for i, p in enumerate(polygons) if p.area > 1e-9]
    # The delivered crop has boundary fragments sharing only part of an edge.
    # Sample its original faces independently so no retriangulation is needed.
    return saved_sampler([polygons[i] for i in rows], xyz[rows])


def saved_parts(neighbor, category):
    footprints, triangles = [], []
    for part in neighbor['components']:
        if part['category'] != category:
            continue
        vertices = np.asarray(part['vertices'])
        for inds in part['triangles']:
            xyz = vertices[inds]
            f = Polygon(xyz[:, :2])
            if f.area > 1e-7:
                footprints.append(f)
                triangles.append(xyz)
    return footprints, np.asarray(triangles)


def saved_sampler(polygons, xyz):
    index = STRtree(polygons)

    def z(x, y):
        q = Point(x, y)
        heights = []
        for i in index.query(q.buffer(0.001)):
            if polygons[i].distance(q) > 0.0006:
                continue
            a, b, c = xyz[i]
            wa, wb = np.linalg.solve(np.column_stack((a[:2] - c[:2], b[:2] - c[:2])), (x - c[0], y - c[1]))
            heights.append(float(wa * a[2] + wb * b[2] + (1 - wa - wb) * c[2]))
        return max(heights) if heights else None

    return z


def sample_path(line, f, g, step):
    samples = []
    for d in np.linspace(0, line.length, max(2, round(line.length / step) + 1)):
        p = line.interpolate(d)
        samples.append({'t_m': float(d), 'xy': (p.x, p.y), 'reference_z_m': f(p.x, p.y),
                        'retained_274_z_m': g(p.x, p.y)})
    return samples


def fill_plan(ax, geom, color, label, alpha=.46):
    first = True
    for p in get_parts(geom):
        if p.geom_type != 'Polygon':
            continue
        ax.add_patch(PolygonPatch(p.exterior.coords, fc=color, ec='none', alpha=alpha, label=label if first else None))
        for h in p.interiors:
            ax.add_patch(PolygonPatch(h.coords, fc='#f5f8f8', ec=color, lw=.65))
        first = False


def plot(result, raw, candidate, a8, a6, a2, lows, stock_ground, outline_274, road, link, approach):
    for family in ['Microsoft YaHei', 'SimHei', 'SimSun']:
        if family in {f.name for f in font_manager.fontManager.ttflist}:
            plt.rcParams['font.family'] = family
            break
    plt.rcParams['axes.unicode_minus'] = False
    fig = plt.figure(figsize=(15.2, 10.4), facecolor='#f5f8f8', layout='constrained')
    grid = fig.add_gridspec(2, 2, width_ratios=[1.65, 1], height_ratios=[1, 1])
    ax = fig.add_subplot(grid[:, 0], facecolor='#f5f8f8')
    for pg, co, st in [(a8, '#527aaa', '八层主带'), (a6, '#a2b8c9', '六层外围'),
                       (a2, '#ad80aa', '东侧低翼'), (lows, '#e0b95f', '低部或入口')]:
        fill_plan(ax, pg, co, st, .60)
    fill_plan(ax, stock_ground, '#95aa88', '274 已封存场地', .24)
    fill_plan(ax, outline_274, '#8f8073', '274 首层回读', .69)
    for dx, p in enumerate([raw.exterior, *raw.interiors]):
        ax.plot(*p.xy, '--', color='#da7046', lw=1.35, label='冻结 R001' if dx == 0 else None)
    for dx, p in enumerate([candidate.exterior, *candidate.interiors]):
        ax.plot(*p.xy, color='#214354', lw=1.10, label='首层候选轮廓' if dx == 0 else None)
    ax.plot(*road.xy, color='#357078', lw=1.0, ls='-.', label='冻存校道中心线')
    ax.plot(*link.xy, color='#925540', lw=1.5, label='东西侧院和校道剖面取样')
    ax.plot(*approach.xy, color='#485e87', lw=1.4, label='南阶至道路剖面取样')
    ax.legend(loc='lower center', ncol=2, frameon=False, fontsize=9)
    ax.axis('equal')
    ax.set(xlim=(20, 163), ylim=(-307, -209), xlabel='V01 X / m', ylabel='V01 Y / m', title='275 文科大楼 · 2022 工程图与 274 保存场地')
    ax.grid(alpha=.15)
    for ix, name, title in [(0, 'east_west_and_courtyards', '东西院、校道和中文堂接地'), (1, 'south_entry', '南阶、校道和完成面')]:
        sub = fig.add_subplot(grid[ix, 1], facecolor='#f5f8f8')
        samples = result['profiles'][name]
        tt = [a['t_m'] for a in samples]
        sub.plot(tt, [a['reference_z_m'] for a in samples], color='#386b5a', label='冻结显示地形')
        sub.plot(tt, [a['retained_274_z_m'] for a in samples], color='#be7533', lw=2, label='274 保存面采样')
        sub.axhline(LEVELS['L1'], color='#49637c', ls=':', label='275 一层试显完成面')
        sub.set(xlabel='沿剖线距离 / m', ylabel='显示 Z / m', title=title)
        sub.grid(alpha=.18)
        sub.legend(loc='best', frameon=False, fontsize=9)
    fig.suptitle('文科大楼证据准备  |  同坐标轮廓与接地剖面', color='#253c48', fontsize=17)
    fig.savefig(ROOT / '文科大楼_轮廓与接地剖面.png', dpi=160)
    plt.close(fig)


def main():
    src = read('campus_input.json')
    neighbor = read_gzip('274保存场地只读参考.json.gz')
    original = shape(src['frozen_plan'])
    xy, reg = registration(original)

    def pg(points):
        return Polygon(xy(points))

    shell = pg(OUTER)
    courts = [pg(COURT_W), pg(COURT_E)]
    candidate = shell.difference(union_all(courts))
    high_courts = [pg(COURT_W_UPPER), pg(COURT_E)]
    east_low = pg(A2).intersection(candidate)
    low_each = [pg(p).intersection(candidate).difference(east_low) for p in (WEST_LOW, SOUTH_LOW)]
    low = union_all(low_each)
    high = union_all([pg(part) for part in (HIGH_N, HIGH_C, HIGH_S)]).intersection(candidate).difference(union_all(high_courts + [low, east_low]))
    a6 = shell.difference(union_all(high_courts + [low, east_low, high]))
    intrusion = pg(COURT_W_UPPER).difference(courts[0])
    if candidate.geom_type != 'Polygon' or len(candidate.interiors) != 2 or not candidate.is_valid:
        raise ValueError('图纸候选应当保留两处开口')
    f, coords = saved_parts(neighbor, 'ground')
    slab_parts, _ = saved_parts(neighbor, 'level_1')
    pav_parts, _ = saved_parts(neighbor, 'walk_paving')
    retained = union_all(f)
    slab = union_all(slab_parts)
    pavement = union_all(pav_parts)
    ground_z = elevation_sampler(read_gzip('terrain_input.json.gz'))
    saved_z = saved_sampler(f, coords)
    road = LineString(src['nearby_roads'][0]['geometry_local']['coordinates'][:2])
    study = shell.buffer(12.0, quad_segs=4)
    seam = study.intersection(retained.boundary).difference(slab.buffer(.03)).difference(pavement.buffer(.03))
    seed = xy((395.0, 328.0))
    angle = np.radians(reg['rotation_deg'] - 12.1)
    uv = np.array((np.cos(angle), np.sin(angle)))
    profile = LineString([seed - 39.0 * uv, seed + 66.0 * uv])
    door_px = np.array([(337.44 + 398.88) / 2, (445.92 + 459.36) / 2])
    door = xy(door_px)
    north = np.array((-uv[1], uv[0]))
    entry = LineString([door - 12.8 * north, door + 9.0 * north])
    seam_samples = [a for piece in get_parts(seam) if piece.geom_type == 'LineString' and piece.length >= .06
                    for a in sample_path(piece, ground_z, saved_z, 1.0)]
    delta = [a['retained_274_z_m'] - a['reference_z_m'] for a in seam_samples
             if a['retained_274_z_m'] is not None and a['reference_z_m'] is not None]
    reference_touch = {'east_low': Point(xy((624., 354.))), 'south_stair': Point(door),
                       'west_entrance': Point(xy((194.8, 275.0))), 'north_wall': Point(xy((417., 191.))),
                       'west_court': courts[0].centroid, 'east_court': courts[1].centroid,
                       'road_north': road.interpolate(0.18, normalized=True), 'road_south': road.interpolate(.84, normalized=True)}
    layers = {'candidate_ground': candidate, 'court_w_low': courts[0], 'court_e': courts[1],
              'court_w_above_intrusion': high_courts[0], 'west_court_rounded_intrusion': intrusion,
              'A8': high, 'A6_only': a6, 'A2_east': east_low, 'A_west': low_each[0], 'A_south': low_each[1],
              'southern_stair_outline_hint': pg(ENTRY_SOUTH), 'western_opening_hint': LineString(xy(ENTRY_WEST)),
              'study_boundary': study, 'display_ground_owned_275_candidate': study.difference(retained).difference(slab),
              'preserved_ground_274': retained, 'existing_paving_274': pavement, 'structural_ground_274': slab,
              'actual_old_ground_ground_overlap_edge': seam, 'shared_way_300949476': road}
    area_own = candidate.intersection(original).area
    result = {'part_id': src['part_id'], 'geometry_revision': src['geometry_revision'],
              'status': 'evidence-stage independent display proposal requiring review', 'coordinates': src['coordinates'],
              'input_sha256': {p: hash_file(p) for p in ('campus_input.json', 'terrain_input.json.gz', '274保存场地只读参考.json.gz')},
              'registration': reg, 'neighbor_saved_sha256': neighbor['source_sha256'],
              'original_footprint_m2': original.area, 'candidate_footprint_m2': candidate.area,
              'footprint_iou': area_own / original.union(candidate).area, 'frozen_only_m2': original.difference(candidate).area,
              'candidate_only_m2': candidate.difference(original).area, 'hausdorff_m': original.boundary.hausdorff_distance(candidate.boundary),
              'gap_275_274_frozen_to_actual_slab_m': original.distance(slab), 'gap_candidate_275_actual_274_slab_m': candidate.distance(slab),
              'gap_candidate_to_shared_centerline_m': candidate.distance(road), 'gap_274_slab_to_shared_centerline_m': slab.distance(road),
              'intersect_candidate_275_274_m2': candidate.intersection(slab).area,
              'candidate_study_overlap_274_display_ground_m2': study.intersection(retained).area,
              'owned_ground_common_edge_length_m': seam.length,
              'seam_samples_count': len(delta), 'seam_old_minus_frozen_z_range_m': [min(delta), max(delta)] if delta else [],
              'seam_samples': seam_samples,
              'profiles': {'east_west_and_courtyards': sample_path(profile, ground_z, saved_z, .41),
                           'south_entry': sample_path(entry, ground_z, saved_z, .22)},
              'display_levels_design_z_m': LEVELS, 'roofs_design_z_m': ROOFS,
              'display_touch_values': {k: {'xy_m': [q.x, q.y], 'frozen_display_z_m': ground_z(q.x, q.y),
                                             'saved_274_z_m': saved_z(q.x, q.y)} for k, q in reference_touch.items()},
              'candidate_areas_m2': {key: g.area for key, g in layers.items() if g.geom_type not in ('LineString', 'MultiLineString')},
              'layers_xy_m': {key: mapping(g) for key, g in layers.items()}}
    (ROOT / '文科大楼图纸与接地量读.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print({key: result[key] for key in ('original_footprint_m2', 'candidate_footprint_m2', 'footprint_iou', 'hausdorff_m',
           'gap_candidate_275_actual_274_slab_m', 'gap_candidate_to_shared_centerline_m', 'seam_samples_count', 'seam_old_minus_frozen_z_range_m',
           'display_touch_values', 'candidate_areas_m2')})
    print('Courtyard registration:', reg['rms_m'], reg['max_m'])
    plot(result, original, candidate, high, a6, east_low, low, retained, slab, road, profile, entry)


if __name__ == '__main__':
    main()
