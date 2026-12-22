"""Derive the planting volumes from the closed coping rings and current saved floor surfaces."""

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import sys

import numpy as np
import shapely
from shapely.geometry import Point, Polygon, box, mapping


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V02 = ROOT.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(V02 / 'M3-松园湖白模复核R11/道路'))
from audit_ground import Mesh
from identify_planters17 import read, sha


def definitions():
    chosen = [('000289', 'SITE-west-planter-coping', 'SITE-west-planters', 'entrance')]
    chosen.extend(('000051', f'annex.west_planter_{n}.stone', f'annex.west_planter_{n}.ground', 'window') for n in range(1, 6))
    chosen.extend(('000287', 'court.planting_kerb.' + end, 'court.planting_bed.' + end, 'court')
                  for end in ('1.1', '2.1', '2.2', '3.1', '4.1'))
    chosen.extend(('000292', f'FL-ENTRY-front-planter-{s}-coping', f'FL-ENTRY-front-planter-{s}-soil', 'entrance')
                  for s in ('west', 'east'))
    return chosen


EVIDENCE = {
    '000289': ['https://news.sina.cn/gn/2023-08-30/detail-imziwzmr8660962.d.html?vt=4',
               'https://sese.sysu.edu.cn/article/6801'],
    '000051': ['空间标定/V02/全校高精度白模/批次03/000051_荣光堂/开放原图/Rongguang_Hall_west_Panoramio.jpg'],
    '000287': ['https://bus.sysu.edu.cn/sites/default/files/2020-09/Shansi%20Hall.jpg'],
    '000292': ['空间标定/V02/全校高精度白模/三栋最终白模-2026-12-03/白模/262/building/evidence.json#FL-NORTH-PLANTERS'],
}


def projection(triangles):
    field = shapely.polygons(triangles[:, :, :2])
    return shapely.union_all(field[shapely.area(field) > 1.e-9], grid_size=.0005).buffer(.00115).buffer(-.00115)


def ring_openings(profile):
    holes = [Polygon(ring) for outer in shapely.get_parts(profile) if outer.geom_type == 'Polygon' for ring in outer.interiors]
    return sorted((h for h in holes if h.area > .14), key=lambda p: (round(p.centroid.x, 3), p.centroid.y))


def curb_levels(xy, curb, mesh):
    q = np.asarray(xy)
    needles = shapely.shortest_line(shapely.points(q), curb)
    touch = shapely.get_coordinates(needles).reshape(-1, 2, 2)[:, 1]
    span = touch - q
    span /= np.maximum(.0001, np.linalg.norm(span, axis=1))[:, None]
    probes = (touch[:, None, :] + span[:, None, :] * np.array([.0010, .0045, .0090, .018])[None, :, None])
    cut, triangle = mesh.sample(probes.reshape(-1, 2))
    cut = cut.reshape(len(q), -1)
    cut[triangle.reshape(len(q), -1) < 0] = -np.inf
    return cut.max(axis=1)


def local_grid(shape, pitch):
    x0,y0,x1,y1 = shape.bounds
    x,y = np.meshgrid(np.arange(x0 + pitch * .48, x1, pitch), np.arange(y0 + pitch * .48, y1, pitch))
    return np.c_[x.ravel(), y.ravel()]


def soil_surface(poly, bottom, seed, curb, rim, occupied):
    # Closed, very thin soil dressing follows the same measured ground on both surfaces.
    x0,y0,x1,y1 = poly.bounds
    pitch = .24 if poly.area > 1.3 else .10
    x,y = np.meshgrid(np.arange(x0, x1, pitch), np.arange(y0, y1, pitch))
    tiles = shapely.box(x.ravel(), y.ravel(), x.ravel()+pitch, y.ravel()+pitch)
    clipped = shapely.get_parts(shapely.intersection(tiles, poly))
    clipped = clipped[(shapely.get_type_id(clipped) == 3) & (shapely.area(clipped) > 1.e-9)]
    canvas = shapely.get_parts(shapely.constrained_delaunay_triangles(clipped))
    edges = shapely.get_coordinates(canvas).reshape(-1,4,2)[:, :3]
    xy, inverse = np.unique(np.round(edges.reshape(-1,2), 6), return_inverse=True, axis=0)
    low, assigned = bottom.sample(xy)
    if (assigned < 0).any():
        focus = np.asarray(poly.representative_point().coords[0])
        fallback, _ = bottom.sample(xy[assigned < 0] + (focus - xy[assigned < 0]) * .0002)
        low[assigned < 0] = fallback
    if not np.isfinite(low).all():
        raise ValueError('A proposed soil layer lacks an actual supporting mesh at its edge.')
    clearance = curb_levels(xy, curb, rim) - low
    physical = np.clip((clearance-.017)/.031,0.,1.)
    blend = physical**2*(3.-2.*physical)
    if len(occupied):
        near = np.min(np.linalg.norm(xy[:,None,:]-occupied[None,:,:2],axis=2),axis=1)
        blend *= np.clip((near-.05)/.19,0.,1.)
    top = low + .0022 + blend*(soil_offset(xy,seed)-.0022)
    face = inverse.reshape(-1,3)
    u, v = xy[face[:,1]]-xy[face[:,0]],xy[face[:,2]]-xy[face[:,0]]
    flip = u[:,0] * v[:,1] - u[:,1] * v[:,0] < 0
    face[flip] = face[flip,::-1]
    sides = np.concatenate((face[:,[0,1]], face[:,[1,2]], face[:,[2,0]]))
    unique,where,counts = np.unique(np.sort(sides,axis=1),return_index=True,return_counts=True,axis=0)
    rim = sides[where[counts==1]]
    n = len(xy)
    verts = np.vstack((np.c_[xy, top], np.c_[xy, low-.014]))
    walls = np.c_[rim[:,1], rim[:,0], rim[:,0]+n, rim[:,1]+n]
    return verts, face, walls


def soil_offset(xy, seed):
    return .009 + .0026*np.sin(xy[:,0]*14.21 + xy[:,1]*8.57 + seed*.074) * np.cos(xy[:,1]*19.7 + seed*.11)


def clip_z(vertices, height, sign):
    if not len(vertices):
        return []
    result = []
    before = vertices[-1]
    prev = sign*(before[2]-height)
    for point in vertices:
        distance = sign*(point[2]-height)
        if (prev >= 0.) != (distance >= 0.):
            ratio = prev/(prev-distance)
            result.append(before+(point-before)*ratio)
        if distance >= 0.:
            result.append(point)
        before,prev = point,distance
    return result


def obstructing_triangles(triangles, region, lower, upper=None):
    if not len(triangles):
        return Polygon()
    x0,y0,x1,y1=region.bounds
    least,greatest = triangles.min(axis=1), triangles.max(axis=1)
    nearby=((greatest[:,0]>=x0)&(greatest[:,1]>=y0)&(least[:,0]<=x1)&(least[:,1]<=y1)&(greatest[:,2]>=lower))
    if upper is not None:
        nearby &= least[:,2]<=upper
    bars=[]
    for t in triangles[nearby]:
        points=clip_z(t,lower,1.)
        if upper is not None:
            points=clip_z(points,upper,-1.)
        if len(points)<3:
            continue
        footprint=Polygon(np.asarray(points)[:,:2])
        if footprint.area>1.e-8:
            bars.append(footprint)
    return shapely.union_all(bars,grid_size=.0005)


def exposed_floor(opening, body, env, rim, cap, other, occupied, adjacent, outside):
    points = local_grid(opening, .10)
    points = points[shapely.covers(opening, shapely.points(points))]
    floor, exposed = body.sample(points)
    pavement, uncovered = env.sample(points)
    ceiling = curb_levels(points, rim, cap)
    clean = (exposed>=0) & ((uncovered < 0) | (pavement < floor + .013))
    if other is not None:
        j, _, z = other.matches(points)
        blocked = (z >= floor[j] + .015) & (z <= ceiling[j] + .004)
        clean[j[blocked]] = False
    free = clean & (ceiling >= floor+.029)
    legal = points[free]
    if not len(legal):
        empty = opening.difference(opening)
        return empty, empty, (len(points),0)
    roots = [Point(*p[:2]).buffer(.245) for p in occupied if opening.covers(Point(*p[:2]))]
    supported = (exposed >= 0) & np.isfinite(ceiling)
    flat = np.ptp(floor[supported]) < .006 and np.ptp(ceiling[supported]) < .007
    if flat:
        lo = float(np.median(floor[supported])) + .013
        hi = float(np.median(ceiling[supported])) + .004
        blockers = shapely.union(obstructing_triangles(adjacent, opening, lo, hi),
                                 obstructing_triangles(outside, opening, lo))
        exact = opening.difference(blockers.buffer(.010))
        dressing = exact
    else:
        x,y = legal.T
        cells = shapely.box(x-.052, y-.052, x+.052, y+.052)
        measured = opening.intersection(shapely.union_all(cells,grid_size=.0005).buffer(.010).buffer(-.010))
        softened = measured.buffer(-.045).buffer(.045).simplify(.024,preserve_topology=True).buffer(-.009)
        exact = softened.intersection(measured.buffer(.003))
        if clean.all():
            dressing = opening
        else:
            u,v = points[clean].T
            tiles=shapely.box(u-.052,v-.052,u+.052,v+.052)
            dressing=opening.intersection(shapely.union_all(tiles,grid_size=.0005).buffer(.035).buffer(-.035))
    if roots:
        exact = exact.difference(shapely.union_all(roots))
    parts = [p for p in shapely.get_parts(exact) if p.geom_type == 'Polygon' and p.area > .039]
    skin_parts = [p for p in shapely.get_parts(dressing) if p.geom_type=='Polygon' and p.area>.039]
    return shapely.union_all(parts).buffer(-.004), shapely.union_all(skin_parts).buffer(-.003), (len(points),int(free.sum()))


def planting_patch(code, kind, pocket, region, floor, ring, rim, earth_seed):
    variation = random.Random(earth_seed)
    small = kind == 'window'
    pitch = .076 if small else .190 if code == '000287' else .196
    points = local_grid(region, pitch)
    points += np.asarray([(variation.uniform(-.43,.43), variation.uniform(-.43,.43)) for _ in points]) * pitch
    active = shapely.covers(region, shapely.points(points))
    points = points[active]
    floor_heights, hits = floor.sample(points)
    cap_heights = curb_levels(points, ring, rim)
    boundary = shapely.distance(region.boundary, shapely.points(points))
    output = []
    for i, (x,y) in enumerate(points):
        phase = .55 + .21 * math.sin(x*2.45 + y*1.16 + earth_seed*.01) + .15*math.sin(y*3.91-x*1.75)
        if hits[i] < 0 or variation.random() > min(.985, .59 + .48*phase):
            continue
        sample = .57*variation.random() + .43*phase
        if small:
            form = 'runner' if sample < .58 else 'strap' if sample > .69 else 'fern'
        else:
            form = 'runner' if sample < .27 else 'fern' if sample < .46 else 'evergreen' if sample < .73 else 'strap'
        extent = (variation.uniform(.082,.145) if small else variation.uniform(.164,.337))
        extent *= .94 if form == 'strap' else 1.07 if form == 'evergreen' else 1.
        radius = min(extent, boundary[i] - .008)
        if radius <= (.039 if small else .063):
            continue
        angle = np.linspace(0.,math.tau,12,endpoint=False)
        ring_directions = np.c_[np.cos(angle),np.sin(angle)]
        center = np.asarray([x,y])
        checks = np.vstack((center, center + radius*.49*ring_directions, center + radius*.96*ring_directions))
        crowning = curb_levels(checks, ring, rim)
        maximum_z = min(cap_heights[i], float(crowning.min())) - .013
        surface_z = floor_heights[i] + float(soil_offset(points[i:i+1], earth_seed)[0])
        let = (variation.uniform(.039,.068) if small else variation.uniform(.060,.103))
        if form == 'runner':
            let *= .71
        elif form == 'evergreen':
            let *= 1.14
        height = min(let, maximum_z - surface_z)
        if height < .016:
            continue
        output.append(dict(id=f'{pocket}/P{len(output)+1:04d}', xyz_m=[float(x),float(y),float(surface_z)],
                           birth_support_m=float(floor_heights[i]), height_limit_m=float(maximum_z), form=form,
                           radius_m=float(radius), height_m=float(height), yaw_rad=variation.uniform(0.,math.tau),
                           variant=variation.randrange(3)))
    return output


def trees_nearby(receipt, vertex_data):
    t = vertex_data['occupied']
    if sha(HERE / '入口地表与既有树草点.npz') != receipt['archive_sha256']:
        raise ValueError('The environment sample has changed since it was read.')
    return t


def prepare():
    proof = read(HERE / '候选池体实际三角.json')
    input_path = HERE / '候选池体实际三角.npz'
    if sha(input_path) != proof['cached_arrays_sha256']:
        raise ValueError('The local physical basin mesh has changed.')
    raw = np.load(input_path)
    now = np.load(HERE / '入口地表与既有树草点.npz')
    env_proof = read(HERE / '入口地表与既有树草点.json')
    occupied = trees_nearby(env_proof, now)
    outside = now['surface']
    env = Mesh(outside)
    areas, marks, held, mud = [], [], [], {}
    for code, rim_key, soil_key, kind in definitions():
        by_id = {record['id']:record for record in proof['parts'][code]['records']}
        rim_row, soil_row = by_id[rim_key], by_id[soil_key]
        rim_tri, soil_tri = raw[rim_row['token']], raw[soil_row['token']]
        curb, substrate = projection(rim_tri), projection(soil_tri)
        curb_mesh, soil_mesh = Mesh(rim_tri), Mesh(soil_tri)
        nearby = [raw[row['token']] for key,row in by_id.items() if key not in {rim_key, soil_key}]
        adjacent = np.concatenate(nearby) if nearby else np.empty((0,3,3))
        context = Mesh(adjacent) if len(adjacent) else None
        for loop, opening in enumerate(ring_openings(curb), 1):
            identity = f'R17/PLANTER/{code}/{sum(r["part"] == code for r in areas)+1:02d}'
            expected = opening.intersection(substrate).buffer(-.014)
            legal, skin, preflight = exposed_floor(expected, soil_mesh, env, curb, curb_mesh, context, occupied, adjacent, outside)
            if legal.is_empty:
                held.append({'part':code,'coping':rim_key,'soil':soil_key,'opening':loop,'reason':'no clear soil beneath the actual coping'})
                continue
            seed = int(hashlib.sha256(identity.encode()).hexdigest()[:8], 16)
            soil, top_face, side_face = soil_surface(skin, soil_mesh, seed, curb, curb_mesh, occupied)
            plants = planting_patch(code, kind, identity, legal, soil_mesh, curb, curb_mesh, seed)
            if not plants:
                held.append({'part':code,'coping':rim_key,'soil':soil_key,'opening':loop,'reason':'clear soil with insufficient vertical planting space'})
                continue
            anchor = f'bed_{len(areas):03d}'
            mud[anchor + '_v'] = soil
            mud[anchor + '_f'] = top_face
            mud[anchor + '_walls'] = side_face
            basis_points = [r for r in plants[::max(1,len(plants)//16)]]
            center = rim_tri.mean(axis=1)[:, :2]
            is_ring = (abs(np.cross(rim_tri[:,1] - rim_tri[:,0], rim_tri[:,2] - rim_tri[:,0])[:, 2]) > 1.e-9)
            is_ring &= shapely.dwithin(opening, shapely.points(center), .42)
            sites = center[is_ring]
            elevation, at = curb_mesh.sample(sites)
            sites, elevation = sites[at >= 0], elevation[at >= 0]
            choose = np.linspace(0, len(sites) - 1, min(len(sites), 12), dtype=int)
            areas.append(dict(id=identity, part=code, token=anchor, coping=rim_key, soil_owner=soil_key, loop=loop,
                              appearance=kind, evidence=EVIDENCE[code], source_library_sha256=proof['parts'][code]['library_source_sha256'],
                              face_cache_lookup_sha256=proof['parts'][code]['component_lookup_sha256'],
                              opening=mapping(opening), retained_soil_domain=mapping(skin), planting_domain=mapping(legal),
                              original_bounds=list(opening.bounds), opening_area_m2=opening.area, activated_area_m2=skin.area,
                              reservable_growing_area_m2=legal.area, seed=seed,
                              roots=len(plants), surveyed_samples=list(preflight),
                              source_pose_check=[dict(xy=r['xyz_m'][:2], base_z_m=r['birth_support_m'],
                                                            limit_z_m=r['height_limit_m']) for r in basis_points],
                              source_coping_check=[dict(xy=sites[j].tolist(), z_m=float(elevation[j])) for j in choose],
                              reserved_original_points=sum(opening.covers(Point(*q[:2])) for q in occupied)))
            marks.extend(plants)
    target = HERE / '花池激活面及泥层.npz'
    np.savez_compressed(target, **mud)
    projection_receipt = dict(planting=marks, beds=areas, held=held, geometry_sha256=sha(target),
                              source_triangle_sha256=sha(input_path), context_source_sha256=env_proof['environment_source_sha256'],
                              outside_coping_policy='Actual inner edge projection and observed cap height both constrain new plants',
                              counts=dict(Counter(r['part'] for r in areas)))
    (HERE / '实体花池种植定位.json').write_text(json.dumps(projection_receipt, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    for region in areas:
        print(region['id'],round(region['opening_area_m2'],3),round(region['activated_area_m2'],3),
              region['roots'],'existing=',region['reserved_original_points'],flush=True)
    print('Plan', projection_receipt['counts'], len(marks),'held',held,flush=True)


if __name__ == '__main__':
    prepare()
