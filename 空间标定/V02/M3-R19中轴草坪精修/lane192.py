from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey192 import *
def pavingmat(k,j):
 group=['窄压边石','深灰铺带','暖褐主路'][k]
 m=bpy.data.materials.new('东道 · '+group+' %d'%j);m.use_nodes=True
 g=m.node_tree;bs=g.nodes.get('Principled BSDF')
 base=np.array([(.408,.384,.333),(.108,.105,.11),(.273,.172,.121)][k])*[.91,1.,1.055][j]
 m.diffuse_color=(*base,1);m['evidence']='photo_estimated / lane192_1 and track192_8';m['finish_status']='inferred material / photos establish visual course only'
 def new(typ,label,x,y):
    n=g.nodes.new('ShaderNode'+typ);n.location=(x,y);n.label=label;return n
 def wire(v,s):
    if hasattr(v,'node'):g.links.new(v,s)
    else:s.default_value=v
 def noise(pos,scale,x,y):
    n=new('TexNoise','骨料与磨耗',x,y);wire(pos,n.inputs[0]);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=3.2;n.inputs['Roughness'].default_value=.646
    return n.outputs['Fac']
 def mix(a,b,f,x,y,op='MULTIPLY'):
    n=new('MixRGB','阴晴与骨料',x,y);n.blend_type=op;wire(f,n.inputs[0]);wire(a,n.inputs[1]);wire(b,n.inputs[2]);return n.outputs[0]
 pos=new('NewGeometry','米制世界坐标',-1560,540).outputs['Position']
 mapping=new('Mapping','沿东道纵轴',-1330,600);wire(pos,mapping.inputs[0])
 mapping.inputs['Rotation'].default_value[2]=math.atan2(float(N[0]),float(N[1]))+.02625
 p=mapping.outputs[0]
 var=noise(p,1.67,-1100,-80);grain=noise(p,94.,-1100,-400)
 a=(*base*.69,1);b=(*base*1.28,1)
 mottled=mix(a,b,var,-795,-66,'MIX')
 h=grain
 if k:
    brick=new('TexBrick','错缝熟砖与砂浆',-1075,570)
    brick.offset=.5;brick.offset_frequency=2
    wire(p,brick.inputs['Vector']);brick.inputs['Scale'].default_value=1.
    brick.inputs['Color1'].default_value=(.78,.76,.75,1);brick.inputs['Color2'].default_value=(1.14,1.115,1.09,1)
    brick.inputs['Mortar'].default_value=(.45,.425,.402,1)
    brick.inputs['Mortar Size'].default_value=.0025 if k==1 else .00155
    brick.inputs['Mortar Smooth'].default_value=.68
    brick.inputs['Brick Width'].default_value=.261 if k==1 else .256
    brick.inputs['Row Height'].default_value=.133 if k==1 else .181
    mottled=mix(mottled,brick.outputs['Color'],.84 if k==1 else .58,-565,360)
    inv=new('Math','灰缝下沉',-797,188);inv.operation='SUBTRACT';inv.inputs[0].default_value=1;wire(brick.outputs['Fac'],inv.inputs[1])
    h=mix(inv.outputs[0],grain,.34,-590,-328,'MIX')
 wire(mix(mottled,grain,.245,-285,364),bs.inputs['Base Color'])
 ramp=new('MapRange','路面粗糙度',-329,52)
 wire(grain,ramp.inputs[0]);ramp.inputs['To Min'].default_value=.54;ramp.inputs['To Max'].default_value=.91;wire(ramp.outputs[0],bs.inputs['Roughness'])
 bump=new('Bump','砂眼',-268,-255);wire(h,bump.inputs['Height'])
 bump.inputs['Strength'].default_value=.38;bump.inputs['Distance'].default_value=.004 if k else .0018
 wire(bump.outputs[0],bs.inputs['Normal'])
 return m
def paint(s):
 mats=[pavingmat(i,j)for i in range(3)for j in range(3)]
 log={}
 for name in read(buf/'palette.json'):
    o=s.objects[name];m=o.data
    a=np.zeros(len(m.polygons),'i');q=a.copy()
    m.attributes['r192_course'].data.foreach_get('value',q)
    m.polygons.foreach_get('material_index',a)
    base=len(m.materials)
    for x in mats:m.materials.append(x)
    a[q>=0]=q[q>=0]+base
    m.polygons.foreach_set('material_index',a)
    log[name]=[int((q==i).sum())for i in range(9)]
    m.update()
 dump(proof/'东道分材.json',log);note('materials',log)
