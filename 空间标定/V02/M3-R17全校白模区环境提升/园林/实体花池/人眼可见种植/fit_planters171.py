"""Fit the visible plant cohorts to the 16 surveyed openings and their existing soil surfaces."""

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import random
import sys

import numpy as np
from shapely.geometry import Point, shape


sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OLD = HERE.parent
sys.path.insert(0, str(OLD))
from plan_planters17 import Mesh, curb_levels, projection


PLAN = OLD / '实体花池种植定位.json'
SOIL = OLD / '花池激活面及泥层.npz'
POOL_TRIANGLES = OLD / '候选池体实际三角.npz'
POOL_RECORDS = OLD / '候选池体实际三角.json'
GROWTH = HERE / '成株种植定位.json'


@dataclass(frozen=True)
class Profile:
    kind: str
    height: tuple
    spread: tuple
    cover: float
    forms: tuple
    cohorts: tuple


WOOD_STRAP = ('evergreen', 'evergreen', 'evergreen', 'strap', 'strap', 'runner')
COURT_FOLIAGE = ('evergreen', 'evergreen', 'runner', 'strap', 'fern', 'fern')
WINDOW_FOLIAGE = ('runner', 'runner', 'strap', 'strap', 'fern')


PROFILES = {
    '000289/01': Profile('坡道南侧阔叶与窄叶', (.37, .56), (.30, .46), .57, WOOD_STRAP, (.12, .34, .77)),
    '000289/02': Profile('北侧条叶和低枝', (.30, .47), (.25, .39), .56, ('strap', 'strap', 'evergreen', 'evergreen', 'runner'), (.17, .42, .82)),
    '000289/03': Profile('靠门坪的低叶岛', (.32, .48), (.25, .37), .60, WOOD_STRAP, (.22, .48, .77)),
    '000289/04': Profile('台阶边内缩短绿篱', (.39, .58), (.30, .47), .66, ('evergreen', 'evergreen', 'evergreen', 'evergreen', 'strap', 'runner'), (.13, .34, .54, .76, .88)),
    '000051/01': Profile('窄池低伏细叶', (.17, .22), (.103, .139), .68, WINDOW_FOLIAGE, (.21, .55, .77)),
    '000051/02': Profile('拱脚旁不齐高叶簇', (.19, .27), (.108, .150), .74, ('runner', 'runner', 'fern', 'strap'), (.18, .39, .69, .81)),
    '000051/03': Profile('窗中段松散细叶', (.145, .20), (.094, .132), .62, WINDOW_FOLIAGE, (.22, .51, .77)),
    '000051/04': Profile('窗两端高低细叶', (.17, .24), (.101, .145), .73, ('runner', 'fern', 'fern', 'strap', 'strap'), (.17, .53, .83)),
    '000051/05': Profile('半阴浅槽细叶簇', (.155, .225), (.099, .134), .65, WINDOW_FOLIAGE, (.21, .45, .79)),
    '000287/01': Profile('院落第一岛的层生矮灌', (.39, .60), (.30, .46), .57, COURT_FOLIAGE, (.15, .36, .74)),
    '000287/02': Profile('近座凳的低矮混合叶层', (.33, .55), (.25, .42), .57, ('evergreen', 'evergreen', 'evergreen', 'strap', 'runner', 'fern'), (.12, .39, .66, .84)),
    '000287/03': Profile('窄转角的低叶和荒丛', (.24, .36), (.15, .24), .54, ('strap', 'strap', 'runner', 'fern'), (.19, .52, .82)),
    '000287/04': Profile('院落主岛的高低叶层', (.39, .68), (.31, .51), .65, COURT_FOLIAGE, (.16, .38, .60, .82)),
    '000287/05': Profile('后岛沿坡的中低叶簇', (.34, .56), (.27, .41), .57, ('evergreen', 'evergreen', 'strap', 'fern', 'runner'), (.17, .43, .77)),
    '000292/01': Profile('三教宽池的阔叶和条叶层', (.39, .62), (.31, .48), .62, WOOD_STRAP, (.13, .33, .67, .84)),
    '000292/02': Profile('三教窄池的短绿篱', (.31, .48), (.24, .37), .60, ('evergreen', 'evergreen', 'evergreen', 'strap', 'runner'), (.18, .36, .69, .83)),
}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def axis_for(domain):
    corners = np.asarray(domain.minimum_rotated_rectangle.exterior.coords[:-1])
    sides = np.roll(corners, -1, axis=0) - corners
    length = np.linalg.norm(sides, axis=1)
    axis = sides[length.argmax()] / length.max()
    centre = np.asarray(domain.centroid.coords[0])
    ends = (corners - centre) @ axis
    return centre, axis, float(ends.min()), float(ends.max())


def grow(row, profile, nearby, geometry):
    rng = random.Random(row['seed'] ^ 171823467)
    domain = shape(row['planting_domain'])
    token = row['token']
    top, vertices = geometry[token + '_f'], geometry[token + '_v']
    root_surface = Mesh(vertices[top])
    rim = projection(nearby)
    rim_surface = Mesh(nearby)
    centre, axis, start, end = axis_for(domain)
    minx, miny, maxx, maxy = domain.bounds
    positions, selected, cover = [], [], 0.
    # The close groups overlap their foliage lightly and leave distinct breaks between stands.
    while len(positions) < 4600:
        positions.append((rng.uniform(minx, maxx), rng.uniform(miny, maxy)))
    xy = np.asarray(positions)
    z, hit = root_surface.sample(xy)
    cap = curb_levels(xy, rim, rim_surface)
    for i in range(len(positions)):
        if cover >= profile.cover * domain.area:
            break
        x, y = xy[i]
        if not hit[i]:
            continue
        point = Point(float(x), float(y))
        if not domain.contains(point):
            continue
        line = ((xy[i] - centre) @ axis - start) / (end - start)
        grouping = max(math.exp(-((line - k) / .108) ** 2) for k in profile.cohorts)
        if rng.random() > .31 + .69 * grouping:
            continue
        form = rng.choice(profile.forms)
        if grouping < .32 and form == 'evergreen':
            form = rng.choice(('runner', 'strap'))
        leaf_spread = rng.uniform(*profile.spread)
        y_scale = rng.uniform(.74, .98)
        if form == 'runner':
            leaf_spread *= .91
        if form == 'strap':
            leaf_spread *= .88
            y_scale *= .91
        horizontal_clearance = point.distance(domain.boundary)
        if horizontal_clearance < leaf_spread + .021:
            continue
        if any(math.hypot(old['xyz_m'][0] - x, old['xyz_m'][1] - y) < (old['size_m'][0] + leaf_spread) * .68 for old in selected):
            continue
        height = rng.uniform(*profile.height)
        vigor = {'evergreen': 1., 'runner': .74, 'strap': .90, 'fern': .88}[form]
        height *= vigor * (.91 + .09 * grouping)
        exposed = float(z[i]) + height - .0018 - float(cap[i])
        if exposed < .033:
            continue
        yaw = math.atan2(axis[1], axis[0]) + rng.uniform(-1.1, 1.1) if form == 'strap' else rng.uniform(0., math.tau)
        selected.append({'id': row['id'] + f'/成株{len(selected) + 1:03d}',
                         'xyz_m': [float(x), float(y), float(z[i]) - .0018],
                         'soil_z_m': float(z[i]), 'coping_z_m': float(cap[i]),
                         'opening_clearance_m': horizontal_clearance,
                         'visible_above_coping_m': exposed, 'form': form, 'variant': rng.randrange(3),
                         'yaw_rad': yaw, 'size_m': [leaf_spread, leaf_spread * y_scale, height]})
        cover += math.pi * leaf_spread ** 2 * y_scale
    return selected


def main():
    base = read(PLAN)
    survey = read(POOL_RECORDS)
    assert sha(SOIL) == base['geometry_sha256']
    assert sha(POOL_TRIANGLES) == survey['cached_arrays_sha256']
    beds = []
    with np.load(SOIL, allow_pickle=False) as geometry, np.load(POOL_TRIANGLES, allow_pickle=False) as surrounds:
        for row in base['beds']:
            identity = row['id'].removeprefix('R17/PLANTER/')
            profile = PROFILES[identity]
            record = next(item for item in survey['parts'][row['part']]['records'] if item['id'] == row['coping'])
            batch = grow(row, profile, surrounds[record['token']], geometry)
            if len(batch) < 2:
                raise ValueError((identity, len(batch)))
            beds.append({'id': row['id'], 'part': row['part'], 'type': profile.kind,
                         'documented': 'documented form with inferred height' if row['part'] == '000051' else 'photo_estimated form and inferred heights',
                         'entry_height_bounds_target_m': list(profile.height), 'new': batch})
            print(identity, len(batch), round(min(p['visible_above_coping_m'] for p in batch), 3),
                  round(max(p['visible_above_coping_m'] for p in batch), 3), dict(Counter(p['form'] for p in batch)))
    assert {row['id'].removeprefix('R17/PLANTER/') for row in beds} == set(PROFILES)
    out = {'base_plan_sha256': sha(PLAN), 'soil_sha256': sha(SOIL), 'source_triangles_sha256': sha(POOL_TRIANGLES),
           'count': sum(len(bed['new']) for bed in beds), 'beds': beds}
    GROWTH.write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
