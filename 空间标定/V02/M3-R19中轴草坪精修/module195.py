"""Appearance, mesh and local reference utilities for the R19.5 overrides."""
import sys,math,bpy,bmesh,numpy as np,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center195 import *
from probe19 import xyz,key,Surface
from mathutils import Vector,Matrix
from math import pi,cos,sin,tau
sys.path.insert(0,str(batch))
from detail31 import Part
from skin193 import tint
from finish194 import finish
# linear reflectance, roughness and metallic weight, tuned as surface families
SPEC={
 'lime':((.72,.742,.705),.796,0),'cornice':((.83,.812,.752),.721,0),'edge':((.492,.494,.44),.693,0),
 'walnut':((.105,.047,.025),.373,0),'oldwood':((.061,.025,.016),.423,0),'beech':((.55,.296,.122),.478,0),
 'green':((.046,.172,.144),.412,.16),'indigo':((.021,.083,.166),.428,.16),'umber':((.178,.038,.023),.415,0),
 'dh':((.092,.125,.139),.377,.79),'stainless':((.44,.438,.394),.323,.84),'brushed':((.31,.319,.323),.324,.56),
 'black':((.023,.027,.028),.438,0),'leather':((.034,.031,.029),.542,0),'sky_pad':((.148,.342,.531),.5,0),'blackpad':((.036,.038,.035),.61,0),
 'paper':((.803,.789,.761),.71,0),'card':((.706,.60,.42),.624,0),'desk':((.694,.649,.547),.54,0),
 'display':((.012,.025,.036),.224,.14),'insideglass':((.138,.224,.244),.21,.26),'interior':((.482,.445,.374),.63,0),
 'lichen':((.104,.135,.069),.85,0),'basalt':((.171,.177,.166),.69,0),'concrete':((.308,.311,.284),.81,0),
 'primer':((.701,.432,.077),.634,0),'putty':((.693,.653,.562),.6,0),'glassgreen':((.404,.653,.51),.657,0),'porcelain':((.644,.677,.663),.369,0),'oak':((.326,.16,.061),.502,0),
 'fabric_gray':((.278,.271,.218),.78,0),'saddle':((.047,.036,.026),.691,0),'tire':((.019,.018,.017),.831,0),'scarlet':((.467,.059,.028),.433,.272),
 'limebook':((.224,.286,.203),.587,0),'tealbook':((.058,.169,.169),.58,0),'russet':((.278,.11,.078),.611,0),
 'redbook':((.39,.07,.047),.54,0),'fog':((.331,.389,.4),.581,0),'small_gold':((.489,.325,.112),.366,.7),
 'lit':((.839,.869,.853),.217,0),'inactive':((.681,.688,.671),.441,.02),'offwhite':((.686,.665,.603),.56,0),
 'mint':((.327,.589,.453),.63,0),'edge_stone':((.35,.355,.336),.719,0),'cotto':((.383,.158,.077),.596,0),
 'water':((.166,.287,.314),.148,.124),'cloud':((.402,.373,.35),.533,0),'ink':((.022,.032,.026),.64,0)
}
bank={}
def surface(code):
 if code in bank:return bank[code]
 if code.startswith('wood/'):
    a=finish(91,'wood',code,1.15)
 elif code in ('granite','terracotta','brick'):
    a=finish(89,dict(granite='stone',terracotta='redtile',brick='brick')[code],code)
 else:
    c,r,t=SPEC[code]
    s=code in ['concrete','basalt','edge_stone','primer']
    a=tint(code,c,r,t,.34 if s else .138,2.71 if s else 3.51,.00164 if s else .000141)
    g=a.node_tree;bs=g.nodes.get('Principled BSDF')
    if code=='lit':
        bs.inputs['Emission Color'].default_value=(.963,.978,1.,1)
        bs.inputs['Emission Strength'].default_value=2.412
    if code in ('insideglass','water'):bs.inputs['Transmission Weight'].default_value=.68
    if code in ['leather','fabric_gray','mint','glassgreen']:bs.inputs['Sheen Weight'].default_value=.22
    if code in ['walnut','oldwood','beech','oak']:
        pos=g.nodes.new('ShaderNodeNewGeometry');pos.location=(-1582,942)
        vec=g.nodes.new('ShaderNodeVectorMath');vec.operation='MULTIPLY';vec.location=(-1380,949);vec.inputs[1].default_value=(.68,4.2,7.67)
        ng=g.nodes.new('ShaderNodeTexNoise');ng.location=(-1055,855);ng.inputs['Scale'].default_value=14.
        mix=g.nodes.new('ShaderNodeMixRGB');mix.location=(-548,984);mix.inputs[1].default_value=(*np.array(c)*.56,1.);mix.inputs[2].default_value=(*np.array(c)*1.52,1.)
        g.links.new(pos.outputs['Position'],vec.inputs[0]);g.links.new(vec.outputs[0],ng.inputs['Vector']);g.links.new(ng.outputs[0],mix.inputs[0]);g.links.new(mix.outputs[0],bs.inputs['Base Color'])
 a.name='R195 · '+code;a['model_basis']='R19.5 finish estimate';bank[code]=a
 return a
class Kit(Part):
 def __init__(self,s,n,col,ref):
    self.s=s;self.C=col;self.n=n;self.code=f'{n:03}';self.frame=frames[n];self.o=self.frame.o;self.m=self.frame.T
    self.r=read(source(n)/'campus_input.json');self.ref=ref
    self.ids={};self.lights=[]
 def start(self,code,role='trim',room=None,walk='obstacle',source=None):
    super().start(code,role,walk,room or '',source or self.ref)
 def attach(self,ob,code,role,room=None):
    cid='R195/%03d/'%self.n+code
    assert cid not in self.ids,cid
    for k in ['entity_id','part_id','geometry_revision']:ob[k]=self.r[k]
    ob['r195_unit']=self.n;ob['r195_revision']='R19.5';ob['component_id']=cid;ob['role']=role
    ob['evidence_state']='inferred';ob['source_ids_json']=json.dumps([self.basis]);ob['walk_role']=self.walk
    if room:ob['room_id']=room
    self.ids[cid]=ob
    return ob
 def end(self,bev=0):
    assert self.f,self.name
    m=bpy.data.meshes.new('细部 · '+self.name)
    vtx=np.array(self.v,float);vtx[:,:2]=vtx[:,:2]@self.frame.T+self.frame.o
    m.from_pydata(vtx.tolist(),[],self.f);m.update()
    names=list(dict.fromkeys(self.slt))
    for k in names:m.materials.append(surface(k))
    m.polygons.foreach_set('material_index',np.array([names.index(k)for k in self.slt],'i'))
    ob=bpy.data.objects.new(self.code+' · '+self.name,m);self.C.objects.link(ob)
    self.attach(ob,self.name,self.role,self.room)
    if bev:
        mod=ob.modifiers.new('边口精修','BEVEL');mod.width=bev;mod.segments=2;mod.limit_method='ANGLE';mod.angle_limit=.53
    return ob
 def softbox(self,x,y,z,W,D,H,r,mat,ang=0):
    r=min(r,W/2-.0003,D/2-.0003);v=[]
    for a in range(4):
        for j in range(6):
            t=(a+j/5)*pi/2;u=(1 if a in [0,3]else -1)*(W*.5-r)+r*cos(t);w=(1 if a<=1 else -1)*(D*.5-r)+r*sin(t)
            v.append((x+u*cos(ang)-w*sin(ang),y+u*sin(ang)+w*cos(ang),z-H/2))
    self.solid(v,[(a,b,c+H)for a,b,c in v],mat)
 def cove(self,x0,x1,y0,y1,top):
    for d,h,off,mat in [(.101,.048,.024,'cornice'),(.079,.022,.057,'edge'),(.058,.044,.089,'lime'),(.025,.045,.133,'cornice')]:
        for side in (0,1):
            self.box((x0+x1)*.5,x0*0+(y0+d*.5 if not side else y1-d*.5),top-off,x1-x0,d,h,mat)
            self.box(x0+d*.5 if not side else x1-d*.5,(y0+y1)*.5,top-off,d,y1-y0-2*d,h,mat)
 def light(self,code,x,y,z,watts,w=1.1,h=.293,color=(1,.94,.838),enabled=True):
    light=bpy.data.lights.new(self.code+' · '+code,'AREA');light.shape='RECTANGLE';light.size=w;light.size_y=h;light.energy=watts if enabled else 0.;light.color=color
    ob=bpy.data.objects.new(light.name,light);self.C.objects.link(ob);ob.location=self.pos(x,y,z)
    self.attach(ob,'light-'+code,'luminaire',self.room);ob['rated_preview_W']=watts;ob['active_day']=enabled
    self.lights.append((ob['component_id'],enabled,watts,list(ob.location)))
 def batten(self,code,x,y,ceiling,w=1.18,W=19.,active=True,along=False):
    a=pi/2 if along else 0.
    self.box(x,y,ceiling-.027,w+.09,.174,.056,'porcelain',a)
    for s in (-1,1):
        if s<0:
            for u in [-1.,1.]:self.box(x+u*w*.5*cos(a),y+u*w*.5*sin(a),ceiling-.075,.037,.153,.067,'offwhite',a)
        self.rod((x-w*.498*cos(a)-s*.038*sin(a),y-w*.498*sin(a)+s*.038*cos(a),ceiling-.086),(x+w*.498*cos(a)-s*.038*sin(a),y+w*.498*sin(a)+s*.038*cos(a),ceiling-.086),.022,'lit'if active else'inactive',n=12)
    self.light(code,x,y,ceiling-.119,W,.153 if along else w,w if along else .153,(1,.978,.935),active)
 def label(self,code,body,x,y,z,H,mat='ink',normal='N',style='simkai.ttf',thick=.002,role='sign',room=None,vertical=False):
    f=Path('C:/Windows/Fonts')/style
    if not f.exists():raise FileNotFoundError(f)
    c=bpy.data.curves.new('铭牌字形','FONT');c.body=body;c.size=1.;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.004;c.resolution_u=5
    font=bpy.data.fonts.load(str(f));c.font=font
    ob=bpy.data.objects.new('文字转换',c);self.C.objects.link(ob)
    dg=bpy.context.evaluated_depsgraph_get()
    mesh=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.curves.remove(c);bpy.data.fonts.remove(font)
    coords=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',coords.ravel())
    assert len(coords)>0 and np.ptp(coords[:,1])>0
    coords-=(coords.max(0)+coords.min(0))*.5
    scale=H/np.ptp(coords[:,1]);u,v,d=coords.T;d=(d/np.ptp(d)+.5)*thick
    if normal=='N':a=x-u*scale;b=y+d
    elif normal=='S':a=x+u*scale;b=y-d
    elif normal=='W':a=x-d;b=y-u*scale
    elif normal=='E':a=x+d;b=y+u*scale
    pos=np.column_stack((np.column_stack((a,b))@self.frame.T+self.frame.o,z+v*scale))
    mesh.vertices.foreach_set('co',pos.astype('f').ravel());mesh.update();mesh.materials.append(surface(mat))
    ob=bpy.data.objects.new(self.code+' · '+code,mesh);self.C.objects.link(ob);self.attach(ob,code,role,room)
    return ob
def columns(s,n,ref):
 col=bpy.data.collections.new('R19.5 · '+ref)
 s.collection.children.link(col);return Kit(s,n,col,ref)
def study_kit(P,x,y,z,angle,shade='fog'):
 def xy(u,v):return x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle)
 for j in range(3):
    P.box(*xy(0,0),z+.004+j*.004,.253-j*.012,.332-j*.011,.004,shade if not j else'paper',angle+j*.02)
 for i in range(12):
    P.box(*xy(.0,-.11+i*.017),z+.01243,.165 if i%4 else .114,.0021,.00065,'fog',angle)
 P.rod((*xy(.126,.073),z+.016),(*xy(.12,-.068),z+.016),.005,'black',n=8)
def keyboard(P,x,y,z):
 P.softbox(x,y,z+.011,.423,.129,.022,.013,'black')
 for i in range(5):
    for j in range(15):P.box(x-.191+j*.027,y-.047+i*.023,z+.024,.022,.019,.007,'dh')
 P.softbox(x+.282,y+.008,z+.016,.062,.102,.032,.024,'black')
def monitor(P,x,y,z):
 P.softbox(x,y,z+.013,.233,.154,.026,.017,'dh');P.box(x,y,z+.15,.053,.045,.254,'dh')
 P.box(x,y,z+.304,.559,.051,.331,'black')
 P.box(x,y+.026,z+.304,.532,.004,.302,'display')
def cup(P,x,y,z):
 P.rod((x,y,z),(x,y,z+.087),.026,'russet',.037,18)
 P.rod((x,y,z+.083),(x,y,z+.092),.038,'paper',n=18);P.rod((x,y,z+.092),(x,y,z+.0927),.034,'oldwood',n=18)
