"""Ground-cover geometry and a continuous, world-coordinate soil and turf material."""

from pathlib import Path
import math
import random

import bpy
from mathutils import Quaternion, Vector
import numpy as np

from tree_forms_r17 import Geometry
from ecology_r17 import forest_debris, ground_shader, habitat, shade_straps, sward_asset
from garden_instances_r17 import native_view, rebind_view


HERE = Path(__file__).resolve().parent
PALETTES = {
    'mown': ((.033, .079, .017), (.091, .171, .045)),
    'shade': ((.025, .065, .019), (.061, .122, .029)),
    'edge': ((.042, .071, .019), (.115, .159, .024)),
    'wet': ((.026, .070, .017), (.063, .134, .028)),
    'creeper': ((.034, .077, .028), (.077, .164, .060)),
    'litter': ((.058, .023, .010), (.180, .094, .036)),
}


def plant_material(kind, backside=False):
    name = f'R17 · 地被 {kind}' + (' 叶背' if backside else '')
    if mat := bpy.data.materials.get(name):
        return mat
    low, hi = PALETTES[kind]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*(a * .42 + b * .58 for a, b in zip(low, hi)), 1.)
    mat.use_nodes = True
    n, link = mat.node_tree.nodes, mat.node_tree.links.new
    surf = n.get('Principled BSDF')
    surf.inputs['Roughness'].default_value = .82 if kind == 'litter' else .56 if backside else .48
    surf.inputs['Specular IOR Level'].default_value = .27
    tint = n.new('ShaderNodeAttribute')
    tint.attribute_name = 'leaf_tone'
    band = n.new('ShaderNodeValToRGB')
    band.color_ramp.elements[0].color = (*low, 1.)
    band.color_ramp.elements[1].color = (*hi, 1.)
    link(tint.outputs['Fac'], band.inputs[0])
    link(band.outputs[0], surf.inputs['Base Color'])
    if kind != 'litter':
        diffuse = n.new('ShaderNodeBsdfTranslucent')
        diffuse.inputs[0].default_value = (hi[0] * 1.35, hi[1] * 1.22, hi[2], 1.)
        mix = n.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = .14
        link(surf.outputs[0], mix.inputs[1])
        link(diffuse.outputs[0], mix.inputs[2])
        link(mix.outputs[0], n.get('Material Output').inputs['Surface'])
    return mat


def low_leaf(g, start, bend, h, length, width, tone):
    """Narrow leaf with a low rolled centre and separate inner/outer surfaces."""
    side = Vector((-bend.y, bend.x, 0)).normalized()
    wrappers = []
    for t, multiplier in ((0.0, .36), (.27, .96), (.61, .88), (.84, .55), (1., .045)):
        p = start + bend * (length * t ** 1.67) + Vector((0., 0., h * (1.32 * t - .40 * t ** 3.9)))
        w = width * multiplier * .5
        fold = Vector((0, 0, w * .37))
        row = [g.vertex(p + side * w), g.vertex(p + fold), g.vertex(p - side * w),
               g.vertex(p + fold - Vector((0., 0., .0011)))]
        wrappers.append(row)
    for a, b in zip(wrappers, wrappers[1:]):
        for row, mat in (([a[0], a[1], b[1], b[0]], 0), ([a[1], a[2], b[2], b[1]], 0),
                         ([a[0], b[0], b[3], a[3]], 1), ([a[3], b[3], b[2], a[2]], 1)):
            g.face(row, mat, tone)


def ground_plant(kind, index):
    name = f'R17 · {kind} · 地被原型 {index:02d}'
    if mesh := bpy.data.meshes.get(name):
        return mesh
    rng = random.Random(164852 + 9229 * index + sum(map(ord, kind)))
    g = Geometry()
    spec = {
        'mown': (18, .094, (.048, .101), (.003, .007), (.036, .104)),
        'shade': (13, .101, (.101, .224), (.007, .024), (.080, .176)),
        'edge': (12, .115, (.054, .167), (.004, .012), (.041, .128)),
        'wet': (11, .136, (.163, .317), (.008, .021), (.090, .217)),
    }
    if kind in spec:
        count, base_spread, height, width, length = spec[kind]
        for _ in range(count + rng.randint(-3, 3)):
            a = rng.uniform(0., math.tau)
            off = base_spread * rng.random() ** .72
            p = Vector((math.cos(a) * off, math.sin(a) * off * .83, -.009))
            ang = a + rng.uniform(-1.40, 1.40)
            lean = Vector((math.cos(ang), math.sin(ang), 0))
            low_leaf(g, p, lean, rng.uniform(*height), rng.uniform(*length), rng.uniform(*width), rng.uniform(.16, .87))
    elif kind == 'creeper':
        for i in range(16 + index):
            a = i * 2.39996 + rng.uniform(-.21, .24)
            d = Vector((math.cos(a), math.sin(a), 0.0))
            p = d * rng.uniform(.022, .16) + Vector((0, 0, rng.uniform(.021, .079)))
            g.blade(p, d + Vector((0, 0, rng.uniform(-.21, .63))), rng.uniform(.042, .091),
                    rng.uniform(.034, .060), rng, rng.uniform(.17, .84), upper=0, lower=1)
    else:
        for _ in range(7 + index):
            a = rng.uniform(0., math.tau)
            d = Vector((math.cos(a), math.sin(a), rng.uniform(-.13, .09)))
            p = Vector((rng.uniform(-.22, .22), rng.uniform(-.21, .21), rng.uniform(.003, .012)))
            g.blade(p, d, rng.uniform(.042, .107), rng.uniform(.018, .048), rng,
                    rng.uniform(.19, .79), upper=0, lower=1, roll=.16)
    return g.mesh(name, [plant_material(kind), plant_material(kind, True)], with_tone=True)


def ground_library(group_label='R17 · 真实叶片地被原型'):
    if collection := bpy.data.collections.get(group_label):
        return collection
    collection = bpy.data.collections.new(group_label)
    for category, kind in enumerate(PALETTES):
        for index in range(4):
            mesh = ground_plant(kind, index)
            collection.objects.link(bpy.data.objects.new(f'R17 · {category * 4 + index:02d} · {kind}', mesh))
    return collection


def developed_ground_library(field, level):
    token = field.name.split(' · ')[-1]
    name = f'R17 · {token} · 地被层 {level}'
    if collection := bpy.data.collections.get(name):
        return collection
    collection = bpy.data.collections.new(name)
    for category, kind in enumerate(PALETTES):
        for index in range(4):
            if level in ('base', 'fine'):
                mesh = sward_asset(kind, index, level == 'fine', field)
            elif kind in ('shade', 'wet'):
                mesh = shade_straps(kind, index, close=level == 'close')
            else:
                mesh = forest_debris(kind, index)
            name_ = f'R17 · {category * 4 + index:02d} · {token} · {kind} · {level}'
            collection.objects.link(bpy.data.objects.new(name_, mesh))
    return collection


def ground_nodes(view, field=None):
    if field is not None:
        return layered_ground_nodes(view, field)
    name = 'R17 · 地被末端视域实例'
    if group := bpy.data.node_groups.get(name):
        node = group.nodes.get('R17_ACTIVE_VIEW')
        if node:
            rebind_view(group, node, view)
        return group
    group = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    group['r17_detail_mode'] = 'adaptive'
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n, link = group.nodes, group.links.new
    incoming = n.new('NodeGroupInput')
    outgoing = n.new('NodeGroupOutput')
    library = n.new('GeometryNodeCollectionInfo')
    library.inputs['Collection'].default_value = ground_library()
    library.inputs['Separate Children'].default_value = True
    library.inputs['Reset Children'].default_value = True
    inst = n.new('GeometryNodeInstanceOnPoints')
    inst.inputs['Pick Instance'].default_value = True
    link(incoming.outputs[0], inst.inputs['Points'])
    link(library.outputs['Instances'], inst.inputs['Instance'])
    for attr, kind, target in (('ground_kind', 'INT', 'Instance Index'), ('ground_scale', 'FLOAT_VECTOR', 'Scale'),
                               ('ground_rotation', 'FLOAT_VECTOR', 'Rotation')):
        a = n.new('GeometryNodeInputNamedAttribute')
        a.data_type = kind
        a.inputs['Name'].default_value = attr
        value = a.outputs['Attribute']
        if target == 'Rotation':
            conv = n.new('FunctionNodeEulerToRotation')
            link(value, conv.inputs[0])
            value = conv.outputs[0]
        link(value, inst.inputs[target])
    if view is not None:
        camera = native_view(group, view)
        pos = n.new('GeometryNodeInputPosition')
        distance = n.new('ShaderNodeVectorMath')
        distance.operation = 'DISTANCE'
        link(pos.outputs['Position'], distance.inputs[0])
        link(camera.outputs['Location'], distance.inputs[1])
        near = n.new('FunctionNodeCompare')
        near.data_type = 'FLOAT'
        near.operation = 'LESS_THAN'
        near.inputs[1].default_value = 29.
        link(distance.outputs['Value'], near.inputs[0])
        link(near.outputs[0], inst.inputs['Selection'])
    link(inst.outputs['Instances'], outgoing.inputs[0])
    return group


def layered_ground_nodes(view, field):
    token = field.name.split(' · ')[-1]
    name = f'R17 · {token} · 矮茬、密叶与林下丛'
    if group := bpy.data.node_groups.get(name):
        rebind_view(group, group.nodes['R17_ACTIVE_VIEW'], view)
        return group
    group = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    group['r17_detail_mode'] = 'adaptive'
    for direction in ('INPUT', 'OUTPUT'):
        group.interface.new_socket(name='Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    n, link = group.nodes, group.links.new
    data = n.new('NodeGroupInput')
    output = n.new('NodeGroupOutput')
    join = n.new('GeometryNodeJoinGeometry')
    link(join.outputs[0], output.inputs[0])
    camera = native_view(group, view)
    pos = n.new('GeometryNodeInputPosition')
    distance = n.new('ShaderNodeVectorMath')
    distance.operation = 'DISTANCE'
    link(pos.outputs['Position'], distance.inputs[0])
    link(camera.outputs['Location'], distance.inputs[1])

    def attribute(attr, datatype):
        node = n.new('GeometryNodeInputNamedAttribute')
        node.data_type = datatype
        node.inputs['Name'].default_value = attr
        return node.outputs['Attribute']

    asset = attribute('ground_kind', 'INT')
    accent = attribute('ground_accent', 'BOOLEAN')
    raw_scale = attribute('ground_scale', 'FLOAT_VECTOR')
    rotation = n.new('FunctionNodeEulerToRotation')
    link(attribute('ground_rotation', 'FLOAT_VECTOR'), rotation.inputs[0])
    for i, (level, far, near) in enumerate((('base', 34., 19.), ('fine', 14.0, 7.0),
                                            ('middle', 18., 6.0), ('close', 6., 0.))):
        proto = n.new('GeometryNodeCollectionInfo')
        proto.inputs['Collection'].default_value = developed_ground_library(field, level)
        proto.inputs['Separate Children'].default_value = True
        proto.inputs['Reset Children'].default_value = True
        instance = n.new('GeometryNodeInstanceOnPoints')
        instance.inputs['Pick Instance'].default_value = True
        link(data.outputs[0], instance.inputs['Points'])
        link(proto.outputs['Instances'], instance.inputs['Instance'])
        link(asset, instance.inputs['Instance Index'])
        link(rotation.outputs[0], instance.inputs['Rotation'])
        pick = n.new('FunctionNodeCompare')
        pick.data_type = 'FLOAT'
        pick.operation = 'LESS_THAN'
        pick.inputs[1].default_value = far
        link(distance.outputs['Value'], pick.inputs[0])
        selection = pick.outputs[0]
        if level in ('middle', 'close'):
            eligible = n.new('FunctionNodeBooleanMath')
            eligible.operation = 'AND'
            link(selection, eligible.inputs[0])
            link(accent, eligible.inputs[1])
            selection = eligible.outputs[0]
        if level == 'middle':
            away = n.new('FunctionNodeCompare')
            away.data_type = 'FLOAT'
            away.operation = 'GREATER_EQUAL'
            away.inputs[1].default_value = near
            link(distance.outputs['Value'], away.inputs[0])
            eligible = n.new('FunctionNodeBooleanMath')
            eligible.operation = 'AND'
            link(selection, eligible.inputs[0])
            link(away.outputs[0], eligible.inputs[1])
            selection = eligible.outputs[0]
        link(selection, instance.inputs['Selection'])
        if level in ('base', 'fine'):
            shrink = n.new('ShaderNodeMapRange')
            shrink.interpolation_type = 'SMOOTHSTEP'
            shrink.clamp = True
            shrink.inputs['From Min'].default_value = near
            shrink.inputs['From Max'].default_value = far
            shrink.inputs['To Min'].default_value = 1.
            shrink.inputs['To Max'].default_value = .04
            link(distance.outputs['Value'], shrink.inputs['Value'])
            xyz = n.new('ShaderNodeCombineXYZ')
            xyz.inputs[0].default_value = 1.
            xyz.inputs[1].default_value = 1.
            link(shrink.outputs[0], xyz.inputs[2])
            scale = n.new('ShaderNodeVectorMath')
            scale.operation = 'MULTIPLY'
            link(raw_scale, scale.inputs[0])
            link(xyz.outputs[0], scale.inputs[1])
            link(scale.outputs[0], instance.inputs['Scale'])
        else:
            link(raw_scale, instance.inputs['Scale'])
        instance.location = (180, 340 - i * 260)
        link(instance.outputs[0], join.inputs[0])
    return group


def ground_batch(parent, label, data, indices, view, field=None):
    name = 'R17 · ' + label + ' · 草叶和林下地被'
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(data['xyz'][indices].tolist(), [], [])
    scale = data['scale'][indices]
    vectors = np.stack((scale[:, 0], scale[:, 0], scale[:, 1]), axis=-1)
    angles = np.zeros_like(vectors)
    normals = data.get('normal') if field is not None else None
    if normals is not None:
        up = Vector((0., 0., 1.))
        angles = np.asarray([(up.rotation_difference(Vector(normal)) @ Quaternion(up, float(yaw))).to_euler()
                             for normal, yaw in zip(normals[indices], data['rotation_z'][indices])])
    else:
        angles[:, 2] = data['rotation_z'][indices]
    for key, items, kind, storage in [('ground_kind', data['asset'][indices].astype('int32'), 'INT', 'value'),
                                      ('ground_scale', vectors.flatten(), 'FLOAT_VECTOR', 'vector'),
                                      ('ground_rotation', angles.flatten(), 'FLOAT_VECTOR', 'vector')]:
        attr = mesh.attributes.new(key, kind, 'POINT')
        attr.data.foreach_set(storage, items)
    if field is not None:
        category = data['asset'][indices] // 4
        stable = (indices * 18737 + 17107) % 100
        active = ((category == 1) | (category == 3)) & (stable < 16)
        active |= (category >= 4) & (stable < 59)
        mesh.attributes.new('ground_accent', 'BOOLEAN', 'POINT').data.foreach_set('value', active)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj['r17_garden_role'] = 'ground_point_instances'
    obj['r17_district'] = label
    parent.objects.link(obj)
    obj.modifiers.new('按视点保留实叶', 'NODES').node_group = ground_nodes(view, field)
    return obj


def packed_ground_fields(file=HERE / '布局草案/layout_fields.npz', eligibility=None, label='R17 · 地表水分和树荫'):
    if image := bpy.data.images.get(label):
        return image
    with np.load(file) as data:
        channels = np.stack([data['short_grass'], data['shade'], data['moisture'], data['soil']], axis=-1)
        domain = data['area']
        if eligibility is not None:
            domain = domain & eligibility
        channels[~domain] = 0
        h, w = channels.shape[:2]
    image = bpy.data.images.new(label, width=w, height=h, alpha=True, float_buffer=False)
    image.alpha_mode = 'CHANNEL_PACKED'
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(channels[::-1].astype('f4').ravel() / 255.)
    image.pack()
    return image


def continuous_ground_material(base, image, origin, dimensions, label='R17 · 校园土草过渡', field=None):
    name = f'{label} · {base.name}'
    if mat := bpy.data.materials.get(name):
        return mat
    mat = base.copy()
    mat.name = name
    mat.diffuse_color = (.073, .113, .035, 1.)
    mat.use_nodes = True
    n, link = mat.node_tree.nodes, mat.node_tree.links.new
    target = next(x for x in n if x.bl_idname == 'ShaderNodeOutputMaterial')
    prior = target.inputs['Surface'].links[0].from_socket if target.inputs['Surface'].is_linked else None
    if field is None:
        field = habitat(image, origin, dimensions, label)
    surface = n.new('ShaderNodeGroup')
    surface.label = '同场根颈、草茬、腐殖和潮土共享扫描'
    surface.node_tree = ground_shader(field)
    surface.location = (-380, 120)
    if prior is not None:
        mix = n.new('ShaderNodeMixShader')
        link(surface.outputs[1], mix.inputs[0])
        link(prior, mix.inputs[1])
        link(surface.outputs[0], mix.inputs[2])
        link(mix.outputs[0], target.inputs['Surface'])
    else:
        link(surface.outputs[0], target.inputs['Surface'])
    return mat
