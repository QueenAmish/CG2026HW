import sys,bpy,bmesh,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import Surface,key,xyz,Vector,BVHTree
from views197 import *
from mathutils import Matrix,Quaternion
from math import sin,cos,pi,tau,atan2,sqrt
V=Vector
palette={
 '橡胶':('28292b',.72,0),'墨铁':('343d41',.41,.59),'玄漆':('1b262b',.3,.23),'银':('b1b8b7',.30,.78),'铝':('879397',.34,.65),'镜':('c3d3dc',.14,.89),
 '米白':('eee7d5',.41,.06),'旧白':('cecabe',.61,.10),'象牙':('f5efde',.76,0),'墨绿':('155444',.43,.2),'青瓷':('80c8b3',.32,.21),'樱':('ae6461',.38,.31),
 '栗':('8f5238',.46,.05),'柚木':('b57041',.54,0),'黄':('e8a520',.33,.17),'蓝':('2b637d',.34,.32),'铜':('b48b59',.34,.52),'枣红':('722e32',.47,.18),
 '珐琅':('476e69',.25,.11),'朱':('b64d42',.36,.18),'旧红':('955e5b',.56,.23),'红灯':('c6322d',.19,.04),'绿篷':('739350',.76,0),'篷边':('3c6044',.8,0),
 '帆布':('c3aa7c',.89,0),'藏青':('263b51',.82,0),'青布':('3b716f',.77,0),'皮':('63392a',.54,.03),'车座':('3c3736',.53,.02),'书脊':('a94b32',.58,0),
 '灰线':('938876',.76,0),'纸':('f2ead6',.83,0),'字':('383a38',.66,0),'地基':('797872',.87,0),'砖1':('ada497',.83,0),'砖2':('a29d92',.85,0),'砖3':('a8a398',.91,0),
 '砖4':('a59a8d',.86,0),'花岗岩':('b3afa4',.80,0),'茎':('837353',.84,0),'新叶':('709442',.82,0),'深叶':('375f2b',.85,0),'叶':('4f7b39',.86,0),'枯叶':('a0783e',.8,0),
 '叶2':('876339',.78,0),'落黄':('bd8739',.81,0),'革':('aa7843',.57,0),'米黄':('e3bc64',.6,0),'钢蓝':('3b5666',.32,.30),'烟蓝':('8aadb0',.37,.14),'标红':('973d36',.45,.03)}
matbank={};fontbank={}
def lin(h):
 return [((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]
def mat(t):
 if t in matbank:return matbank[t]
 h,r,m=palette[t];col=lin(h);a=bpy.data.materials.new('日常 · '+t);a.diffuse_color=(*col,1.);a.roughness=r;a.metallic=m;a.use_nodes=True
 g=a.node_tree;b=g.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=m;b.inputs['Roughness'].default_value=r
 fabric=t in ['绿篷','篷边','帆布','藏青','青布','车座'];stone=t.startswith('砖')or t in ['花岗岩','地基'];organic=t in ('叶','落黄','新叶','深叶','枯叶','叶2','栗','皮','革','柚木')
 if fabric:b.inputs['Sheen Weight'].default_value=.18
 if r<.4 and m<.5:b.inputs['Coat Weight'].default_value=.23
 node=g.nodes.new;link=g.links.new
 if fabric or stone or organic or t in ['橡胶','旧红','银','铝','书脊','纸']:
    geom=node('ShaderNodeNewGeometry');geom.location=(-1080,290)
    noise=node('ShaderNodeTexNoise');noise.location=(-847,280);noise.inputs['Scale'].default_value=235 if stone else 619 if fabric else 108 if organic else 430;noise.inputs['Detail'].default_value=3.17
    link(geom.outputs['Position'],noise.inputs['Vector'])
    mix=node('ShaderNodeMixRGB');mix.location=(-495,360);fac=.54 if stone or organic else .28
    for d,j in [(-1,1),(1,2)]:mix.inputs[j].default_value=(*(v*(1+d*fac)for v in col),1.)
    link(noise.outputs['Fac'],mix.inputs[0]);link(mix.outputs[0],b.inputs['Base Color'])
    rough=node('ShaderNodeMapRange');rough.location=(-463,85);rough.inputs['To Min'].default_value=max(.12,r-.16);rough.inputs['To Max'].default_value=min(1,r+.14);link(noise.outputs[0],rough.inputs[0]);link(rough.outputs[0],b.inputs['Roughness'])
    bump=node('ShaderNodeBump');bump.location=(-216,-265);bump.inputs['Strength'].default_value=.32 if stone else .15;bump.inputs['Distance'].default_value=.002 if stone else .00037;link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],b.inputs['Normal'])
 matbank[t]=a;return a
def basis(yaw=0,pitch=0,roll=0):
 return Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(pitch,3,'X')@Matrix.Rotation(roll,3,'Y')
def curve(A,B,C,D,n=12):
 return [(1-t)**3*V(A)+3*t*(1-t)**2*V(B)+3*t*t*(1-t)*V(C)+t**3*V(D)for t in [i/n for i in range(n+1)]]
class Ground:
 def __init__(self,s):
    self.s=s;self.h=Surface(s);self.banks={};self.added=[]
    for o in s.objects:
        if o.type=='MESH'and (o.get('surface194')=='apron'or '北校道至踏步短接铺装'in o.name or o.name.startswith('木石长凳')or o.get('r197_ground')):self.attach(o)
 def attach(self,o):
    dg=self.h.dg
    self.banks[key(o)]=(BVHTree.FromObject(o,dg),o)
 def hit(self,x,y,bench=False):
    z,typ,n,*_=self.h.hit(x,y,27,9);name=n
    for k,(tree,ob)in self.banks.items():
        if not bench and ob.name.startswith('木石长凳'):continue
        p=tree.ray_cast(ob.matrix_world.inverted()@V((x,y,27)),V((0,0,-1)),18)[0]
        if p is not None:
            zz=(ob.matrix_world@p).z
            if zz>z:z,name=zz,k
    return z,name
class Kit:
 def __init__(self,env,id,title,site,x,y,yaw,bank,ref,z=None):
    self.env=env;self.id=id;self.title=title;self.ref=ref;self.site=site;self.bank=bank
    p=xy(site,x,y);a=frame(site)[1][0];self.R=basis(yaw+atan2(a[1],a[0]))
    self.origin=V((*p,env.g.hit(*p)[0]if z is None else z))
    assert 10<self.origin.z<30,(id,p,self.origin)
    self.verts=[];self.faces=[];self.mt=[];self.slots={};self.smooth=[];self.check=[];self.parts=[];self.sw=[];self.words=[]
 def at(self,p):return self.origin+self.R@V(p)
 def floor(self,x=0,y=0):
    w=self.at((x,y,0));return self.env.g.hit(w.x,w.y)[0]-self.origin.z
 def test(self,x,y,z,what):
    self.check.append([what,list(self.at((x,y,z)))])
 def poly(self,p):self.verts.append(tuple(p));return len(self.verts)-1
 def face(self,l,t,sm=False):
    if t not in self.slots:self.slots[t]=len(self.slots)
    self.mt.append(self.slots[t]);self.smooth.append(sm);self.faces.append(tuple(l))
 def bridge(self,r,s,t,sm=False,cyc=True):
    for i in range(len(r) if cyc else len(r)-1):
        j=(i+1)%len(r);self.face([r[i],r[j],s[j],s[i]],t,sm)
 def loft(self,rows,t,sm=False,caps=True):
    last=None
    for i,row in enumerate(rows):
        ids=[self.poly(p)for p in row]
        if last:self.bridge(last,ids,t,sm)
        elif caps:self.face(ids[::-1],t)
        last=ids
    if caps:self.face(last,t)
 def box(self,p,dim,t,R=None,r=0):
    w,d,h=[i/2 for i in dim];p=V(p);r=min(r,w*.99,d*.99);R=R if R is not None else Matrix.Identity(3)
    if r:
        xy0=[((w-r)*(1 if i in (0,3)else -1)+r*cos((i+j/4)*pi/2),(d-r)*(1 if i<2 else -1)+r*sin((i+j/4)*pi/2))for i in range(4)for j in range(5)]
    else:xy0=[(-w,-d),(w,-d),(w,d),(-w,d)]
    self.loft([[p+R@V((x,y,z))for x,y in xy0]for z in (-h,h)],t)
 def link(self,a,b,w,d,t):
    a=V(a);b=V(b);self.box((a+b)/2,(w,d,(b-a).length),t,(b-a).to_track_quat('Z','Y').to_matrix())
 def lathe(self,p,profile,t,n=28,axis=(0,0,1),oval=1.,sm=True):
    p=V(p);R=V((0,0,1)).rotation_difference(V(axis).normalized()).to_matrix()
    self.loft([[p+R@V((r*cos(j*tau/n),r*oval*sin(j*tau/n),z))for j in range(n)]for z,r in profile],t,sm)
 def tube(self,points,r,t,n=10,cyc=False):
    ps=[V(p)for p in points];d=[(b-a).normalized()for a,b in zip(ps,ps[1:]+([ps[0]]if cyc else []))]
    assert min(p.length for p in d)>.99,(self.id,points)
    prev=None;start=None
    for i,p in enumerate(ps):
        v=d[i-1]if i or cyc else d[0];u=d[i%len(d)] if cyc or i<len(d)else d[-1]
        a=(v+u).normalized()
        if i==0:B=a.orthogonal().normalized();ax=a
        else:B=(ax.rotation_difference(a)@B).normalized();ax=a
        C=a.cross(B);rad=r[i] if isinstance(r,(tuple,list,np.ndarray))else r
        # Miter in the tangent bisector plane. Both pieces share a single rim.
        D=(v-u).normalized();f=1/max(a.dot(v),.42)-1
        row=[]
        for j in range(n):
            z=B*cos(j*tau/n)+C*sin(j*tau/n);row.append(self.poly(p+rad*(z+f*z.dot(D)*D)))
        if prev:self.bridge(prev,row,t,True)
        else:
            start=row
            if not cyc:self.face(row[::-1],t)
        prev=row
    if cyc:
        offset=min(range(n),key=lambda q:(V(self.verts[start[q]])-V(self.verts[prev[0]])).length)
        self.bridge(prev,start[offset:]+start[:offset],t,True)
    else:self.face(prev,t)
    self.sw.append([len(ps),n,cyc])
 def rod(self,a,b,r,t,n=12):self.tube([a,b],r,t,n)
 def ring(self,p,r,d,t,axis=(0,0,1),n=36):
    R=V((0,0,1)).rotation_difference(V(axis).normalized())
    self.tube([V(p)+R@V((r*cos(a*tau/n),r*sin(a*tau/n),0))for a in range(n)],d,t,9,True)
 def text(self,p,txt,w,h,t,angle=0,pitch=pi/2):
    self.words.append((p,txt,w,h,t,angle,pitch))
 def end(self,piece='主体',bevel=0.,ground=False):
    if not self.faces:return
    me=bpy.data.meshes.new(self.id+' · '+piece);me.from_pydata(self.verts,[],self.faces);me.update()
    for t in self.slots:me.materials.append(mat(t))
    me.polygons.foreach_set('material_index',np.array(self.mt,'i'));me.polygons.foreach_set('use_smooth',np.array(self.smooth,'?'))
    o=self.add(me,piece);o.matrix_world=Matrix.Translation(self.origin)@self.R.to_4x4()
    if bevel:
        b=o.modifiers.new('压边','BEVEL');b.width=bevel;b.segments=3;b.limit_method='ANGLE';b.angle_limit=.68;b.harden_normals=True
    if ground:o['r197_ground']=True;self.env.s.view_layers[0].update();self.env.g.attach(o)
    self.verts=[];self.faces=[];self.mt=[];self.slots={};self.smooth=[]
    return o
 def add(self,me,part):
    title=self.id+' · '+self.title+' · '+part
    o=bpy.data.objects.new(title,me);self.env.groups[self.bank].objects.link(o)
    o['part_id']='R197-SITE-'+self.site;o['entity_id']='R197/'+self.id;o['geometry_revision']='R19.7'
    o['component_id']='R197/'+self.id+'/'+str(len(self.parts)+1).zfill(2)
    o['basis']=self.ref;o['evidence_state']='inferred'if self.ref in ('reading','avenue')else 'photo_estimated'
    o['walk_role']='obstacle';self.parts.append(key(o));return o
 def finish(self):
    self.end()
    if self.words:
        if not fontbank:fontbank['h']=bpy.data.fonts.load('C:/Windows/Fonts/msyhbd.ttc',check_existing=True)
        for p,txt,w,h,t,yaw,pitch in self.words:
            f=bpy.data.curves.new('字形','FONT');f.font=fontbank['h'];f.body=txt;f.align_x='CENTER';f.align_y='CENTER';f.resolution_u=5
            obj=bpy.data.objects.new('本地排字',f);self.env.groups[self.bank].objects.link(obj);self.env.s.view_layers[0].update()
            mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            v=np.array([tuple(u.co)for u in mesh.vertices])
            assert len(v)>0,txt
            ext=np.ptp(v,axis=0);cen=(v.max(0)+v.min(0))*.5;scale=min(w/ext[0],h/ext[1])
            offset=len(self.verts);R=basis(yaw,pitch)
            self.verts.extend([tuple(V(p)+R@V((a-cen)*scale))for a in v])
            for face in mesh.polygons:self.face([offset+i for i in face.vertices],t)
            bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh);bpy.data.curves.remove(f)
        self.end('字面')
    self.env.items.append(dict(item=self.id,title=self.title,ref=self.ref,group=self.bank,origin=list(self.origin),contacts=self.check,components=self.parts,sweeps=len(self.sw),words=[v[1]for v in self.words]))
    return self
