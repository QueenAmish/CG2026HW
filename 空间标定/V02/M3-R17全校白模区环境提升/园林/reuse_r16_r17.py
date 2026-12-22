"""Read established R16.2 vegetation helpers and the existing CC0 texture library."""

import importlib.util
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
R162 = V02 / 'M3-R16.2连片景观精修'
TOOLS = R162 / '随包工具'


def shared(name, path=None):
    if str(R162) not in sys.path:
        sys.path.insert(0, str(R162))
    if str(TOOLS) not in sys.path:
        sys.path.insert(1, str(TOOLS))
    if path is None:
        return __import__(name)
    alias = f'campus_r17_reuse_{name}'
    if alias not in sys.modules:
        spec = importlib.util.spec_from_file_location(alias, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[alias] = module
        spec.loader.exec_module(module)
    return sys.modules[alias]


def scanned_bark(habit):
    mapping = {'fig': 'old', 'rough': 'brown', 'pale': 'silver', 'scar': 'hollow'}
    name = f'R17 · CC0 扫描树皮 · {habit}'
    if mat := bpy.data.materials.get(name):
        return mat
    bark = shared('living161', TOOLS / 'living161.py')
    mat = bark.bark_material(mapping[habit]).copy()
    mat.name = name
    mat['r17_reuse'] = 'R16.2 / living161 metric bark material'
    for n in mat.node_tree.nodes:
        if n.bl_idname == 'ShaderNodeNormalMap':
            n.inputs['Strength'].default_value = 1.03 if habit in ('fig', 'rough') else .81
        elif n.bl_idname == 'ShaderNodeBump' and habit == 'fig':
            n.inputs['Strength'].default_value = .46
            n.inputs['Distance'].default_value = .0106
    return mat


def leaf_tissue(surface, back, colour, *, dry=0., strap=0.):
    """Use the R16.2 vascular shader on explicit leaf coordinates."""
    shader = shared('lamina162').tissue()
    tree = surface.node_tree
    n, wire = tree.nodes, tree.links.new
    tissue = n.new('ShaderNodeGroup')
    tissue.label = '卷边、中脉、侧脉与背面叶肉'
    tissue.node_tree = shader
    tissue.inputs[1].default_value = float(back)
    tissue.inputs[2].default_value = dry
    tissue.inputs[3].default_value = strap
    if isinstance(colour, bpy.types.NodeSocket):
        wire(colour, tissue.inputs[0])
    else:
        tissue.inputs[0].default_value = colour
    principled = next(x for x in n if x.bl_idname == 'ShaderNodeBsdfPrincipled')
    principled.inputs['Specular IOR Level'].default_value = .24 if strap else .29
    for i, prop in ((0, 'Base Color'), (2, 'Roughness'), (3, 'Normal')):
        wire(tissue.outputs[i], principled.inputs[prop])
    if translucent := next((x for x in n if x.bl_idname == 'ShaderNodeBsdfTranslucent'), None):
        wire(tissue.outputs[1], translucent.inputs[0])
        wire(tissue.outputs[3], translucent.inputs['Normal'])
        if mix := next((x for x in n if x.bl_idname == 'ShaderNodeMixShader'), None):
            wire(tissue.outputs[4], mix.inputs[0])
    return tissue
