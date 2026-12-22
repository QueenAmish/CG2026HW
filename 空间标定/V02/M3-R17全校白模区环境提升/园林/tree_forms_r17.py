"""Editable tree prototypes with explicit wood, curved leaves and instanced shoots."""

from dataclasses import dataclass
import importlib.util
import math
from pathlib import Path
from types import SimpleNamespace
import random
import sys

import bpy
from mathutils import Vector
import numpy as np

from reuse_r16_r17 import leaf_tissue, scanned_bark, shared


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / 'M3-R16.2连片景观精修/随包工具/tree_geometry.py'
SHARED = 'campus_shared_tree_geometry_r17'
if SHARED not in sys.modules:
    spec = importlib.util.spec_from_file_location(SHARED, SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[SHARED] = module
    spec.loader.exec_module(module)
Geometry = sys.modules[SHARED].Geometry
shoots_on_points = sys.modules[SHARED].shoots_on_points
UP = Vector((0.0, 0.0, 1.0))
GOLDEN = math.pi * (3 - math.sqrt(5))
BARK_UV = '肌理沿干轴'


@dataclass(frozen=True)
class Habit:
    bark: str
    leaf: tuple
    leaf_size_m: tuple
    lower_crown: float
    lean: float
    main_count: int
    branching: float
    sparse: float


HABITS = {
    'fig_forked': Habit('fig', (.029, .097, .024), (.117, .041), .30, .16, 11, .78, .80),
    'fig_buttressed': Habit('fig', (.034, .112, .028), (.105, .043), .32, .10, 12, .81, .86),
    'rounded_broadleaf': Habit('rough', (.035, .112, .022), (.139, .052), .38, .075, 11, .77, .93),
    'open_canopy': Habit('rough', (.055, .147, .034), (.100, .036), .43, .10, 9, .68, .59),
    'tall_broadleaf': Habit('pale', (.048, .128, .039), (.136, .028), .56, .055, 9, .55, .61),
    'small_dappled': Habit('fig', (.062, .142, .039), (.120, .049), .33, .13, 9, .77, .72),
    'upright_row': Habit('rough', (.041, .125, .033), (.110, .044), .47, .03, 9, .63, .77),
    'palm_upright': Habit('palm', (.055, .148, .026), (.25, .050), .72, .035, 10, .52, .70),
    'palm_leaning': Habit('palm', (.065, .159, .032), (.22, .046), .66, .155, 9, .52, .70),
}


class Wood(Geometry):
    def __init__(self):
        super().__init__()
        self.wraps = []

    def tube(self, points, radii, sides, rng, slot=0, ridges=.07):
        start = len(self.faces)
        grain = rng.uniform(1.18, 1.67)
        wraps = math.tau * max(radii) * .74 / grain
        if wraps > .70:
            wraps = max(1., round(wraps))
        offset = rng.random() * 1.65
        super().tube(points, radii, sides, rng, slot, ridges)
        arclength = [offset]
        for a, b in zip(points, points[1:]):
            arclength.append(arclength[-1] + (b - a).length / grain)
        self.wraps.append((start, sides, arclength, max(.027, wraps), rng.random()))

    def bark_mesh(self, name, materials):
        mesh = self.mesh(name, materials)
        uv = mesh.uv_layers.new(name=BARK_UV)
        for entry in self.wraps:
            start, sides, lengths = entry[:3]
            span, offset = entry[3:] if len(entry) > 3 else (.72, .12)
            first = mesh.polygons[start]
            last = mesh.polygons[start + 1 + (len(lengths) - 1) * sides]
            for cap in (first, last):
                for j, k in enumerate(cap.loop_indices):
                    a = j * math.tau / sides
                    uv.uv[k].vector = (.3 + .18 * math.cos(a), .3 + .18 * math.sin(a))
            for i, (a, b) in enumerate(zip(lengths, lengths[1:])):
                for j in range(sides):
                    corners = mesh.polygons[start + 1 + i * sides + j].loop_indices
                    x0, x1 = offset + span * j / sides, offset + span * (j + 1) / sides
                    for k, coord in zip(corners, ((x0, a), (x1, a), (x1, b), (x0, b))):
                        uv.uv[k].vector = coord
        return mesh


def bark_material(kind):
    if kind in ('fig', 'rough', 'pale', 'scar'):
        return scanned_bark(kind)
    name = f'R17 · 树皮 {kind}'
    if mat := bpy.data.materials.get(name):
        return mat
    colors = {'fig': ((.064, .055, .041, 1), (.31, .29, .235, 1)),
              'rough': ((.035, .025, .018, 1), (.237, .164, .103, 1)),
              'pale': ((.110, .087, .065, 1), (.52, .49, .402, 1)),
              'palm': ((.061, .049, .036, 1), (.322, .295, .215, 1)),
              'palm_crown': ((.060, .106, .034, 1), (.260, .325, .123, 1)),
              'stem': ((.030, .022, .012, 1), (.17, .145, .083, 1))}
    low, high = colors[kind]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = tuple(low[i] + (high[i] - low[i]) * .33 for i in range(4))
    mat.use_nodes = True
    nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
    surface = nodes.get('Principled BSDF')
    surface.inputs['Roughness'].default_value = .77
    uv = nodes.new('ShaderNodeUVMap')
    uv.uv_map = BARK_UV
    uv.location = (-750, 180)
    stretched = nodes.new('ShaderNodeVectorMath')
    stretched.operation = 'MULTIPLY'
    stretched.inputs[1].default_value = (8.3, 1.9, .9) if kind != 'palm' else (2.2, 36., 1.)
    stretched.location = (-565, 180)
    link(uv.outputs['UV'], stretched.inputs[0])
    grooves = nodes.new('ShaderNodeTexNoise')
    grooves.inputs['Scale'].default_value = 4.3
    grooves.inputs['Detail'].default_value = 4.7
    grooves.inputs['Roughness'].default_value = .67
    grooves.location = (-367, 230)
    link(stretched.outputs['Vector'], grooves.inputs['Vector'])
    base = nodes.new('ShaderNodeValToRGB')
    base.location = (-114, 245)
    base.color_ramp.elements[0].position = .23
    base.color_ramp.elements[0].color = low
    base.color_ramp.elements[1].position = .78
    base.color_ramp.elements[1].color = high
    mid = base.color_ramp.elements.new(.49)
    mid.color = tuple(lo + (hi - lo) * .33 for lo, hi in zip(low, high))
    link(grooves.outputs['Fac'], base.inputs[0])
    grain = base.outputs['Color']
    if kind in ('fig', 'rough', 'pale'):
        position = nodes.new('ShaderNodeNewGeometry')
        position.location = (-755, -180)
        patches = nodes.new('ShaderNodeTexNoise')
        patches.inputs['Scale'].default_value = 1.9 if kind == 'fig' else 2.7
        patches.inputs['Detail'].default_value = 3.4
        patches.location = (-548, -155)
        link(position.outputs['Position'], patches.inputs['Vector'])
        variation = nodes.new('ShaderNodeValToRGB')
        variation.color_ramp.elements[0].color = (.46, .43, .38, 1.)
        variation.color_ramp.elements[1].color = (1., .97, .81, 1.)
        variation.color_ramp.elements[0].position = .24
        variation.color_ramp.elements[1].position = .75
        variation.location = (-335, -165)
        link(patches.outputs['Fac'], variation.inputs[0])
        shading = nodes.new('ShaderNodeMixRGB')
        shading.blend_type = 'MULTIPLY'
        shading.inputs[0].default_value = .63
        shading.location = (-48, 255)
        link(base.outputs['Color'], shading.inputs[1])
        link(variation.outputs['Color'], shading.inputs[2])
        grain = shading.outputs[0]
    link(grain, surface.inputs['Base Color'])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-103, -30)
    bump.inputs['Strength'].default_value = .46
    bump.inputs['Distance'].default_value = .023 if kind in {'rough', 'fig'} else .012
    link(grooves.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs['Normal'], surface.inputs['Normal'])
    surface.location = (140, 188)
    nodes.get('Material Output').location = (470, 188)
    return mat


def leaf_material(form, reverse=False):
    name = f'R17 · 叶 {form}' + (' 叶背' if reverse else '')
    if mat := bpy.data.materials.get(name):
        return mat
    hue = HABITS[form].leaf
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*hue, 1.0)
    mat.use_nodes = True
    n, link = mat.node_tree.nodes, mat.node_tree.links.new
    surface = n.get('Principled BSDF')
    surface.inputs['Roughness'].default_value = .53 if reverse else .42
    surface.inputs['Coat Weight'].default_value = .10 if reverse else .17
    surface.inputs['Coat Roughness'].default_value = .40
    surface.inputs['Specular IOR Level'].default_value = .29
    surface.location = (100, 225)
    attrs = n.new('ShaderNodeAttribute')
    attrs.attribute_name = 'leaf_tone'
    attrs.location = (-640, 230)
    tones = n.new('ShaderNodeValToRGB')
    tones.color_ramp.elements[0].position = .07
    tones.color_ramp.elements[0].color = (hue[0] * .68, hue[1] * .58, hue[2] * .64, 1)
    tones.color_ramp.elements[1].position = .97
    tones.color_ramp.elements[1].color = (hue[0] * 1.86, hue[1] * 1.55, hue[2] * 1.18, 1)
    tones.location = (-390, 230)
    link(attrs.outputs['Fac'], tones.inputs[0])
    link(tones.outputs['Color'], surface.inputs['Base Color'])
    transmitted = n.new('ShaderNodeBsdfTranslucent')
    transmitted.inputs[0].default_value = (hue[0] * 2.45, hue[1] * 1.57, hue[2] * .94, 1)
    transmitted.location = (115, -155)
    mix = n.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .19 if reverse else .12
    mix.location = (415, 210)
    link(surface.outputs[0], mix.inputs[1])
    link(transmitted.outputs[0], mix.inputs[2])
    output = n.get('Material Output')
    output.location = (620, 210)
    link(mix.outputs[0], output.inputs['Surface'])
    leaf_tissue(mat, reverse, tones.outputs['Color'])
    return mat


def flat(bearing):
    return Vector((math.cos(bearing), math.sin(bearing), 0.0))


def arc(a, b, side, sweep, bow, n):
    points = []
    for i in range(n):
        f = i / (n - 1)
        bend = math.sin(math.pi * f)
        points.append(a.lerp(b, f) + side * (sweep * bend) + UP * (bow * bend))
    return points


def along(points, fraction):
    u = max(0., min(fraction, .99999)) * (len(points) - 1)
    i = int(u)
    return points[i].lerp(points[i + 1], u - i)


def small_leaf(g, start, heading, length, width, tone, material=1):
    heading = heading.normalized()
    span = heading.cross(UP)
    if span.length < .08:
        span = heading.cross(Vector((0, 1, 0)))
    span.normalize()
    n = span.cross(heading).normalized()
    bow = start + heading * (length * .48) + n * (length * .13)
    tail = start + heading * length - n * (length * .07)
    p = [g.vertex(v) for v in (start, bow + span * width * .50, bow + n * .006,
                                bow - span * width * .49, tail, bow - n * .002)]
    for a, b, c in ((0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3),
                    (0, 5, 1), (0, 3, 5), (1, 5, 4), (5, 3, 4)):
        g.face((p[a], p[b], p[c]), material, tone)
    if not hasattr(g, 'simple_leaf_sites'):
        g.simple_leaf_sites = []
    g.simple_leaf_sites.append(p)


def vascular_map(mesh, geometry):
    leaves = shared('lamina162')
    registered = leaves.register(mesh)
    simple = getattr(geometry, 'simple_leaf_sites', ())
    if simple:
        a = mesh.attributes.get(leaves.UV) or mesh.attributes.new(leaves.UV, 'FLOAT_VECTOR', 'POINT')
        for ids in simple:
            for i, coord in zip(ids, [(0, 0, 1), (-1, .48, 1), (0, .48, 1), (1, .48, 1), (0, 1, 1), (0, .48, 1)]):
                a.data[i].vector = coord
    mesh['r17_measured_leaf_sections'] = len(simple) + ((registered or {}).get('broad', 0))
    return mesh


def make_sprig(form, tier, variant):
    habit = HABITS[form]
    name = f'R17 · {form} · {tier} · 叶枝 {variant:02d}'
    if mesh := bpy.data.meshes.get(name):
        return mesh
    rng = random.Random(671130 + variant * 7219 + sum(map(ord, form)))
    g = Geometry()
    n, branch_count = {'near': (12, 4), 'middle': (12, 4), 'context': (9, 4)}[tier]
    leaves = (leaf_material(form), leaf_material(form, True))
    spread = 1.0 if tier == 'near' else 1.14 if tier == 'middle' else 1.42
    stem = [Vector((0, 0, 0)), Vector((.24, .043, -.024)), Vector((.54, .051, .028)), Vector((.83, 0, .041))]
    g.tube(stem, [.015, .012, .006, .0023], 5, rng)
    for arm in range(branch_count):
        direction = 1 if arm % 2 else -1
        base = along(stem, .14 + arm * (.65 / branch_count))
        tip = base + Vector((rng.uniform(.26, .56), direction * rng.uniform(.24, .40), rng.uniform(-.14, .18))) * spread
        twig = arc(base, tip, Vector((0, 1, 0)), rng.uniform(-.035, .035), rng.uniform(.03, .08), 4)
        g.tube(twig, [.010, .007, .004, .0014], 4, rng)
        for i in range(n):
            q = along(twig, .10 + (.88 / n) * (i + rng.uniform(.18, .79)))
            sign = -1 if i % 2 else 1
            heading = Vector((rng.uniform(.27, .77), sign * rng.uniform(.37, .89), rng.uniform(-.47, .39)))
            length = habit.leaf_size_m[0] * rng.uniform(.72, 1.33) * spread
            width = habit.leaf_size_m[1] * rng.uniform(.70, 1.28) * spread
            tone = rng.uniform(.23, .82)
            if tier == 'near':
                g.blade(q, heading, length, width, rng, tone, upper=1, lower=2)
            else:
                small_leaf(g, q, heading, length * 1.12, width * 1.08, tone)
    return vascular_map(g.mesh(name, [bark_material('stem'), *leaves], with_tone=True), g)


def dense_sprig(form, variant):
    src = HERE.parents[1] / 'M3-R15.1北湖北门实景修正/evergreen_r151.py'
    clusters = shared('evergreen_r151', src)
    lamina = shared('lamina162')
    name = f'R17 {form} · 实叶冠簇 {variant:02d}'
    if mesh := bpy.data.meshes.get(name):
        return mesh
    leaf_length = HABITS[form].leaf_size_m[0] * (.98 if 'fig' in form else 1.03)
    mats = [bark_material(HABITS[form].bark), leaf_material(form), leaf_material(form, True)]
    mesh = clusters.lobe_mesh(name, SimpleNamespace(leaf_length=leaf_length), variant, mats)
    result = lamina.register(mesh)
    mesh['r17_dense_crown_laminae'] = result['fan'] if result else 0
    mesh['r17_reuse'] = 'R16.2 canopy bank / evergreen_r151 closed leaves'
    return mesh


def shoot_library(form, tier, dense=False):
    label = f'R17 · {form} · {tier} · ' + ('密冠实叶簇原型' if dense else '叶枝原型')
    if group := bpy.data.node_groups.get(label):
        return group
    collection = bpy.data.collections.new(label)
    for variant in range(5):
        mesh = dense_sprig(form, variant) if dense else make_sprig(form, tier, variant)
        collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
    group = bpy.data.node_groups.new(label, 'GeometryNodeTree')
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, link = group.nodes, group.links.new
    input_ = n.new('NodeGroupInput')
    output = n.new('NodeGroupOutput')
    info = n.new('GeometryNodeCollectionInfo')
    info.inputs['Collection'].default_value = collection
    info.inputs['Separate Children'].default_value = True
    info.inputs['Reset Children'].default_value = True
    instance = n.new('GeometryNodeInstanceOnPoints')
    instance.inputs['Pick Instance'].default_value = True
    link(input_.outputs['Geometry'], instance.inputs['Points'])
    link(info.outputs['Instances'], instance.inputs['Instance'])
    for field, datatype, socket in (('shoot_variant', 'INT', 'Instance Index'),
                                    ('shoot_scale', 'FLOAT_VECTOR', 'Scale'),
                                    ('shoot_angles', 'FLOAT_VECTOR', 'Rotation')):
        a = n.new('GeometryNodeInputNamedAttribute')
        a.data_type = datatype
        a.inputs['Name'].default_value = field
        value = a.outputs['Attribute']
        if socket == 'Rotation':
            angle = n.new('FunctionNodeEulerToRotation')
            link(value, angle.inputs[0])
            value = angle.outputs[0]
        link(value, instance.inputs[socket])
    link(instance.outputs['Instances'], output.inputs['Geometry'])
    return group


def far_leaf_mesh(form, label, sprouts):
    source = [make_sprig(form, 'context', i) for i in range(5)]
    contents = Geometry()
    faces = [tuple((tuple(p.vertices), p.material_index, p.use_smooth, m.attributes['leaf_tone'].data[p.index].value)
                   for p in m.polygons) for m in source]
    coords = [tuple(v.co.copy() for v in m.vertices) for m in source]
    leaf_attrs = [np.zeros((len(m.vertices), 3), dtype=np.float32) for m in source]
    for a, m in zip(leaf_attrs, source):
        m.attributes['leaf_sheet_162'].data.foreach_get('vector', a.ravel())
    shaders = []
    for origin, variant, scale, rotation in sprouts:
        start = len(contents.verts)
        orient = rotation.to_matrix()
        for v in coords[variant]:
            contents.vertex(origin + orient @ Vector((v.x * scale[0], v.y * scale[1], v.z * scale[2])))
        for indices, material, smooth, tone in faces[variant]:
            contents.face(tuple(start + i for i in indices), material, tone, smooth)
        shaders.append(leaf_attrs[variant])
    mesh = contents.mesh(label + ' · 低面实体叶枝', list(source[0].materials), with_tone=True)
    uvs = mesh.attributes.new('leaf_sheet_162', 'FLOAT_VECTOR', 'POINT')
    uvs.data.foreach_set('vector', np.concatenate(shaders).ravel())
    return mesh


def palm_geometry(form, tier, h, radius, diameter, seed, lean_vec):
    wood, leaves = Wood(), Geometry()
    rng = random.Random(seed)
    sided = {'near': 17, 'middle': 12, 'context': 8}[tier]
    rings = {'near': 30, 'middle': 15, 'context': 9}[tier]
    fronds = {'near': 17, 'middle': 14, 'context': 11}[tier]
    blades = {'near': 33, 'middle': 22, 'context': 14}[tier]
    top = h * .81
    stem = [lean_vec * (t ** 1.58) + UP * (top * t - .042) for t in (j / rings for j in range(rings + 1))]
    rr = [diameter * (.55 - .15 * j / rings + (.14 if j == 0 else .026 * (j % 2))) for j in range(rings + 1)]
    wood.tube(stem, rr, sided, rng, ridges=.028)
    lip = max(.08, h * .012)
    collar = [stem[-2], stem[-1] + UP * lip, stem[-1] + UP * (h * .051), stem[-1] + UP * (h * .087)]
    wood.tube(collar, [diameter * .42, diameter * .51, diameter * .52, diameter * .42], sided, rng, slot=1)
    for i in range(fronds):
        a = i * GOLDEN + rng.uniform(-.15, .26)
        direction = flat(a)
        side = UP.cross(direction)
        layer = i / max(1, fronds - 1)
        span = radius * rng.uniform(.76, 1.10) * (1.19 - .29 * layer)
        base = collar[-1] + direction * (.30 * diameter) + UP * ((layer - .45) * h * .088)
        path = []
        for j in range(blades + 1):
            u = j / blades
            lift = (.35 + .60 * layer) * radius * math.sin(1.64 * u) - (.71 - .49 * layer) * radius * u ** 3
            path.append(base + direction * (span * u) + UP * lift + side * math.sin(math.pi * u) * span * .15)
        wood.tube(path, [max(.0012, diameter * .081 * (1 - j / blades) ** .8) for j in range(blades + 1)],
                  5, rng, slot=1, ridges=.035)
        for j, p in enumerate(path[2:-2], 2):
            u = j / blades
            blade = radius * (.07 + .21 * max(math.sin(math.pi * u), 0.0) ** .76) * rng.uniform(.83, 1.10)
            width = radius * .030 * (1.10 - .53 * u)
            for sign in (-1, 1):
                v = (direction * (.23 + .39 * u) + side * (sign * .82) - UP * (.46 + .22 * u)).normalized()
                tone = rng.uniform(.34, .76)
                if tier == 'near':
                    leaves.blade(p, v, blade, width, rng, tone, upper=1, lower=2)
                else:
                    small_leaf(leaves, p, v, blade, width * 1.55, tone)
    return wood, leaves


def woody_geometry(form, tier, h, radius, diameter, clear, seed, lean_vec, sector_scales=None):
    rng = random.Random(seed)
    habit = HABITS[form]
    near = tier == 'near'
    sides = {'near': 14, 'middle': 10, 'context': 7}[tier]
    wood = Wood()
    sprouts = []
    angle = rng.uniform(0, math.tau)
    side = UP.cross(flat(angle))
    fig = 'fig' in form
    target = h * (.68 if form == 'fig_buttressed' else .76 if fig else .91)
    fractions = (0, .03, .12, .23, .38, .50, .63, .72, .82, .90, .96, 1)
    trunk = [UP * (target * f - (.05 if not f else 0)) + lean_vec * f ** 1.44
             + side * (diameter * .48 * math.sin(5.7 * f)) for f in fractions]
    trunk_radii = [diameter * (v + (.13 if i == 0 and 'fig' in form else 0))
                   for i, v in enumerate((.68, .54, .50, .46, .41, .36, .29, .24, .18, .11, .057, .015))]
    wood.tube(trunk, trunk_radii, sides + 7 if near else sides, rng, ridges=.19 if fig else .070)
    if near and fig:
        n_cords = 7 if form == 'fig_buttressed' else 4
        for i in range(n_cords):
            direction = flat(angle + i * math.tau / n_cords + rng.uniform(-.17, .21))
            lean = UP.cross(direction)
            levels = rng.uniform(.18, .31) * h
            swollen = []
            for j, f in enumerate((0., .10, .28, .59, .84, 1.)):
                shifted = diameter * (.72 - .40 * f ** .72)
                p = direction * shifted + lean * (diameter * .10 * math.sin(3.0 * f + i))
                p += lean_vec * f * .19 + UP * (levels * f - (.053 if j == 0 else 0))
                swollen.append(p)
            width = diameter * rng.uniform(.092, .161)
            wood.tube(swollen, [width * scale for scale in (1.25, 1.06, .78, .60, .43, .16)], 8, rng, ridges=.21)

    def canopy_trip(p, theta):
        ratio = sector_scales[round(theta * 12 / math.tau) % 12] if sector_scales else 1.
        crown_centre = lean_vec * (.35 + .48 * min(1.0, p.z / h))
        scale = max(.44, 1.0 - .51 * max(0.0, (p.z - .79 * h) / (.23 * h)))
        delta = p - crown_centre
        edge = radius * ratio * scale
        flat_length = math.hypot(delta.x, delta.y)
        if flat_length > edge:
            p -= Vector((delta.x, delta.y, 0)) * (1 - edge / flat_length)
        p.z = min(h * .986, max(clear + .12, p.z))
        return p

    def shoot(base, v, magnification=1.0):
        q = (v + UP * rng.uniform(-.43, .37)).normalized()
        size = rng.uniform(.89, 1.38) * magnification
        sprouts.append((base, rng.randrange(5), (size, size * rng.uniform(.81, 1.28), size), q.to_track_quat('X', 'Z').to_euler()))

    n = habit.main_count + rng.randrange(-1, 2) - int(tier == 'context') * 3
    for i in range(n):
        rank = i / max(1, n - 1)
        theta = angle + i * GOLDEN + rng.uniform(-.21, .27)
        bearing = flat(theta)
        lateral = UP.cross(bearing)
        lower = max(habit.lower_crown - .05, clear / h - .023)
        attachment = min(.81, lower + rank * (.40 - .18 * lower) + rng.uniform(-.016, .021))
        j = next(k for k, f in enumerate(fractions[1:]) if f >= attachment)
        f = (attachment - fractions[j]) / (fractions[j+1] - fractions[j])
        base = trunk[j].lerp(trunk[j + 1], f) - bearing * diameter * .03
        branch_rank = habit.branching * rng.uniform(.74, 1.11) * (1.0 - .32 * rank)
        branch_tip = bearing * (radius * branch_rank) + lean_vec * (.44 + .19 * rank)
        if fig:
            branch_tip.z = h * (.58 + .31 * rank + rng.uniform(-.089, .083))
            if i < 3:
                branch_tip.z = h * rng.uniform(.70, .84)
                branch_tip += bearing * radius * rng.uniform(.12, .28)
        else:
            branch_tip.z = h * (.57 + .31 * rank + rng.uniform(-.066, .08))
        if form == 'tall_broadleaf':
            branch_tip.z += h * .10
        branch_tip = canopy_trip(branch_tip, theta)
        centreline = arc(base, branch_tip, lateral, rng.uniform(-.15, .18) * radius,
                         rng.uniform(-.063, .023) * h, 7 if near else 5)
        b = diameter * (.31 - .21 * rank) * rng.uniform(.83, 1.17)
        wood.tube(centreline, [max(.007, b * (1 - k / (len(centreline) + .08)) ** 1.3)
                              for k in range(len(centreline))], max(5, sides - 4), rng)
        n_side = 6 if near else 5 if tier == 'middle' else 3
        for k in range(n_side):
            span = .24 + .74 * (k + rng.uniform(.2, .88)) / n_side
            fork = along(centreline, span)
            rotation = theta + (-1 if k % 2 else 1) * rng.uniform(.43, 1.17)
            way = flat(rotation)
            end = canopy_trip(fork + way * (radius * rng.uniform(.28, .57))
                              + UP * (h * rng.uniform(-.027, .103)), rotation)
            second = arc(fork, end, UP.cross(way), rng.uniform(-.12, .10), h * .015, 5)
            thick = max(.008, b * (.44 - .22 * span))
            if (end - fork).length > .04:
                wood.tube(second, [thick, thick * .77, thick * .59, thick * .39, .003], max(4, sides - 7), rng)
            else:
                continue
            turns = 5 if near else 4 if tier == 'middle' else 2
            for s in range(turns):
                t = .20 + .79 * (s + rng.uniform(.11, .91)) / turns
                k0 = along(second, t)
                psi = rotation + (-1 if s % 2 else 1) * rng.uniform(.62, 1.39)
                twig_axis = (flat(psi) + UP * rng.uniform(-.35, .82)).normalized()
                k1 = canopy_trip(k0 + twig_axis * (radius * rng.uniform(.095, .34)), psi)
                if (k1 - k0).length > .035:
                    wood.tube([k0, k0.lerp(k1, .54) + UP * .024, k1], [thick * .37, thick * .25, .0015], 4, rng)
                shoot(k0, twig_axis, .86 + habit.sparse * .30)
                shoot(k1, twig_axis, .93 + habit.sparse * .41)
                if near and rng.random() < habit.sparse:
                    shoot(k1.lerp(k0, .40), twig_axis.cross(UP), .85 + habit.sparse * .23)
                if tier != 'context' and s in (1, 3) and rng.random() < habit.sparse:
                    spread = rng.uniform(.09, .15) * radius
                    direction = flat(psi + 1.2)
                    twig_offset = direction * spread + UP * (spread * .51)
                    side_tip = canopy_trip(k1 + twig_offset, psi + 1.2)
                    if (side_tip - k1).length > .035:
                        wood.tube([k1, k1.lerp(side_tip, .56), side_tip], [thick * .16, thick * .08, .0012], 4, rng)
                        shoot(side_tip, twig_offset, 1.15)
        shoot(branch_tip, bearing, 1.03)
        if near and 'fig' in form and i < 5:
            for _ in range(1 + int(form == 'fig_buttressed')):
                root = along(centreline, rng.uniform(.44, .80))
                e = root - UP * min(root.z - 1.3, h * rng.uniform(.079, .24)) + lateral * diameter * .16
                suspended = arc(root, e, lateral, diameter * .082, .0, 5)
                root_radius = diameter * rng.uniform(.014, .030)
                wood.tube(suspended, [root_radius * v for v in (1., .77, .62, .39, .19)], 5, rng)

    for n in range(12 if near else 6):
        tip = along(trunk[-6:], rng.uniform(.42, .95))
        heading = flat(angle + GOLDEN * n)
        rising = rng.uniform(.08, .24) * h if fig else rng.uniform(.025, .077) * h
        edge = canopy_trip(tip + heading * (radius * rng.uniform(.13, .42)) + UP * rising, angle + GOLDEN * n)
        d = (edge - tip).length
        if d > .025:
            wood.tube([tip, tip.lerp(edge, .5), edge], [diameter * .042, diameter * .027, .0025], 5, rng)
        shoot(edge, heading, 1.05 if fig else .92)
    return wood, sprouts


def prototype(form, tier, variant, shoots=None, *, size=None, sector_scales=None, lean=None):
    """Create a dependency collection. Size values are H, crown radius, DBH and clear stem in metres."""
    habit = HABITS[form]
    seed = 17094 + variant * 5123 + sum(map(ord, form)) * 11
    r = random.Random(seed)
    h, radius, diameter, clear = size or (10.0, 4.0, .45 if not form.startswith('palm') else .36, habit.lower_crown * 10)
    lean_vec = (flat(r.uniform(0., math.tau)) * (h * habit.lean * r.uniform(.47, .90))
                if lean is None else Vector((*lean, 0)))
    label = f'R17 · {form} · {tier} · {variant:02d}'
    if collection := bpy.data.collections.get(label):
        return collection
    collection = bpy.data.collections.new(label)
    if form.startswith('palm'):
        wood, fronds = palm_geometry(form, tier, h, radius, diameter, seed, lean_vec)
        mesh = vascular_map(fronds.mesh(label + ' · 羽片', [bark_material('palm'), leaf_material(form), leaf_material(form, True)], with_tone=True), fronds)
        collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
    else:
        if 'fig' in form:
            from fig_architecture_r17 import mature_fig
            wood, specks = mature_fig(form, tier, h, radius, diameter, clear, seed, lean_vec,
                                      sector_scales, individual=size is not None)
        else:
            wood, specks = woody_geometry(form, tier, h, radius, diameter, clear, seed, lean_vec, sector_scales)
        if tier == 'context':
            leaves = far_leaf_mesh(form, label, specks)
            collection.objects.link(bpy.data.objects.new(leaves.name, leaves))
        else:
            if shoots is None:
                shoots = shoot_library(form, tier)
            collection.objects.link(shoots_on_points(label + ' · 末端实叶', specks, shoots))
            if tier == 'near' or 'fig' in form or form == 'rounded_broadleaf':
                typed = random.Random(seed ^ 41733)
                individual = size is not None and 'fig' in form
                fraction = (.74 if individual else .40 if tier == 'near' else .42)
                clumps = []
                for i, (anchor, variant, proportions, rotation) in enumerate(specks):
                    if i % 2 and typed.random() > fraction:
                        continue
                    if tier == 'middle' and typed.random() > .70:
                        continue
                    factor = typed.uniform(.76, 1.04) * (1.07 if individual else 1.)
                    shift = Vector((0., 0., typed.uniform(-.17, .18)))
                    clumps.append((anchor + shift, variant,
                                   tuple(a * factor for a in proportions), rotation))
                bank = shoot_library(form, tier, dense=True)
                collection.objects.link(shoots_on_points(label + ' · 叠枝密冠', clumps, bank))
    materials = [bark_material(habit.bark)]
    if form.startswith('palm'):
        materials.append(bark_material('palm_crown'))
    maker = wood.bark_mesh if isinstance(wood, Wood) else None
    mesh = maker(label + ' · 干枝木质', materials) if maker else wood.finish(label + ' · 干枝木质')
    trunk = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(trunk)
    collection['r17_form'] = form
    collection['r17_detail'] = tier
    collection['r17_prototype_size_m'] = [h, radius, diameter, clear]
    return collection
