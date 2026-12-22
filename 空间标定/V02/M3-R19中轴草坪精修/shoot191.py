from pathlib import Path
import sys,bpy,random,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sites191 import *
sys.path.insert(0,str(D.parent/'M3-R16.2连片景观精修/随包工具'))
from tree_geometry import Geometry,shoots_on_points
from math import sin,cos,pi,tau
UP=Vector((0,0,1))
def flat(a):return Vector((cos(a),sin(a),0))
def blend(a,b,t):return a*(1-t)+b*t
def leafmat(name,rgb):
 m=bpy.data.materials.new('中轴 · '+name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
 g=m.node_tree;n=g.nodes.new;link=g.links.new
 bs=g.nodes.get('Principled BSDF');bs.inputs[0].default_value=(*rgb,1)
 bs.inputs['Roughness'].default_value=.68;bs.inputs['Specular IOR Level'].default_value=.245
 trans=n('ShaderNodeBsdfTranslucent');trans.inputs[0].default_value=(*[min(c*1.48,1.)for c in rgb],1);trans.location=(20,-290)
 mix=n('ShaderNodeMixShader');mix.location=(350,80);mix.inputs[0].default_value=.25
 out=g.nodes.get('Material Output');out.location=(560,90)
 link(bs.outputs[0],mix.inputs[1]);link(trans.outputs[0],mix.inputs[2]);link(mix.outputs[0],out.inputs['Surface'])
 return m
def leaflet(g,p,a,d,r,ln,wd,mat):
 v=(flat(a)+UP*d).normalized();across=Vector((-sin(a),cos(a),r.uniform(-.44,.44))).normalized();normal=v.cross(across).normalized()
 ridge=p+v*ln*.425+normal*(ln*.095)
 i=len(g.verts)
 g.vertex(p);g.vertex(ridge-across*wd*.52-normal*(wd*.125));g.vertex(ridge);g.vertex(ridge+across*wd*.52-normal*(wd*.13))
 tip=p+v*ln-normal*(ln*.14)
 g.vertex(blend(ridge,tip,.46)-across*wd*.355);g.vertex(blend(ridge,tip,.46)+across*wd*.38);g.vertex(tip)
 for q in [(0,1,2),(0,2,3),(1,4,6,2),(2,6,5,3)]:g.face([i+k for k in q],mat,smooth=True)
def sprig(form,index,mats):
 r=random.Random(19129+index*713);U=r.uniform
 g=Geometry();span=U(.86,1.14);wide=form in ['lime','dark'];phase=U(0,tau)
 # A terminal fan, with lateral shoots rooted along a curved leader and alternating folded leaves.
 def axis(t):return Vector((t*span,.067*sin(3*t+phase)-.067*sin(phase),.15*t+.13*sin(t*pi)))
 g.tube([axis(j/7)for j in range(8)],[.012,.009,.008,.0075,.006,.004,.003,.0014],5,r,0)
 for j in range(11):
    t=U(.09,.14)+j*.077
    a=U(.53,1.43)*(1 if j%2 else -1);q=axis(t);d=flat(a)
    length=U(.34,.68)*(1.-.45*t);rise=U(-.6,.81)
    def pt(w):return q+d*(w*length)+UP*(w*length*rise+.087*sin(pi*w))
    g.tube([pt(0.),pt(.5),pt(1.)],[.0041,.0027,.001],3,r)
    for k in range(10):
        w=.135+.092*k;beta=a+(1 if k%2 else -1)*U(.3,1.5)
        sz=U(.118,.198) if wide else U(.096,.177)
        leaflet(g,pt(w),beta,U(-.61,.6)+rise*.4,r,sz,sz*U(.36,.56)if form!='silver'else sz*U(.19,.30),r.choices([1,2,3,4,5],[19,36,26,15,4])[0])
 return g.mesh('嫩梢 · '+form+' · '+str(index),mats)
def bank(form):
 cols={'silver':(.111,.211,.092),'dark':(.062,.156,.032),'fork':(.105,.212,.058),'lime':(.225,.391,.048)}
 steps=[(.41,.52,.58),(.77,.85,.79),(1.10,1.09,.9),(1.41,1.30,.94),(1.83,1.48,.76)]
 mats=[bpy.data.materials['R17 · CC0 扫描树皮 · rough']]+[leafmat('叶簇 '+form+' '+str(j),[v*f for v,f in zip(cols[form],col)])for j,col in enumerate(steps)]
 source=bpy.data.collections.new('中轴 · '+form+' · 末梢库')
 for i in range(6):
    m=sprig(form,i,mats);source.objects.link(bpy.data.objects.new(m.name,m))
 g=bpy.data.node_groups.new('中轴 · '+form+' · 叶簇实例','GeometryNodeTree')
 g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
 g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 n=g.nodes.new;link=g.links.new
 one=n('NodeGroupInput');two=n('NodeGroupOutput');one.location=(-610,280);two.location=(280,200)
 group=n('GeometryNodeCollectionInfo');group.location=(-610,65)
 for k,v in [('Collection',source),('Separate Children',True),('Reset Children',True)]:group.inputs[k].default_value=v
 scatter=n('GeometryNodeInstanceOnPoints');scatter.location=(15,240);scatter.inputs['Pick Instance'].default_value=True
 link(one.outputs[0],scatter.inputs['Points']);link(group.outputs[0],scatter.inputs['Instance'])
 for k,(name,data,socket) in enumerate([('shoot_variant','INT','Instance Index'),('shoot_angles','FLOAT_VECTOR','Rotation'),('shoot_scale','FLOAT_VECTOR','Scale')]):
    a=n('GeometryNodeInputNamedAttribute');a.data_type=data;a.inputs[0].default_value=name;a.location=(-590,-175-k*150)
    out=a.outputs['Attribute']
    if k==1:
        convert=n('FunctionNodeEulerToRotation');convert.location=(-274,-271);link(out,convert.inputs[0]);out=convert.outputs[0]
    link(out,scatter.inputs[socket])
 link(scatter.outputs[0],two.inputs[0])
 return g
class Bark(Geometry):
 def __init__(self):
    super().__init__();self.uv=[]
 def bough(self,path,start,end,sides,r,slot=0,flare=1.,ribs=.068):
    n=len(path);d=[(p-q).length for p,q in zip(path[1:],path[:-1])]
    if sum(d)<.001:return
    lengths=np.r_[0.,np.cumsum(d)];t=lengths/lengths[-1]
    radius=(end+(start-end)*(1-t)**.84)*(1+(flare-1)*np.exp(-t*7.5))
    off=len(self.verts)
    self.tube(path,radius,sides,r,slot,ribs)
    u0=r.random();v0=r.random()*1.4
    wrap=max(.04,2*pi*start/1.32)
    self.uv.extend([(u0+wrap*j/sides,v0+l/1.42)for l in lengths for j in range(sides)])
 def materialize(self,name,mats):
    m=self.mesh(name,mats)
    attr=m.uv_layers.new(name='肌理沿干轴')
    li=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',li)
    xy=np.array(self.uv,'f')[li];attr.data.foreach_set('uv',xy.ravel())
    return m
