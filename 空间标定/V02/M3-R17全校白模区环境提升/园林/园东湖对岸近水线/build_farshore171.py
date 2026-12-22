"""Craft shared editable shrubs, curled shoreline leaves and uneven young crowns for the far bank."""

from pathlib import Path
import hashlib
import json
import math
import random
import sys

sys.dont_write_bytecode=True

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from tree_forms_r17 import Geometry
from garden_instances_r17 import link_attribute


PLAN=HERE/'园东湖对岸补植控制.json'
LIBRARY=HERE/'R17.1园东湖对岸林缘小层.blend'
MANIFEST=HERE/'园东湖对岸小层指纹.json'
GROUP='R17.1 · 园东湖对岸 · 林缘和断续低层'
TAG='r171_east_far_shore_layer'
TYPES=('young_broadleaf','low_woody','understory')
UP=Vector((0.,0.,1.))
CN={'young_broadleaf':'疏密不同的林缘小乔木','low_woody':'断续阔叶和低灌','understory':'林下和岸边条叶'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def flat(theta):
    return Vector((math.cos(theta),math.sin(theta),0.))


def shades():
    data=[('枝皮浅灰褐',(.123,.082,.048,1.),False),('湿脚旧叶',(.028,.063,.020,1.),True),
          ('常绿宽叶',(.055,.124,.031,1.),True),('背光嫩叶',(.096,.203,.056,1.),True),
          ('老叶褐尖',(.152,.138,.057,1.),True),('林下冷绿',(.035,.092,.044,1.),True)]
    library=[]
    for name,color,leaf in data:
        m=bpy.data.materials.new('园东湖远岸 · '+name)
        m.use_nodes=True
        m.diffuse_color=color
        nodes,lnk=m.node_tree.nodes,m.node_tree.links
        pbr=nodes.get('Principled BSDF')
        pbr.inputs['Base Color'].default_value=color
        pbr.inputs['Roughness'].default_value=.76 if leaf else .89
        pbr.inputs['Specular IOR Level'].default_value=.23 if leaf else .19
        pos=nodes.new('ShaderNodeTexCoord')
        detail=nodes.new('ShaderNodeTexNoise')
        detail.inputs['Scale'].default_value=12.7 if leaf else 28.6
        lnk.new(pos.outputs['Object'],detail.inputs['Vector'])
        colorize=nodes.new('ShaderNodeValToRGB')
        colorize.color_ramp.elements[0].color=tuple(c*.53 for c in color[:3])+(1.,)
        colorize.color_ramp.elements[1].color=tuple(c*1.31 for c in color[:3])+(1.,)
        lnk.new(detail.outputs['Fac'],colorize.inputs[0])
        lnk.new(colorize.outputs[0],pbr.inputs['Base Color'])
        if leaf:
            transmission=nodes.new('ShaderNodeBsdfTranslucent')
            lnk.new(colorize.outputs[0],transmission.inputs['Color'])
            mix=nodes.new('ShaderNodeMixShader')
            mix.inputs[0].default_value=.118
            lnk.new(pbr.outputs[0],mix.inputs[1])
            lnk.new(transmission.outputs[0],mix.inputs[2])
            lnk.new(mix.outputs[0],nodes.get('Material Output').inputs['Surface'])
        library.append(m)
    return library


def blade(g, root, axis, ell, wid, rng, tint, strap=False):
    forward=axis.normalized()
    normal=forward.cross(UP)
    if normal.length<.1:
        normal=flat(rng.random()*math.tau)
    normal.normalize()
    up=normal.cross(forward).normalized()
    n=5 if strap else 4
    curve=ell*rng.uniform(.13,.29) if strap else ell*rng.uniform(.08,.19)
    rims=[]
    for i in range(n+1):
        t=i/n
        reach=(math.sin(math.pi*t)*.93+.05)*wid
        if strap:reach*=1.42-.56*t
        base=root+forward*(ell*t)+UP*(curve*math.sin(t*math.pi*1.2))+(normal*ell*.09*math.sin(t*math.pi))
        fold=up*(reach*(.17+.1*math.sin(t*math.pi)))
        ridge=g.vertex(base+fold)
        a=g.vertex(base-normal*reach+fold*.09)
        b=g.vertex(base+normal*reach*.83+fold*.10)
        rims.append((a,ridge,b))
    for i,(lo,hi) in enumerate(zip(rims,rims[1:])):
        tone=4 if (i==n-1 and rng.random()<(.26 if strap else .055)) else tint
        g.face((lo[0],hi[0],hi[1],lo[1]),tone,smooth=True)
        g.face((lo[1],hi[1],hi[2],lo[2]),tone,smooth=True)


def grass(g, variant, rng):
    ring=[(0.,0.),(.18,-.11),(-.17,.06)]
    for k,(x,y) in enumerate(ring[:2 if variant in (0,2) else 3]):
        base=Vector((x,y,-.018))
        blades=15+k*3+variant*2
        for index in range(blades):
            a=index*2.39996+rng.uniform(-.28,.28)
            outward=flat(a)
            lean=rng.uniform(.29,.79)
            start=base+outward*rng.uniform(.004,.036)
            axis=outward*lean+UP*(1.-lean*.62)
            length=rng.uniform(.49,.95)*(1.05 if variant==1 else .86 if variant==3 else 1.)
            leaf_width=rng.uniform(.015,.029)*(1.38 if variant==2 else 1.)
            blade(g,start,axis,length,leaf_width,rng,rng.choice((1,2,2,3,5)),strap=True)
    for i in range(2 if variant%2 else 4):
        a=rng.random()*math.tau
        anchor=flat(a)*rng.uniform(.10,.31)
        shoot=[anchor+UP*z for z in (-.02,.26,.41,.65)]
        g.tube(shoot,(.017,.012,.009,.004),6,rng,0,.044)
        if variant in (1,3):
            for j in range(5):
                site=shoot[-1]-UP*(j*.027)
                blade(g,site,flat(a+j*.7)+UP*.4,rng.uniform(.10,.19),.013,rng,4,strap=True)


def woody(g, variant, rng, young):
    core=rng.uniform(0,math.tau)
    axis=flat(core)*(.39 if young else .19)
    trunk=[UP*-.055,UP*.10+axis*.06,UP*.32+axis*.24,UP*.54+axis*.63,UP*.78+axis,UP*(.93+variant*.04)+axis*1.21]
    treatment=[.067,.059,.039,.032,.018,.008] if young else [.046,.031,.019,.012,.008,.003]
    g.tube(trunk,treatment,10 if young else 8,rng,0,.108)
    height=.92 if young else .81
    amount=(12 if young else 10)+variant
    for limb in range(amount):
        a=core+limb*2.39996+rng.uniform(-.29,.37)
        ray=flat(a);across=UP.cross(ray)
        root_i=(1 if limb<4 else 2 if limb<amount-2 else 3) if young else (0 if limb<5 else 1 if limb<amount-2 else 2)
        anchor=trunk[root_i]
        end=axis*(.59+.42*limb/amount)+ray*rng.uniform(.31,.85)*(1.14 if limb<2 else .86 if young else .91)
        strength=(1.0+.20*math.cos(a-core)) if young else .91
        end.z=rng.uniform(.48,height)*strength
        d=end-anchor
        bow=anchor+d*.46+across*rng.uniform(-.15,.18)+UP*rng.uniform(.08,.17)
        before=end.lerp(bow,.28)-UP*rng.uniform(.019,.066)
        base_size=(.024 if young else .015)*rng.uniform(.73,1.2)
        g.tube([anchor,bow,before,end],(base_size,base_size*.63,base_size*.28,.004),7,rng,0,.077)
        for twig in range(4 if young else 5):
            fork=bow.lerp(end,(twig+.34)/5)
            wing=flat(a+(-1 if twig%2 else 1)*rng.uniform(.61,1.19))
            endlet=fork+wing*rng.uniform(.122,.30)+ray*rng.uniform(.10,.16)+UP*rng.uniform(-.05,.13)
            half=fork.lerp(endlet,.52)+UP*.025
            g.tube([fork,half,endlet],(base_size*.32,.0058,.0022),5,rng,0,.071)
            for cluster in range(4):
                t=(cluster+.6)/4.
                leaf_bed=fork.lerp(endlet,t)
                for k in range(4 if young else 3):
                    lng=rng.uniform(.088,.178)*(1.19 if variant%3==1 else .90) if young else rng.uniform(.10,.21)
                    tone=rng.choice((1,2,2,2,3,3,5,5))
                    lax=flat(a+k*1.30+rng.uniform(-.49,.50))+UP*rng.uniform(-.53,.65)
                    blade(g,leaf_bed,lax,lng,lng*rng.uniform(.20,.38),rng,tone)


def banks(materials):
    bins={}
    for role in TYPES:
        library=bpy.data.collections.new('园东湖远岸 · '+CN[role]+' · 原型')
        data={}
        for index in range(3 if role=='young_broadleaf' else 4):
            rng=random.Random(398171+2197*index+sum(map(ord,role))*53)
            g=Geometry()
            if role=='understory':
                grass(g,index,rng)
            else:
                woody(g,index,rng,role=='young_broadleaf')
            geometry=g.mesh(f'{CN[role]} · {index:02d}',materials)
            xyz=np.asarray([v.co[:] for v in geometry.vertices])
            limits=(np.linalg.norm(xyz[:,:2],axis=1).max(),xyz[:,2].max())
            obj=bpy.data.objects.new(geometry.name,geometry)
            obj['r171_east_unit_size']=[float(a) for a in limits]
            library.objects.link(obj)
            data[index]=limits
        bins[role]=(library,data)
    return bins


def graph(label,collection):
    tree=bpy.data.node_groups.new('园东湖远岸 · '+label+' · 共享三维植株','GeometryNodeTree')
    tree.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    source=tree.nodes.new('NodeGroupInput')
    target=tree.nodes.new('NodeGroupOutput')
    source.location=(-450.,190.);target.location=(370.,190.)
    info=tree.nodes.new('GeometryNodeCollectionInfo')
    info.inputs['Collection'].default_value=collection
    info.inputs['Separate Children'].default_value=True
    info.inputs['Reset Children'].default_value=True
    info.location=(-450.,-17.)
    render=tree.nodes.new('GeometryNodeInstanceOnPoints')
    render.inputs['Pick Instance'].default_value=True
    render.location=(90.,190.)
    x=tree.links.new
    x(source.outputs['Geometry'],render.inputs['Points'])
    x(info.outputs['Instances'],render.inputs['Instance'])
    x(render.outputs['Instances'],target.inputs['Geometry'])
    for attribute,category,into in [('plant_variant','INT','Instance Index'),('plant_scale','FLOAT_VECTOR','Scale'),
                                    ('plant_rotation','FLOAT_VECTOR','Rotation')]:
        link_attribute(tree,attribute,category,[render.inputs[into]])
    tree[TAG]='native individual foliage'
    return tree


def points(scene,group,stock,rows,role):
    xy=np.asarray([r['xy'] for r in rows])
    z=np.asarray([r['ground_z_m']-.012 for r in rows])
    points=np.c_[xy,z]
    m=bpy.data.meshes.new(CN[role])
    m.from_pydata(points.tolist(),[],[])
    m.update()
    library,config=stock
    scale=[]
    for r in rows:
        radius,height=config[r['variant']]
        sx=r['radius_m']/radius
        scale.append((sx,sx*min(1.,r['compression']),r['height_m']/height))
    for label,kind,values,slot in [('plant_variant','INT',[r['variant'] for r in rows],'value'),
                                   ('plant_rotation','FLOAT_VECTOR',[(0.,0.,r['bearing']) for r in rows],'vector'),
                                   ('plant_scale','FLOAT_VECTOR',scale,'vector')]:
        a=m.attributes.new(label,kind,'POINT')
        a.data.foreach_set(slot,np.asarray(values,dtype=np.int32 if kind=='INT' else np.float32).ravel())
    obj=bpy.data.objects.new(CN[role],m)
    obj['r171_east_low_bank_ids']=[r['id'] for r in rows]
    obj['r171_east_low_bank_role']=role
    obj.modifiers.new('原生真叶实例','NODES').node_group=graph(CN[role],library)
    group.objects.link(obj)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.threads_mode='FIXED';scene.render.threads=2
    bank=banks(shades())
    group=bpy.data.collections.new(GROUP)
    group[TAG]=sha(PLAN)
    plan=read(PLAN)
    for role in TYPES:
        wants=[row for row in plan['points'] if row['type']==role]
        points(scene,group,bank[role],wants,role)
    bpy.data.libraries.write(str(LIBRARY),{group},fake_user=True,compress=True)
    write(MANIFEST,{'library_sha256':sha(LIBRARY),'plan_sha256':sha(PLAN),'bytes':LIBRARY.stat().st_size,
                    'primitive_count':len([1 for role in TYPES for k in bank[role][1]]),
                    'rooted_instance_total':plan['total'],'source_environment_sha256':plan['reference_environment_sha256']})
    print('EAST FAR SHORE SMALL NATIVE LIBRARY',read(MANIFEST),flush=True)


if __name__=='__main__':
    main()
