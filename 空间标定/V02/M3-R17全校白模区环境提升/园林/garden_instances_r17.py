"""Camera-dependent tree batches. All tiers are editable dependency collections."""

from collections import defaultdict
import hashlib
import math
import random

import bpy
from mathutils import Vector
import numpy as np

from tree_forms_r17 import HABITS, Wood, bark_material, prototype
from reuse_r16_r17 import TOOLS, shared


VARIANT_COUNT = 4


def seed_for(key):
    return int.from_bytes(hashlib.blake2s(key.encode('utf-8'), digest_size=4).digest(), 'little')


def variant_collection(form, detail):
    name = f'R17 · {form} · {detail} · 树组'
    if col := bpy.data.collections.get(name):
        return col
    col = bpy.data.collections.new(name)
    for j in range(VARIANT_COUNT):
        row = bpy.data.objects.new(f'{name} {j:02d}', None)
        row.instance_type = 'COLLECTION'
        row.instance_collection = prototype(form, detail, j)
        col.objects.link(row)
    return col


def link_attribute(group, attr, type, target):
    n, link = group.nodes, group.links.new
    node = n.new('GeometryNodeInputNamedAttribute')
    node.data_type = type
    node.inputs['Name'].default_value = attr
    value = node.outputs['Attribute']
    if attr == 'plant_rotation':
        r = n.new('FunctionNodeEulerToRotation')
        link(value, r.inputs[0])
        value = r.outputs[0]
    for socket in target:
        link(value, socket)


def rebind_view(group, node, view):
    node.inputs['Object'].default_value = view
    if view is not None and view.type == 'CAMERA':
        if not node.inputs['Object'].is_linked:
            active = group.nodes.new('GeometryNodeInputActiveCamera')
            active.label = '随保存场景的当前相机切换'
            group.links.new(active.outputs[0], node.inputs['Object'])
        group['r17_lod_source'] = 'native_active_camera'
    elif not node.inputs['Object'].is_linked:
        group['r17_lod_source'] = 'explicit_view_anchor'


def native_view(group, view):
    """Bind the saved scene camera in Blender itself and keep an explicit test/edit fallback."""
    node = group.nodes.new('GeometryNodeObjectInfo')
    node.name = 'R17_ACTIVE_VIEW'
    node.transform_space = 'RELATIVE'
    rebind_view(group, node, view)
    return node


def distance_lod(form, camera, detail='adaptive'):
    name = f'R17 · {form} · {detail} · 视点树木层次'
    if group := bpy.data.node_groups.get(name):
        node = group.nodes.get('R17_ACTIVE_VIEW')
        if node is not None:
            rebind_view(group, node, camera)
        return group
    group = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    group['r17_detail_mode'] = detail
    group.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    nodes, link = group.nodes, group.links.new
    source = nodes.new('NodeGroupInput')
    target = nodes.new('NodeGroupOutput')
    joined = nodes.new('GeometryNodeJoinGeometry')
    source.location = (-800, 440)
    target.location = (760, 438)
    joined.location = (550, 438)
    link(joined.outputs['Geometry'], target.inputs['Geometry'])
    masks = {}
    if detail == 'adaptive':
        near_limit, middle_limit = (26.0, 83.0)
        view = native_view(group, camera)
        view.location = (-792, -120)
        position = nodes.new('GeometryNodeInputPosition')
        position.location = (-792, -25)
        distance = nodes.new('ShaderNodeVectorMath')
        distance.operation = 'DISTANCE'
        distance.location = (-570, -55)
        link(position.outputs['Position'], distance.inputs[0])
        link(view.outputs['Location'], distance.inputs[1])
        stagger = nodes.new('GeometryNodeInputNamedAttribute')
        stagger.data_type = 'FLOAT'
        stagger.inputs['Name'].default_value = 'plant_lod_bias'
        measured = nodes.new('ShaderNodeMath')
        measured.operation = 'ADD'
        link(distance.outputs['Value'], measured.inputs[0])
        link(stagger.outputs['Attribute'], measured.inputs[1])
        comparisons = []
        for i, (op, cutoff) in enumerate([('LESS_THAN', near_limit), ('LESS_THAN', middle_limit),
                                          ('GREATER_EQUAL', near_limit), ('GREATER_EQUAL', middle_limit)]):
            c = nodes.new('FunctionNodeCompare')
            c.data_type = 'FLOAT'
            c.operation = op
            c.inputs[1].default_value = cutoff
            c.location = (-350, -135 - 112 * i)
            link(measured.outputs[0], c.inputs[0])
            comparisons.append(c.outputs['Result'])
        intersection = nodes.new('FunctionNodeBooleanMath')
        intersection.operation = 'AND'
        intersection.location = (-115, -265)
        link(comparisons[1], intersection.inputs[0])
        link(comparisons[2], intersection.inputs[1])
        masks.update(near=comparisons[0], middle=intersection.outputs[0], context=comparisons[3])
    else:
        masks[detail] = None

    instances = []
    for j, (tier, mask) in enumerate(masks.items()):
        prototypes = nodes.new('GeometryNodeCollectionInfo')
        prototypes.inputs['Collection'].default_value = variant_collection(form, tier)
        prototypes.inputs['Separate Children'].default_value = True
        prototypes.inputs['Reset Children'].default_value = True
        prototypes.location = (-170, 430 - 183 * j)
        instance = nodes.new('GeometryNodeInstanceOnPoints')
        instance.inputs['Pick Instance'].default_value = True
        instance.location = (295, 430 - 218 * j)
        link(source.outputs['Geometry'], instance.inputs['Points'])
        link(prototypes.outputs['Instances'], instance.inputs['Instance'])
        if mask is not None:
            link(mask, instance.inputs['Selection'])
        link(instance.outputs['Instances'], joined.inputs['Geometry'])
        instances.append(instance)
    for attr, kind, pin in (('plant_variant', 'INT', 'Instance Index'), ('plant_rotation', 'FLOAT_VECTOR', 'Rotation'),
                             ('plant_scale', 'FLOAT_VECTOR', 'Scale')):
        link_attribute(group, attr, kind, [node.inputs[pin] for node in instances])
    return group


def plant_transform(row):
    seed = seed_for(row['id'])
    # All template sizes are H=10 and R=4 m, except the real-scale individual trees.
    rx = row['crown_radius_m'] / 4.0
    ry = rx * (.80 + .18 * ((seed >> 2) % 100) / 100)
    spread = row['crown_sector_scales']
    rx *= .91 + sum(spread) / len(spread) * .09
    dx, dy = row['crown_offset_xy_m']
    yaw = row['original_rotation_rad'] if math.hypot(dx, dy) < .08 else math.atan2(dy, dx)
    yaw += (((seed >> 10) % 100) - 50) / 100 * .67
    return (seed % VARIANT_COUNT, (0., 0., yaw), (rx, ry, row['height_m'] / 10.0))


def point_mesh(name, rows):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([r['xy_z_m'] for r in rows], [], [])
    poses = [plant_transform(row) for row in rows]
    for i, (name, dtype) in enumerate((('plant_variant', 'INT'), ('plant_rotation', 'FLOAT_VECTOR'),
                                       ('plant_scale', 'FLOAT_VECTOR'))):
        att = mesh.attributes.new(name, dtype, 'POINT')
        vals = [pose[i] for pose in poses]
        if dtype == 'INT':
            att.data.foreach_set('value', vals)
        else:
            att.data.foreach_set('vector', [scalar for tuple_ in vals for scalar in tuple_])
    lag = [((seed_for(r['id']) >> 6) % 1024 / 1023.0 - .5) * 7. for r in rows]
    mesh.attributes.new('plant_lod_bias', 'FLOAT', 'POINT').data.foreach_set('value', lag)
    mesh.update()
    return mesh


def tree_batch(parent, district, form, rows, camera, detail):
    name = f'R17 · {district} · {form} · {len(rows)} 株'
    host = bpy.data.objects.new(name, point_mesh(name, rows))
    host['r17_garden_role'] = 'tree_point_instances'
    host['r17_district'] = district
    host['r17_tree_form'] = form
    host['r17_tree_ids'] = [r['id'] for r in rows]
    host['r17_lod'] = detail
    parent.objects.link(host)
    host.modifiers.new('按当前视点选实体树冠', 'NODES').node_group = distance_lod(form, camera, detail)
    return host


def hero_tree(row, parent, index):
    h, r, d, c = [row[k] for k in ('height_m', 'crown_radius_m', 'diameter_m', 'clear_bole_m')]
    lean = row['crown_offset_xy_m']
    opts = dict(size=(h, r, d, c), sector_scales=row['crown_sector_scales'], lean=lean)
    source = prototype(row['form'], 'near', 100 + index, **opts)
    anchor = bpy.data.objects.new('R17 · ' + row['label'], None)
    anchor.instance_type = 'COLLECTION'
    anchor.instance_collection = source
    anchor.location = row['xy_z_m']
    anchor.empty_display_size = .16
    anchor['r17_tree_id'] = row['id']
    anchor['r17_district'] = row['district']
    anchor['r17_garden_role'] = 'hero_tree_instance'
    anchor['r17_source_ids'] = row['source_ids']
    parent.objects.link(anchor)
    return anchor


def activate_tree_view(camera):
    for group in bpy.data.node_groups:
        if group.get('r17_detail_mode') == 'adaptive':
            node = group.nodes.get('R17_ACTIVE_VIEW')
            if node:
                rebind_view(group, node, camera)


def seated_root(wood, points, radii, soil_levels, appearance):
    """Closed root with a low bank contacting the sampled ground along the spine."""
    n = 12
    start = len(wood.faces)
    rings, lengths = [], [appearance.uniform(.17, 3.9)]
    profile = [(-1.0, -.056), (-.91, -.015), (-.66, .24), (-.47, .54), (-.26, .83), (-.035, 1.),
               (.29, .91), (.48, .71), (.71, .35), (.87, -.017), (1., -.056), (.03, -.071)]
    bias = appearance.uniform(.80, 1.22)
    grain = appearance.uniform(.71, 1.20)
    width_uv = appearance.uniform(.5, .85)
    for i, (p, radius, z) in enumerate(zip(points, radii, soil_levels)):
        axis = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        side = Vector((axis.y, -axis.x, 0)).normalized()
        f = i / (len(points) - 1)
        wavelength = .92 + .12 * math.sin(f * 13.5) + .07 * math.sin(f * 31.4)
        ridge = max(0.004, p.z - z + radius * .78)
        ring = []
        for v, t in profile:
            xy = p + side * (v * radius * wavelength * (bias if v > 0 else 1.))
            rim = .89 + .105 * math.sin(v * 21.35 + f * 14.4) + .065 * math.sin(v * 43.52 - f * 25.1)
            xy.z = z + (t * ridge * rim if t > 0 else t * min(.68, .52 + radius))
            ring.append(wood.vertex(xy))
        if i:
            lengths.append(lengths[-1] + (p - points[i-1]).length / grain)
        rings.append(ring)
    wood.face(reversed(rings[0]), smooth=False)
    for a, b in zip(rings, rings[1:]):
        for j in range(n):
            k = (j + 1) % n
            wood.face((a[j], a[k], b[k], b[j]))
    wood.face(rings[-1], smooth=False)
    wood.wraps.append((start, n, lengths, width_uv, appearance.random()))
    mean = sum((Vector(wood.verts[i]) for i in rings[-1]), Vector((0., 0., 0.))) / n
    return mean, n


def root_batches(parent, rows, surveys):
    r16 = shared('living161', TOOLS / 'living161.py')
    sections = defaultdict(list)
    for row in rows:
        if row['visual_band'] in ('hero', 'near') and not row['form'].startswith('palm'):
            surveys_row = surveys[row['id']]
            if surveys_row.get('root_trials'):
                sections[HABITS[row['form']].bark].append((row, surveys_row['root_trials']))
    groups = []
    for bark, plants in sections.items():
        wood = Wood()
        anchors = []
        for row, trials in plants:
            d = row['diameter_m']
            centre = Vector(row['xy_z_m'])
            rng = random.Random(seed_for(row['id']))
            max_count = 8 if row['visual_band'] == 'hero' else 6 if d >= .40 else 4
            chosen = sorted(trials, key=lambda t: -(Vector(t['anchors'][-1]['xy_z_m']) - centre).length)
            selected = chosen[:2] + rng.sample(chosen[2:], max(0, min(max_count, len(trials)) - 2)) if len(chosen) > 2 else chosen
            for root_index, section in enumerate(selected):
                spine = [Vector(k['xy_z_m']) for k in section['anchors']]
                ray = spine[-1] - centre
                flat = Vector((ray.x, ray.y, 0.))
                if flat.length < .20:
                    continue
                direction = flat.normalized()
                old = row['visual_band'] == 'hero' and 'fig' in row['form']
                strength = rng.uniform(.70, 1.28) * (1.38 if root_index == 0 else 1.14 if root_index == 1 else .91)
                z_bias = min(1.04, d * (.58 if old else .29) * strength)
                radius = d * rng.uniform(.102, .176) * strength
                x0 = min(d * .31, flat.length * .36)
                lower = min(d * .54, flat.length * .57)
                joints = [centre + direction * x0 + Vector((0., 0., z_bias)),
                          centre + direction * lower + Vector((0., 0., z_bias * .53))]
                radii = [max(.014, radius * .53), max(.018, radius * .86)]
                levels = [centre.z, centre.z + (spine[0].z - centre.z) * .60]
                for j, support in enumerate(spine):
                    f = (j + 1) / len(spine)
                    if (support - centre).xy.length <= lower + .024:
                        continue
                    joints.append(support + Vector((0.0, 0.0, z_bias * .49 * (1 - f) ** 2.22 - .024 * f)))
                    radii.append(max(.008, radius * (1 - .91 * f) ** 1.3))
                    levels.append(support.z)
                if len(joints) < 4:
                    continue
                points = r16.curve(joints, 4 if old else 2)
                t = np.linspace(0, len(joints) - 1, len(points))
                mapped_radii = np.interp(t, np.arange(len(radii)), radii)
                mapped_levels = np.interp(t, np.arange(len(levels)), levels)
                mean, sides = seated_root(wood, points, mapped_radii, mapped_levels, rng)
                anchors.append({'tree': row['id'], 'tip': list(spine[-1]), 'centreline_end': list(mean),
                                'area': row['district'], 'radius_m': radii[-1],
                                'tip_ring_start': len(wood.verts) - sides, 'tip_ring_vertices': sides})
        label = 'R17 · ' + bark + ' · 与地形相接的根'
        mesh = wood.bark_mesh(label, [bark_material(bark)])
        obj = bpy.data.objects.new(label, mesh)
        obj['r17_garden_role'] = 'seated_wood_roots'
        obj['r17_root_count'] = len(anchors)
        parent.objects.link(obj)
        groups.append((obj, anchors))
    return groups
