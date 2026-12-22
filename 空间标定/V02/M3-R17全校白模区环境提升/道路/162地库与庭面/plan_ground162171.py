"""Read and plan the 162 display joins in the signed building's local u,v,z frame."""

from pathlib import Path
import hashlib
import json
import math

import numpy as np
import shapely as sh
from shapely.geometry import Point, Polygon, box, mapping


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT.parent / '全校高精度白模/批次24/000282_162栋'
SURFACES = HERE / '162局部实网格.npz'
MANIFEST = HERE / '162局部实网格索引.json'
SPEC = json.loads((SOURCE / '设计定位.json').read_text(encoding='utf-8'))
FRAME = np.array(SPEC['origin_xy_m'], dtype=float)
ANGLE = math.radians(SPEC['u_azimuth_ccw_from_world_east_deg'])
COS, SIN = math.cos(ANGLE), math.sin(ANGLE)
TURN = np.array(((COS, SIN), (-SIN, COS)))
SOIL = 'CAMPUS/TERRAIN/2/1/0'
ROAD = 'CAMPUS/TERRAIN/2/1/1'
L1 = 10.82
UNDER_L1 = 10.60
ROOF = 7.49
B1 = 4.42
L1_LIMIT = 10.796
MOUTH_END = 24.10
OUTPUT = HERE / '162显示修订控制.npz'
RECEIPT = HERE / '162显示修订依据.json'


def sha(f):
    with Path(f).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def local(xyz):
    q = np.array(xyz, dtype=float, copy=True)
    q[..., :2] = (q[..., :2] - FRAME) @ TURN.T
    return q


def world(xyz):
    q = np.array(xyz, dtype=float, copy=True)
    q[..., :2] = q[..., :2] @ TURN + FRAME
    return q


def read_components():
    note = json.loads(MANIFEST.read_text(encoding='utf-8'))
    if sha(SURFACES) != note['its_sha256']:
        raise ValueError('Local native mesh extraction changed')
    db = np.load(SURFACES)
    by_id = {(row['code'], row['id']): row for row in note['components']}
    return note, db, by_id


def positive(tri):
    return np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])[:, 2] > .0000000008


class Surface:
    def __init__(self, tris):
        keep = positive(tris)
        self.indices = np.flatnonzero(keep)
        self.xyz = tris[keep]
        self.polys = sh.polygons(self.xyz[:, :, :2])
        self.tree = sh.STRtree(self.polys)
        base = self.xyz[:, 0]
        arm = self.xyz[:, 1:] - base[:, None]
        self.gradient = np.linalg.solve(arm[:, :, :2], arm[:, :, 2:3]).reshape((-1, 2))

    def sample(self, xy):
        xy = np.asarray(xy, dtype=float).reshape(-1, 2)
        pts, hits = self.tree.query(sh.points(xy), predicate='intersects')
        p = self.xyz[hits, 0]
        z = p[:, 2] + np.einsum('ij,ij->i', xy[pts] - p[:, :2], self.gradient[hits])
        values = np.full(len(xy), -np.inf)
        np.maximum.at(values, pts, z)
        found = np.full(len(xy), -1, dtype=int)
        keep = z == values[pts]
        found[pts[keep]] = self.indices[hits[keep]]
        return values, found

    def outline(self):
        return sh.union_all(self.polys, grid_size=.00001)


def masks(tables):
    roof = Surface(tables['B1-ROOF-DECK']).outline()
    floor = Surface(tables['B1-FLOOR']).outline()
    deck_voids = floor.difference(roof)
    exact_shaft = deck_voids.intersection(box(6.50, -5.7, 16.02, -1.5)).buffer(.014, join_style=2)
    assert 35 < exact_shaft.area < 39
    body = box(*SPEC['body_uv_m'])

    # Cut to the physical inside face of the retaining walls. The original site model
    # leaves the covered ramp reach below the 161/162 courtyard undisturbed.
    ramp_start = SPEC['body_uv_m'][1] - .025
    channels = {'WEST': box(-50.6 - 2.465, ramp_start, -50.6 + 2.465, 22.8),
                'EAST': box(49.9 - 2.465, ramp_start, 49.9 + 2.465, 22.8)}
    return body, roof, floor, exact_shaft, channels


def path(ramp):
    q = ramp[np.ptp(ramp[:, :, 0], axis=1) > 3.0]
    q = q[positive(q)]
    assert len(q) == 2
    return Surface(q)


def safe_value(value):
    return float(value) if np.isfinite(value) else None


def survey():
    meta, native, components = read_components()
    tables = {key: local(native[r['mesh_key']]) for (part, key), r in components.items() if part != '000283'}
    body, roof, floor, shaft, channels = masks(tables)
    ground = Surface(tables[SOIL])
    road = Surface(tables[ROAD])
    original = Surface(tables['SITE-GRADE'])
    north_access = Surface(np.concatenate((tables['SITE-ENTRY-WALK'], tables['SITE-NORTH-PORCH-LANDING'])))
    stride = .33
    u_ticks = np.arange(-58., 58.01, stride)
    v_ticks = np.arange(-52., 29.0, stride)
    U, V = np.meshgrid(u_ticks, v_ticks)
    xy = np.c_[U.ravel(), V.ravel()]
    hz, faces = ground.sample(xy)
    top_public_road, _ = road.sample(xy)
    dw = {}
    for side, x in zip(channels, SPEC['north_ramp_u_m']):
        ramp = path(tables['B1-DRIVE-' + side])
        uv = np.array([(x + edge, v) for v in (-17., -12.16, -11.5, 0., 9.5, 11.6, 12.14, 14., 17.0, 18.3, 20.7, 22.7, 22.8, 22.9, 23.2, 23.8, 24.6)
                       for edge in (-2.49, -1.9, 0., 1.9, 2.49)])
        levels = {'soil': ground, 'road': road, 'drive': ramp, 'white_162': original}
        cases = np.c_[uv, *(lookup.sample(uv)[0] for lookup in levels.values())]
        projection = sh.intersects_xy(channels[side], xy[:, 0], xy[:, 1])
        dr_z, ds = ramp.sample(xy)
        above = projection & (ds >= 0) & (hz > dr_z + .025)
        road_hit = projection & (ds >= 0) & (top_public_road > dr_z + .025)
        diff = hz[above] - dr_z[above]
        dw[side] = {'slot_before_ground_block_count': int(above.sum()), 'slot_above_drive_median_m': float(np.median(diff)),
                    'slot_above_drive_max_m': float(np.max(diff)), 'hard_road_above_lane_count': int(road_hit.sum()),
                    'samples': [[safe_value(v) for v in line] for line in cases], 'fields': ['u', 'v', *levels]}
    apron = [(u, v) for u in (-1.4, 0., 1.4) for v in (11.91, 12.23, 13., 14.6, 15.9, 16.5, 17., 17.51, 18.05, 19., 21., 23., 25., 27., 27.2)]
    ap = np.array(apron, dtype=float)
    h_apron = np.c_[ap, ground.sample(ap)[0], road.sample(ap)[0], north_access.sample(ap)[0], original.sample(ap)[0]]
    inbody = sh.intersects_xy(body, xy[:, 0], xy[:, 1])
    cover = sh.intersects_xy(roof, xy[:, 0], xy[:, 1])
    proj_shaft = sh.intersects_xy(shaft, xy[:, 0], xy[:, 1])
    beyond_floor = inbody & (hz > L1 + .0295)
    under_roof = cover & (hz > B1) & (hz < ROOF)
    cases = np.argwhere(beyond_floor).ravel()
    exterior = [(u, v) for u in (-54., -43., -30., -21., -10., 0., 12., 30., 45., 53.)
                for v in (-13.2, -12.30, -12.16, 12.16, 12.30, 13.2)]
    ex = np.array(exterior, dtype=float)
    measurements = np.c_[ex, ground.sample(ex)[0], road.sample(ex)[0], original.sample(ex)[0]]
    evidence = {'coordinates': 'per signed 162 local UV, display Z EGM2008',
                'components': {key: list(get.bounds) for key, get in [('floor',floor), ('roof',roof), ('shaft',shaft)]},
                'signed_extract_sha256': meta['its_sha256'], 'terrain_key': SOIL, 'ramp_results': dw,
                'covered_b1_ground_below_top_count': int(under_roof.sum()), 'body_surface_occupied_samples': len(cases),
                'l1_uv_extents': [xy[cases].min(0).tolist(), xy[cases].max(0).tolist()], 'l1_vertical_max_m': float(np.max(hz[cases])-L1),
                'central_stair_soil_area_m2': float(proj_shaft.sum()*stride**2),
                'entry_columns': ['u','v','soft','road','signed_walk','accepted_original_display'],
                'entry_samples': [[safe_value(v) for v in line] for line in h_apron], 
                'facade_columns': ['u','v','soft','road','accepted_original_display'],
                'facade_samples': [[safe_value(v) for v in line] for line in measurements]}
    (HERE / '162真实接地调查.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('L1 exposed ground', len(cases), evidence['l1_uv_extents'], evidence['l1_vertical_max_m'], 'intact B1 roof violations', int(under_roof.sum()))
    for side, row in dw.items():
        print(side, {k: v for k, v in row.items() if k not in ('samples', 'fields')})
    print('stair footprint', round(float(shaft.area),3))
    return evidence


def above_plane(triangle, limit):
    kept = []
    p = triangle[-1]
    for q in triangle:
        left, right = p[2] >= limit, q[2] >= limit
        if left != right:
            kept.append((p + (q-p) * ((limit-p[2]) / (q[2]-p[2])))[:2])
        if right:
            kept.append(q[:2])
        p = q
    return Polygon(kept) if len(kept) >= 3 else Polygon()


def parts(geometry, kind):
    if geometry.is_empty:
        return []
    if geometry.geom_type == kind:
        return [geometry]
    return [part for item in geometry.geoms for part in parts(item, kind)] if hasattr(geometry, 'geoms') else []


def triangulate(geometry, triangle):
    # Height is barycentric on the saved public triangle. Only the two mouths are reshaped later.
    base = triangle[0]
    gradient = np.linalg.solve(triangle[1:, :2] - base[:2], triangle[1:, 2] - base[2])
    result = []
    for polygon in parts(geometry, 'Polygon'):
        if polygon.area < 1.e-10:
            continue
        for face in sh.constrained_delaunay_triangles(polygon).geoms:
            xy = np.asarray(sh.orient_polygons(face).exterior.coords)[:3]
            result.append(np.c_[xy, base[2] + (xy-base[:2]) @ gradient])
    return result


def raster(left, bottom, right, top, step):
    u, v = np.meshgrid(np.arange(left, right, step), np.arange(bottom, top, step))
    return np.c_[u.ravel(), v.ravel()]


def mouth_profile(coordinates, center, ground, end_elevation):
    coordinates = np.asarray(coordinates)
    start = 22.80
    upstream = np.clip((MOUTH_END - coordinates[:, 1]) / (MOUTH_END-start), 0., 1.)
    cross = np.clip((2.465 - np.abs(coordinates[:, 0]-center))/.23, 0., 1.)
    native, _ = ground.sample(coordinates)
    original_lip, _ = ground.sample(np.c_[coordinates[:, 0], np.full(len(coordinates), start)])
    taper = (3. - 2.*upstream) * upstream**2
    return native + ((end_elevation - original_lip) * taper * cross)


def apron_support(tables, ground):
    # Fit directly to the two original walking faces. The top nests into the slab and the bottom joins virgin ground.
    walk = Surface(tables['SITE-ENTRY-WALK'])
    uq, vq = np.meshgrid(np.linspace(-1.644, 1.644, 10), np.linspace(18.162,27.08,33))
    xy = np.c_[uq.ravel(), vq.ravel()]
    pavement, _ = walk.sample(xy)
    native, _ = ground.sample(xy)
    if not np.all(np.isfinite(pavement)) or not np.all(np.isfinite(native)):
        raise ValueError('Missing physical reference under the signed entrance apron')
    t = pavement - .192
    b = np.minimum(native - .026, t - .019)
    xyz = np.r_[np.c_[xy, t], np.c_[xy, b]]
    cols, rows = uq.shape[1], uq.shape[0]
    stride = rows * cols
    faces = []
    for i in range(rows-1):
        for j in range(cols-1):
            a = i*cols+j
            top = [a, a+1, a+1+cols, a+cols]
            faces.append(top)
            faces.append([i+stride for i in reversed(top)])
    rim = [*range(cols), *range(cols*2-1, stride, cols), *range(stride-2,stride-cols-1,-1), *range(stride-cols-cols,0,-cols)]
    for a, b_i in zip(rim, rim[1:]+rim[:1]):
        faces.append([b_i, a, a+stride, b_i+stride])
    inner_u, inner_v = np.meshgrid(np.linspace(-1.595,1.595,7), np.linspace(18.195,27.051,13))
    inner = np.c_[inner_u.ravel(),inner_v.ravel()]
    accepted, _ = walk.sample(inner)
    return xyz, np.asarray(faces, dtype=int), {
        'support_plan_bounds_uv_m': [float(xy[:, 0].min()), float(xy[:, 1].min()), float(xy[:, 0].max()), float(xy[:, 1].max())],
        'confirmed_visible_slab_underside_gap_max_m': float((pavement-.21-native).max()),
        'support_rays': len(inner), 'center_samples': world(np.c_[inner, accepted-.192]).tolist()}


def geometry():
    note, native, components = read_components()
    tables = {key: local(native[r['mesh_key']]) for (part,key), r in components.items() if part != '000283'}
    body, roof, _, shaft, channels = masks(tables)
    body = body.buffer(-.012, join_style=2)
    src_world = native[components['ENV', SOIL]['mesh_key']]
    ground = Surface(tables[SOIL])
    fixed_road = Surface(tables[ROAD])
    mouth = {side: box(p.bounds[0],22.80,p.bounds[2],MOUTH_END) for side,p in channels.items()}
    wall_cells = {}
    for side, uc in zip(channels, SPEC['north_ramp_u_m']):
        u = np.r_[uc-2.465,uc-2.35,np.linspace(uc-2.235,uc+2.235,9),uc+2.35,uc+2.465]
        v = np.linspace(22.80,MOUTH_END,11)
        quads = [box(a,b,c,d) for a,c in zip(u,u[1:]) for b,d in zip(v,v[1:])]
        wall_cells[side] = quads, sh.STRtree(quads)
    open_volume = sh.union_all([shaft, *channels.values()])
    direct_limit = sh.union_all([open_volume, *mouth.values()])
    search = sh.union_all([direct_limit, body])
    usable = {side: path(tables['B1-DRIVE-' + side]) for side in channels}
    slope = {side: float(max(usable[side].xyz[:,:,2].ravel())) for side in channels}
    capture_indices = ground.tree.query(search, predicate='intersects')
    solid, solid_src, source_codes = [], [], []
    carry, carry_src, shoulders = [], [], []
    changed, cut_area = [], {'l1_high': 0., 'b1_shafts': 0., 'lip': 0.}
    soft_key = components['ENV', SOIL]['mesh_key']
    all_codes = native[soft_key+'_codes']
    all_mat = native[soft_key+'_mat']
    for slot in sorted(capture_indices):
        t, polygon = ground.xyz[slot], ground.polys[slot]
        current = int(ground.indices[slot])
        direct = polygon.intersection(direct_limit)
        lift = above_plane(t, L1_LIMIT).intersection(body) if t[:,2].max() >= L1_LIMIT else Polygon()
        change = sh.union_all([direct, lift])
        if change.area < 1.e-10:
            continue
        changed.append(current)
        dst = len(changed)-1
        cut_area['l1_high'] += lift.difference(direct).area
        cut_area['b1_shafts'] += direct.intersection(open_volume).area
        cut_area['lip'] += direct.difference(open_volume).area
        for fragment in triangulate(polygon.difference(change), t):
            solid.append(fragment)
            solid_src.append(dst)
        for side, outline in mouth.items():
            piece = polygon.intersection(outline)
            if piece.area > 1.e-10:
                mesh_cells, pick_cells = wall_cells[side]
                for cell in pick_cells.query(piece,predicate='intersects'):
                    for fragment in triangulate(piece.intersection(mesh_cells[cell]), t):
                        carry.append(fragment)
                        carry_src.append(dst)
                        shoulders.append(side)
        source_codes.append((int(all_codes[current]), int(all_mat[current])))

    carry_native = np.asarray(carry, dtype=float).copy()
    carry_new = carry_native.copy()
    shoulder_owner = np.array(shoulders)
    for side, center in zip(channels, SPEC['north_ramp_u_m']):
        mark = shoulder_owner == side
        block = carry_native[mark]
        new_height = mouth_profile(block[:,:,:2].reshape(-1,2), center, ground, slope[side])
        carry_new[mark,:,2] = new_height.reshape(-1,3)
        if not np.all(np.isfinite(carry_new[mark])):
            raise ValueError('Untracked soil station at a lip')
    xyz, support_faces, support_info = apron_support(tables, ground)

    # Neighborhood and occupancy checks kept at a small distance from an exact boundary to avoid counting an edge hit.
    uv_l1 = raster(-55.14,-11.98,55.14,11.98,.39)
    l1_height, l1_faces = ground.sample(uv_l1)
    l1_probes = world(np.c_[uv_l1[l1_height > L1+.0295], l1_height[l1_height > L1+.0295]])
    uv_stair = raster(6.79,-5.34,15.7,-1.82,.23)
    stair_h, _ = ground.sample(uv_stair)
    stair_probes = world(np.c_[uv_stair, stair_h])
    ramp_probes, lip_probes = [], []
    for side, uc in zip(channels, SPEC['north_ramp_u_m']):
        probes = raster(uc-2.28,-12.03,uc+2.3,22.755,.32)
        accepted, _ = usable[side].sample(probes)
        assert np.all(np.isfinite(accepted))
        ramp_probes.extend(world(np.c_[probes, accepted]).tolist())
        across = raster(uc-2.02,22.823,uc+2.02,24.08,.115)
        adjust = mouth_profile(across, uc, ground, slope[side])
        lip_probes.extend(world(np.c_[across,adjust]).tolist())
        road_top, _ = fixed_road.sample(across)
        assert not np.isfinite(road_top).any(), 'a saved road crosses the planned shoulder'
    uv_yard = raster(-53.85,-48.00,54.5,-12.27,1.1)
    patio_height, _ = ground.sample(uv_yard)
    use = np.isfinite(patio_height)
    patio_probes = world(np.c_[uv_yard[use],patio_height[use]])
    near_outside = raster(-59.6,-14.0,60.0,26.2,.65)
    nearby_stable = ~sh.intersects_xy(search.buffer(.05),near_outside[:,0],near_outside[:,1])
    levels, _ = ground.sample(near_outside)
    keep = nearby_stable & np.isfinite(levels)
    unchanged = world(np.c_[near_outside[keep], levels[keep]])
    area = {k: float(v) for k, v in cut_area.items()}
    np.savez_compressed(OUTPUT, source=src_world[changed], source_codes=np.asarray(source_codes, dtype=int),
                        outside=world(np.asarray(solid)), outside_from=np.asarray(solid_src, dtype=int),
                        mouths_native=world(carry_native), mouths=world(carry_new), mouths_from=np.asarray(carry_src,dtype=int),
                        support=world(xyz), support_faces=support_faces, l1=l1_probes, shaft=stair_probes,
                        ramps=np.asarray(ramp_probes), lips=np.asarray(lip_probes), patio=patio_probes, unchanged=unchanged)
    notes = {'control_sha256': sha(OUTPUT), 'source_sha256': note['environment_sha256'], 'local_source_geometry_sha256': note['its_sha256'],
             'rooted_components': [SOIL,ROAD,'L1-FLOOR-PLATE','B1-ROOF-DECK','B1-DRIVE-EAST','B1-DRIVE-WEST',
                                   'ST-CENTRAL-B1-L1-TREADS','SITE-ENTRY-WALK'],
             'source_polygon_count': len(changed), 'preserved_fragment_count': len(solid), 'retied_mouth_polygon_count': len(carry),
             'projected_area_m2': area, 'drive_exit_elevation_m': slope, 'entry_support':support_info,
             'maximum_mouth_change_m': float(np.max(abs(carry_new[:,:,2]-carry_native[:,:,2]))),
             'courtyard_guard_range_uv': [float(v) for v in (-54.,-51.5,55.,-12.27)], 'roof_elevation_m':[7.245,7.49],
             'threshold_elevations_m': [L1_LIMIT, L1], 'world_datum': 'EPSG:32649 V01 / EGM2008, metre'}
    RECEIPT.write_text(json.dumps(notes, ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    defining_shapes = [('L1 active slab boundary', body), ('central stair drop', shaft), *channels.items(),
                       *((side+'-mouth', value) for side,value in mouth.items()),
                       ('161–162 retained courtyard check',box(-54.,-51.5,55.,-12.27))]
    from shapely.ops import transform

    def to_world(x,y,z=None):
        return COS*np.asarray(x)-SIN*np.asarray(y)+FRAME[0],SIN*np.asarray(x)+COS*np.asarray(y)+FRAME[1]

    boundary = {'type':'FeatureCollection','reference':'EPSG:32649 V01 world xy, north up, metre',
                'features':[{'type':'Feature','geometry':mapping(transform(to_world, geom)),
                             'properties':{'name':key}} for key,geom in defining_shapes]}
    (HERE/'162显示修订与保留界线.geojson').write_text(json.dumps(boundary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('162 prepared local coverage',notes['source_polygon_count'],area, 'lip change',notes['maximum_mouth_change_m'])
    return notes


if __name__ == '__main__':
    survey()
    geometry()
