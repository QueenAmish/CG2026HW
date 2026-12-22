"""Wood scans and leaf tissue used by the R17.1 editable tree dependencies."""

import bpy

from reuse_r16_r17 import leaf_tissue
from tree_forms_r17 import HABITS, bark_material


PREFIX = 'R17.1 · 乔木 · '


def assign(tree, socket, value):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, socket)
    else:
        socket.default_value = value


def scalar(tree, operation, a, b=None):
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = operation
    assign(tree, node.inputs[0], a)
    if b is not None:
        assign(tree, node.inputs[1], b)
    return node.outputs[0]


def ramp(tree, value, stops):
    node = tree.nodes.new('ShaderNodeValToRGB')
    for index, (position, colour) in enumerate(stops):
        control = node.color_ramp.elements[index] if index < 2 else node.color_ramp.elements.new(position)
        control.position, control.color = position, colour
    assign(tree, node.inputs['Fac'], value)
    return node.outputs['Color']


def mix(tree, weight, a, b, mode='MIX'):
    node = tree.nodes.new('ShaderNodeMixRGB')
    node.blend_type = mode
    for socket, value in zip(node.inputs, (weight, a, b)):
        assign(tree, socket, value)
    return node.outputs[0]


def mapping(tree, value, from_min, from_max, to_min, to_max):
    node = tree.nodes.new('ShaderNodeMapRange')
    for socket, entry in zip(node.inputs, (value, from_min, from_max, to_min, to_max)):
        assign(tree, socket, entry)
    return node.outputs[0]


def noise(tree, vector, scale, detail):
    node = tree.nodes.new('ShaderNodeTexNoise')
    node.inputs['Scale'].default_value = scale
    node.inputs['Detail'].default_value = detail
    assign(tree, node.inputs['Vector'], vector)
    return node.outputs['Fac']


def attr(tree, name):
    node = tree.nodes.new('ShaderNodeAttribute')
    node.attribute_name = name
    return node.outputs['Fac']


def previous(socket):
    return socket.links[0].from_socket if socket.is_linked else socket.default_value


def lay_out(tree):
    """Keep inherited scan nodes and added material controls legible on inspection."""
    pending = {node: 0 for node in tree.nodes}
    for _ in range(len(pending)):
        changes = False
        for link in tree.links:
            step = pending[link.from_node] + 1
            if pending[link.to_node] < step:
                pending[link.to_node] = step
                changes = True
        if not changes:
            break
    rows = {}
    for node in tree.nodes:
        col = pending[node]
        row = rows.get(col, 0)
        node.location = (col * 232, -row * 265)
        rows[col] = row + 1


def leaf(form, reverse=False):
    name = PREFIX + f'{form} · ' + ('叶背' if reverse else '叶面')
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat['r171_material'] = 'leaf'
    mat['r171_lamina'] = 'Closed cross-section, vascular field, diffuse leaf tissue and variable age'
    tree = mat.node_tree
    surface = tree.nodes.get('Principled BSDF')
    hue = tuple(HABITS[form].leaf)
    matured = (hue[0] * 1.17, hue[1] * 1.21, hue[2] * 1.06, 1.)
    young = (hue[0] * 2.04, hue[1] * 1.64, hue[2] * 1.27, 1.)
    shaded = (hue[0] * .76, hue[1] * .86, hue[2] * .93, 1.)
    mat.diffuse_color = matured
    colour = ramp(tree, attr(tree, 'leaf_tone'), ((.07, shaded), (.51, matured), (.97, young)))
    age = attr(tree, 'r171_leaf_age')
    senescent = mapping(tree, age, .76, 1., 0., .77)
    colour = mix(tree, senescent, colour, (.281, .154, .038, 1.))
    surface.inputs['Coat Weight'].default_value = .035 if reverse else .044
    surface.inputs['Coat Roughness'].default_value = .68
    surface.inputs['Subsurface Weight'].default_value = .145 if reverse else .13
    surface.inputs['Subsurface Radius'].default_value = (.38, 1., .24)
    surface.inputs['Subsurface Scale'].default_value = .00135
    translucent = tree.nodes.new('ShaderNodeBsdfTranslucent')
    mix_shader = tree.nodes.new('ShaderNodeMixShader')
    assign(tree, mix_shader.inputs[1], surface.outputs[0])
    assign(tree, mix_shader.inputs[2], translucent.outputs[0])
    assign(tree, tree.nodes.get('Material Output').inputs['Surface'], mix_shader.outputs[0])
    tissue = leaf_tissue(mat, reverse, colour)
    dryness = mapping(tree, age, .69, 1., .06, .89)
    assign(tree, tissue.inputs[2], dryness)
    assign(tree, surface.inputs['Roughness'], scalar(tree, 'MAXIMUM', .62 if not reverse else .68, tissue.outputs[2]))
    surface.inputs['Specular IOR Level'].default_value = .22 if reverse else .235
    lamina_spread = scalar(tree, 'MULTIPLY', tissue.outputs[4], 1.38)
    assign(tree, mix_shader.inputs[0], scalar(tree, 'MINIMUM', .47, lamina_spread))
    lay_out(tree)
    return mat


def bark(kind, roots=False):
    name = PREFIX + f'{kind} · ' + ('伏根' if roots else '干枝')
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bark_material(kind).copy()
    mat.name = name
    mat['r171_material'] = 'root' if roots else 'bark'
    mat['r171_bark_maps'] = 'R16.1 packed CC0 scan in measured axial UVs'
    tree = mat.node_tree
    surface = next(n for n in tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    pos = tree.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    irregular = noise(tree, pos, 5.8 if kind == 'fig' else 7.1, 3.6)
    local = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    assign(tree, split.inputs[0], local.outputs['Object'])
    damp = .34 if roots else mapping(tree, split.outputs[2], .12, 2.4, .36, .04)
    base = previous(surface.inputs['Base Color'])
    grain = ramp(tree, irregular, ((.19, (.66, .65, .56, 1.)), (.82, (1.19, 1.14, 1.07, 1.))))
    base = mix(tree, .62 if kind != 'stem' else .30, base, grain, 'MULTIPLY')
    base = mix(tree, damp, base, (.70, .75, .57, 1.), 'MULTIPLY')
    if kind != 'stem':
        dusty = noise(tree, pos, 14.6 if kind == 'fig' else 19.8, 3.8)
        lichen = mapping(tree, scalar(tree, 'ADD', irregular, dusty), 1.20, 1.59, 0., .32)
        speck = (.286, .277, .207, 1.) if kind != 'pale' else (.341, .331, .269, 1.)
        base = mix(tree, lichen, base, speck)
    assign(tree, surface.inputs['Base Color'], base)
    assign(tree, surface.inputs['Roughness'], scalar(tree, 'MAXIMUM', .72, previous(surface.inputs['Roughness'])))
    surface.inputs['Specular IOR Level'].default_value = .235
    lay_out(tree)
    return mat
