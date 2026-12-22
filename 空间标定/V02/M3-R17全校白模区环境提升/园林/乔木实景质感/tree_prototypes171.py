"""Build independent, native instance dependencies from the accepted R17 tree families."""

from dataclasses import dataclass
import math
import random

import bpy
from mathutils import Vector

from fig_architecture_r17 import mature_fig
from reuse_r16_r17 import TOOLS, shared
from tree_forms_r17 import GOLDEN, HABITS, UP, Geometry, Wood, along, arc, flat, shoots_on_points
from tree_materials171 import PREFIX, bark, leaf


TIERS = ('near', 'middle', 'context')
FORMS = tuple(form for form in HABITS if not form.startswith('palm'))
VARIANTS = 4
SPRIG_VARIANTS = 5


@dataclass(frozen=True)
class Growth:
    lean: float
    dominance: float
    climb: float
    branching: int
    spread: float
    persistence: float
    leaf_shape: float
    leaves_per_twig: int


GROWTH = {
    'fig_forked': Growth(.14, .38, .30, 4, .96, .78, .58, 8),
    'fig_buttressed': Growth(.12, .34, .34, 4, .96, .83, .54, 8),
    'rounded_broadleaf': Growth(.083, .63, .34, 5, .93, .81, .59, 9),
    'open_canopy': Growth(.105, .55, .27, 4, .97, .61, .48, 7),
    'tall_broadleaf': Growth(.056, .84, .55, 4, .90, .74, .45, 7),
    'small_dappled': Growth(.135, .47, .27, 4, .96, .70, .60, 8),
    'upright_row': Growth(.044, .77, .47, 4, .91, .67, .57, 8),
}


def bank_name(form, tier):
    return PREFIX + f'{form} · {tier} · 共享树组'


def hero_name(identifier):
    return PREFIX + f'{identifier} · 实位个体'


def closed_blade(g, site, axis, length, width, tone, age, profile, rows, rng, uv, aging):
    """Draw both faces, curled margins and an elliptic petiole-to-tip envelope."""
    axis = axis.normalized()
    across = axis.cross(UP)
    if across.length < .08:
        across = axis.cross(Vector((0., 1., 0.)))
    across.normalize()
    normal = across.cross(axis).normalized()
    roll = rng.uniform(-.53, .53)
    across, normal = across * math.cos(roll) + normal * math.sin(roll), normal * math.cos(roll) - across * math.sin(roll)
    arch = rng.uniform(.045, .133)
    bent_tip = rng.uniform(-.20, .045)
    twist = rng.uniform(-.16, .16)
    hook = rng.uniform(-.072, .084)
    half_thick = max(.00019, min(.00065, length * .0041))
    top, underside = [], []
    for t in rows:
        # The exponent controls a broad elliptic tip or the narrow, tapered tall-tree blade.
        swelling = max(.012, math.sin(math.pi * t) ** (.71 + .65 * (1. - profile)))
        swelling *= 1. + (profile - .52) * (.55 - t) * 1.85
        centre = site + axis * (length * t) + normal * (length * (math.sin(t * math.pi) * arch + t ** 3 * bent_tip))
        centre += across * (hook * length * t ** 1.55)
        edge = width * swelling * .5
        curl = edge * (.13 + t * .17)
        mids = (centre - across * edge - normal * (curl + edge * twist),
                centre, centre + across * edge * (.97 + .15 * t) - normal * (curl - edge * twist))
        thickness = half_thick * (.36 + swelling * .64)
        top.append([g.vertex(p + normal * thickness) for p in mids])
        underside.append([g.vertex(p - normal * thickness) for p in mids])
        for ring in (top[-1], underside[-1]):
            uv.extend((idx, u, t) for idx, u in zip(ring, (-1., 0., 1.)))
    first_face = len(g.faces)
    for a, b, c, d in zip(top, top[1:], underside, underside[1:]):
        for j in (0, 1):
            g.face((a[j], a[j + 1], b[j + 1], b[j]), 1, tone)
            g.face((c[j], d[j], d[j + 1], c[j + 1]), 2, tone)
        g.face((c[0], a[0], b[0], d[0]), 2, tone)
        g.face((a[2], c[2], d[2], b[2]), 2, tone)
    for j in (0, 1):
        g.face((underside[0][j], underside[0][j + 1], top[0][j + 1], top[0][j]), 2, tone)
        g.face((top[-1][j], top[-1][j + 1], underside[-1][j + 1], underside[-1][j]), 2, tone)
    aging.extend((i, age) for i in range(first_face, len(g.faces)))


def sprig(form, tier, variant):
    habit = HABITS[form]
    growth = GROWTH[form]
    tag = PREFIX + f'{form} · {tier} · 枝叶 {variant}'
    g = Geometry()
    leaf_rng = random.Random(261077 + variant * 1873 + sum(ord(c) for c in form))
    topology = random.Random(350836 + variant * 6673 + sum(ord(c) for c in form))
    uv, aging = [], []
    rows = {
        'near': (0., .113, .27, .48, .67, .84, 1.),
        'middle': (0., .22, .48, .76, 1.),
        'context': (0., .27, .59, .81, 1.),
    }[tier]
    width = (.80 + variant * .077) * (.94 if form == 'tall_broadleaf' else 1.)
    length = .68 + .043 * variant
    dominant = [Vector((0, 0, 0)), Vector((length * .31, .012, -.021)),
                Vector((length * .67, .031, .018)), Vector((length, .055, .075))]
    g.tube(dominant, [.0095, .0078, .0045, .0018], 5 if tier == 'near' else 4, topology)
    for arm in range(5):
        side = -1 if (variant + arm) % 2 else 1
        base = along(dominant, .13 + arm * .161)
        forward = leaf_rng.uniform(.24, .41)
        fan = width * leaf_rng.uniform(.19, .31) * (.90 if arm > 2 else 1.06)
        tip = base + Vector((forward, side * fan, leaf_rng.uniform(-.100, .133)))
        twig = arc(base, tip, Vector((0, side, 0)), leaf_rng.uniform(-.023, .028), .039, 4)
        g.tube(twig, [.0051, .0037, .0024, .00091], 4, topology)
        tangent = (tip - base).normalized()
        cohort = growth.leaves_per_twig + int(arm < 3)
        for j in range(cohort):
            t = (j + leaf_rng.uniform(.85, 1.19)) / (cohort + .54)
            stalk = along(twig, t)
            outward = Vector((.29, (1 if j % 2 else -1) * leaf_rng.uniform(.57, .95), leaf_rng.uniform(-.65, .37)))
            axis = (tangent * .57 + outward).normalized()
            petiole = leaf_rng.uniform(.0065, .016)
            site = stalk + axis * petiole
            blade_length = habit.leaf_size_m[0] * leaf_rng.uniform(.77, 1.46) * (.91 + .14 * t)
            blade_width = habit.leaf_size_m[1] * leaf_rng.uniform(.78, 1.47)
            tone = min(.98, max(.09, leaf_rng.gauss(.46 + .19 * t, .14)))
            age = leaf_rng.uniform(.04, .65) if leaf_rng.random() > .075 else leaf_rng.uniform(.74, .99)
            if tier != 'context':
                g.tube((stalk, site), (.0011, .00082), 3, topology)
            closed_blade(g, site, axis, blade_length, blade_width, tone, age, growth.leaf_shape, rows, leaf_rng, uv, aging)
    mesh = g.mesh(tag, [bark('stem'), leaf(form), leaf(form, True)], with_tone=True)
    uv_field = mesh.attributes.new('leaf_sheet_162', 'FLOAT_VECTOR', 'POINT')
    vectors = [0.] * (3 * len(g.verts))
    for i, u, v in uv:
        vectors[3 * i:3 * i + 3] = (u, v, 1.)
    uv_field.data.foreach_set('vector', vectors)
    age_field = mesh.attributes.new('r171_leaf_age', 'FLOAT', 'FACE')
    ages = [0.] * len(g.faces)
    for index, age in aging:
        ages[index] = age
    age_field.data.foreach_set('value', ages)
    mesh['r171_leaf_count'] = len(uv) // (6 * len(rows))
    mesh['r171_closed_sections'] = len(rows)
    mesh.update()
    return mesh


def shoot_graph(form, tier):
    label = PREFIX + f'{form} · {tier} · 共享实叶枝'
    existing = bpy.data.node_groups.get(label)
    if existing is not None:
        return existing
    collection = bpy.data.collections.new(label)
    for variant in range(SPRIG_VARIANTS):
        mesh = sprig(form, tier, variant)
        collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
    group = bpy.data.node_groups.new(label, 'GeometryNodeTree')
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nodes, link = group.nodes, group.links.new
    source, destination = nodes.new('NodeGroupInput'), nodes.new('NodeGroupOutput')
    info = nodes.new('GeometryNodeCollectionInfo')
    info.inputs['Collection'].default_value = collection
    info.inputs['Separate Children'].default_value = True
    info.inputs['Reset Children'].default_value = True
    instance = nodes.new('GeometryNodeInstanceOnPoints')
    instance.inputs['Pick Instance'].default_value = True
    link(source.outputs[0], instance.inputs['Points'])
    link(info.outputs['Instances'], instance.inputs['Instance'])
    for attr_name, data_type, pin in (('shoot_variant', 'INT', 'Instance Index'),
                                      ('shoot_scale', 'FLOAT_VECTOR', 'Scale'),
                                      ('shoot_angles', 'FLOAT_VECTOR', 'Rotation')):
        attribute = nodes.new('GeometryNodeInputNamedAttribute')
        attribute.data_type = data_type
        attribute.inputs['Name'].default_value = attr_name
        value = attribute.outputs['Attribute']
        if pin == 'Rotation':
            euler = nodes.new('FunctionNodeEulerToRotation')
            link(value, euler.inputs[0])
            value = euler.outputs[0]
        link(value, instance.inputs[pin])
    link(instance.outputs['Instances'], destination.inputs[0])
    for index, node in enumerate(nodes):
        node.location = ((index % 4) * 225, -(index // 4) * 215)
    return group


def branch_structure(form, tier, variant, size):
    h, radius, dbh, bole = size
    growth = GROWTH[form]
    habit = HABITS[form]
    shape = random.Random(771320 + variant * 11987 + sum(map(ord, form)))
    timber = random.Random(728126 + variant * 3727 + sum(map(ord, form)))
    renewal = random.Random(170849 + variant * 13181 + sum(map(ord, form)))
    near = tier == 'near'
    sides = {'near': 21, 'middle': 13, 'context': 9}[tier]
    old_r16_curve = shared('living161', TOOLS / 'living161.py').curve
    wood = Wood()
    shoots = []
    trunk_heading = shape.uniform(-.87, .87)
    fall = flat(trunk_heading) * h * growth.lean * shape.uniform(.40, .91)
    side = UP.cross(flat(trunk_heading))
    phase = shape.uniform(-math.pi, math.pi)
    dbh *= shape.uniform(.89, 1.14)
    trunk_height = h * (.77 + .163 * growth.dominance) * shape.uniform(.96, 1.035)
    fractions = (0., .010, .033, .068, .109, .17, .25, .34, .45, .56, .67, .78, .89, .96, 1.)
    centres = []
    for fraction in fractions:
        curve = dbh * .48 * math.sin(phase + 7.1 * fraction) * math.sin(math.pi * fraction)
        centre = fall * (fraction ** 1.38) + side * curve
        centre.z = fraction * trunk_height - (.077 if fraction == 0. else 0.)
        centres.append(centre)
    stem_radii = [dbh * val for val in (.66, .596, .56, .522, .498, .48, .435, .395, .352,
                                        .309, .262, .199, .111, .055, .012)]
    wood.tube(centres, stem_radii, sides, timber, ridges=.13 if near else .089)

    def centre_at(z):
        for i, point in enumerate(centres[1:], 1):
            if point.z >= z:
                a = centres[i - 1]
                ratio = (z - a.z) / (point.z - a.z)
                return a.lerp(point, ratio), stem_radii[i - 1] * (1. - ratio) + stem_radii[i] * ratio
        return centres[-1].copy(), stem_radii[-1]

    def crown_point(point, limit=.95):
        angle = math.atan2(point.y, point.x)
        upper_taper = max(.56, 1. - .53 * max(0., (point.z / h - .77) / .27))
        prominence = 1. + .083 * math.cos(angle - trunk_heading) + .061 * math.cos(2. * angle + phase)
        edge = radius * limit * upper_taper * prominence
        reach = math.hypot(point.x, point.y)
        if reach > edge:
            point.x *= edge / reach
            point.y *= edge / reach
        point.z = max(bole + .24, min(h * .977, point.z))
        return point

    def bud(site, direction, bulk=1., rng=shape):
        direction = (direction.normalized() + UP * rng.uniform(-.33, .42)).normalized()
        distance = math.hypot(site.x, site.y)
        envelope = max(.63, min(1.10, (radius * 1.055 - distance) / .77))
        maturity = (1.055 + .020 * variant) if growth.climb < .40 else 1.01
        length = rng.uniform(.84, 1.22) * bulk * envelope * maturity
        angles = direction.to_track_quat('X', 'Z').to_euler()
        shoots.append((site, rng.randrange(SPRIG_VARIANTS), (length, length * rng.uniform(.78, 1.16), length), angles))

    number = habit.main_count + shape.randrange(-1, 2)
    branches_angle = shape.uniform(-math.pi, math.pi)
    for index in range(number):
        rank = index / max(1, number - 1)
        heading = branches_angle + index * GOLDEN + shape.uniform(-.30, .30)
        direction = flat(heading)
        lateral = UP.cross(direction)
        level = min(trunk_height * .94, bole + h * (.027 + rank * (.42 - .13 * growth.climb)) + shape.uniform(-.15, .20))
        root, root_radius = centre_at(level)
        # The first few branches share the crown with the main leader. Opposite shoulders differ by age and exposure.
        size_factor = growth.spread * (1. - (.28 - .13 * growth.climb) * rank) * shape.uniform(.70, 1.07)
        size_factor *= 1. + .15 * math.cos(heading - trunk_heading)
        tip = root * .54 + direction * (radius * size_factor)
        tip.z = level + h * (.09 + growth.climb * .25 + shape.uniform(-.026, .077))
        tip = crown_point(tip)
        centreline = arc(root - direction * root_radius * .059, tip, lateral,
                         radius * shape.uniform(-.12, .14), h * shape.uniform(-.050, .024), 7)
        main = min(root_radius * shape.uniform(.48, .69), dbh * (.308 - rank * .158))
        width = [max(.0038, main * taper) for taper in (1., .86, .69, .51, .37, .24, .096)]
        wood.tube(centreline, width, max(5, sides - 5), timber, ridges=.118 if near else .076)
        for j in range(growth.branching):
            t = .24 + .71 * (j + shape.uniform(.21, .94)) / growth.branching
            fork = along(centreline, t)
            angle = heading + (-1 if j % 2 else 1) * shape.uniform(.41, 1.20)
            arm = flat(angle)
            # Some lateral forks descend at first and turn back toward the open sky.
            end = crown_point(fork + arm * (radius * shape.uniform(.19, .49))
                              + UP * h * shape.uniform(-.018, .112), .974)
            branch = old_r16_curve([fork, fork.lerp(end, .40) - UP * (h * shape.uniform(.006, .019)), end], 2)
            thick = max(.0051, main * (.455 - .22 * t))
            wood.tube(branch, [thick, thick * .79, thick * .57, thick * .34, .003],
                      max(4, sides // 2), timber)
            for k in range(3):
                sprout = along(branch, .24 + .69 * (k + shape.uniform(.16, .89)) / 3.)
                angle2 = angle + (-1 if k % 2 else 1) * shape.uniform(.36, 1.39)
                twig_dir = (flat(angle2) + UP * shape.uniform(-.44, .66)).normalized()
                twig_end = crown_point(sprout + twig_dir * (radius * shape.uniform(.112, .245)), .984)
                if (twig_end - sprout).length < .015:
                    continue
                elbow = sprout.lerp(twig_end, .47) + UP * .029
                wood.tube((sprout, elbow, twig_end), (thick * .33, thick * .19, .0018), 4, timber)
                bud(twig_end, twig_dir, shape.uniform(.84, 1.08))
                if shape.random() < growth.persistence:
                    bud(elbow, (twig_dir + UP * .34), .82)
            bud(end, arm + UP * .19, .89)
            # Renewal at the shaded side of selected shoulders partially closes the upper
            # canopy. The younger outer forks and spaces beneath the crown stay legible.
            frequency = growth.persistence * (.49 + variant * .112)
            if renewal.random() < frequency:
                shoulder = along(branch, renewal.uniform(.30, .61))
                bearing = flat(angle + renewal.choice((-1., 1.)) * renewal.uniform(.62, 1.38))
                renewal_tip = crown_point(shoulder + bearing * radius * renewal.uniform(.093, .208)
                                          + UP * h * renewal.uniform(.037, .089), .968)
                knot = shoulder.lerp(renewal_tip, .44) - UP * .021
                if (renewal_tip - shoulder).length > .032:
                    wood.tube((shoulder, knot, renewal_tip), (thick * .283, thick * .17, .0015), 4, timber)
                    bud(knot, bearing + UP * .25, .81, renewal)
                    bud(renewal_tip, bearing + UP * .56, .94, renewal)
        bud(tip, direction + UP * .25, 1.)

    for j in range(11):
        angle = branches_angle + j * GOLDEN
        shoot_site = centres[-3].lerp(centres[-1], shape.uniform(.01, .91))
        direction = flat(angle)
        end = crown_point(shoot_site + direction * (radius * shape.uniform(.12, .27))
                          + UP * (h * shape.uniform(.035, .147)), .96)
        middle = shoot_site.lerp(end, .49)
        wood.tube((shoot_site, middle, end), (dbh * .041, dbh * .026, .0019), 4, timber)
        bud(middle, direction * .8 + UP * .26, .78)
        bud(end, direction + UP * .31, .91)
    return wood, shoots


def tree(form, tier, variant, name, *, row=None, hero_index=None):
    collection = bpy.data.collections.new(name)
    habit = HABITS[form]
    base_size = (10., 4., .45, habit.lower_crown * 10.)
    size, sector_scales = base_size, None
    if row is not None:
        size = tuple(row[field] for field in ('height_m', 'crown_radius_m', 'diameter_m', 'clear_bole_m'))
        sector_scales = row['crown_sector_scales']
    if form.startswith('fig_'):
        source_variant = 100 + hero_index if row else variant
        seed = 17094 + source_variant * 5123 + sum(map(ord, form)) * 11
        random_source = random.Random(seed)
        inferred_lean = flat(random_source.uniform(0., math.tau)) * (size[0] * habit.lean * random_source.uniform(.47, .90))
        lean = inferred_lean if row is None else Vector((*row['crown_offset_xy_m'], 0.))
        # Retain the accepted old-fig branching and archived individual geometry. The middle
        # wood topology also carries the far crown so row silhouettes agree at the switch.
        actual_tier = 'middle' if tier == 'context' else tier
        wood, terminal = mature_fig(form, actual_tier, *size, seed, lean, sector_scales, individual=row is not None)
        wood.palette = [bark('fig'), bark('rough'), bark('scar')]
        mesh = wood.finish(name + ' · 木质')
        draw = [(p, v, tuple(f * (.87 if tier == 'near' else 1.04) for f in s), r)
                for p, v, s, r in terminal]
    else:
        wood, draw = branch_structure(form, tier, variant, size)
        mesh = wood.bark_mesh(name + ' · 木质', [bark(habit.bark)])
    collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
    limbs = shoots_on_points(name + ' · 枝端实体叶', draw, shoot_graph(form, tier))
    collection.objects.link(limbs)
    collection['r17_form'] = form
    collection['r17_detail'] = tier
    collection['r17_prototype_size_m'] = size
    collection['r171_shoot_count'] = len(draw)
    collection['r171_shoot_anchor_min_m'] = min(p[0].z for p in draw)
    collection['r171_shoot_anchor_max_m'] = max(p[0].z for p in draw)
    collection['r171_wood_vertices'] = len(mesh.vertices)
    return collection


def bank(form, tier):
    label = bank_name(form, tier)
    collection = bpy.data.collections.new(label)
    for variant in range(VARIANTS):
        name = PREFIX + f'{form} · {tier} · {variant:02d}'
        prototype = tree(form, tier, variant, name)
        handle = bpy.data.objects.new(name + ' · 实例', None)
        handle.instance_type = 'COLLECTION'
        handle.instance_collection = prototype
        collection.objects.link(handle)
    collection['r171_form'] = form
    collection['r171_tier'] = tier
    return collection
