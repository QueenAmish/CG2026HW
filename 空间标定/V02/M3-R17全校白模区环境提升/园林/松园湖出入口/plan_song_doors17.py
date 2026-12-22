"""Solve small continuous entrance grades from the current and R16.2 world meshes."""

import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import shapely
from shapely.affinity import translate
from shapely.geometry import MultiPoint, Polygon, box, mapping


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V02 = ROOT.parent
R162 = V02 / 'M3-R16.2连片景观精修/工作'
sys.path.insert(0, str(V02 / 'M3-松园湖白模复核R11/道路'))
from audit_ground import Mesh


SETUPS = {
    '278_south': ('000278', 'south-steps', 'm000', 3.3, .27, (376., 297., 428., 310.)),
    '277_east': ('000277', '369-east-flush-ramp', 'm002', 1.18, .14, (465.8, 444.3, 476.2, 450.2)),
    '277_west': ('000277', '369-west-athlete-step', 'm002', .88, .12, (373., 451., 378.8, 457.)),
    '274_south': ('000274', 'south-porch-slab', 'm000', 1.33, .12, (342.7, 364.4, 355.7, 372.9)),
}
PORCH_COVER = ('brick-rail', 'south-pier-', 'wall-base-south-recessed', 'wall-base-east', 's-pdoor-threshold')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def source_part(code, cid, archive, index):
    entries = index[code]
    record = next((e for e in entries if e[0] == cid), None)
    if not record:
        return np.empty((0, 3, 3))
    name, start, size = record[2], record[5], record[6]
    token = index['tokens'].get(name)
    if token is None:
        return np.empty((0, 3, 3))
    sequence = archive[token + '_face_index']
    return archive[token][(sequence >= start) & (sequence < start + size)]


def pixels(rect, gap=.065):
    x0, y0, x1, y1 = rect
    x, y = np.meshgrid(np.arange(x0 + gap * .5, x1, gap), np.arange(y0 + gap * .5, y1, gap))
    return np.c_[x.ravel(), y.ravel()]


def geometry_cases(archive, index, reference):
    old = Mesh(np.concatenate((archive['m000'], archive['m001'])))
    cases = {}
    for key, (code, part, terrain, width, pitch, fence) in SETUPS.items():
        assembly = source_part(code, part, archive, index)
        if not len(assembly):
            raise ValueError(f'Missing actual saved component {part}')
        target = Mesh(assembly)
        samples = pixels(fence)
        heights, tread = target.sample(samples)
        z, support = old.sample(samples)
        exposed = (tread >= 0) & (support >= 0)
        protected = np.zeros(len(samples), dtype=bool)
        if key == '274_south':
            covers = [source_part(code, e[0], archive, index) for e in index[code] if any(term in e[0] for term in PORCH_COVER)]
            structure = Mesh(np.concatenate([a for a in covers if len(a)]))
            protected = structure.sample(samples)[1] >= 0
            exposed &= ~protected
        over = np.zeros(len(samples))
        over[exposed] = z[exposed] - heights[exposed]
        confirmed = over > .028
        if not confirmed.any():
            raise ValueError(f'No confirmed top-face overlap remains in {part}')
        repair = exposed & (over > .001 if key == '277_west' else over > .028)
        raw = MultiPoint(samples[repair]).convex_hull
        shape = MultiPoint(assembly[:, :, :2].reshape(-1, 2)).convex_hull
        approach = None
        if key == '278_south':
            core = shapely.union(raw, translate(raw, yoff=-.66)).convex_hull.buffer(.27)
        elif key == '277_east':
            all_verts = np.unique(assembly.reshape(-1, 3), axis=0)
            all_verts = all_verts[np.argsort(all_verts[:, 0])]
            entry = np.unique(all_verts[-4:, :2], axis=0)
            vector = entry.mean(0) - np.unique(all_verts[:4, :2], axis=0).mean(0)
            vector /= np.linalg.norm(vector)
            a, b = entry
            approach = Polygon([a, b, b + vector * .90, a + vector * .90])
            core = shapely.union(shape, approach).convex_hull.buffer(.25)
        else:
            core = raw.buffer(.26 if key == '277_west' else .31)
        outer = core.buffer(width).intersection(box(*fence))
        core = core.intersection(outer.buffer(-.02))
        incoming = Mesh(reference[terrain])
        cases[key] = dict(code=code, part=part, footprint=shape, tread=target, base=old, reference=incoming,
                          width=width, pitch=pitch, core=core, outer=outer, approach=approach,
                          samples=samples, original=z, top=heights, tested=exposed, confirmed=confirmed, repair=repair,
                          projected_area_m2=round(confirmed.sum() * .065 ** 2, 4), maximum_cover_m=float(over.max()),
                          protected_area_m2=round((protected & (tread >= 0)).sum() * .065 ** 2, 4))
    return cases


def remap_height(key, case, xy, old):
    points = shapely.points(xy)
    outer, core = case['outer'], case['core']
    in_patch = shapely.covers(outer, points)
    dst = old.copy()
    if not in_patch.any():
        return dst
    current = old[in_patch]
    here = xy[in_patch]
    sample = points[in_patch]
    d_outer = shapely.distance(outer.boundary, sample)
    d_core = shapely.distance(core, sample)
    ratio = d_outer / np.maximum(1.e-10, d_core + d_outer)
    if key == '278_south':
        eased = .10
        both = 1. - eased
        soft = np.minimum(ratio, 1. - ratio)
        curve = np.where(soft < eased, soft ** 2 / (2. * eased * both), (soft - eased * .5) / both)
        ratio = np.where(ratio <= .5, curve, 1. - curve)
    else:
        ratio = ratio ** 2 * (3. - 2. * ratio)
    old_grade, matched = case['reference'].sample(here)
    supported = current.copy()
    supported[matched >= 0] = old_grade[matched >= 0]
    tread_z, tread_index = case['tread'].sample(here)
    within = tread_index >= 0
    clearance = .016 if key in ('278_south', '274_south') else .013
    if key in ('277_east', '277_west'):
        edge = ~within & (shapely.distance(case['footprint'], sample) <= .235)
        if key == '277_east':
            edge &= ~shapely.covers(case['approach'], sample)
        if edge.any():
            clamped = shapely.shortest_line(sample[edge], case['footprint'])
            xy_edge = shapely.get_coordinates(clamped).reshape(-1, 2, 2)[:, 1]
            center = np.asarray(case['footprint'].centroid.coords[0])
            v, owner = case['tread'].sample(xy_edge + (center - xy_edge) * 1.e-4)
            accepted = np.flatnonzero(edge)[owner >= 0]
            tread_z[accepted] = v[owner >= 0]
            within[accepted] = True
    if key == '277_east':
        clearance = np.where((here[:, 0] > 474.10) & within, .005, clearance)
    supported[within] = np.minimum(supported[within], (tread_z - clearance)[within])
    if key == '277_west':
        supported[within] = np.minimum(supported[within], 8.514)
    goal = np.minimum(current, supported)
    if key == '277_east':
        mouth = shapely.covers(case['approach'].buffer(.045), sample) & ~within & (matched >= 0)
        goal[mouth] = supported[mouth]
    dst[in_patch] = current + ratio * (goal - current)
    return dst


def multipart_triangles(shapes):
    if len(shapes) == 0:
        return np.empty((0, 3, 2))
    regions = shapely.get_parts(shapes)
    regions = regions[shapely.get_type_id(regions) == 3]
    regions = regions[shapely.area(regions) > 5.e-11]
    if not len(regions):
        return np.empty((0, 3, 2))
    tri = shapely.get_parts(shapely.constrained_delaunay_triangles(regions))
    tri = tri[shapely.area(tri) > 5.e-11]
    if not len(tri):
        return np.empty((0, 3, 2))
    return shapely.get_coordinates(tri).reshape(-1, 4, 2)[:, :3]


def subdivide(polygon, patch, pitch):
    inside = polygon.intersection(patch)
    x0, y0, x1, y1 = inside.bounds
    x, y = np.meshgrid(np.arange(math.floor(x0 / pitch), math.ceil(x1 / pitch)) * pitch,
                       np.arange(math.floor(y0 / pitch), math.ceil(y1 / pitch)) * pitch)
    grid = shapely.box(x.ravel(), y.ravel(), x.ravel() + pitch, y.ravel() + pitch)
    cells = shapely.intersection(grid, inside)
    revised = multipart_triangles(cells)
    untouched = multipart_triangles(np.asarray([polygon.difference(patch)], dtype=object))
    return np.concatenate((revised, untouched)), len(revised)


def canonical(triangles):
    q = np.rint(np.asarray(triangles) * 1.e5).astype('i8')
    order = np.lexsort((q[:, :, 2], q[:, :, 1], q[:, :, 0]), axis=1)
    return np.take_along_axis(q, order[:, :, None], axis=1)


def splice(base, cases, prefix='entrances'):
    determinant = np.cross(base[:, 1] - base[:, 0], base[:, 2] - base[:, 0])[:, 2]
    eligible = abs(determinant) > 2.e-10
    idx = np.flatnonzero(eligible)
    polys = shapely.polygons(base[eligible, :, :2])
    index = shapely.STRtree(polys)
    chosen, all_faces, all_parents, all_weights, edits = [], [], [], [], {}
    assigned = set()
    for key, case in cases.items():
        patch = case['outer']
        hit = index.query(patch, predicate='intersects')
        hit = hit[shapely.area(shapely.intersection(polys[hit], patch)) > 2.e-10]
        face_count = 0
        patch_delta = []
        point_sets = []
        z_lists = []
        mapping = []
        for item in sorted(hit):
            source_index = idx[item]
            if source_index in assigned:
                raise ValueError('Two entrance repairs reach the same current terrain triangle')
            parent = base[source_index]
            cell, n_inner = subdivide(polys[item], patch, case['pitch'])
            if not n_inner:
                continue
            measured_area = shapely.area(shapely.polygons(cell)).sum()
            if abs(measured_area - polys[item].area) > 1.e-7:
                raise ValueError(f'Footprint altered for original world triangle at {parent.mean(0)}')
            crossed = np.cross(np.pad(cell[:, 1] - cell[:, 0], ((0, 0), (0, 1))),
                               np.pad(cell[:, 2] - cell[:, 0], ((0, 0), (0, 1))))[:, 2]
            flip = crossed * determinant[source_index] < 0
            cell[flip] = cell[flip, ::-1]
            axes = parent[1:, :2] - parent[0, :2]
            uv = (cell - parent[0, :2]) @ np.linalg.inv(axes)
            weights = np.concatenate((1. - uv.sum(axis=2, keepdims=True), uv), axis=2)
            z = weights @ parent[:, 2]
            point_sets.append(cell)
            z_lists.append(z)
            mapping.append((source_index, weights, len(cell)))
            assigned.add(source_index)
            face_count += len(cell)
        points = np.concatenate(point_sets)
        before_z = np.concatenate(z_lists)
        after_z = remap_height(key, case, points.reshape(-1, 2), before_z.ravel()).reshape(-1, 3)
        patch_delta = after_z - before_z
        all_faces.append(np.concatenate((points, after_z[:, :, None]), axis=2))
        for source_index, weights, count in mapping:
            all_parents.extend([len(chosen)] * count)
            all_weights.append(weights)
            chosen.append(source_index)
        edits[key] = dict(changed_original_faces=len(mapping), child_faces=face_count,
                          deepest_cut_m=round(float(patch_delta.min(initial=0.)), 6),
                          highest_fill_m=round(float(patch_delta.max(initial=0.)), 6))
    chosen = np.asarray(chosen, dtype=np.int64)
    identity = canonical(base[chosen])
    if len({q.tobytes() for q in identity}) != len(chosen):
        raise ValueError('Found truly duplicate current triangles in the local patch')
    tri = np.concatenate(all_faces)
    mask = np.ones(len(base), dtype=bool)
    mask[chosen] = False
    result = dict(keys=identity, faces=tri, parent=np.asarray(all_parents, dtype=np.int32),
                  roles=np.zeros(len(tri), dtype=np.int32), barycentric=np.concatenate(all_weights))
    return {prefix + '_' + k: v for k, v in result.items()}, mask, edits


def controls(cases, floor):
    table = {}
    for name, case in cases.items():
        samples, top, prior = (case[k] for k in ('samples', 'top', 'original'))
        after, indices = floor.sample(samples)
        use = case['tested'] & (indices >= 0)
        clipped = case['repair'] & use
        remains = use & (after > top + .0035)
        chosen = np.flatnonzero(clipped)
        positions = chosen[np.linspace(0, len(chosen) - 1, min(51, len(chosen)), dtype=int)]
        edge = np.asarray(case['outer'].exterior.coords[:-1])
        edge = edge[np.linspace(0, len(edge)-1, min(56, len(edge)), dtype=int)]
        unchanged, i0 = case['base'].sample(edge)
        adjusted, i1 = floor.sample(edge)
        eligible = (i0 >= 0) & (i1 >= 0)
        seam = np.max(abs(unchanged[eligible] - adjusted[eligible])) if eligible.any() else 1.
        table[name] = dict(part=case['code'], component_id=case['part'], previously_covered_m2=case['projected_area_m2'],
                           previously_max_cover_m=case['maximum_cover_m'], still_covered_m2=round(remains.sum() * .065 ** 2, 5),
                           maximum_remaining_obstruction_m=float(np.max((after-top)[clipped])) if len(chosen) else None,
                           patch_bounds_xy_m=list(case['outer'].bounds), patch_area_m2=float(case['outer'].area),
                           edge_station_error_m=float(seam), routes=[dict(xy=samples[k].tolist(), tread_z_m=float(top[k]),
                                    original_z_m=float(prior[k]), final_ground_z_m=float(after[k])) for k in positions],
                           retained_boundary=[dict(xy=q.tolist(), public_z_m=float(z)) for q,z in zip(edge[eligible], unchanged[eligible])])
    return table


def main():
    note = read(HERE / '实际接地及门阶抽取.json')
    source = HERE / '实际接地及门阶抽取.npz'
    if sha(source) != note['asset_sha256']:
        raise ValueError('The world-triangle survey changed since its readback')
    index = {'tokens': {e['object']: e['token'] for e in note['objects']}}
    for code in ('000274', '000277', '000278'):
        path = ROOT / '装配/构件定位' / (code + '.json.gz')
        if sha(path) != note['source_sha256'][str(path.relative_to(ROOT))]:
            raise ValueError(f'The actual component lookup changed for {code}')
        with gzip.open(path, 'rt', encoding='utf-8') as data:
            index[code] = json.load(data)['parts']['R17_Out_' + code]
    with np.load(source) as archive, np.load(R162 / '场地.npz') as historic:
        cases = geometry_cases(archive, index, historic)
        stock, intact, edits = splice(archive['m000'], cases)
        overlay, overlay_intact, overlay_edits = splice(archive['m001'], {'277_west': cases['277_west']}, 'west_road_edge')
        contact = Mesh(np.concatenate((archive['m000'][intact], stock['entrances_faces'],
                                       archive['m001'][overlay_intact], overlay['west_road_edge_faces'])))
        audit = controls(cases, contact)
    keys = list(audit)
    draft = HERE / '门阶接合候选.npz'
    np.savez_compressed(draft, **stock, **overlay)
    manifest = dict(receivers={'CAMPUS/TERRAIN/1/1/0': 'entrances', 'CAMPUS/TERRAIN/1/1/1': 'west_road_edge'},
                    extraction_sha256=sha(source), candidate_mesh_sha256=sha(draft),
                    reference_sha256=sha(R162 / '场地.npz'), preview=audit, edits=edits, road_edge_edits=overlay_edits,
                    pass_local_preview=all(audit[k]['still_covered_m2'] < .035 and audit[k]['edge_station_error_m'] < .008 for k in keys),
                    features=dict(type='FeatureCollection', features=[dict(type='Feature', properties={'id': k},
                                                         geometry=mapping(cases[k]['outer'])) for k in keys]))
    (HERE / '门阶接合候选.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for k in keys:
        a = audit[k]
        print(k, 'remaining_m2', a['still_covered_m2'], 'overlap_m', a['maximum_remaining_obstruction_m'],
              'boundary_m', a['edge_station_error_m'], edits[k], flush=True)


if __name__ == '__main__':
    main()
