"""Independent checks against the evaluated meshes of a saved 335 Blend.

Use Blender --background --factory-startup --disable-autoexec
    --python-exit-code 2 --python audit_335_portals.py --
    --blend MODEL.blend --report readback.json [--old-blend R03.blend]
    [--render-dir private-directory]

The audit reads the exterior survey file and the saved Blend. It has no
dependency on the construction sources, model manifest, or declared routes.
"""

import argparse
from dataclasses import dataclass
from hashlib import file_digest
from itertools import groupby
import json
from pathlib import Path
from statistics import median
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


HERE = Path(__file__).resolve().parent
PART_ID = 'SYSU-SC-DRAFT-PART-000288'
FROZEN_REVISION = 'SYSU-SC-DRAFT-GEOM-000288-R001'
CONTACT_ERROR = .03
WEST_GLASS = ('W-SCREEN-LITES',)
WEST_SCREEN = (*WEST_GLASS, 'W-SCREEN-FRAME', 'W-OPEN-LEAVES', 'W-ENTRY-LINTEL')
EAST_GLASS = ('E-EIGHT-LIGHTS',)
EAST_SCREEN = (*EAST_GLASS, 'E-RECESSED-FRAME', 'E-SWING-DOORS')
REGIONS = {'west': (-26., 9., 4., 33.), 'east': (69., 100., 58., 82.)}
VIEWS = ('match_west_2026', 'west_door_detail', 'match_east_2021', 'east_arch_oblique')


def sha256(path):
    with path.open('rb') as handle:
        return file_digest(handle, 'sha256').hexdigest()


def samples(start, stop, spacing):
    steps = max(1, round(abs(stop - start) / spacing))
    return [start + (stop - start) * index / steps for index in range(steps + 1)]


def clean(numbers, places=4):
    return [round(value, places) for value in numbers]


class Frame:
    def __init__(self, data):
        self.origin = Vector((*data['origin_uv_xy_m'], 0.))
        self.east, self.north = [Vector((*row, 0.)) for row in data['uv_axis_rows']]

    def local(self, world):
        delta = world - self.origin
        return (delta.dot(self.east), delta.dot(self.north), world.z)

    def world(self, u, v, z):
        return clean(self.origin + u*self.east + v*self.north + Vector((0, 0, z)))


class Audit:
    def __init__(self):
        self.checks = []

    def require(self, name, decision, actual, limit):
        self.checks.append({'id': name, 'passed': bool(decision), 'actual': actual, 'criterion': limit})

    def between(self, name, value, low, high):
        self.require(name, value is not None and low <= value <= high, value, [low, high])

    @property
    def passed(self):
        return bool(self.checks) and all(row['passed'] for row in self.checks)


@dataclass
class FaceSet:
    walk_role: str
    points: list
    polygons: list
    materials: list
    bounds: tuple


@dataclass
class Hits:
    tree: BVHTree
    keys: list

    def at(self, start, direction, length):
        point, normal, index, distance = self.tree.ray_cast(Vector(start), Vector(direction), length)
        if point is None:
            return None
        component, material = self.keys[index]
        return {'uvz': clean(point), 'component_id': component, 'material': material,
                'normal_uvz': clean(normal), 'distance_m': round(distance, 4)}


class SavedMeshes:
    def __init__(self, root, frame):
        self.members = {}
        self.duplicates = []
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for obj in root.all_objects:
            if obj.type != 'MESH':
                continue
            key = obj.get('component_id') or obj.name
            if key in self.members:
                self.duplicates.append(key)
                continue
            evaluated = obj.evaluated_get(depsgraph)
            box = [frame.local(evaluated.matrix_world @ Vector(p)) for p in evaluated.bound_box]
            bounds = tuple((min(p[i] for p in box), max(p[i] for p in box)) for i in range(3))
            relevant = any(self.in_region(bounds, region) for region in REGIONS.values())
            if not relevant and not key.startswith(('W-', 'E-', 'WEST-', 'EAST-')):
                continue
            mesh = evaluated.to_mesh()
            try:
                points = [frame.local(evaluated.matrix_world @ vertex.co) for vertex in mesh.vertices]
                polygons = [tuple(poly.vertices) for poly in mesh.polygons]
                slot_names = [m.name.rsplit('·', 1)[-1].strip().casefold() if m else '' for m in mesh.materials]
                materials = [slot_names[p.material_index] if p.material_index < len(slot_names) else '' for p in mesh.polygons]
            finally:
                evaluated.to_mesh_clear()
            if polygons:
                # The world-aligned object box overestimates a rotated narrow
                # ramp. Use actual evaluated vertices for every reported extent.
                actual_bounds = tuple((min(p[i] for p in points), max(p[i] for p in points)) for i in range(3))
                self.members[key] = FaceSet(obj.get('walk_role', ''), points, polygons, materials, actual_bounds)

    @staticmethod
    def in_region(bounds, region):
        return (bounds[0][1] >= region[0] and bounds[0][0] <= region[1]
                and bounds[1][1] >= region[2] and bounds[1][0] <= region[3])

    def select_region(self, name, supports=False):
        return tuple(key for key, item in self.members.items()
                     if self.in_region(item.bounds, REGIONS[name])
                     and (not supports or item.walk_role in ('support', 'both')))

    def tree(self, keys, only_material=None):
        points, faces, labels = [], [], []
        for key in keys:
            mesh = self.members[key]
            start = len(points)
            points.extend(mesh.points)
            for polygon, material in zip(mesh.polygons, mesh.materials, strict=True):
                if only_material and material != only_material:
                    continue
                faces.append(tuple(i + start for i in polygon))
                labels.append((key, material))
        if not faces:
            raise ValueError(f'No saved faces for {keys}')
        return Hits(BVHTree.FromPolygons(points, faces), labels)


def down(tree, u, v, high, depth=12.):
    return tree.at((u, v, high), (0, 0, -1), depth)


def elevation(hit):
    return hit['uvz'][2] if hit else None


def separation(first, second):
    return abs(elevation(first) - elevation(second)) if first and second else None


def planar_lites(meshes, ids, z, center_v, half_width, u_bounds):
    """Pair the real outside faces of each pane at an interior section height."""
    bands = {}
    for key in ids:
        mesh = meshes.members[key]
        for face, mat in zip(mesh.polygons, mesh.materials, strict=True):
            if mat != 'glass' and not mat.endswith(' glass'):
                continue
            u, v, h = zip(*(mesh.points[i] for i in face))
            lo, hi = min(v), max(v)
            depth = sum(u) / len(u)
            if (max(u) - min(u) > .015 or hi - lo < .22 or not (min(h) + .01 < z < max(h) - .01)
                    or abs((lo + hi) / 2 - center_v) > half_width or not (u_bounds[0] <= depth <= u_bounds[1])):
                continue
            bands.setdefault((round(lo, 3), round(hi, 3)), set()).add(round(depth, 4))
    return [{'v_span': list(span), 'glass_face_u': sorted(planes)} for span, planes in sorted(bands.items())]


def covered_segments(sampled, step, min_width):
    runs = []
    for status, group in groupby(sampled, key=lambda pair: pair[1]):
        values = [pair[0] for pair in group]
        width = values[-1] - values[0] + step
        if status and width >= min_width:
            runs.append({'v_span': clean((values[0], values[-1])),
                         'v_center': round(median(values), 4), 'width_m': round(width, 4)})
    return runs


def screen_test(audit, meshes, side, f, v0, u_bounds, pane_ids, screen_ids, count, sections):
    radius = 3.1 if side == 'west' else 3.93
    panes_by_height = [planar_lites(meshes, pane_ids, f + dz, v0, radius, u_bounds) for dz in sections]
    primary = panes_by_height[0]
    for dz, panes in zip(sections, panes_by_height, strict=True):
        audit.require(f'{side}_saved_glass_lites_z_{dz:.2f}', len(panes) == count, panes, count)
        audit.require(f'{side}_two_faces_per_lite_z_{dz:.2f}', len(panes) == count and all(
            len(pane['glass_face_u']) == 2 and .008 <= pane['glass_face_u'][1] - pane['glass_face_u'][0] <= .12
            for pane in panes), [pane['glass_face_u'] for pane in panes],
            'Each pane has front and rear faces 0.008–0.12 m apart.')
    if not primary:
        raise ValueError(f'{side} has no readable pane faces')
    axis_v = (primary[0]['v_span'][0] + primary[-1]['v_span'][1]) / 2
    axis_u = median([median(pane['glass_face_u']) for pane in primary])
    sign = 1. if side == 'west' else -1.
    ray_u = axis_u - sign * 1.22
    screen = meshes.tree(screen_ids)
    glazing = meshes.tree(pane_ids, 'glass')
    for dz, panes in zip(sections, panes_by_height, strict=True):
        cuts = []
        for left, right in zip(panes[:-1], panes[1:]):
            gap = right['v_span'][0] - left['v_span'][1]
            v = (right['v_span'][0] + left['v_span'][1]) / 2
            glass = glazing.at((ray_u, v, f + dz), (sign, 0, 0), 2.4)
            frame = screen.at((ray_u, v, f + dz), (sign, 0, 0), 2.4)
            cuts.append({'v': round(v, 4), 'glass_gap_m': round(gap, 4), 'glass_hit': glass, 'frame_hit': frame})
        audit.require(f'{side}_actual_mullion_gaps_z_{dz:.2f}', len(cuts) == count - 1 and all(
            .012 <= cut['glass_gap_m'] <= .25 and cut['glass_hit'] is None
            and cut['frame_hit'] and cut['frame_hit']['component_id'] not in pane_ids for cut in cuts),
            cuts, f'{count - 1} clear cuts in the glass, each backed by a saved frame surface.')
    scan_radius = 2.45 if side == 'west' else 3.56
    heights = (.55, 1.15, 1.83)
    scan = [(v, all(screen.at((ray_u, v, f + z), (sign, 0, 0), 2.4) is None for z in heights))
            for v in samples(axis_v - scan_radius, axis_v + scan_radius, .025)]
    openings = covered_segments(scan, .025, .50)
    count_open = 1 if side == 'west' else 2
    audit.require(f'{side}_open_screen_spans', len(openings) == count_open and all(
        .85 <= opening['width_m'] <= 2.65 for opening in openings), openings,
        f'{count_open} span(s), each 0.85–2.65 m across three heights in a photo-based check.')
    if side == 'west' and len(openings) == 1:
        audit.between('west_passable_span_center_relative_to_glass', round(openings[0]['v_center'] - axis_v, 4), -.20, .20)
    return {'glass_axis_uv': clean((axis_u, axis_v)),
            'upper_span_v_m': round(primary[-1]['v_span'][1] - primary[0]['v_span'][0], 4),
            'clear_spans': openings, 'section_heights_above_landing_m': list(sections), 'aperture_scan_heights_m': list(heights)}


def pier_support(audit, meshes, supports, side, f, v0, foot_id, shaft_id, u_start, sign, radius):
    feet = meshes.tree((foot_id,))
    shaft = meshes.tree((shaft_id,))
    positions = samples(v0 - radius, v0 + radius, .025)
    runs = covered_segments([(v, feet.at((u_start, v, f + .21), (sign, 0, 0), 3.5) is not None)
                             for v in positions], .025, .30)
    records = []
    for run in runs:
        v = run['v_center']
        face = feet.at((u_start, v, f + .21), (sign, 0, 0), 3.5)
        u = face['uvz'][0] + sign * .21
        bottom = feet.at((u, v, f - .22), (0, 0, 1), .45)
        surface = down(supports, u, v, f + .06, .22)
        # The round shafts have no separate stone base component.
        foot_top, masonry = None, None
        if foot_id != shaft_id:
            foot_top = down(feet, u, v, f + 1.14, 1.10)
            masonry = shaft.at((u, v, f + .24), (0, 0, 1), .86)
        records.append({'foot_uv': clean((u, v)), 'outer_face': face, 'foot_bottom': bottom, 'floor_support': surface,
                        'support_gap_m': separation(bottom, surface),
                        'top_of_base': foot_top, 'bottom_of_shaft': masonry,
                        'shaft_to_base_gap_m': separation(foot_top, masonry)})
    audit.require(f'{side}_{foot_id}_two_feet_seated', len(records) == 2 and all(
        item['support_gap_m'] is not None and item['support_gap_m'] <= CONTACT_ERROR for item in records), records,
        f'Two saved feet, each meeting a support surface within {CONTACT_ERROR:.2f} m.')
    if foot_id != shaft_id:
        audit.require(f'{side}_{foot_id}_shaft_to_base', len(records) == 2 and all(
            item['shaft_to_base_gap_m'] is not None and item['shaft_to_base_gap_m'] <= CONTACT_ERROR for item in records),
            records, f'Both shafts meet the top of their own stone bases within {CONTACT_ERROR:.2f} m.')
    return records


def supported_portal(audit, campus, supports, side, f, screen):
    u, _ = screen['glass_axis_uv']
    sign = 1. if side == 'west' else -1.
    extent = (2.1, 1.45) if side == 'west' else (5.8, 1.50)
    results = []
    for opening in screen['clear_spans']:
        v = opening['v_center']
        collisions = []
        for shoulder in (0., -.28, .28):
            for height in (.58, 1.18, 1.80):
                hit = campus.at((u - sign * extent[0], v + shoulder, f + height),
                                (sign, 0, 0), sum(extent))
                if hit:
                    collisions.append({'shoulder_m': shoulder, 'height_m': height, **hit})
        bad_floor = []
        floor_count = 0
        for du in samples(-extent[0] + .02, extent[1] - .02, .13):
            floor_count += 1
            support = down(supports, u + sign * du, v, f + .09, .30)
            error = abs(elevation(support) - f) if support else None
            if error is None or error > CONTACT_ERROR:
                bad_floor.append({'u': round(u + sign * du, 3), 'hit': support, 'floor_error_m': error})
        results.append({'center_v_m': v, 'clearance_rays': 9, 'floor_samples': floor_count,
                        'clearance_hits': collisions, 'bad_threshold_floor_samples': bad_floor})
    audit.require(f'{side}_whole_collection_through_portal', bool(results) and all(not result['clearance_hits'] for result in results),
                  results, 'Nine body rays per opening cross the reserved approach and screen into the hall.')
    audit.require(f'{side}_whole_collection_threshold_support', bool(results)
                  and all(not result['bad_threshold_floor_samples'] for result in results),
                  results, f'At the span centers, floor rays every 0.13 m match the landing within {CONTACT_ERROR:.2f} m.')
    return results


def stairs(audit, meshes, support, side, floor_z, v, component_id, counts):
    bounds = meshes.members[component_id].bounds[0]
    tree = meshes.tree((component_id,))
    limits = (bounds[0] - .025, bounds[1] + .025)
    if side == 'east':
        limits = limits[::-1]
    profiles = []
    for dv in (0., -.53, .53):
        groups = []
        trace = [(u, elevation(down(tree, u, v + dv, floor_z + .23))) for u in samples(*limits, .013)]
        for present, values in groupby(trace, key=lambda item: item[1] is not None):
            if not present:
                continue
            plateaus = []
            for _, rows in groupby(values, key=lambda row: round(row[1], 2)):
                heights = list(rows)
                length = abs(heights[-1][0] - heights[0][0]) + .013
                if length >= .09:
                    plateaus.append({'u_span': clean((heights[0][0], heights[-1][0])),
                                     'z': heights[len(heights)//2][1], 'tread_run_m': round(length, 4)})
            if plateaus:
                groups.append(plateaus)
        profiles.append({'v': round(v + dv, 4), 'groups': groups})
    for profile in profiles:
        observed = [len(series) for series in profile['groups']]
        audit.require(f'{side}_saved_riser_count_v_{profile["v"]:.2f}', observed == counts, observed, counts)
        heights = [b['z'] - a['z'] for run in profile['groups'] for a, b in zip(run[:-1], run[1:])]
        audit.require(f'{side}_saved_riser_heights_v_{profile["v"]:.2f}', bool(heights)
                      and all(.075 <= h <= .26 for h in heights), clean(heights),
                      'Successive tread elevations increase by 0.075–0.26 m in the photo-based reconstruction.')
    runs = profiles[0]['groups']
    junctions = []
    outside_sign = -1. if side == 'west' else 1.
    if runs:
        first, last = runs[0][0], runs[-1][-1]
        outer = down(support, first['u_span'][0] + .075 * outside_sign, v, floor_z + .09)
        inner = down(support, last['u_span'][1] - .075 * outside_sign, v, floor_z + .09)
        first_height = first['z'] - elevation(outer) if outer else None
        last_gap = abs(last['z'] - elevation(inner)) if inner else None
        audit.between(f'{side}_first_riser_from_lower_approach', first_height, .075, .26)
        audit.between(f'{side}_last_tread_matches_landing', last_gap, 0., CONTACT_ERROR)
        junctions = [{'foot': outer, 'rise_m': first_height}, {'top': inner, 'height_error_m': last_gap}]
    if side == 'west' and len(runs) == 2:
        middle_ends = (runs[0][-1]['u_span'][1], runs[1][0]['u_span'][0])
        gap = abs(middle_ends[1] - middle_ends[0])
        platform = down(support, median(middle_ends), v, floor_z + .09)
        delta = abs(runs[0][-1]['z'] - elevation(platform)) if platform else None
        audit.between('west_mid_landing_length', round(gap, 4), .48, 2.30)
        audit.between('west_mid_landing_matches_lower_flight', delta, 0., CONTACT_ERROR)
        junctions.append({'middle_landing': platform, 'length_m': gap, 'height_error_m': delta})
        widths = []
        for series in runs:
            u = median(series[len(series)//2]['u_span'])
            width = covered_segments([(y, down(tree, u, y, floor_z + .1) is not None)
                                      for y in samples(v - 10., v + 10., .035)], .035, .60)
            widths.extend(row['width_m'] for row in width)
        audit.require('west_lower_flight_is_wider', len(widths) == 2 and .20 < widths[0] - widths[1] < 3.4, widths,
                      'Lower stone flight widens at the intermediate landing by more than 0.20 m.')
    return {'profiles': profiles, 'junctions': junctions}


def east_ramp(audit, meshes, support, f, east_v):
    ramp_id = 'E-RAMP'
    tree = meshes.tree((ramp_id,))
    u_bounds, v_bounds, _ = meshes.members[ramp_id].bounds
    stair_v = meshes.members['E-STAIR'].bounds[1]
    v = median(v_bounds)
    audit.require('east_ramp_south_of_steps', v < east_v - .70 and v_bounds[1] <= stair_v[0] + .035,
                  {'ramp_v': clean(v_bounds), 'stair_v': clean(stair_v), 'entry_v': east_v},
                  'Ramp is on the building-south side and does not run through the stair solids.')
    us = samples(u_bounds[1] - .05, u_bounds[0] + .05, .22)
    profile = [down(tree, u, v, f + .12, 2.) for u in us]
    z = [elevation(hit) for hit in profile]
    slopes = [(b - a) / abs(x - u) for a, b, u, x in zip(z[:-1], z[1:], us[:-1], us[1:]) if a is not None and b is not None]
    audit.require('east_ramp_continuous_saved_faces', len(slopes) == len(us) - 1 and all(.015 < slope < .32 for slope in slopes),
                  clean(slopes), 'Each sampled surface interval rises toward the entry in the photo-based reconstruction.')
    upper = down(support, u_bounds[0] - .06, v, f + .09, 1.)
    lower = down(support, u_bounds[1] + .06, v, f + .09, 2.)
    audit.between('east_ramp_top_joins_landing', separation(upper, profile[-1]), 0., CONTACT_ERROR)
    audit.between('east_ramp_bottom_joins_outer_paving', separation(lower, profile[0]), 0., CONTACT_ERROR)
    return {'axis_v_m': v, 'extents_u_m': clean(u_bounds), 'width_m': v_bounds[1] - v_bounds[0],
            'center_samples': profile, 'top_support': upper, 'bottom_support': lower}


def east_arch(audit, meshes, f, axis_v, screen_u):
    arch_id = 'E-SEGMENTAL-ARCH'
    arch = meshes.tree((arch_id, 'E-RADIAL-VOUSSOIRS'))
    structure = meshes.tree((arch_id,))
    bearing = meshes.tree(('E-COLONNADE', 'E-COLUMN-STONE'))
    # The crown ray stays inside the actual arch's front-back envelope and
    # below the taller curtain wall. Its ends are checked separately.
    u = median(meshes.members[arch_id].bounds[0])
    lower = structure.at((u, axis_v, f + 4.0), (0, 0, 1), 4.0)
    upper = down(structure, u, axis_v, f + 8.4, 4.)
    front = arch.at((meshes.members[arch_id].bounds[0][1] + 1.6, axis_v, f + 6.54), (-1, 0, 0), 4.)
    audit.require('east_saved_arch_crown', bool(front and upper and lower), {'front_face': front, 'intrados': lower, 'extrados': upper},
                  'The solid arched member has actual intrados and extrados faces at center.')
    audit.between('east_crown_thickness_m', separation(upper, lower), .43, 1.15)
    audit.between('east_glass_recess_behind_arch_m', front['uvz'][0] - screen_u if front else None, 3.1, 7.2)
    ends = {'south': [], 'north': []}
    mesh = meshes.members[arch_id]
    for arch_index, bearing_index in structure.tree.overlap(bearing.tree):
        face = mesh.polygons[arch_index]
        mid = [sum(mesh.points[i][axis] for i in face) / len(face) for axis in range(3)]
        if abs(mid[1] - axis_v) > 2.5 and f + 4.75 <= mid[2] <= f + 6.4:
            side = 'south' if mid[1] < axis_v else 'north'
            ends[side].append({'arch_uvz': clean(mid), 'pier_component_id': bearing.keys[bearing_index][0]})
    joints = {side: {'intersecting_face_pairs': len(pairs), 'examples': pairs[:6]} for side, pairs in ends.items()}
    audit.require('east_saved_arch_has_two_bearing_joints', all(ends.values()), joints,
                  'Arch springing faces meet the adjacent masonry pier or its stone cap at both sides.')
    return {'front_crown': front, 'intrados': lower, 'extrados': upper, 'springing_joints': joints}


def check_west(audit, meshes, support, f, gate):
    u, v = gate['screen']['glass_axis_uv']
    piers = pier_support(audit, meshes, support, 'west', f, v, 'W-PLINTH-CAPS', 'W-PILASTERS', -.6, 1., 4.5)
    inner = pier_support(audit, meshes, support, 'west', f, v, 'W-CIRCULAR-SHAFTS', 'W-CIRCULAR-SHAFTS', 1.8, 1., 4.)
    gate['pier_feet'] = {'outer': piers, 'inner_round': inner}
    if len(piers) == 2 and len(inner) == 2:
        outer_face = median(pier['outer_face']['uvz'][0] for pier in piers)
        inner_face = median(pier['outer_face']['uvz'][0] for pier in inner)
        audit.require('west_two_structural_rows_before_glass', outer_face + .6 < inner_face and inner_face + .20 < u,
                      clean((outer_face, inner_face, u)), 'Saved square piers precede inner round columns and rear glass.')
        openings = gate['screen']['clear_spans']
        if len(openings) == 1:
            spacing = abs(piers[1]['foot_uv'][1] - piers[0]['foot_uv'][1])
            width = openings[0]['width_m']
            audit.between('west_clear_span_to_front_pier_spacing', width / spacing, .185, .34)
            audit.between('west_clear_span_to_three_light_group_width', width / gate['screen']['upper_span_v_m'], .24, .44)
    gate['stairs'] = stairs(audit, meshes, support, 'west', f, v, 'W-STAIR', [15, 16])


def west_wall_finish(meshes, gate):
    """Locate the apparent horizontal streak in the matched exterior image."""
    upper_id = 'W-UPPER-BRICK-WINGS'
    if upper_id not in meshes.members:
        return []
    wall = meshes.tree((upper_id,))
    _, v0 = gate['screen']['glass_axis_uv']
    findings = []
    for key in ('L3-SLAB', 'L4-SLAB'):
        if key not in meshes.members:
            continue
        slab = meshes.tree((key,))
        z = median(meshes.members[key].bounds[2])
        for dv in (-9.05, -7.9, 7.9, 9.05):
            v = v0 + dv
            brick = wall.at((-3., v, z), (1, 0, 0), 7.)
            floor = slab.at((-3., v, z), (1, 0, 0), 7.)
            depth_difference = floor['uvz'][0] - brick['uvz'][0] if brick and floor else None
            findings.append({'v': round(v, 3), 'z': round(z, 3), 'brick_hit': brick, 'floor_hit': floor,
                             'floor_setback_from_brick_m': depth_difference,
                             'coincident_or_projecting': depth_difference <= .012 if depth_difference is not None else None})
    return findings


def check_east(audit, meshes, support, f, gate):
    u, v = gate['screen']['glass_axis_uv']
    gate['pier_feet'] = pier_support(audit, meshes, support, 'east', f, v, 'E-COLUMN-STONE', 'E-COLONNADE', 80.6, -1., 5.2)
    gate['arch'] = east_arch(audit, meshes, f, v, u)
    gate['stairs'] = stairs(audit, meshes, support, 'east', f, v, 'E-STAIR', [4])
    gate['ramp'] = east_ramp(audit, meshes, support, f, v)


def current_result(audit, meshes, frame, registration):
    gates = {}
    west_v = registration['camera_motion_line_v_at_u0_m']
    east_v = registration['observations']['E']['uv_m'][1]
    cases = [
        ('west', west_v, (1.9, 6.0), 'W-LANDING', -.62, WEST_GLASS, WEST_SCREEN, 3, (3.02,), check_west),
        ('east', east_v, (70.7, 76.7), 'E-APRON', 80.13, EAST_GLASS, EAST_SCREEN, 8, (3.02, 5.91, 7.43), check_east),
    ]
    for side, expected_v, u_bounds, floor_id, floor_u, glass_ids, screen_ids, count, sections, check in cases:
        try:
            missing = sorted(set((*screen_ids, floor_id)) - meshes.members.keys())
            audit.require(f'{side}_required_saved_meshes', not missing, missing, 'All named entrance pieces exist in Campus_Model.')
            if missing:
                continue
            floor = meshes.tree((floor_id,))
            f = down(floor, floor_u, expected_v, meshes.members[floor_id].bounds[2][1] + .2, 2.)
            if f is None:
                raise ValueError(f'No saved exterior landing surface at {side} independent probe')
            level = elevation(f)
            campus = meshes.tree(meshes.select_region(side))
            supports = meshes.tree(meshes.select_region(side, supports=True))
            screen = screen_test(audit, meshes, side, level, expected_v, u_bounds, glass_ids, screen_ids, count, sections)
            u, v = screen['glass_axis_uv']
            screen['glass_axis_world_xyz'] = frame.world(u, v, level)
            gate = {'saved_landing': f, 'screen': screen}
            gates[side] = gate
            audit.between(f'{side}_screen_v_from_independent_evidence', v, expected_v - 1.45, expected_v + 1.45)
            audit.between(f'{side}_screen_u_from_guide_and_setback', u, *u_bounds)
            gate['through_passage'] = supported_portal(audit, campus, supports, side, level, screen)
            check(audit, meshes, supports, level, gate)
            if side == 'west':
                gate['west_wall_finish_diagnostics'] = west_wall_finish(meshes, gate)
        except (KeyError, RuntimeError, ValueError) as error:
            audit.require(f'{side}_complete_readback', False, repr(error), 'All required measurements run against the saved geometry.')
    return gates


def open_saved(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    root = bpy.data.collections.get('Campus_Model')
    if root is None:
        raise ValueError('Campus_Model is missing from the saved file')
    return root, bpy.context.scene


def old_readback(path, frame):
    root, _ = open_saved(path)
    index = SavedMeshes(root, frame)
    windows = [('west', 'WEST-DOOR-THREE', 39.7, (1.0, 8.0)),
               ('east', 'EAST-SCREEN-EIGHT', 70.9, (77., 85.))]
    result = {}
    for side, key, expected_v, urange in windows:
        if key not in index.members:
            result[side] = {'problem': f'Archive has no {key} mesh.'}
            continue
        lower = index.members[key].bounds[2][0]
        panes = planar_lites(index, (key,), lower + 3., expected_v, 4.4, urange)
        if not panes:
            panes = planar_lites(index, (key,), lower + 2.6, expected_v, 4.4, urange)
        row = {'saved_component_id': key, 'glass_panes': panes}
        if panes:
            u = median([median(pane['glass_face_u']) for pane in panes])
            v = (panes[0]['v_span'][0] + panes[-1]['v_span'][1]) / 2
            row['axis_uv'] = clean((u, v))
            row['axis_world_xy'] = frame.world(u, v, 0.)[:2]
        else:
            row['problem'] = 'No reliable pane groups could be read from the archive.'
        result[side] = row
    return result


def render_reference(scene, out, digest):
    out.mkdir(parents=True, exist_ok=True)
    rendered = {}
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.resolution_percentage = 100
    for key in VIEWS:
        camera = next((obj for obj in scene.objects if obj.type == 'CAMERA' and obj.get('view_id') == key), None)
        if camera is None:
            continue
        camera.hide_set(False)
        scene.camera = camera
        scene.render.resolution_x, scene.render.resolution_y = (1536, 1152)
        output = out / f'{key}.png'
        scene.render.filepath = str(output)
        bpy.ops.render.render(write_still=True)
        rendered[key] = {'file': str(output), 'camera_matrix': [list(row) for row in camera.matrix_world],
                         'lens_mm': camera.data.lens, 'image_sha256': sha256(output), 'saved_blend_sha256': digest}
    return rendered


def main(args):
    blend = args.blend.resolve()
    initial_hash = sha256(blend)
    registration = json.loads(args.registration.read_text(encoding='utf-8'))
    frame = Frame(registration)
    audit = Audit()
    root, scene = open_saved(blend)
    meshes = SavedMeshes(root, frame)
    revision = root.get('design_revision') or scene.get('design_revision')
    audit.require('saved_part_and_frozen_geometry_identity', root.get('part_id') == PART_ID
                  and root.get('geometry_revision') == FROZEN_REVISION,
                  [root.get('part_id'), root.get('geometry_revision')], [PART_ID, FROZEN_REVISION])
    audit.between('blender_m_per_unit', scene.unit_settings.scale_length, .9999, 1.0001)
    audit.require('component_ids_unique_in_entry_regions', not meshes.duplicates, meshes.duplicates, [])
    gates = current_result(audit, meshes, frame, registration)
    renders = {}
    if args.render_dir:
        try:
            renders = render_reference(scene, args.render_dir.resolve(), initial_hash)
            audit.require('requested_review_views_rendered', bool(renders), sorted(renders),
                          'The reopened file provided at least one saved entrance comparison camera.')
        except RuntimeError as error:
            audit.require('requested_review_views_rendered', False, repr(error), 'The saved comparison cameras can render.')
    model_hash = sha256(blend)
    audit.require('saved_file_unchanged_during_readback', initial_hash == model_hash, model_hash, initial_hash)
    old = None
    if args.old_blend:
        old_path = args.old_blend.resolve()
        archived_hash = sha256(old_path)
        rows = old_readback(old_path, frame)
        after = sha256(old_path)
        audit.require('archived_file_unchanged_during_readback', archived_hash == after, after, archived_hash)
        audit.require('both_archived_screens_read_from_geometry', len(rows) == 2
                      and all('axis_uv' in row for row in rows.values()), rows, 'West and east R03 glazing planes and centers were located.')
        old = {'file': str(old_path), 'saved_blend_sha256': archived_hash, 'screens': rows}
        for side, row in rows.items():
            if side in gates and 'axis_uv' in row:
                a, b = row['axis_uv'], gates[side]['screen']['glass_axis_uv']
                row['new_minus_old_delta_uv_m'] = clean((b[0] - a[0], b[1] - a[1]))
    report = {'passed': audit.passed, 'blend': str(blend), 'saved_blend_sha256': initial_hash,
              'design_revision': revision, 'blender_version': bpy.app.version_string,
              'registration_sha256': sha256(args.registration),
              'registration_opening_uv_m': {key: registration['observations'][key]['uv_m'] for key in ('W', 'E')},
              'archive_comparison': old, 'gates': gates, 'checks': audit.checks, 'renders': renders,
              'scope': 'Photo agreement and measurements of saved entry geometry. Architectural metric details are estimates.'}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    failed = [row['id'] for row in audit.checks if not row['passed']]
    print(json.dumps({'passed': audit.passed, 'sha256': initial_hash, 'check_count': len(audit.checks),
                      'failed': failed, 'report': str(args.report)}, ensure_ascii=False), flush=True)
    if failed:
        raise RuntimeError(f'{len(failed)} portal checks failed: {", ".join(failed)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blend', type=Path, required=True)
    parser.add_argument('--old-blend', type=Path)
    parser.add_argument('--registration', type=Path, default=HERE.parent / '取证/外部取证/门位坐标.json')
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--render-dir', type=Path)
    main(parser.parse_args(sys.argv[sys.argv.index('--') + 1:]))
