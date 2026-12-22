"""Shared mesh primitives and serialization. No rooms or plans live here."""
from reference import *
import bpy,sys,runpy
from math import sin,cos,pi,sqrt,hypot
from types import SimpleNamespace
from mathutils import Vector,Matrix
from collections import Counter
from shades import material,neutral
QUAD=((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
class Batch:
 def __init__(self):
  self.vertices=[];self.faces=[];self.colors=[];self.smooth=[];self.leaves=[];self.fittings=[];self.stanchions=[]
 def add(self,v,f,k):
  offset=len(self.vertices);self.vertices.extend(v)
  self.faces.extend(tuple(i+offset for i in x) for x in f)
  if isinstance(k,(tuple,list)):self.colors.extend(k)
  else:self.colors.extend([k]*len(f))
class Shape:
 def __init__(self,mesh,base=(0.,0.,0.),r=(1.,0.),n=(0.,1.)):
  self.data=mesh;self.base=base;self.r=r;self.n=n;self.flip=(r[0]*n[1]-n[0]*r[1])<0
 def xy(self,x,y):
  return (self.r[0]*x+self.n[0]*y,self.r[1]*x+self.n[1]*y)
 def at(self,x,y,z):
  q,t=self.xy(x,y);a,b,c=self.base
  return a+q,b+t,c+z
 def offset(self,x=0,y=0,z=0,r=(1,0),n=(0,1)):
  return Shape(self.data,self.at(x,y,z),self.xy(*r),self.xy(*n))
 def oriented(self,x=0,y=0,z=0,angle=0):
  a=angle*pi/180;return self.offset(x,y,z,(cos(a),sin(a)),(-sin(a),cos(a)))
 def poly(self,v,f,k):
  if self.flip:f=[x[::-1]for x in f]
  self.data.add([self.at(*x)for x in v],f,k)
 def box(self,x,X,y,Y,z,Z,k):
  x,X=sorted([x,X]);y,Y=sorted([y,Y]);z,Z=sorted([z,Z])
  if min(X-x,Y-y,Z-z)<.00008:raise ValueError(('invalid box',x,X,y,Y,z,Z,k))
  self.poly([(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],QUAD,k)
 def cube(self,x,y,z,dx,dy,dz,k):self.box(x-dx*.5,x+dx*.5,y-dy*.5,y+dy*.5,z,z+dz,k)
 def stanchion(self,x,y,z,dx,dy,dz,k):
  self.data.stanchions.append([len(self.data.vertices),len(self.data.faces)])
  self.cube(x,y,z,dx,dy,dz,k)
 def bands(self,rows,k,cap=True):
  m=len(rows);n=len(rows[0]);assert all(len(row)==n for row in rows)
  faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)for i in range(m-1)for j in range(n)]
  if cap:faces+=[tuple(range(n-1,-1,-1)),tuple(range((m-1)*n,m*n))]
  self.poly([p for row in rows for p in row],faces,k)
 def soft(self,x,X,y,Y,z,Z,k,ch=.025):
  c=min(ch,(X-x)*.39,(Y-y)*.39,(Z-z)*.39);b=c*.45
  def outline(d,h):
   return [(x+c,y+d,h),(X-c,y+d,h),(X-d,y+c,h),(X-d,Y-c,h),(X-c,Y-d,h),(x+c,Y-d,h),(x+d,Y-c,h),(x+d,y+c,h)]
  self.bands([outline(b,z),outline(0,z+b),outline(0,Z-b),outline(b,Z)],k)
 def roundbox(self,x,X,y,Y,z,Z,k,r=.05,N=3,bulge=0):
  r=min((X-x)*.43,(Y-y)*.43,(Z-z)*.46,r)
  assert r>0,(x,X,y,Y,z,Z)
  def row(rad,H):
   corners=[(X-r,Y-r),(x+r,Y-r),(x+r,y+r),(X-r,y+r)]
   return [(u+rad*cos((j+i/N)*pi*.5),v+rad*sin((j+i/N)*pi*.5),H)for j,(u,v) in enumerate(corners)for i in range(N+1)]
  body=[row(max(r*cos(j*pi/6),.0007),z+r+r*sin(j*pi/6))for j in range(-3,1)]
  if bulge:body.append(row(r+bulge,(z+Z)*.5))
  body.extend(row(max(r*cos(j*pi/6),.0007),Z-r+r*sin(j*pi/6))for j in range(4))
  start=len(self.data.faces);self.bands(body,k)
  self.data.smooth.append((start,len(self.data.faces)-2))
 def tube(self,p,q,r,k,n=8,r2=None):
  a=Vector(p);b=Vector(q);ax=(b-a).normalized()
  if (a-b).length<1.e-5:raise ValueError('zero length')
  u=Vector((1,0,0)) if abs(ax.x)<.8 else Vector((0,1,0))
  v=ax.cross(u).normalized();u=v.cross(ax)
  dirs=[u*cos(i*2*pi/n)+v*sin(i*2*pi/n)for i in range(n)]
  self.bands([[tuple(a+x*r)for x in dirs],[tuple(b+x*(r if r2 is None else r2))for x in dirs]],k)
 def spindle(self,x,y,rings,k,n=12,aspect=1.):
  self.bands([[(x+r*cos(i*2*pi/n),y+aspect*r*sin(i*2*pi/n),h)for i in range(n)]for r,h in rings],k)
 def bar(self,x,y,X,Y,z,h,w,k):
  L=hypot(X-x,Y-y);c=(X-x)/L;s=(Y-y)/L
  self.offset(x,y,z,(c,s),(-s,c)).box(0,L,-w/2,w/2,0,h,k)
 def loop(self,x,y,z,r,w,k,n=10,aspect=1.):
  row=lambda rad,h:[(x+rad*cos(i*2*pi/n),y+aspect*rad*sin(i*2*pi/n),h)for i in range(n)]
  self.bands([row(r-w,z),row(r,z),row(r,z+w),row(r-w,z+w),row(r-w,z)],k,cap=False)
def tri_context(scene,s):
 """Only the original public faces. The temporary reference never enters either appendable collection."""
 meta=read(HERE/'context.json')
 root=bpy.data.collections.new('原位查读 · 公共面及邻栋｜不入库');scene.collection.children.link(root)
 def raw(n,v,f,k):
  m=bpy.data.meshes.new(n);m.from_pydata(v,[],f);m.update()
  o=bpy.data.objects.new(n,m);root.objects.link(o);o['reference_only']=True
  m.materials.append(neutral(k));return o
 access=np.asarray([(0,0)])
 lo=np.minimum(-35,access.min(axis=0)-2.0);hi=np.maximum(35,access.max(axis=0)+2.0)
 mask=(s.lo<hi).all(axis=1)&(s.hi>lo).all(axis=1)
 for yes,clr in [(True,'pave'),(False,'grass')]:
  sub=np.load(s.home/'R17_window.npz');v=sub['tri'][sub['road']==yes].reshape(-1,3)
  if len(v):raw('Ref.R17.'+clr,v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),clr)
 for ident,d in meta['massing'].items():
  if int(ident)==s.n:continue
  if np.linalg.norm(np.mean(np.array(d['world_bounds'])[:,:2],axis=0)-s.o)>52:continue
  mesh=raw('Ref.Old.'+ident,d['vertices_world'],d['triangles'],'context')
  mesh['part_id']=d['part_id'];mesh.hide_render=True
 return root
class House:
 def __init__(self,n):
  self.s=s=Site(n);self.a=a=SimpleNamespace(**runpy.run_path(str(s.home/'architecture.py')))
  self.grade=Site(n,bend=True)if n==100 else s
  self.surfaces=read(s.home/'构造放样.json')
  self.id=f'{n:06d}';self.name=f'M27.{s.school}';self.entries={};self.rooms={};self.n=n
  self.levels=a.levels
  self.manifest={k:s.src[k]for k in ('part_id','entity_id','geometry_revision')}
  self.manifest.update(scene=self.name,school_number=s.school,collection='Campus_Model',
   levels=[dict(id=k,floor_z_m=z,state='inferred')for k,z in self.levels.items()],
   rooms=[],paths=[],site_contacts=[],control_points=[],frame={'origin':s.o.tolist(),'axes':s.mat.tolist(),'E':a.W,'N':a.D},
   ground_source_sha256=s.context['source_sha256'],display='R17.2.B27',approach=[],portals=[],stairs=[],access_nodes=[])
  assert read(s.home/'evidence.json')['part_id']==self.manifest['part_id']
  self.w=a.W;self.d=a.D;self.t=a.T;self.z=a.levels['L1'];self.Z=max(a.levels.values());self.basis=s.mat
  self.stamp='Site';self.o=0;self.current=None
  if n==100:
   self.manifest['apron_alignment']=dict(source_sha256=read(HERE/'原位公面依据.json')['sha256']['329坡脚连续过渡.npz'],
    excerpt_sha256=sha(HERE/'329原位坡脚.npz'),changed_components=['M27.329.Site.Toe'],
    scope='只调整外缘 88 mm 勒脚线，使其沿 R17.2 已批准的改坡面随坡。主体基床、所有门阶及路点均保持。')
  self.control_ids=[];self.seq=Counter()
 def batch(self,cid,role,outer=True,walk='obstacle',room=None,src='DES',state='inferred',level=None):
  key=(level or self.stamp)+'.'+cid
  assert key not in self.entries,key
  mesh=Batch();full=self.name+'.'+key
  self.entries[key]=(mesh,dict(role=role,component_id=full,evidence_state=state,walk_role=walk,source_ids_json=json.dumps(list(dict.fromkeys(src.split()+['DES']))),layer_id=(level or self.stamp),assembly='out'if outer else'in',room_id=room or''))
  if room:
   assert room in self.rooms,room
   if role in ['furniture','equipment','fixture']:self.rooms[room]['fixture_ids'].append(full)
  return Shape(mesh)
 def part(self,*args,**kwargs):return self.batch(*args,**kwargs).offset(z=self.o)
 def auto(self,k,role,**kw):
  ix=self.seq[(self.stamp,k)];self.seq[(self.stamp,k)]+=1
  return self.part(k+f'.{ix+1:02d}',role,**kw)
 def room(self,short,name,use,bounds=None):
  key=self.name+'.'+self.stamp+'.'+short;assert key not in self.rooms
  self.rooms[key]=dict(id=key,level=self.stamp,name=name,use=use,state='inferred',fixture_ids=[],local_clear_box=bounds)
  return key
 def route(self,id,pts,width=.255,level=None,coordinates='local'):
  foot=[self.s.w(*p) for p in pts]if coordinates=='local'else pts
  self.manifest['paths'].append(dict(id=(level or self.stamp)+'.'+id,level=level or self.stamp,points=foot,clearance_m=width))
 def witness(self,key):self.control_ids.append(self.stamp+'.'+key)
 def contact(self,key,x,y,z):
  self.manifest['site_contacts'].append(dict(id=key,xyz=self.s.w(x,y,z)))
 def flush(self):
  if hasattr(self,'handrails'):
   from flight import handrails
   handrails(self)
  bpy.ops.wm.read_factory_settings(use_empty=True)
  prefs=bpy.context.preferences.filepaths;prefs.save_version=0;prefs.file_preview_type='NONE'
  sc=bpy.context.scene;sc.name=self.name;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
  sc.render.engine='BLENDER_WORKBENCH';sc.render.threads_mode='FIXED';sc.render.threads=2
  sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
  sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_cavity=True;sc.display.shading.cavity_type='BOTH'
  sc.display.shading.curvature_ridge_factor=1.05;sc.display.shading.curvature_valley_factor=1.15
  sc.display.shading.cavity_ridge_factor=.88;sc.display.shading.cavity_valley_factor=1.75
  sc.display.shading.show_object_outline=False;sc.display.shading.show_specular_highlight=False
  sc.view_settings.view_transform='Standard';sc.world=bpy.data.worlds.new('White');sc.world.color=(.86,.88,.90)
  def child(n,parent):
   col=bpy.data.collections.new(n);parent.children.link(col);return col
  campus=child('Campus_Model',sc.collection)
  cols={k:child('R172_'+k.capitalize()+'_'+self.id,campus) for k in ['out','in']}
  groups={};objs={};colormap={}
  for key,(mesh,attrs)in self.entries.items():
   if not mesh.faces:raise RuntimeError('empty '+key)
   name=attrs['component_id'];m=bpy.data.meshes.new(name)
   m.from_pydata(mesh.vertices,[],mesh.faces);m.update()
   ks=list(dict.fromkeys(mesh.colors));colormap[key]=ks
   for k in ks:m.materials.append(neutral(k))
   if len(ks)>1:
    palette={k:j for j,k in enumerate(ks)}
    m.polygons.foreach_set('material_index',np.array([palette[c]for c in mesh.colors],dtype='i'))
   if mesh.smooth:
    flags=np.zeros(len(mesh.faces),dtype=bool)
    for a,b in mesh.smooth:flags[a:b]=True
    m.polygons.foreach_set('use_smooth',flags)
   ob=bpy.data.objects.new(name,m)
   k=attrs['assembly'];group=(k,attrs['layer_id'])
   if group not in groups:groups[group]=child(self.name+'_'+'.'.join(group),cols[k])
   groups[group].objects.link(ob);ob.location=(*self.s.o,0);ob.rotation_euler.z=math.atan2(*self.s.e[::-1]);objs[key]=ob
   for id in ['part_id','entity_id','geometry_revision']:ob[id]=self.manifest[id]
   for ak,av in attrs.items():ob[ak]=av
   if mesh.leaves:
    ob['leaves_json']=json.dumps(mesh.leaves)
    self.manifest.setdefault('leaves',{})[name]=mesh.leaves
   if mesh.fittings:
    ob['fittings_json']=json.dumps(mesh.fittings)
    self.manifest.setdefault('fittings',{})[name]=mesh.fittings
   if mesh.stanchions:
    ob['stanchions_json']=json.dumps(mesh.stanchions)
    self.manifest.setdefault('stanchions',{})[name]=mesh.stanchions
   if key in self.control_ids:
    self.manifest['control_points'].append(dict(component_id=name,vertex_index=0,expected_xyz=self.s.w(*mesh.vertices[0])))
  self.manifest['rooms']=list(self.rooms.values())
  self.manifest['mesh_counts']={'objects':len(objs),'faces':sum(len(m.faces)for m,d in self.entries.values()),'vertices':sum(len(m.vertices)for m,d in self.entries.values())}
  self.manifest['review_state']='maker_review_pending'
  self.manifest['cut_ground']=self.a.cut
  self.manifest['school_name']=self.a.name
  self.manifest['source_outline']=self.s.src['frozen_plan']
  root=self.s.home;save(root/'model.json',self.manifest)
  context=tri_context(sc,self.s)
  bpy.context.view_layer.update()
  bpy.ops.wm.save_as_mainfile(filepath=str(root/'model.blend'),compress=True,copy=True)
  for q in list(context.objects):bpy.data.objects.remove(q,do_unlink=True)
  bpy.data.collections.remove(context)
  for col in cols.values():campus.children.unlink(col);sc.collection.children.link(col)
  bpy.data.collections.remove(campus)
  for key,ob in objs.items():
   for i,k in enumerate(colormap[key]):ob.data.materials[i]=material(k,self.n)
  sc.name=self.name+'.R172';sc.render.engine='CYCLES';sc.view_settings.view_transform='AgX'
  bpy.data.orphans_purge(do_recursive=True)
  bpy.ops.wm.save_as_mainfile(filepath=str(root/'scene.blend'),compress=True,copy=True)
  print('built',self.id,self.manifest['mesh_counts'],flush=True)

