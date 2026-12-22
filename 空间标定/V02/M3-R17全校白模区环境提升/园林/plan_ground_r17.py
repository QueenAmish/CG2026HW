"""Propose close ground-cover locations on the same triangulated terrain as the tree layout."""

from collections import Counter
import numpy as np
import shapely
from shapely.geometry import shape

from layout_r17 import HERE, SUPPORT, TerrainSupport, digest, load, write


STUDY_WINDOWS = {
    'library_axis': [(138., 67., 29.), (120., 153., 22.), (119., 245., 24.), (193., 244., 20.)],
    'heritage_axis': [(139., -103., 28.), (108., 13., 29.), (63., -112., 28.), (-30., -224., 17.)],
    'east_lake_hill': [(594., -49., 26.), (541., -120., 23.), (524., -208., 20.)],
    'east_residences': [(632., 348., 27.), (596., 171., 25.), (639., 70., 19.)],
    'west_courts': [(-254., -104., 24.), (-112., -39., 23.), (-68., 22., 24.)],
    'west_lake_gate': [(-465., -360., 26.), (-517., -377., 24.), (-596., -178., 20.)],
    'southern_academic': [(22., -363., 20.), (-124., -493., 22.), (-47., -507., 22.)],
    'north_lakes': [(121., 512., 24.), (142., 390., 26.), (326., 342., 24.), (323., 391., 19.)],
}
KINDS = ('mown', 'shade', 'edge', 'wet', 'creeper', 'litter')


def run(folder=HERE / '布局草案'):
    cfg = load(HERE / 'layout_controls.json')
    geo = load(folder / 'layout_masks.geojson')['features']
    categories = {f['properties']['id']: shape(f['geometry']) for f in geo if f['properties']['kind'] == 'layout_mask'}
    barrier = shapely.union_all([categories[s] for s in ('hard', 'nominal_road_context', 'water')]).buffer(.28)
    protected = categories['building_footprints'].buffer(.58)
    hard = barrier.union(protected)
    shapely.prepare(hard)
    soft = set(cfg['confirmed_ground_material_candidates'])
    allowed = TerrainSupport(SUPPORT)
    seed = np.random.default_rng(170907)
    claimed = set()
    rows, counts = [], Counter()
    field_path = folder / 'layout_fields.npz'
    with np.load(field_path) as f:
        pitch, (x0, y1) = float(f['pixel_m']), f['upper_left_xy_m']
        use = f['area']
        shade, exposure, grass, moisture, dirt = (f[k] for k in ('shade', 'pressure', 'short_grass', 'moisture', 'soil'))
        under, root, lawn = (f[k] for k in ('understory', 'root_collars', 'lawns'))
        owner, part_ids = f['part_owner'], f['part_ids']
    details = cfg['focus_order']
    for district, windows in STUDY_WINDOWS.items():
        district_index = details.index(district)
        for cx, cy, radius in windows:
            # Density drops outward while the material covering both zones stays continuous.
            dx = .27
            ax = np.arange(cx - radius, cx + radius, dx)
            ay = np.arange(cy - radius, cy + radius, dx)
            a, b = np.meshgrid(ax, ay)
            a += seed.uniform(-.47 * dx, .47 * dx, size=a.shape)
            b += seed.uniform(-.47 * dx, .47 * dx, size=b.shape)
            l = ((a - cx) ** 2 + (b - cy) ** 2) ** .5 / radius
            y = np.floor((y1 - b) / pitch).astype(int)
            x = np.floor((a - x0) / pitch).astype(int)
            chance = np.clip(.63 * (1.22 - l), .17, .74)
            selected = (l < 1) & (seed.random(l.shape) < chance)
            selected &= (x >= 0) & (y >= 0) & (x < use.shape[1]) & (y < use.shape[0])
            a, b, y, x = (j[selected] for j in (a, b, y, x))
            selected = use[y, x] & ~shapely.intersects_xy(hard, a, b)
            for px, py, j, i in zip(a[selected], b[selected], y[selected], x[selected]):
                cell = (int(np.floor(px / .21)), int(np.floor(py / .21)))
                if cell in claimed:
                    continue
                depth = shade[j, i] / 255.
                short = grass[j, i] / 255.
                edge = exposure[j, i] / 255.
                moist = moisture[j, i] / 255.
                bare = dirt[j, i] / 255.
                broad = under[j, i] / 255.
                collar = root[j, i] / 255.
                if lawn[j, i]:
                    weights = (1.06 * short, .033 * depth, .19 * edge, 0.0, .02, .10 * bare)
                else:
                    weights = (.85 * short, .65 * broad, .51 * edge, .42 * max(0., (moist - .52)),
                               .42 * max(0., broad - .10), .35 * bare * (1.08 - .58 * collar))
                w = np.asarray(weights)
                rate = w.sum()
                if rate <= .01 or seed.random() > min(.88, rate):
                    continue
                form = int(seed.choice(len(KINDS), p=w / rate))
                ground = allowed.sample(px, py)
                if ground is None or ground['source_surface_code'] not in soft or ground['slope'] > .78:
                    continue
                if ground['slope'] > .47 and form in (0, 1):
                    form = 2
                yaw = seed.uniform(0., 2 * np.pi)
                variant = int(seed.integers(0, 4))
                height = seed.uniform(.70, 1.32) * (1. - .34 * collar)
                breadth = seed.uniform(.74, 1.12)
                claimed.add(cell)
                counts[district, KINDS[form]] += 1
                rows.append((px, py, ground['z_m'] - .0048, yaw, breadth, height,
                             form * 4 + variant, district_index, ground['source_surface_code'], owner[j, i],
                             *ground['normal']))
    xyz = np.asarray(rows, dtype=np.float32)
    payload = folder / 'ground_candidates.npz'
    np.savez_compressed(payload, xyz=xyz[:, :3], rotation_z=xyz[:, 3], scale=xyz[:, 4:6],
                        asset=xyz[:, 6].astype('uint8'), district=xyz[:, 7].astype('uint8'),
                        surface_code=xyz[:, 8].astype('uint8'), part_owner=xyz[:, 9].astype('uint8'),
                        part_ids=part_ids, normal=xyz[:, 10:13])
    write(folder / '近景地被候选.json', dict(state='inferred_layout', total=len(rows),
          source_mask_sha256=digest(field_path), positions_sha256=digest(payload), soft_source_codes=sorted(soft),
          category_order=KINDS, district_order=details,
          districts={i: {k: counts[i, k] for k in KINDS} for i in details}))
    print('R17 ground layout candidate count:', len(rows), flush=True)


if __name__ == '__main__':
    run()
