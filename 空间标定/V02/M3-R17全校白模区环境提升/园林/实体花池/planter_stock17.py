"""Reusable closed leaf meshes and dry, layered soil for shallow campus planters."""

import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from tree_forms_r17 import Geometry, along, small_leaf, vascular_map
from reuse_r16_r17 import shared


FORMS = ('runner', 'fern', 'evergreen', 'strap')
UP = Vector((0.,0.,1.))
COLORS = {'runner': (.068,.149,.035), 'fern': (.065,.183,.039),
          'evergreen': (.043,.112,.028), 'strap': (.081,.160,.037)}


def material(name):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing, existing.node_tree, False
    new = bpy.data.materials.new(name)
    if new.node_tree is None:
        new.use_nodes = True
    return new, new.node_tree, True


def tea_soil():
    surface,tree,fresh = material('R17花池 · 种植土、细腐殖和湿粒')
    if not fresh:
        return surface
    surface.diffuse_color = (.159,.104,.054,1.)
    nodes,links=tree.nodes,tree.links
    p = nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value = .88
    p.inputs['Specular IOR Level'].default_value = .24
    coordinates = nodes.new('ShaderNodeNewGeometry')
    broad = nodes.new('ShaderNodeTexNoise')
    broad.inputs['Scale'].default_value = 7.2
    broad.inputs['Detail'].default_value = 3.4
    links.new(coordinates.outputs['Position'],broad.inputs['Vector'])
    color = nodes.new('ShaderNodeValToRGB')
    color.color_ramp.elements[0].color = (.048,.029,.014,1.)
    color.color_ramp.elements[1].color = (.241,.171,.096,1.)
    color.color_ramp.elements.new(.58).color = (.110,.071,.038,1.)
    links.new(broad.outputs['Fac'],color.inputs[0])
    links.new(color.outputs['Color'],p.inputs['Base Color'])
    grains = nodes.new('ShaderNodeTexNoise')
    grains.inputs['Scale'].default_value = 137.
    grains.inputs['Detail'].default_value = 2.1
    links.new(coordinates.outputs['Position'],grains.inputs['Vector'])
    relief = nodes.new('ShaderNodeBump')
    relief.inputs['Distance'].default_value = .0035
    relief.inputs['Strength'].default_value = .40
    links.new(grains.outputs['Fac'],relief.inputs['Height'])
    links.new(relief.outputs[0],p.inputs['Normal'])
    return surface


def woody():
    diffuse,t,fresh = material('R17花池 · 根际枝茎')
    if fresh:
        diffuse.diffuse_color = (.114,.087,.039,1.)
        p=t.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value = diffuse.diffuse_color
        p.inputs['Roughness'].default_value = .80
    return diffuse


def leaf_color(form, age):
    name = f'R17花池 · {form} · ' + {'mature': '成熟叶', 'young': '嫩叶', 'old': '旧叶与枯尖'}[age]
    leaf,tree,fresh = material(name)
    if not fresh:
        return leaf
    tint = {'mature': (1.,1.,1.), 'young': (1.32,1.30,.83), 'old': (1.15,.84,.68)}[age]
    rgb = tuple(u * f for u, f in zip(COLORS[form], tint))
    leaf.diffuse_color = (*rgb,1.)
    nodes, links = tree.nodes, tree.links
    p = nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value = .72 if form != 'evergreen' else .67
    p.inputs['IOR'].default_value = 1.43
    p.inputs['Specular IOR Level'].default_value = .23
    source = nodes.new('ShaderNodeAttribute')
    source.attribute_name = 'leaf_tone'
    color = nodes.new('ShaderNodeValToRGB')
    color.color_ramp.elements[0].color = (*[v*.59 for v in rgb],1.)
    color.color_ramp.elements[1].color = (rgb[0]*1.43,rgb[1]*1.32,rgb[2]*1.23,1.)
    links.new(source.outputs['Fac'],color.inputs[0])
    tissue = nodes.new('ShaderNodeGroup')
    tissue.node_tree = shared('lamina162').tissue()
    geom = nodes.new('ShaderNodeNewGeometry')
    links.new(geom.outputs['Backfacing'], tissue.inputs['背面'])
    links.new(color.outputs['Color'], tissue.inputs['母色'])
    tissue.inputs['干叶'].default_value = .71 if age == 'old' else .0
    tissue.inputs['细叶'].default_value = 1. if form == 'strap' else .18
    pigment = tissue.outputs['漫反射']
    if age == 'old':
        axial = nodes.new('ShaderNodeAttribute')
        axial.attribute_name = 'leaf_sheet_162'
        segments = nodes.new('ShaderNodeSeparateXYZ')
        links.new(axial.outputs['Vector'], segments.inputs[0])
        tips = nodes.new('ShaderNodeValToRGB')
        tips.color_ramp.interpolation = 'EASE'
        tips.color_ramp.elements[0].position = .74
        tips.color_ramp.elements[0].color = (0.,0.,0.,1.)
        tips.color_ramp.elements[1].position = .998
        tips.color_ramp.elements[1].color = (.83,.83,.83,1.)
        links.new(segments.outputs['Y'], tips.inputs[0])
        change = nodes.new('ShaderNodeMixRGB')
        change.inputs[2].default_value = (.218,.135,.058,1.)
        links.new(tips.outputs['Color'], change.inputs[0])
        links.new(pigment, change.inputs[1])
        pigment = change.outputs[0]
    links.new(pigment,p.inputs['Base Color'])
    rough = nodes.new('ShaderNodeMath')
    rough.operation = 'MAXIMUM'
    rough.inputs[1].default_value = .64 if age != 'old' else .81
    links.new(tissue.outputs['粗糙度'], rough.inputs[0])
    links.new(rough.outputs[0], p.inputs['Roughness'])
    links.new(tissue.outputs['微法线'], p.inputs['Normal'])
    transmission = nodes.new('ShaderNodeBsdfTranslucent')
    links.new(tissue.outputs['透射色'], transmission.inputs['Color'])
    foliage = nodes.new('ShaderNodeMixShader')
    links.new(tissue.outputs['叶背透光'], foliage.inputs[0])
    links.new(p.outputs[0],foliage.inputs[1])
    links.new(transmission.outputs[0],foliage.inputs[2])
    links.new(foliage.outputs[0],nodes.get('Material Output').inputs['Surface'])
    return leaf


def direction(theta):
    return Vector((math.cos(theta), math.sin(theta), 0.))


def thin_branch(g, pins, rnd, width):
    size = len(pins) - 1
    g.tube(pins,[width*(.12+.88*(1.-i/size)**1.12) for i in range(size+1)],5,rnd,0,.06)


def fronds(g, rnd, count):
    for i in range(count):
        a = direction(i*2.39996+rnd.uniform(-.33,.33))
        s = UP.cross(a)
        reach = rnd.uniform(.15,.32)
        arch = rnd.uniform(.102,.218)
        mature = rnd.random()
        origin = a*rnd.uniform(.002,.022) - UP*.008
        pins = [origin + a*reach*t + s*(.032*math.sin(math.pi*t+i)*t)
                + UP*(arch*math.sin(math.pi*t*.78)+t*.032) for t in np.linspace(0.,1.,8)]
        thin_branch(g,pins,rnd,.0031)
        for j in range(8):
            t = .17+.79*(j+.3)/8.
            size = rnd.uniform(.78,1.14)*(.019+.075*math.sin(math.pi*t)**.6)
            p=along(pins,t)
            for side in (-1.,1.):
                leaf = (s*side+a*(.35+.27*t)+UP*rnd.uniform(-.09,.20)).normalized()
                age = 3 if mature > .83 and j >= 5 else 2 if mature < .31 else 1
                small_leaf(g,p,leaf,size,size*rnd.uniform(.16,.26),rnd.uniform(.28,.83),age)


def runner(g,rnd,shoots,wooden=False):
    for i in range(shoots):
        a=direction(i*2.39996+rnd.uniform(-.34,.34))
        sid=UP.cross(a)
        length=rnd.uniform(.112,.27)
        lift=rnd.uniform(.092,.221) if wooden else rnd.uniform(.053,.114)
        mature = rnd.random()
        origin=a*rnd.uniform(.005,.027)-UP*.011
        pins=[origin+a*length*t**1.31+sid*(.033*math.sin(t*5.+i)*t)+UP*lift*(1.62*t-.70*t*t)
              for t in (0.,.22,.46,.70,1.)]
        thin_branch(g,pins,rnd,.0042 if wooden else .0031)
        for j in range(6 if wooden else 7):
            t=.18+.8*(j+.12)/(5 if wooden else 6)
            p=along(pins,min(.98,t))
            f=(a*rnd.uniform(.29,.61)+sid*((-1)**j)*rnd.uniform(.44,.81)+UP*rnd.uniform(-.14,.38)).normalized()
            size=rnd.uniform(.043,.071) if wooden else rnd.uniform(.037,.068)
            young = (j >= 4 and mature < .63) or mature < .14
            old = (j == 0 and mature > .67) or (j == 5 and mature > .94)
            age = 3 if old else 2 if young else 1
            size *= .83 if young else 1.
            g.blade(p,f,size,size*rnd.uniform(.40,.63),rnd,rnd.uniform(.28,.81),upper=age,lower=age)
        if wooden:
            for j,to in enumerate((.44,.68)):
                fork=along(pins,to)
                lateral=(a*.50+sid*((-1)**(j+i))*.84+UP*rnd.uniform(.14,.44)).normalized()
                tip=fork+lateral*rnd.uniform(.041,.083)
                twig=[fork,fork.lerp(tip,.49)+UP*.009,tip]
                thin_branch(g,twig,rnd,.0019)
                for k in range(3):
                    p=along(twig,.38+k*.27)
                    f=(lateral*.61+a*((-1)**k)*.57+UP*rnd.uniform(.11,.32)).normalized()
                    length=rnd.uniform(.032,.061)
                    age=2 if k==2 or mature<.25 else 1
                    g.blade(p,f,length,length*rnd.uniform(.39,.60),rnd,rnd.uniform(.32,.83),upper=age,lower=age)


def strappy(g,rnd,count):
    for j in range(count):
        outward=direction(j*2.39996+rnd.uniform(-.29,.29))
        origin=outward*rnd.uniform(0.,.024)-UP*.008
        incline=(outward*rnd.uniform(.51,1.10)+UP*rnd.uniform(.213,.66)).normalized()
        length=rnd.uniform(.13,.31)
        age = 3 if j < 2 or rnd.random() < .11 else 2 if j>count*.66 else 1
        length *= .81 if age==2 else 1.04 if age==3 else 1.
        g.blade(origin,incline,length,rnd.uniform(.012,.028),rnd,rnd.uniform(.23,.81),upper=age,lower=age)


def stock():
    name = 'R17 · 花池共享植株原型'
    collection = bpy.data.collections.get(name)
    if collection:
        return collection
    collection = bpy.data.collections.new(name)
    stem = woody()
    for i, form in enumerate(FORMS):
        shades = [stem, *(leaf_color(form, stage) for stage in ('mature','young','old'))]
        for variant in range(3):
            rn = random.Random(119597 + i*4421 + 6337*variant)
            foliage=Geometry()
            if form=='fern':
                fronds(foliage,rn,7+variant)
            elif form=='strap':
                strappy(foliage,rn,15+variant*3)
            else:
                runner(foliage,rn,8+variant,wooden=form=='evergreen')
            label=f'R17花池原型 {i*3+variant:02d} {form}'
            mesh=vascular_map(foliage.mesh(label,shades,with_tone=True),foliage)
            points=np.array([v.co for v in mesh.vertices])
            radius=float(np.max(np.linalg.norm(points[:,:2],axis=1)))
            h=float(points[:,2].max())
            points[:,:2]/=radius
            points[:,2]/=h
            mesh.vertices.foreach_set('co',points.astype('float32').ravel())
            mesh.update()
            obj=bpy.data.objects.new(label,mesh)
            obj['r17_planter_stock_index']=i*3+variant
            obj['r17_planter_natural_form']=form
            collection.objects.link(obj)
    return collection
