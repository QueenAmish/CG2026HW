"""Make closed, soil-seated root relief around the four existing Blackstone stems."""

import math
from pathlib import Path
import random
import sys

sys.dont_write_bytecode = True

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
GARDEN = HERE.parent
sys.path[:0] = [str(HERE), str(GARDEN), str(GARDEN / '乔木实景质感'), str(GARDEN / '实体花池')]

from survey_blackstone171 import RECEIPT, SHAPES, read, sha
from reuse_r16_r17 import TOOLS, shared
from tree_forms_r17 import GOLDEN, UP, Wood, Geometry, flat, vascular_map
from tree_materials171 import bark
from planter_stock17 import leaf_color, woody


SOUTH = 'BLACKSTONE_W_S'
NORTH = 'BLACKSTONE_W_N'
H10 = 'R17_CHM_13182'
H12 = 'R17_CHM_13181'
FORM = {SOUTH: 'fig', NORTH: 'fig', H10: 'pale', H12: 'rough'}


class Land:
    def __init__(self, triangles, keys, labels):
        self.keys = keys
        self.labels = labels
        self.tree = BVHTree.FromPolygons(triangles.reshape(-1, 3).tolist(),
                                         np.arange(triangles.shape[0] * 3).reshape(-1, 3).tolist(), all_triangles=True)

    def at(self, xy):
        xyz, normal, index, _ = self.tree.ray_cast((*xy, 24.5), (0., 0., -1.), 8.)
        if xyz is None:
            return None
        src = self.labels[self.keys[index]]
        return {'z': xyz.z, 'normal': tuple(normal), **src}


def approved_land():
    record = read(RECEIPT)
    if sha(SHAPES) != record['geometry_sha256']:
        raise ValueError('Blackstone support and archive receipt differ')
    with np.load(SHAPES, allow_pickle=False) as file:
        surface = Land(file['terrain'], file['faces'], record['terrain_categories'])
        archived = {row['key']: file[row['key']] for row in record['root_segments']}
    return record, surface, archived


class Stem:
    def __init__(self, identity, record, surface):
        self.id = identity
        shape = record['actual_stem_cross_sections'][identity]
        self.row = record['tree_poses'][identity]
        self.origin = Vector(self.row['xyz'])
        self.slices = np.asarray(shape['radii_m'], dtype=float)
        self.levels = shape['level_heights']
        self.base = float(np.nanmedian(self.slices[0]))
        self.surface = surface
        self.seed = random.Random(318007 + sum(map(ord, identity)))
        self.rim_angle = self.seed.uniform(0., math.tau)
        self.support = []

    def radius(self, theta, z):
        normalized = (theta % math.tau) * self.slices.shape[1] / math.tau
        left = int(normalized) % self.slices.shape[1]
        right = (left + 1) % self.slices.shape[1]
        fraction = normalized % 1.
        r = self.slices[:, left] * (1. - fraction) + self.slices[:, right] * fraction
        return float(np.interp(z, self.levels, r))

    def ground(self, local_xy):
        world_xy = self.origin.xy + Vector(local_xy)
        return self.surface.at(tuple(world_xy))


def link_closed(wood, rings, distance, widths):
    sides = len(rings[0])
    first = len(wood.faces)
    offset = .21
    span = max(.15, math.tau * max(widths) * .71)
    arclength = [offset + value * .74 for value in distance]
    wood.face(reversed(rings[0]), smooth=False)
    for a, b in zip(rings, rings[1:]):
        for i in range(sides):
            j = (i + 1) % sides
            wood.face((a[i], a[j], b[j], b[i]))
    wood.face(rings[-1], smooth=False)
    wood.wraps.append((first, sides, arclength, span, .27))


def make_spoke(stem, wood, theta, reach, width, crown, sway):
    """Seat every edge of a convex root section on the measured continuous surface."""
    edge = flat(theta + math.pi / 2.)
    start_radius = stem.radius(theta, crown * .88) * .72
    azimuth = flat(theta)
    target = reach - start_radius
    if target <= .14:
        return None
    points, dist, widths = [], [], []
    profile = ((-1., -.065), (-.92, .17), (-.71, .56), (-.46, .82), (-.19, .96),
               (.06, 1.), (.29, .88), (.54, .74), (.78, .49), (.94, .16),
               (1., -.059), (.53, -.090), (-.14, -.105), (-.67, -.091))
    length_set = (0., .055, .131, .220, .321, .432, .545, .661, .775, .879, .953, 1.)
    for t in length_set:
        centre = azimuth * (start_radius + target * t) + edge * (sway * math.sin(math.pi * t) + sway * .44 * (t**2))
        thickness = width * (.19 + .81 * (1. - t)**.71)
        relief = max(.008, crown * (1. - t) ** 1.34 + (.025 + width * .057) * math.sin(math.pi * t))
        tip_ring = []
        for i, (side, elevation) in enumerate(profile):
            rough = .95 + .07 * math.sin(i * 1.52 + t * 15.) + .035 * math.sin(i * 1.93 - t * 25.)
            xy = centre + edge * (side * thickness * rough)
            hit = stem.ground(xy.xy)
            if hit is None or hit['category'] in ('hard', 'water'):
                tip_ring = []
                break
            z = hit['z'] - stem.origin.z
            top = elevation * relief * rough if elevation > 0. else elevation * min(.42, .36 + thickness)
            tip_ring.append((xy.x, xy.y, z + top))
        if not tip_ring:
            break
        points.append(tip_ring)
        dist.append((centre - azimuth * start_radius).length)
        widths.append(thickness)
    if len(points) < 5:
        return None
    # Buried tapered toes use the last sampled section rather than a vertical cut on the surface.
    if len(points) != len(length_set):
        for offset, factor in ((-3, .88), (-2, .53), (-1, .22)):
            last = []
            for x, y, z in points[offset]:
                support = stem.ground((x, y))
                soil = support['z'] - stem.origin.z
                last.append((x, y, soil + (z - soil) * factor if z > soil else z))
            points[offset] = last
        terminal = np.asarray(points[-1])
        heel = terminal.mean(axis=0)
        local_width = max(.018, widths[-1] * .39)
        p = np.array([heel[0] + azimuth.x * .02, heel[1] + azimuth.y * .02])
        ending = stem.ground(p)
        if ending is not None and ending['category'] == 'soil':
            terminal_ring = [(p[0] + edge.x * a * local_width, p[1] + edge.y * a * local_width,
                              ending['z'] - stem.origin.z + (-.006 + max(0., h) * .018)) for a, h in profile]
            points.append(terminal_ring); widths.append(local_width); dist.append(dist[-1] + .026)
    revision_before = len(wood.verts)
    indices = [[wood.vertex(value) for value in r] for r in points]
    link_closed(wood, indices, dist, widths)
    last = np.array(points[-1]); center = last.mean(axis=0) + np.asarray(stem.origin)
    point_support = stem.surface.at(center[:2])
    stem.support.append({'xy': center[:2].tolist(), 'source_z': None if point_support is None else point_support['z'],
                         'root_tip_world_z': float(center[2]), 'actual_length_m': float(dist[-1]),
                         'spoke_start_vertex': revision_before, 'spoke_end_vertex': len(wood.verts),
                         'root_envelope_span_m': float(np.linalg.norm(last[:, :2].mean(axis=0)))})
    return float(dist[-1])


def make_flare(stem, wood, angles):
    # An enclosed irregular shoulder merges back into the actual trunk, avoiding a visible cuff seam.
    sides = 52
    levels = (-.066, -.016, .057, .15, .28, .47, .56)
    if stem.id in (SOUTH, NORTH):
        levels = (-.086, -.021, .056, .14, .24, .40, .52)
    rings, arclength, widths = [], [], []
    for layer, height in enumerate(levels):
        ring = []
        max_r = 0.
        for i in range(sides):
            theta = i * math.tau / sides
            radial = stem.radius(theta, max(.025, height))
            ridge = max(max(0., math.cos(theta - direction)) ** 13 for direction in angles)
            fade = max(0., 1. - max(0., height + .02) / (levels[-1] * .88)) ** 1.7
            swelling = stem.base * (.12 + .36 * ridge) * fade
            if layer >= len(levels) - 2:
                swelling = -.028 - stem.base * .018
            r = radial + swelling * (.92 + .1 * math.sin(theta * 7 + stem.rim_angle))
            p = flat(theta) * r
            hit = stem.ground(p.xy)
            if hit is None or hit['category'] == 'hard':
                r = radial - .016
                p = flat(theta) * r
                hit = stem.ground(p.xy)
            local_floor = (hit['z'] - stem.origin.z) if hit else 0.
            p.z = (max(-.15, min(.11, local_floor)) * fade) + height
            ring.append(wood.vertex(p))
            max_r = max(max_r, r)
        rings.append(ring)
        widths.append(max_r)
        arclength.append(height - levels[0])
    link_closed(wood, rings, arclength, widths)


def wood_material(tree):
    return bark(FORM[tree], roots=False)


def roped_bark(stem, root_aims):
    timber = shared('living161', TOOLS / 'living161.py')
    shades = [wood_material(stem.id), bark('fig'), bark('scar')]
    obj = timber.Timber(random.Random(stem.seed.randrange(100000)), shades)
    ropes = 18 if stem.id == SOUTH else 7
    feet = []
    for i in range(ropes):
        angle = math.pi + stem.seed.uniform(-1.45, 1.18) + .09 * math.sin(i)
        high = stem.seed.uniform(.79, 2.83) if stem.id == SOUTH else stem.seed.uniform(.54, 1.98)
        if stem.id == SOUTH and i in (2, 5, 9, 11):
            high = stem.seed.uniform(2.14, 2.87)
        light = .083 if i % 6 == 0 else stem.seed.uniform(.019, .050)
        toe = i % 4 != 1
        lowest = .015 if toe else stem.seed.uniform(.13, .56)
        shape = []
        for t in (0., .12, .26, .43, .61, .78, .90, 1.):
            z = high * (1. - t) + lowest * t
            theta = angle + (.18 * math.sin(i * .93 + .9 + t * 6.6) + .092 * t * math.cos(i)) * (t * .66 + .34)
            radius = stem.radius(theta, z) + light * .68 + (.10 if stem.id == SOUTH else .041) * math.sin(t * math.pi) ** 1.1
            if toe:
                radius += .25 * (t**5) if stem.id == SOUTH else .115 * (t**5)
            p = flat(theta) * radius
            p.z = z
            if t >= .90:
                hit = stem.ground(p.xy)
                if hit is None or hit['category'] in ('hard', 'water'):
                    p = flat(theta) * (stem.radius(theta, z) + light * .31)
                    p.z = z
                    hit = stem.ground(p.xy)
                if hit and toe:
                    soil = hit['z'] - stem.origin.z
                    p.z = max(soil + (.023 if t == 1. else .105), p.z + soil * (t**5))
                    if t == 1.:
                        q = stem.origin + p
                        feet.append({'xy': list(q.xy), 'source_z': hit['z'], 'root_tip_world_z': q.z})
            shape.append(p)
        path = timber.curve(shape, 3)
        widths = [light * (.64 + .43 * (i0 / (len(path) - 1)) + .15 * math.sin(i0 * .43 + i)) for i0 in range(len(path))]
        obj.tube(path, widths, 9 if i % 4 == 0 else 7, flute=.17, mat=2 if i % 5 == 0 else 0, aspect=.78, grain=.82)
    return obj.finish(stem.id + ' · 附干根束'), feet


def plant_young(stem, shrub, site, live):
    # Handmade folded broad leaves and the smaller lanceolate blades observed at the stone-rim foot.
    geometry = Geometry()
    materials = [woody(), leaf_color('runner', 'mature'), leaf_color('runner', 'young'),
                 leaf_color('runner', 'old'), leaf_color('strap', 'mature')]
    stems = 4 if shrub == 'epiphyte' else 6
    for j in range(stems):
        vector = flat(stem.seed.uniform(0., math.tau))
        if shrub == 'epiphyte':
            heading = (live + vector * .67 + UP * stem.seed.uniform(-.29, .49)).normalized()
            length = stem.seed.uniform(.049, .158)
        else:
            heading = (vector + UP * stem.seed.uniform(.48, .95)).normalized()
            length = stem.seed.uniform(.073, .225) * (1.15 if stem.id == SOUTH else .89)
        tip = site + heading * length
        mid = site.lerp(tip, .54) + UP * .028
        geometry.tube((site, mid, tip), (.0029, .0021, .0008), 4, stem.seed)
        for k in range(4 if j % 2 else 5):
            t = .29 + .66 * (k + .27) / 5.
            p = site.lerp(tip, t) + UP * (.028 * math.sin(t * math.pi))
            soft = (heading * .55 + UP.cross(vector) * ((-1.)**k * .63) + UP * stem.seed.uniform(-.12, .38)).normalized()
            habit = 4 if shrub == 'margin' and j % 3 == 0 else stem.seed.choice((1, 1, 1, 2, 2, 3))
            size = stem.seed.uniform(.031, .092) * (.78 if shrub == 'epiphyte' else 1.)
            geometry.blade(p, soft, size, size * (.29 if habit == 4 else stem.seed.uniform(.45, .61)), stem.seed,
                           stem.seed.uniform(.31, .74), upper=habit, lower=habit, roll=.55)
    return vascular_map(geometry.mesh(f'{stem.id} · {shrub} · 根际实叶', materials, with_tone=True), geometry)


def ornamental(stem, group, angles):
    checks = []
    if stem.id in (SOUTH, NORTH):
        for j in range(6 if stem.id == SOUTH else 4):
            t = math.pi + stem.seed.uniform(-1.25, 1.02)
            h = stem.seed.uniform(.31, 1.53)
            position = flat(t) * (stem.radius(t, h) - .006) + UP * h
            mesh = plant_young(stem, 'epiphyte', position, flat(t))
            item = bpy.data.objects.new(mesh.name, mesh)
            item.location = stem.origin
            item['r171_blackstone_layer'] = 'stem_epiphyte'
            item['r171_blackstone_tree_id'] = stem.id
            group.objects.link(item)
    for j in range(5 if stem.id == SOUTH else 4 if stem.id == NORTH else 3):
        angle = angles[j % len(angles)] + stem.seed.uniform(.27, .71)
        radius = stem.base + stem.seed.uniform(.24, .59)
        xy = flat(angle) * radius
        land = stem.ground(xy.xy)
        if land is None or land['category'] != 'soil':
            continue
        xy.z = land['z'] - stem.origin.z - .005
        mesh = plant_young(stem, 'margin', xy, flat(angle))
        item = bpy.data.objects.new(mesh.name, mesh)
        item.location = stem.origin
        item['r171_blackstone_layer'] = 'understory'
        item['r171_blackstone_tree_id'] = stem.id
        group.objects.link(item)
        checks.append({'xyz': list(xy + stem.origin), 'support': land['feature']})
    return checks


def stage_tree(group, identity, record, site, archived):
    stem = Stem(identity, record, site)
    wood = Wood()
    old_roots = [row for row in record['root_segments'] if row['tree'] == identity]
    angles = []
    for root in old_roots:
        tip = np.asarray(root['tip'][:2]) - np.asarray(stem.origin.xy)
        if np.linalg.norm(tip) > .15:
            angles.append(math.atan2(tip[1], tip[0]))
    if not angles:
        angles = [stem.rim_angle + GOLDEN * i for i in range(5)]
    if identity == SOUTH:
        lengths = (1.46, 1.33, 1.63, 1.52, 1.32, 1.44)
        for j, theta in enumerate(angles):
            radius = stem.radius(theta, .10)
            make_spoke(stem, wood, theta, max(radius + .28, lengths[j % len(lengths)]),
                       stem.seed.uniform(.21, .38), stem.seed.uniform(.39, .66), stem.seed.uniform(-.18, .24))
    elif identity in (H10, H12):
        for i, theta in enumerate(angles):
            radius = stem.radius(theta, .10)
            make_spoke(stem, wood, theta, radius + stem.seed.uniform(.36, .67),
                       stem.seed.uniform(.096, .168) * (1.15 if identity == H12 else 1.0),
                       stem.seed.uniform(.19, .37), stem.seed.uniform(-.095, .116))
    if identity in (SOUTH, NORTH):
        make_flare(stem, wood, angles)
    layer = bpy.data.objects.new(stem.id + ' · 凸根颈及贴地伏根', wood.bark_mesh(stem.id + ' · 根盘', [wood_material(stem.id)]))
    layer.location = stem.origin
    layer['r171_blackstone_layer'] = 'collar_roots'
    layer['r171_blackstone_tree_id'] = stem.id
    group.objects.link(layer)
    rope_tips = []
    if stem.id in (SOUTH, NORTH):
        mesh, rope_tips = roped_bark(stem, angles)
        ropes = bpy.data.objects.new(mesh.name, mesh)
        ropes.location = stem.origin
        ropes['r171_blackstone_layer'] = 'aerial_roots'
        ropes['r171_blackstone_tree_id'] = stem.id
        group.objects.link(ropes)
    details = ornamental(stem, group, angles)
    return {'xyz': list(stem.origin), 'base_radius_from_actual_mesh_m': stem.base, 'roots': stem.support,
            'aerial_root_tips': rope_tips, 'understory': details, 'root_vertices': len(wood.verts)}
