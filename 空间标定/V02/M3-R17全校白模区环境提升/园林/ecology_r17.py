"""R16.2 soil scans and physical grass tissue driven by the R17 habitat field."""

import bpy
from mathutils import Vector

from reuse_r16_r17 import shared


def habitat(image, origin, dimensions, label):
    name = f'R17 · 林荫土壤与草叶 · {label}'
    if existing := bpy.data.node_groups.get(name):
        return existing
    e = shared('earth162')
    g = e.group(name, [('草叶色', 'NodeSocketColor'), ('露土', 'NodeSocketFloat'), ('湿度', 'NodeSocketFloat'),
                       ('荫蔽', 'NodeSocketFloat'), ('地被区域', 'NodeSocketFloat'), ('草缘', 'NodeSocketFloat'),
                       ('短草生长', 'NodeSocketFloat')])
    p = e.pos(g)
    uv = e.vector(g, 'MULTIPLY', e.vector(g, 'SUBTRACT', p, (*origin, 0.0)),
                  (1 / dimensions[0], 1 / dimensions[1], 0.))
    tile = e.create(g, 'ShaderNodeTexImage', 'R17 草量、冠荫、水分与露土')
    tile.image = image
    tile.extension = 'CLIP'
    e.assign(g, tile.inputs['Vector'], uv)
    grass, shade, wet = e.rgb(g, tile.outputs['Color'])
    soil = tile.outputs['Alpha']
    region = e.scalar(g, 'GREATER_THAN', wet, .055)
    coarse = e.noise(g, p, 1.83, 3.9)
    intermediate = e.noise(g, p, 7.6, 3.17)
    grains = e.noise(g, p, 25.8, 2.5)
    patch = e.plus(g, e.rv(g, soil, 1.16, -.16),
                   e.plus(g, e.rv(g, coarse, .41, -.205), e.rv(g, intermediate, .34, -.17)))
    expose = e.fade(g, patch, .21, .83)
    mottled = e.fade(g, e.plus(g, coarse, e.rv(g, grass, .49, -.14)), .19, .93)
    sun = e.mix(g, mottled, (.061, .128, .018, 1.), (.225, .273, .074, 1.))
    shadow = e.mix(g, mottled, (.026, .078, .014, 1.), (.101, .159, .032, 1.))
    shoot = e.mix(g, e.rv(g, shade, .94), sun, shadow)
    inoc = e.mix(g, e.rv(g, wet, .43), shoot, (.071, .163, .039, 1.))
    leaf = e.scale(g, inoc, e.rv(g, grains, .29, .83))
    edge = e.fade(g, e.plus(g, e.rv(g, soil, .62), e.rv(g, intermediate, .34)), .56, .92)
    growth = e.clamp(g, e.plus(g, e.rv(g, expose, -.82, 1.), e.rv(g, edge, -.17)))
    output = e.create(g, 'NodeGroupOutput')
    for sock, val in zip(output.inputs, (leaf, expose, wet, shade, region, edge, growth)):
        e.assign(g, sock, val)
    e.tidy(g)
    return g


def use_r17_field(tree, habitat_group):
    for node in tree.nodes:
        if node.type == 'GROUP' and node.node_tree and node.node_tree.name.startswith('R162 · 林荫土壤与草叶共用'):
            node.node_tree = habitat_group


def ground_shader(habitat_group):
    name = habitat_group.name.replace('林荫土壤与草叶', 'CC0 土、腐叶与草底')
    if group := bpy.data.node_groups.get(name):
        return group
    native = shared('earth162').soil()
    group = native.copy()
    group.name = name
    group['r17_reuse'] = 'R16.2 / earth162 scan graph with R17 world-space canopy and soil'
    use_r17_field(group, habitat_group)
    return group


def authored_soil_habitat(field, kind):
    name = field.name + (' · 实体缓岸' if kind == 'bank' else ' · 校道草坡')
    if group := bpy.data.node_groups.get(name):
        return group
    e = shared('earth162')
    outputs = [('草叶色', 'NodeSocketColor'), ('露土', 'NodeSocketFloat'), ('湿度', 'NodeSocketFloat'),
               ('荫蔽', 'NodeSocketFloat'), ('地被区域', 'NodeSocketFloat'), ('草缘', 'NodeSocketFloat'),
               ('短草生长', 'NodeSocketFloat')]
    group = e.group(name, outputs)
    base = e.create(group, 'ShaderNodeGroup', '继承同坐标树荫和原草缘')
    base.node_tree = field
    out = e.create(group, 'NodeGroupOutput')
    dry = e.noise(group, e.pos(group), 4.62, 3.1)
    if kind == 'bank':
        fallback = ((.043, .103, .031, 1.), .72, .69, .38, 1., .68, .24)
    else:
        fallback = ((.074, .155, .032, 1.), .34, .39, .37, 1., .32, .62)
    e.assign(group, out.inputs[0], e.mix(group, base.outputs[4], fallback[0], base.outputs[0]))
    for ix in (1, 2, 3, 5, 6):
        fac = e.rv(group, base.outputs[4], -.98, 1)
        low = e.rv(group, dry, .20 if ix != 2 else .11, fallback[ix] - .07)
        value = e.plus(group, e.times(group, fac, low), e.times(group, base.outputs[4], base.outputs[ix]))
        if kind == 'bank' and ix == 2:
            value = e.scalar(group, 'MAXIMUM', value, .63)
        if kind == 'bank' and ix == 1:
            value = e.scalar(group, 'MAXIMUM', value, .54)
        e.assign(group, out.inputs[ix], value)
    out.inputs[4].default_value = 1.
    e.tidy(group)
    return group


def sward_asset(habit, variant, detail, habitat_group):
    sward = shared('sward162')
    field_name = habitat_group.name.split(' · ')[-1]
    kind = {'mown': 0, 'shade': 2, 'edge': 4, 'wet': 3, 'creeper': 1, 'litter': 5}[habit]
    name = f'R17 · {field_name} · {habit} · 矮茬 {variant:02d}-{int(detail)}'
    if mesh := bpy.data.meshes.get(name):
        return mesh
    mats = []
    for i in range(len(sward.TYPES)):
        material_name = f'R17 · {field_name} · 矮茬材质 {i:02d}'
        if material := bpy.data.materials.get(material_name):
            mats.append(material)
            continue
        material = sward.grass_material(i)
        material.name = material_name
        use_r17_field(material.node_tree, habitat_group)
        material['r17_reuse'] = 'R16.2 / sward162 leaf-age-and-clump material'
        mats.append(material)
    size = {'mown': .215, 'shade': .200, 'edge': .190, 'wet': .192, 'creeper': .182, 'litter': .162}[habit]
    mesh = sward.mesh_kernel('D', size, kind, variant, int(detail), mats)
    mesh.name = name
    mesh['radius_m'] = size
    mesh['r17_reuse'] = 'R16.2 / sward162 bent real blades'
    return mesh


def forest_debris(habit, variant):
    name = f'R17 · {habit} · 丛缘与落物 {variant:02d}'
    if mesh := bpy.data.meshes.get(name):
        return mesh
    duff = shared('duff162')
    import random
    mats = duff.palette()
    chooser = random.Random(170441 + 328 * variant + sum(map(ord, habit)))
    if habit == 'litter':
        number = 3
    elif habit == 'creeper':
        number = 1 if variant % 2 else 0
    else:
        number = 2
    pieces = duff.pieces(number, chooser, mats)
    mesh = pieces.mesh(name, mats, with_tone=True)
    mesh['r17_reuse'] = 'R16.2 / duff162 rolled litter, stems and crumbs'
    return mesh


def shade_straps(kind, variant, close):
    """Use R16.2 vein and edge reconstruction on R17 strap-leaf crowns."""
    import random
    import math
    rng = random.Random(172992 + 636 * variant + sum(map(ord, kind)))
    vascular = shared('vascular162')
    material_name = 'R17 · 林下弧垂实叶与干尖'
    material = bpy.data.materials.get(material_name)
    if material is None:
        material = vascular.material()
        material.name = material_name
    name = f'R17 · {kind} · 卷缘纵脉 {variant:02d}-{int(close)}'
    if mesh := bpy.data.meshes.get(name):
        return mesh
    pts, polys, observed = [], [], []
    for blade in range(29 + variant * 4):
        angle = blade * 2.399963 + rng.uniform(-.38, .34)
        direction = Vector((math.cos(angle), math.sin(angle), 0))
        side = Vector((-direction.y, direction.x, 0))
        start = direction * rng.uniform(.004, .056) - Vector((0, 0, .014))
        stem = rng.uniform(.148, .339) * (1.18 if kind == 'wet' else 1.)
        height = stem * rng.uniform(.73, 1.15)
        length = stem * rng.uniform(.59, 1.14)
        sag = rng.uniform(.69, 1.16)
        twist = rng.uniform(-.61, .67)
        width = rng.uniform(.0048, .0119)
        dry = rng.random() < .081
        anchor = len(pts)
        for step, f in enumerate((0., .19, .40, .63, .83, 1.)):
            bias = side * (twist * .031 * f)
            p = start + direction * (length * f ** 1.64) + bias + Vector((0., 0., height * (1.61 * f - sag * f * f)))
            breadth = (side * math.cos(twist * f) + Vector((0, 0, math.sin(twist * f)))) * width * (1 - .978 * f ** 3)
            pts.extend([p - breadth, p + Vector((0, 0, .0014)), p + breadth])
            if step:
                k = anchor + 3 * (step - 1)
                polys.extend([(k, k + 3, k + 4, k + 1), (k + 1, k + 4, k + 5, k + 2)])
                observed.extend([3 if dry else 1, 3 if dry else 2])
    tmp = bpy.data.meshes.new('R17 · 六截面真实带状叶')
    tmp.from_pydata(pts, [], polys)
    for _ in range(4):
        tmp.materials.append(material)
    tmp.polygons.foreach_set('material_index', observed)
    donor = bpy.data.objects.new('R17 · 临时叶坯', tmp)
    mesh, count = vascular.rebuild(donor, material, variant, close)
    mesh.name = name
    mesh['r17_leaf_count'] = count
    mesh['r17_reuse'] = 'R16.2 / vascular162 Hermite sections and real leaf margins'
    bpy.data.objects.remove(donor)
    bpy.data.meshes.remove(tmp)
    return mesh
