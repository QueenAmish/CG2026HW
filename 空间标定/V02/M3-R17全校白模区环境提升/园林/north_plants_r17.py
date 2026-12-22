"""Compact reusable pinnate, fan and rooted low-plant meshes for the northern landmarks."""

import ast
from functools import lru_cache
import math
import random
from types import SimpleNamespace

import bpy
from mathutils import Vector
import numpy as np

from reuse_r16_r17 import V02
from tree_forms_r17 import Geometry, small_leaf, vascular_map


UP = Vector((0., 0., 1.))
R152 = V02 / 'M3-R15.2北湖岸线与草地精修'


@lru_cache(maxsize=1)
def original():
    from tree_forms_r17 import along

    path = R152 / 'planting152.py'
    module = ast.parse(path.read_text(encoding='utf-8-sig'), filename=str(path))
    names = {'botanical_mat', 'form_trunk', 'blade_mesh'}
    functions = [p for p in module.body if isinstance(p, ast.FunctionDef) and p.name in names]
    if {f.name for f in functions} != names:
        raise ValueError('The inherited palm geometry recipes have changed')
    inherited = dict(math=math, bpy=bpy, np=np, Vector=Vector, Geometry=Geometry, UP=UP,
                     horizontal=flat, point_on=along)
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(path), 'exec'), inherited)
    return SimpleNamespace(**{key: inherited[key] for key in (*names, 'point_on')})


_palette = None


def palette():
    global _palette
    token = bpy.data.materials.get('R17 北湖 · 灰绿叶痕')
    if token and _palette:
        return _palette
    source = original()
    wood = [source.botanical_mat('棕榈灰绿老茎', (.20, .187, .154), .73),
            source.botanical_mat('黄绿冠轴', (.17, .232, .081), .54, True),
            source.botanical_mat('羽叶主脉', (.119, .193, .046), .56, True),
            source.botanical_mat('宿存叶基', (.161, .117, .068), .78)]
    leaves = []
    for i, colour in enumerate(((.084, .220, .062), (.138, .281, .074), (.180, .183, .078))):
        material = source.botanical_mat('真实羽片', colour, .56 if i < 2 else .67, True)
        tree = material.node_tree
        ops = tree.nodes
        blend = ops.new('ShaderNodeMixShader')
        blend.inputs[0].default_value = (.27, .31, .21)[i]
        transmission = ops.new('ShaderNodeBsdfTranslucent')
        transmission.inputs['Color'].default_value = (*[x * 1.24 for x in colour], 1.)
        tree.links.new(ops.get('Principled BSDF').outputs[0], blend.inputs[1])
        tree.links.new(transmission.outputs[0], blend.inputs[2])
        tree.links.new(blend.outputs[0], ops.get('Material Output').inputs['Surface'])
        leaves.append(material)
    wood[0].name = 'R17 北湖 · 灰绿叶痕'
    for i, mat in enumerate(leaves):
        mat.name = f'R17 北湖 · 实体羽叶 {i}'
    _palette = wood, leaves
    return _palette


def flat(theta):
    return Vector((math.cos(theta), math.sin(theta), 0.))


def pinnate(name, low, tier, variant):
    source = original()
    woods, mats = palette()
    rng = random.Random((64327 if low else 94711) + variant * 1723)
    wood = Geometry()
    if tier == 'near':
        h, head, rad, axis = source.form_trunk(low, rng, wood, woods)
    else:
        h = 2.48 if low else 16.
        head = h * (.39 if low else .785)
        rad = .138 if low else .274
        tilt = flat(rng.uniform(0, math.tau)) * (.15 if low else (.25 + .12 * variant))
        side = UP.cross(tilt)

        def axis(z):
            f = max(0., z / head)
            return UP * z + tilt * f ** 1.23 + side * (.21 * math.sin(f * math.pi))

        shift = head - h * (.11 if low else .23)
        k = np.linspace(-.10, shift, 15 if tier == 'middle' else 8)
        shank = [rad * (1.02 + .29 * math.exp(-s * s / .41) - .13 * max(0, s / shift)) for s in k]
        wood.tube([axis(s) for s in k], shank, 12 if tier == 'middle' else 9, rng, 0, .055)
        b = np.linspace(shift - .02, head + .08, 9 if tier == 'middle' else 5)
        wood.tube([axis(s) for s in b], np.linspace(rad, rad * .62, len(b)), 12, rng, 1, .037)
    radius = 1.72 if low else 4.72
    phase = rng.uniform(0, math.tau)
    detail = {'near': (30 if low else 37, 43 if low else 65, 16),
              'middle': (24 if low else 32, 31 if low else 49, 12),
              'context': (18 if low else 25, 19 if low else 28, 9)}
    frond_n, number, steps = detail[tier]
    frond_n += variant
    leaf_data = []
    distant = Geometry()
    for j in range(frond_n):
        layer = (j + .5) / frond_n
        angle = phase + j * 2.399963 + rng.uniform(-.11, .11)
        along = flat(angle)
        across = UP.cross(along)
        origin = axis(head) + UP * (rad * (1.5 * layer - .83) - radius * .12 * max(0., .56 - layer))
        hanging = layer < .28
        end_z = radius * (-.98 + 1.88 * layer ** 1.12) * rng.uniform(.86, 1.16)
        if low:
            end_z = max(-head * .87, end_z * .80)
        length = radius * rng.uniform(.91, 1.18) * (1. - .52 * layer ** 2.2)
        arch = radius * (.34 + .16 * layer) * rng.uniform(.82, 1.18)
        curve = rng.uniform(-.19, .19) * radius
        t = np.linspace(0, 1, steps)
        knots = [origin + along * (length * u) + across * (curve * (u ** 1.8 - .35 * u))
                 + UP * (arch * math.sin(math.pi * u * .89) + end_z * u) for u in t]
        wood.tube(knots, [rad * (.184 * (1 - u) ** 1.17 + .014) for u in t], 6, rng, 2 if not hanging else 3, .064)
        for k in range(number):
            f = .065 + .918 * (k + .4) / number
            for s in (-1., 1.):
                mark = np.clip(f + rng.uniform(-.007, .007), .012, .998)
                start = source.point_on(knots, mark)
                band = math.sin(math.pi * mark) ** .65
                size = radius * (.054 + .225 * band) * rng.uniform(.88, 1.12) * (1. - .14 * layer)
                width = size * rng.uniform(.074, .128)
                sign = s * (.88 + .22 * math.sin(mark * 9 + j))
                bearing = (along * (.16 + .50 * mark) + across * sign + UP *
                           ((.38 if layer > .61 else .10) - (.36 if hanging else .20) * mark
                           + rng.uniform(-.20, .16))).normalized()
                tone = rng.uniform(.29, .84)
                slot = 2 if j < 2 and rng.random() < .66 else (1 if (j + k // 7) % 5 in (1, 2) else 0)
                if tier != 'context':
                    flex = rng.uniform(.54, .93) * (1.12 if hanging else .94)
                    width *= 1.17 if tier == 'middle' else 1.0
                    leaf_data.append((tuple(start), tuple(bearing), size, width, flex, tone, slot,
                                      rng.uniform(-.63, .66)))
                else:
                    small_leaf(distant, start, bearing, size, width * 1.59, tone, material=slot)
    stem = wood.mesh(name + ' · 环痕老茎与冠轴', woods)
    if tier != 'context':
        leaf = source.blade_mesh(name + ' · 闭合折叠羽片', leaf_data, mats)
    else:
        leaf = vascular_map(distant.mesh(name + ' · 中远立体羽片', mats, with_tone=True), distant)
    return stem, leaf, frond_n


def fan(name, tier, variant):
    woods, mats = palette()
    rng = random.Random(84562 + variant * 817)
    g, f = Geometry(), Geometry()
    near = tier == 'near'
    medium = tier == 'middle'
    count = 13 if near else 10 if medium else 8
    span = 14 if near else 12 if medium else 9
    slope = flat(variant * 2.4 + .33)
    shank = [UP * z + slope * (.13 * t * t) for z, t in [(-.085, 0.), (.28, .1), (.69, .23),
                                                               (1.16, .42), (1.67, .65), (2.25, 1.)]]
    g.tube(shank, [r for r in (.22, .17, .16, .155, .141, .12)], 12, rng, 0, .083)
    for k in range(count):
        angle = variant * .43 + k * 2.399963 + rng.uniform(-.27, .27)
        a = flat(angle)
        b = UP.cross(a)
        origin = shank[-1] + UP * ((k / count - .42) * .28)
        mid = origin + a * rng.uniform(.64, .89) + UP * (k / count * .58 - .22)
        g.tube([origin, origin.lerp(mid, .51) + UP * .10, mid], [.025, .016, .008], 7, rng, 2, .044)
        for i in range(span):
            w = (i / (span - 1) - .5) * 2.
            r = 1.14 * (1 - .40 * abs(w) ** 1.7) * rng.uniform(.81, 1.09)
            d = (a * .71 + b * w * .98 + UP * (.20 - abs(w) * .08 + k / count * .31)).normalized()
            if near:
                f.blade(mid, d, r, .127 - .04 * abs(w), rng, rng.uniform(.32, .68), upper=1, lower=0)
            else:
                small_leaf(f, mid, d, r, .142 - .04 * abs(w), rng.uniform(.37, .69), 1)
    return g.mesh(name + ' · 棕柱与叶柄', woods), vascular_map(f.mesh(name + ' · 分叶折片', mats, with_tone=True), f), count


def palm_library(role, tier):
    collection_name = f'R17 · 北湖标志群落 · {role} · {tier}'
    if col := bpy.data.collections.get(collection_name):
        return col
    col = bpy.data.collections.new(collection_name)
    for i in range(4 if role == 'tall_palm' else 2):
        variant_name = f'R17 · {role} · {tier} · {i:02d}'
        variant = bpy.data.collections.new(variant_name)
        stems, leaves, fronds = fan(variant_name, tier, i) if role == 'fan_palm' else pinnate(variant_name, role == 'low_palm', tier, i)
        variant['r17_palm_fronds'] = fronds
        for mesh in (stems, leaves):
            variant.objects.link(bpy.data.objects.new(mesh.name, mesh))
        obj = bpy.data.objects.new(variant_name, None)
        obj.instance_type = 'COLLECTION'
        obj.instance_collection = variant
        col.objects.link(obj)
    return col


def shore_stock(kind, variant, detailed):
    name = f'R17 北湖 · {kind} · {variant:02d} · ' + ('实叶' if detailed else '连续远层')
    if mesh := bpy.data.meshes.get(name):
        return mesh
    woods, mats = palette()
    g = Geometry()
    rng = random.Random(sum(map(ord, kind)) * 101 + 170735 + 931 * variant)
    stems = {'runners': (7, .084, .25, .112), 'forb': (7, .24, .36, .141),
             'shrub': (9, .41, .49, .127)}
    count, high, extent, leaf = stems[kind]
    if not detailed:
        count -= 2
    phase = rng.uniform(0, math.tau)
    for k in range(count):
        d = flat(phase + k * 2.399963 + rng.uniform(-.33, .33))
        side = UP.cross(d)
        height = high * rng.uniform(.53, 1.42)
        reach = extent * rng.uniform(.57, 1.34)
        base = d * rng.uniform(.0, .027) - UP * .011
        joints = [base + d * (reach * t ** 1.29) + side * (.045 * math.sin(5.4 * t + k) * t)
                  + UP * height * (1.46 * t - .54 * t * t) for t in (0., .23, .45, .71, 1.)]
        g.tube(joints, [.008, .0066, .0043, .0021, .0007], 5, rng, 0, .066)
        n = 6 if detailed else 4
        for j in range(n):
            t = .10 + .90 * (j + .30) / n
            tip = original().point_on(joints, t)
            f = (d * rng.uniform(.23, .58) + side * (rng.uniform(.42, 1.04) * (-1) ** j)
                 + UP * rng.uniform(-.26, .52)).normalized()
            length = leaf * rng.uniform(.66, 1.37)
            width = length * rng.uniform(.36, .51)
            tone = rng.uniform(.29, .74)
            if detailed:
                g.blade(tip, f, length, width, rng, tone, upper=1, lower=2)
            else:
                small_leaf(g, tip, f, length * 1.22, width * 1.22, tone)
    return vascular_map(g.mesh(name, [woods[1], mats[0], mats[1]], with_tone=True), g)
