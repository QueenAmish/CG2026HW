"""Build the portable layout, slab triangulations and a welded graded site in normal Python."""

import gzip
import json
import math
from pathlib import Path

import numpy as np
from shapely import constrained_delaunay_triangles, get_parts, union_all
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import polygonize
from shapely.prepared import prep

from wenke_program import (ANGLE, CENTRAL_CORRIDOR, GENERIC_TYPES, NORTH_CORRIDOR, ORIGIN, PUBLIC_ROOMS,
                           SOUTH_CORRIDOR, STAIRS, TRANSFORM, TYPE_NAMES, door_xy, local, world)
from 文科大楼图纸与接地策划 import elevation_sampler, read, read_gzip, saved_parts, saved_sampler


HERE = Path(__file__).resolve().parent


def to_local(geom):
    return rotate(translate(geom, xoff=-ORIGIN[0], yoff=-ORIGIN[1]), -ANGLE, origin=(0., 0.))


def part_polygons(geom):
    return [p for p in get_parts(geom) if p.geom_type == 'Polygon' and p.area > 1e-9]


def triangles(geom):
    return [[list(xy) for xy in t.exterior.coords[:3]] for p in part_polygons(geom)
            for t in get_parts(constrained_delaunay_triangles(p)) if t.area > 1e-9]


def serialize_plate(geom):
    return {'triangles': triangles(geom),
            'rings': [[list(map(list, poly.exterior.coords)), *[list(map(list, h.coords)) for h in poly.interiors]]
                      for poly in part_polygons(geom)],
            'area_m2': geom.area}


def compute_floors(layers):
    ground = layers['candidate_ground']
    upper = ground.difference(union_all([layers[k] for k in ('A2_east', 'A_west', 'A_south', 'west_court_rounded_intrusion')]))
    middle = ground.difference(union_all([layers['A_west'], layers['A_south']]))
    # Two independent line traces for the A8 north and central wings end a few
    # centimetres apart on the plan. Keep a short connector within the L6 shell.
    high = union_all([layers['A8'], box(-5.95, 7.03, 3.90, 7.55)]).intersection(upper).simplify(.018, preserve_topology=True)
    results = {'L1': ground, 'L2': middle}
    results.update({f'L{i}': upper for i in range(3, 7)})
    results.update({f'L{i}': high for i in (7, 8)})
    return results


def passage_test(level, floor, room):
    x, y = door_xy(room)
    if room['type'] == 'hall225':
        path = [(CENTRAL_CORRIDOR, NORTH_CORRIDOR), (x, NORTH_CORRIDOR), (x, y)]
    elif room['door'] in ('south', 'north'):
        center = NORTH_CORRIDOR if room['door'] == 'south' else SOUTH_CORRIDOR
        path = [(CENTRAL_CORRIDOR, center), (x, center), (x, y)]
    else:
        x_cross = -22.44 if room['door'] == 'east' else 19.00
        path = [(CENTRAL_CORRIDOR, NORTH_CORRIDOR), (x_cross, NORTH_CORRIDOR), (x_cross, y), (x, y)]
    if not floor.buffer(.012).covers(LineString(path).buffer(.17, cap_style='flat')):
        return None
    return path


def allocate_rooms(level, floor):
    rooms = []
    blocked = [box(*a['bounds']).buffer(.025) for a in STAIRS.values()]

    def add(data, strict=False, route=None):
        rid, name, use, bounds, side, sources = data
        room = {'id': rid, 'name': name, 'type': use, 'bounds': bounds, 'door': side, 'sources': sources}
        rect = box(*bounds)
        reachable = passage_test(level, floor, room) if route is None else [*route,door_xy(room)]
        valid = (floor.buffer(-.13).covers(rect) and not any(last.intersection(rect).area > .002 for last in blocked)
                 and reachable and floor.buffer(.012).covers(LineString(reachable).buffer(.16,cap_style='flat')))
        if not valid:
            if strict:
                raise ValueError(f'{level} 官方用房 {rid} 与结构或通行冲突: {bounds}, coverage {rect.intersection(floor).area:.4f}/{rect.area:.4f}, reachable {reachable}')
            return False
        room['entrance_route'] = reachable
        room['evidence_state'] = 'documented_use_approximate_location' if sources else 'inferred_display_only'
        rooms.append(room)
        blocked.append(rect.buffer(.035))
        return True

    for row in PUBLIC_ROOMS[level]:
        add(row, strict=True)
    main_north=(CENTRAL_CORRIDOR,NORTH_CORRIDOR)
    if level=='L1':
        for entry in [
            (('L1-E1','东翼会务准备','office',(17.25,-8.76,27.56,-4.28),'north',()), [(18.67,NORTH_CORRIDOR)]),
            (('L1-E2','东翼访客和学院资料','reception',(26.77,-3.87,32.76,2.89),'west',()), [(23.85,NORTH_CORRIDOR),(23.85,-.49)]),
            (('L1-E3','东翼媒体与设备取用','resources',(18.12,3.51,28.62,6.76),'north',()), [(19.54,NORTH_CORRIDOR)]),
        ]:
            row,route=entry
            # Use the west side of the two eastern rooms as a continuous hall.
            if row[0]=='L1-E1':
                route=[(26.20,NORTH_CORRIDOR),(26.20,7.18),(29.02,7.18),(29.02,3.20),
                       (25.52,3.20),(25.52,-3.36),(18.67,-3.36)]
            if row[0]=='L1-E2':
                route=[(26.20,NORTH_CORRIDOR),(26.20,7.18),(29.02,7.18),(29.02,3.21),(25.20,3.21),(25.20,-.49)]
            add(row,strict=True,route=[main_north,*route])
        add(('L1-W0','西入口服务和用具','resources',(-31.58,-8.21,-27.37,-2.39),'north',()),
            strict=True,route=[(CENTRAL_CORRIDOR,SOUTH_CORRIDOR),(-22.7,SOUTH_CORRIDOR),(-22.7,-.47),(-30.16,-.47)])
    if int(level[-1])<=6:
        feature='reading' if int(level[-1])%2==1 else 'resources'
        side=(f'{level}-W','西翼'+TYPE_NAMES[feature],feature,(-27.73 if level=='L1' else -26.43,1.47,-23.49,6.36),'east',())
        add(side,strict=True,route=[main_north,(-22.35,NORTH_CORRIDOR),(-22.35,3.915)])
    ranges = [(-20.71, -14.44), (-14.16, -8.54), (-8.24, -2.54), (-2.25, 3.93), (4.19, 9.79),
              (19.11, 25.30), (-20.79, -14.44), (-10.66, -4.96), (-4.68, 1.85), (2.12, 8.53),
              (8.96, 14.75), (15.02, 20.0), (20.09, 25.83)]
    number = int(level[-1])
    for i, (a, b) in enumerate(ranges):
        north = i < 6
        outer = 15.28 if number >= 7 else 16.82
        inner = -18.19 if number >= 2 else -19.91
        bounds = (a, 10.90, b, outer) if north else (a, inner, b, -13.10)
        use = GENERIC_TYPES[level][(i * 7 + number) % len(GENERIC_TYPES[level])]
        add((f'{level}-{i+1:02}', TYPE_NAMES[use], use, bounds, 'south' if north else 'north', ()))
    middle = {'L1': ('reception', 'resources'), 'L2': ('study', 'reading'), 'L3': ('archive', 'service'),
              'L4': ('reception', 'office'), 'L5': ('study', 'reading'), 'L6': ('resources', 'service'),
              'L7': ('archive', 'office'), 'L8': ('reading', 'service')}
    for i, bounds in enumerate([(-5.78, -8.70, -2.00, -4.12), (.62, 2.80, 3.80, 6.29)]):
        use = middle[level][i]
        room = {'id': f'{level}-C{i+1}', 'name': TYPE_NAMES[use], 'type': use, 'bounds': bounds,
                'door': 'east' if i == 0 else 'west', 'sources': [], 'evidence_state': 'inferred_display_only'}
        x, y = door_xy(room)
        line = [(CENTRAL_CORRIDOR, NORTH_CORRIDOR), (CENTRAL_CORRIDOR, y), (x, y)]
        if floor.buffer(-.13).covers(box(*bounds)) and floor.buffer(.012).covers(LineString(line).buffer(.17)):
            room['entrance_route'] = line
            rooms.append(room)
    return rooms


def core_openings():
    holes = {}
    for name, item in STAIRS.items():
        x0, y0, x1, y1 = item['bounds']
        holes[name] = box(x0+1.47, y0+.23, x0+7.24, y1-.23)
    return holes


def build_site(layers):
    doc = read('campus_input.json')
    terrain = read_gzip('terrain_input.json.gz')
    frozen_z = elevation_sampler(terrain)
    adjacent = read_gzip('274保存场地只读参考.json.gz')
    neighbor_polys, neighbor_xyz = saved_parts(adjacent, 'ground')
    past_z = saved_sampler(neighbor_polys, neighbor_xyz)
    candidate = layers['candidate_ground']
    prior = layers['preserved_ground_274']
    prior_building = layers['structural_ground_274']
    prior_paving = layers['existing_paving_274']
    domain = layers['study_boundary']
    neighbor_exclusion = union_all([prior, prior_paving, prior_building])
    site = domain.difference(union_all([candidate, neighbor_exclusion]))
    full_bounds = to_local(box(*terrain['bounds_xy_m']))
    all_native = np.asarray(terrain['vertices'])
    original_faces=[Polygon([local(*all_native[j])[:2] for j in f]) for f in terrain['faces']]
    native_extent=union_all(original_faces)
    ground_void = domain.union(neighbor_exclusion)
    frozen_context = full_bounds.difference(ground_void).intersection(native_extent)

    # Both approaches use grade-continuous landings independent of the footprint.
    roads = [to_local(shape(row['geometry_local'])) for row in doc['nearby_roads']]
    paths = union_all([g.buffer(1.62 if i == 0 else 1.81, cap_style='flat') for i, g in enumerate(roads)])
    south_walk = box(-5.48, -34.22, 4.91, -21.30).intersection(domain)
    west_walk = box(-38.15, -5.12, -31.70, 2.93).intersection(domain)
    court_w = layers['court_w_low']; court_e = layers['court_e']
    court_walks = union_all([LineString([(-6.02, 2.85), (-8.98, 2.85), (-9.87, 4.60), (-15.9, 4.60)]).buffer(.78),
                             LineString([(4.15, -1.88), (9.70, -1.88), (12.11, 2.04), (14.5, 2.04)]).buffer(.84)])
    south_stair = box(-4.62, -24.18, 3.83, -21.99)
    west_stair = box(-33.79, -2.96, -32.35, 1.78)
    steps = union_all([south_stair, west_stair])
    paved = union_all([paths, south_walk, west_walk, court_walks]).difference(steps).intersection(site)
    campus_road = paths.difference(steps).intersection(site)
    land = site.difference(steps)
    mesh_extent = land.union(frozen_context)
    south_marker = LineString([(-4.55, -24.18), (3.90, -24.18)])
    west_marker = LineString([(-33.79, -2.95), (-33.79, 1.78)])
    court_entries = [Point(-6.10, 2.85), Point(4.15, -1.88)]

    def native(x, y):
        return frozen_z(*world(x, y)[:2])

    def falloff(distance, extent):
        t = max(0.0, min(1.0, 1.0 - distance / extent))
        return t*t*(3.0 - 2.0*t)

    def grade(x, y):
        z = native(x, y)
        if z is None:
            raise ValueError(f'显示地形缺采样 {x:.6f},{y:.6f}')
        point = Point(x, y)
        if not domain.covers(point):
            return z
        boundary_distance = domain.boundary.distance(point)
        edge_factor = min(1.0, max(0.0, boundary_distance / 2.4))
        seam_d = prior.distance(point)
        if seam_d < .002:
            kept = past_z(*world(x, y)[:2])
            if kept is not None:
                return kept
        seam_factor = min(1.0, seam_d / 2.0)
        if court_w.covers(point) or court_e.covers(point):
            ref = max(falloff(point.distance(c), 3.9) for c in court_entries)
            return z + (18.065 - z) * ref
        south = falloff(south_marker.distance(point), 4.45)
        west = falloff(west_marker.distance(point), 3.65)
        delta = south*(17.53-z) + west*(17.635-z)
        # The uphill north face retains the planted slope, with a shallow
        # drained wall edge. The publicly traversed roads remain on the stock grade.
        if y > 13.52 and not campus_road.covers(point):
            skirt = falloff(candidate.exterior.distance(point), 2.05)
            delta -= max(0.0, z-18.70)*skirt*.58
        return z + delta*edge_factor*seam_factor

    # The surrounding native TIN and the edited lot share one planar graph.
    # Keeping the far triangles separate here would create T-junctions and a
    # different corner normal where the two otherwise continuous grades meet.
    subdivision = [mesh_extent.boundary, land.boundary, paved.boundary, campus_road.boundary]
    clip_box = land.bounds
    for p in original_faces:
        line = p.boundary.intersection(mesh_extent)
        if line.length:
            subdivision.append(line)
    mnx, mny, mxx, mxy = clip_box
    for x in np.arange(math.floor(mnx/.64)*.64, mxx, .64):
        line = LineString([(float(x), mny-1.), (float(x), mxy+1.)]).intersection(land)
        if line.length:
            subdivision.append(line)
    for y in np.arange(math.floor(mny/.66)*.66, mxy, .66):
        line = LineString([(mnx-1., float(y)), (mxx+1., float(y))]).intersection(land)
        if line.length:
            subdivision.append(line)
    if not frozen_context.is_empty:
        nx0,ny0,nx1,ny1=frozen_context.bounds
        for x in np.arange(math.floor(nx0/2.31)*2.31,nx1,2.31):
            line=LineString([(float(x),ny0-1.),(float(x),ny1+1.)]).intersection(frozen_context)
            if line.length:
                subdivision.append(line)
        for y in np.arange(math.floor(ny0/2.36)*2.36,ny1,2.36):
            line=LineString([(nx0-1.,float(y)),(nx1+1.,float(y))]).intersection(frozen_context)
            if line.length:
                subdivision.append(line)
    graph = union_all(subdivision, grid_size=1e-7)
    extent = prep(mesh_extent)
    owned = prep(land)
    groups = {'site': [], 'walk': [], 'road': [], 'reference_context': []}
    cut = fill = 0.0
    peak = [0.0, 0.0]
    vertices = []
    lookup = {}
    for face in polygonize(get_parts(graph)):
        q = face.representative_point()
        if not extent.covers(q) or face.area < 1e-8:
            continue
        trimmed=owned.covers(q)
        kind = ('road' if campus_road.covers(q) else 'walk' if paved.covers(q) else 'site') if trimmed else 'reference_context'
        for tri in get_parts(constrained_delaunay_triangles(face)):
            if tri.area < 1e-9:
                continue
            indices = []
            adjustments = []
            for x, y in tri.exterior.coords[:3]:
                key = (round(x, 6), round(y, 6))
                if key not in lookup:
                    lookup[key] = len(vertices)
                    vertices.append((x, y, grade(x, y)))
                idx = lookup[key]
                indices.append(idx)
                adjustments.append(vertices[idx][2]-native(x, y))
            if len(set(indices)) < 3:
                continue
            if not tri.exterior.is_ccw:
                indices.reverse()
            groups[kind].append(indices)
            if trimmed:
                dz = sum(adjustments)*tri.area/3.0
                fill += max(0.0, dz)
                cut -= min(0.0, dz)
                peak[0] = min(peak[0], *adjustments)
                peak[1] = max(peak[1], *adjustments)
    # Use physically shared triangulated support at every control point. These
    # points are reported in the scene and audited once the .blend is reopened.
    pins = [(-4.1,-26.55), (3.16,-25.28), (-31.73,10.6), (27.48,18.05),
            (34.65,-7.86), (-8.95,2.84), (8.40,-1.91), (-35.48,.01)]
    controls = [{'name': f'WK-SITE-{i+1:02}', 'local_xyz': (x, y, grade(x,y))} for i, (x,y) in enumerate(pins)
                if land.covers(Point(x,y))]
    return {'vertices': vertices, 'groups': groups, 'site_controls': controls,
            'surface_partition': {'adjusted_area_m2':land.area, 'reference_context_area_m2':frozen_context.area,
                                  'method':'single noded shared mesh preserving stock TIN elevation in context'},
            'profiles': {'south_entry': {'toe_y_m': -24.18, 'toe_z_m': 17.53, 'steps': 4, 'tread_m': .34},
                         'west_entry': {'toe_x_m': -33.79, 'toe_z_m': 17.635, 'steps': 3, 'tread_m': .33}},
            'grade_stats': {'cut_m3_approx': cut, 'fill_m3_approx': fill,
                            'deepest_cut_m': -peak[0], 'greatest_fill_m': peak[1], 'grade_area_m2': land.area},
            'neighbor_sha256': adjacent['source_sha256'], 'frozen_road_ids': [row['osm_id'] for row in doc['nearby_roads']]}


def main():
    q = read('文科大楼图纸与接地量读.json')
    layers = {key: to_local(shape(value)) for key, value in q['layers_xy_m'].items()}
    horizontal = compute_floors(layers)
    openings = core_openings()
    slabs = {}
    programs = {}
    for level, floor in horizontal.items():
        programs[level] = allocate_rooms(level, floor)
        if not all(floor.buffer(-.08).covers(h) for h in openings.values()):
            raise ValueError(f'{level} 的楼板不能完整托住两条楼梯')
        slab = floor if level == 'L1' else floor.difference(union_all(list(openings.values())))
        slabs[level] = {'outer': serialize_plate(floor), 'slab': serialize_plate(slab),
                        'elevation_m': q['display_levels_design_z_m'][level]}
    plates = {}
    for key, lo, hi in [('A', 'L1', 'L2'), ('A2', 'L2', 'L3'), ('A6', 'L6', 'L7'), ('A8', 'L8', None)]:
        geometry = horizontal[lo] if hi is None else horizontal[lo].difference(horizontal[hi])
        plates[key] = serialize_plate(geometry)
    project = {'transformation': TRANSFORM, 'source_measurement': q['registration'], 'slabs': slabs, 'rooms': programs,
               'roof_plates': plates, 'roofs_design_z_m': q['roofs_design_z_m'],
               'stairs': {name: {'opening': mapping(openings[name]), **values} for name, values in STAIRS.items()},
               'site': build_site(layers),
               'source_geometry': q['geometry_revision'], 'display_revision': 'WK275-CAD-DISPLAY-01'}
    blob = json.dumps(project, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    (HERE/'文科大楼空间底稿.json.gz').write_bytes(gzip.compress(blob, 8, mtime=0))
    print('Floor polygons', {k: (round(float(v.area), 2), len(part_polygons(v)), len(programs[k])) for k,v in horizontal.items()})
    print('Grading',project['site']['grade_stats'])


if __name__ == '__main__':
    main()
