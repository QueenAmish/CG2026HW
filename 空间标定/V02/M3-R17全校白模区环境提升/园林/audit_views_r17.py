"""Allocate the released garden eye views for visibility, canopy gaps and LOD review."""

from collections import defaultdict
import sys

import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import label
from scipy.spatial import cKDTree

from layout_r17 import HERE, SUPPORT, TerrainSupport, digest, load, write


ROOT = HERE.parent
CONTACT = HERE / '接地复筛'
VIEW_PAIRS = {
    'library_axis': ('L04', 'L06', 'L05'),
    'heritage_axis': ('H06', 'H04', 'H05'),
    'east_lake_hill': ('E07', 'E04', 'E06', 'E01'),
    'east_residences': ('D06', 'D02', 'D05'),
    'west_courts': ('C01', 'C02'),
    'west_lake_gate': ('W03', 'W01', 'W02'),
    'southern_academic': ('S03', 'S04', 'S05'),
    'north_lakes': ('N05', 'N01', 'N02'),
}


def observed_views():
    path = ROOT / '台账/现场复查机位.json'
    if path.is_file():
        return load(path), digest(path)
    sys.path.insert(0, str(ROOT))
    from views17 import steps
    return steps(), digest(ROOT / 'views17.py')


def approved_points():
    plan = load(CONTACT / 'tree_candidates.json')
    foot = load(CONTACT / '保存环境试算.json')
    grounds = load(CONTACT / '建筑场地树脚复核.json')
    hits = {r['id']: r for r in foot['points'] if r['state'] == 'soil_candidate'}
    held = {r['id'] for r in grounds['matches_and_exceptions'] if r['state'] != 'soil_candidate'}
    trees = [{**r, 'xyz': hits[r['id']]['resolved_xyz_m']} for r in plan['proposed'] if r['id'] in hits and r['id'] not in held]
    with np.load(CONTACT / 'ground_surface_eligibility.npz', allow_pickle=False) as surface, np.load(
        CONTACT / 'ground_building_eligibility.npz', allow_pickle=False
    ) as buildings:
        grass = surface['xyz'][surface['valid'] & buildings['valid']]
    return trees, grass


def canopy_footprints(trees):
    angles = np.arange(12) * np.pi / 6.0
    dirs = np.vstack((np.cos(angles), np.sin(angles))).T
    centers = np.array([r['xyz'][:2] for r in trees]) + np.array([r['crown_offset_xy_m'] for r in trees])
    base = np.array([r['crown_radius_m'] for r in trees])
    scales = np.array([r['crown_sector_scales'] for r in trees])
    return shapely.polygons(centers[:, None, :] + dirs[None, :, :] * (base[:, None] * scales)[:, :, None])


def possible_occlusions(eye, aim, sources, trees):
    points = np.array([r['xyz'] for r in trees])
    crown = points.copy()
    crown[:, :2] += np.asarray([r['crown_offset_xy_m'] for r in trees])
    high = np.asarray([r['height_m'] for r in trees])
    bole = np.asarray([r['clear_bole_m'] for r in trees])
    bottom = np.maximum(bole, high * .45)
    crown[:, 2] += (high + bottom) / 2
    width = np.asarray([r['crown_radius_m'] for r in trees])
    radial = np.asarray([max(.07, r['diameter_m'] * .48) for r in trees])
    direct = aim - eye
    xy = direct[:2]
    planar = np.linalg.norm(xy)
    if planar < .001:
        return {'stem_ray_flags': [], 'canopy_ray_flags': []}
    t = ((points[:, :2] - eye[:2]) @ xy) / planar ** 2
    ray_z = eye[2] + t * direct[2]
    side = np.linalg.norm(eye[:2] + xy * t[:, None] - points[:, :2], axis=1)
    trunks = np.flatnonzero((t > .025) & (t < .980) & (side <= radial)
                            & (ray_z > points[:, 2]) & (ray_z < points[:, 2] + bole))
    spans = np.column_stack((width, width * .84, (high - bottom) / 2))
    x = (eye - crown) / np.maximum(spans, .08)
    y = direct / np.maximum(spans, .08)
    proj = -np.einsum('ij,ij->i', x, y) / np.maximum(np.einsum('ij,ij->i', y, y), .00001)
    distance = np.linalg.norm(x + y * proj[:, None], axis=1)
    clusters = np.flatnonzero((proj > .07) & (proj < .93) & (distance < .97))
    stamp = lambda i, v: dict(id=sources[i], ray_distance_m=round(float(v[i] * np.linalg.norm(direct)), 3),
                              estimated_branch_form=trees[i]['form'])
    return {'stem_ray_flags': [stamp(i, t) for i in trunks[np.argsort(t[trunks])]],
            'canopy_ray_flags': [stamp(i, proj) for i in clusters[np.argsort(proj[clusters])]][:8]}


def fov_grid(view, gap_mask, pitch, origin, evidence):
    eye = np.asarray(view['eye'])
    aim = np.asarray(view['aim'])
    delta = aim[:2] - eye[:2]
    distance = np.linalg.norm(delta)
    if distance < .03:
        return {}
    angle = np.arctan2(delta[1], delta[0])
    far = max(35., min(160., distance + 50.))
    w, h = gap_mask.shape[1], gap_mask.shape[0]
    x0, top = origin
    cx = int((eye[0] - x0) / pitch)
    cy = int((top - eye[1]) / pitch)
    r = int(np.ceil(far / pitch)) + 2
    u = slice(max(0, cx - r), min(w, cx + r + 1))
    v = slice(max(0, cy - r), min(h, cy + r + 1))
    yy, xx = np.mgrid[v, u]
    x = x0 + (.5 + xx) * pitch - eye[0]
    y = top - (.5 + yy) * pitch - eye[1]
    d = np.hypot(x, y)
    forward = np.cos(angle) * x + np.sin(angle) * y
    side = np.cos(angle) * y - np.sin(angle) * x
    wedge = (d > 6.) & (d < far) & (forward > 0) & (np.abs(side) < (18. / view['lens']) * forward)
    visible_evidence = evidence[v, u] & wedge
    field = gap_mask[v, u] & wedge
    regions, n = label(field)
    if not n:
        return dict(candidate_gap_fragment_count=0, suspected_crown_gap_m2=0.,
                    observed_canopy_signal_m2=round(float(visible_evidence.sum()) * pitch ** 2, 1), large_fragments=[])
    bins = np.bincount(regions.ravel())
    order = np.argsort(bins[1:])[-3:][::-1] + 1
    entries = []
    for i in order:
        if bins[i] * pitch ** 2 < 18:
            continue
        zone = regions == i
        entries.append(dict(area_m2=round(int(bins[i]) * pitch ** 2, 1),
                            local_xy_m=[round(x0 + (xx[zone].mean() + .5) * pitch, 2),
                                        round(top - (yy[zone].mean() + .5) * pitch, 2)]))
    return dict(candidate_gap_fragment_count=int(np.count_nonzero(bins[1:] * pitch ** 2 >= 18)),
                suspected_crown_gap_m2=round(float(field.sum()) * pitch ** 2, 1),
                observed_canopy_signal_m2=round(float(visible_evidence.sum()) * pitch ** 2, 1), large_fragments=entries)


def lateral_alternative(view, ids, trees, terrain):
    eye, aim = map(np.asarray, (view['eye'], view['aim']))
    direction = (aim - eye)[:2]
    axis = np.array([-direction[1], direction[0]]) / np.linalg.norm(direction)
    base = terrain.sample(*eye[:2])
    if not base:
        return None
    for delta in (1.1, -1.1, 1.8, -1.8, 2.5, -2.5):
        x, y = eye[:2] + delta * axis
        place = terrain.sample(x, y)
        if not place or place['source_surface_code'] in {3, 4, 129, 141}:
            continue
        z = place['z_m'] + np.clip(eye[2] - base['z_m'], 1.42, 1.82)
        candidate = np.array([x, y, z])
        result = possible_occlusions(candidate, aim, ids, trees)
        if not result['stem_ray_flags']:
            return {**view, 'eye': candidate.tolist(), 'name': view['name'] + ' · 侧移复看',
                    'source': '同目标平移的备用机位，仍需对保存景观审阅'}
    return None


def main():
    trees, grass = approved_points()
    view_data, source_sha = observed_views()
    xyz = np.array([t['xyz'] for t in trees])
    ids = [r['id'] for r in trees]
    tree_index = cKDTree(xyz)
    grass_index = cKDTree(grass)
    field_path = HERE / '布局草案/layout_fields.npz'
    with np.load(field_path, allow_pickle=False) as f:
        pitch = float(f['pixel_m'])
        origin = f['upper_left_xy_m']
        pixels = f['area']
        lawns = f['lawns']
        data_support = (f['chm_height_m'] >= 7.) | ((f['chm_height_m'] >= 5.) & (f['esa_worldcover_class'] == 10))
    coverage = rasterize(((t, 1) for t in canopy_footprints(trees)), out_shape=pixels.shape,
                         transform=from_origin(*origin, pitch, pitch), dtype='uint8').astype(bool)
    expected = pixels & ~lawns & data_support
    gap = expected & ~coverage
    notes = defaultdict(list)
    choices = {}
    terrain = None
    for district, keys in VIEW_PAIRS.items():
        for index, key in enumerate(keys):
            view = view_data[key]
            eye, aim = map(np.asarray, (view['eye'], view['aim']))
            scene_views = {f'{name}_points': int(i.query_ball_point(eye, radius, return_length=True))
                           for name, i, radius in [('near_trees', tree_index, 26.),
                                                   ('supporting_trees', tree_index, 83.),
                                                   ('fine_ground', grass_index, 14.),
                                                   ('base_sward', grass_index, 34.)]}
            screen = possible_occlusions(eye, aim, ids, trees)
            gap_note = fov_grid(view, gap, pitch, origin, expected)
            flags = []
            if screen['stem_ray_flags']:
                flags.append('actual_combined_stem_framing_required')
            elif screen['canopy_ray_flags']:
                flags.append('canopy_contact_with_aim_confirm_in_eye_view')
            if gap_note.get('candidate_gap_fragment_count', 0):
                flags.append('check_contiguous_canopy_signal_against_photo_and_final_picture')
            if scene_views['base_sward_points'] < 70:
                flags.append('inspect_ground_appearance_at_native_camera')
            notes[district].append(dict(view_id=key, name=view['name'], view_slot='default' if index == 0 else 'alternate', **scene_views,
                                        **screen, **gap_note, review=flags))
            is_default = index == 0
            if screen['stem_ray_flags']:
                if terrain is None:
                    terrain = TerrainSupport(SUPPORT)
                alternative = lateral_alternative(view, ids, trees, terrain)
                if alternative:
                    choices[f'{key}A'] = {**alternative, 'default': is_default}
                    is_default = False
            choices[key] = {**view, 'default': is_default}
    result = dict(status='camera_screening_before_staged_scene', scope='保留实景与候选树位，安排保存件的视线与疏密复看',
                  camera_control_sha256=source_sha, contact_sha256=load(CONTACT / '整合保存面复验.json')['surface_sha256'],
                  method='同坐标植株几何的保守包络，最新软面落地，按既有地类/草坪和道路掩膜，仅供优先级判读',
                  region_reviews=dict(notes), view_population=len(choices))
    write(CONTACT / '园林视点遮挡与林缘缺口预分配.json', result)
    write(CONTACT / '园林人眼相机.json', choices)
    print('Garden eye reviews:', {k: [(r['view_id'], len(r['stem_ray_flags']), r['base_sward_points'])
                                    for r in v] for k, v in notes.items()}, flush=True)


if __name__ == '__main__':
    main()
