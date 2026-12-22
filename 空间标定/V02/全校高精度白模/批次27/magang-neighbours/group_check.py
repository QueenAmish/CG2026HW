"""Fresh append of the signed colour collections, all R17.2 approach faces and six measured neighbours."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from verify import area_tree
from collections import defaultdict
DEST=HERE/'只读复核'
GROUP=HERE/'组验'
def convex(rows):
 pts=sorted(set((float(x),float(y)) for x,y in rows))
 def d(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
 a=[]
 for seq in [pts,pts[::-1]]:
  b=[]
  for v in seq:
   while len(b)>1 and d(b[-2],b[-1],v)<=0:b.pop()
   b.append(v)
  a+=b[:-1]
 return a
def xyz(ob):
 v=np.empty(len(ob.data.vertices)*3,dtype='f')
 ob.data.vertices.foreach_get('co',v);m=np.asarray(ob.matrix_world)
 return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def measurements(n,objs,md):
 o=np.asarray(md['frame']['origin']);axes=np.asarray(md['frame']['axes']);z={r['id']:r['floor_z_m'] for r in md['levels']}
 walls=[];bays=[]
 for ob in objs:
  name=ob['component_id'];k=ob['layer_id']
  if k not in ['L1','L2','L3','L4']:continue
  if not (name.endswith(('.Masonry.S','.Masonry.N'))or ob['role']=='balcony'):continue
  world=xyz(ob);pos=(world[:,:2]-o)@axes.T;dv=world[:,2]-z[k]
  if ob['role']=='balcony':
   # Underside of the structural shelf, excluding outer drip returns and rail caps.
   plate=pos[np.abs(dv+.144)<.0002];assert len(plate)>=4
   x,y=plate.min(0);X,Y=plate.max(0)
   near=max(y,Y) if y<0 else min(y,Y)
   outer=y if y<0 else Y
   ends=np.array([[x,outer],[X,outer]])@axes+o
   bays.append(dict(component_id=name,level=k,side='S'if y<0 else'N',x=[x,X],y=[y,Y],mid_x=(x+X)/2,
     slab_width=X-x,projection=abs(near-outer),slab_world_front=ends.tolist(),outline_world=(np.array([[x,y],[X,y],[X,Y],[x,Y]])@axes+o).tolist(),
     overall_with_trim_world=convex(world[:,:2])))
  else:
   # Horizontal probe through each real wall. Opening edges come from the
   # actual vertical faces intersecting the horizontal section plane.
   wall=area_tree([ob]);col=name[-1]
   cut=1.343
   start=pos[:,0].min();end=pos[:,0].max()
   y=np.mean([pos[:,1].min(),pos[:,1].max()])
   bound=[start,end]
   for e in ob.data.edges:
    i,j=e.vertices
    if (dv[i]-cut)*(dv[j]-cut)>=0:continue
    bound.append(pos[i,0]+(pos[j,0]-pos[i,0])*(cut-dv[i])/(dv[j]-dv[i]))
   edges=sorted(set(round(float(u),4) for u in bound))
   clear=[]
   for u,v in zip(edges,edges[1:]):
    if v-u<.001:continue
    p=np.array([(u+v)/2,y-.451])@axes+o
    if wall((*p,z[k]+cut),(*axes[1],0),.91)[0] is None:clear.append([u,v])
   walls.append(dict(component_id=name,level=k,side=col,x=[start,end],surface_y=pos[:,1].min() if col=='S'else pos[:,1].max(),probe_z=z[k]+cut,apertures=clear))
 assert len(walls)==8 and len(bays)==(8 if n==53 else 16),(n,len(walls),len(bays))
 return dict(scene_sha256=sha(root(n)/'scene.blend'),part_id=md['part_id'],frame=md['frame'],walls=walls,balconies=bays)
def raw(sc,id,v,f,shade):
 mesh=bpy.data.meshes.new(id);mesh.from_pydata(v,[],f);mesh.update()
 material=bpy.data.materials.new(id);material.diffuse_color=(*shade,1.);mesh.materials.append(material)
 ob=bpy.data.objects.new(id,mesh);sc.collection.objects.link(ob);return ob
def append(sc,n):
 path=root(n)/'scene.blend';md=read(root(n)/'model.json')
 keys=[f'R172_{a}_{n:06d}'for a in ['Out','In']]
 with bpy.data.libraries.load(str(path),link=False)as(src,dst):
  assert set(keys)<=set(src.collections)
  dst.collections=list(keys)
 for c in dst.collections:sc.collection.children.link(c)
 bpy.context.view_layer.update()
 exterior=list(dst.collections[0].all_objects)
 all_items=list(dst.collections[1].all_objects)+exterior
 parts={o['component_id']:o for o in all_items if o.type=='MESH'}
 assert len(parts)==len(all_items) and all(o['part_id']==md['part_id']for o in parts.values())
 errors=[]
 for c in md['control_points']:
  ob=parts[c['component_id']]
  errors.append((ob.matrix_world@ob.data.vertices[c['vertex_index']].co-Vector(c['expected_xyz'])).length)
 assert max(errors)<.01
 outer=[];nv=0
 for o in exterior:
  q=xyz(o);outer+=convex(q[:,:2]);nv+=len(q)
 result=dict(sha256=sha(path),part_id=md['part_id'],school=SCHOOL[n],mesh_count=len(all_items),exterior_count=len(exterior),vertices=nv,
   hull=convex(outer),max_control_error=max(errors),controls=len(errors),collections=[c.name for c in dst.collections])
 print('appended',n,len(all_items),max(errors),flush=True)
 return result,exterior,all_items,md
def trace_paths(d,sources,surface,paver,obstacle):
 result={};errors=[]
 for n in (87,100,112):
  k=f'{n:06d}';routes=read(root(n)/'contacts_R172.json')['paths']
  for path in routes:
   name=k+'-'+path['id'];record=sources['route_metadata'][name]
   q=np.array(path['existing_ground_only_xyz'])[:,:2]
   if n==87:
    # Last short tangent is normal to the actual tread edge, as in public_alignment().
    v=np.subtract(path['toe_left_center_right_xyz'][2],path['toe_left_center_right_xyz'][0])
    r=np.array([v[1],-v[0]]);r/=np.linalg.norm(r)
    if r@(q[-1]-q[-2])<0:r=-r
    mid=q[-1]-r*(1.57 if path['id']=='N'else 1.89)
    q=np.insert(q,len(q)-1,mid,0)
   L=sum(math.dist(a,b)for a,b in zip(q,q[1:]))
   assert abs(L-record['length_m'])<.002,(L,record['length_m'])
   support=defaultdict(int);profile=[];height=[];witness=[];distance=0
   for a,b in zip(q,q[1:]):
    length=math.dist(a,b);u=(b-a)/length;normal=np.array([-u[1],u[0]])
    for t in np.linspace(0,length,math.ceil(length/.102),endpoint=False):
     center=a+t*u;tr=[]
     for ot in (-.448,0,.448):
      xy=center+normal*ot
      g,who,_=surface((*xy,32),(0,0,-1),30.)
      pad,slab,_=paver((*xy,32),(0,0,-1),30.)
      if g is None:errors.append([name,'surface missing',xy.tolist()]);continue
      at=g[2]
      if pad and pad[2]>=at-.002:at=pad[2];who=slab
      support[who]+=1
      hit,group,dist=obstacle((*xy,at+.214),(0,0,1),1.72)
      if hit:errors.append([name,group,xy.tolist(),dist])
      tr.append(round(at,5))
      if ot==0:
       profile.append([distance+t,*xy,at]);height.append(g[2])
     if tr:witness.append([distance+t,*tr])
    distance+=length
   first=path['treads'][0]
   nose=np.asarray(first['edge_xyz']);v=nose[2]-nose[0]
   stops=[]
   for t in np.linspace(.11,.89,9):
    xy=nose[0,:2]+v[:2]*t-u*.036
    g,_,_=surface((*xy,32),(0,0,-1),30.)
    pad,slab,_=paver((*xy,32),(0,0,-1),30.)
    high=max(g[2],pad[2]if pad else -1)
    stops.append([*xy,high,nose[1,2]-high,slab])
   stairs=[p[3]for p in stops]
   result[name]=dict(section_count=len(profile),total_span=L,geometry_samples=sum(support.values()),
    surface_hits=dict(support),max_adjacent_center_step_m=float(np.max(np.abs(np.diff(np.asarray(profile)[:,-1])))),
    first_rise_min_max_m=[min(stairs),max(stairs)],actual_tread_approach=stops,controller_max_slope=record['max_slope'],
    effective_span_in_plan_m=record['min_width'],plan_xy=q.tolist(),longitudinal_x_y_z_m=profile,cross_m=witness)
   print(name,dict(support),len(errors),[min(stairs),max(stairs)],flush=True)
 return result,errors
def main():
 assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
 # An interrupted run may still hold the old colour library after a grade
 # revision. Do not publish its checks against a different surface.
 pending=read(root(100)/'model.json').get('apron_alignment')
 if not pending:
  print('329 awaits 172 toe alignment, group preview deferred.',flush=True);return
 assert pending['excerpt_sha256']==sha(HERE/'329原位坡脚.npz')
 GROUP.mkdir(exist_ok=True);DEST.mkdir(exist_ok=True)
 bpy.ops.wm.read_factory_settings(use_empty=True)
 sc=bpy.context.scene;sc.unit_settings.system='METRIC'
 base=read(HERE/'context.json');surf=read(HERE/'原位公面依据.json')
 records={};project=[];idset=set();cad={};old=[];active={};all_new=[]
 for n in [87,100,112,53,54,55,56,57,58]:
  x,exterior,all_items,md=append(sc,n)
  ids={o['component_id']for o in all_items};assert not ids&idset;idset|=ids
  records[str(n)]=x;project+=exterior;active[n]=all_items
  if n in (53,54):cad[str(n)]=measurements(n,exterior,md)
  if n in (87,100,112):
   rawmesh=base['massing'][str(n)]
   old.append(raw(sc,'Former.'+str(n),rawmesh['vertices_world'],rawmesh['triangles'],(.68,.68,.68)))
   all_new.extend(all_items)
 save(DEST/'既有实网局部量测.json',cad)
 # Public ground and empty topological strip under the basement are already reconciled.
 d=np.load(HERE/'private/site172.npz');earth=[];paths=[]
 for flag,col in [(True,(.462,.457,.428)),(False,(.253,.314,.217))]:
  v=d['tri'][d['road']==flag].reshape(-1,3);earth.append(raw(sc,'R17.2.cut.'+str(flag),v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),col))
 for k in ['000087','000100','000053','000054','000055','000058']:
  v=d[k+'v'];faces=[tuple(int(j)for j in f if j>=0)for f in d[k+'f']]
  paths.append(raw(sc,'R17.2.walk.'+k,v.tolist(),faces,(.672,.622,.557)))
 bpy.context.view_layer.update()
 plots,incidents=trace_paths(d,surf,area_tree(earth),area_tree(paths),area_tree(project))
 save(GROUP/'三栋与六邻楼同坐标回读.json',dict(sha256_source=base['source_sha256'],buildings=records,object_ids=len(idset),
  approach=plots,issues=incidents,passed=not incidents,scope='原位链接片内三栋及批次25之053至058。全组外壳参与净空射线。采用总图铺装和329末段过渡。'))
 for o in old:o.hide_render=True
 sc.render.engine='BLENDER_WORKBENCH';sc.render.threads_mode='FIXED';sc.render.threads=2
 sc.world=bpy.data.worlds.new('Sky');sc.world.color=(.897,.903,.915)
 if not bpy.context.preferences.studio_lights.get('residence.sl'):
  bpy.context.preferences.studio_lights.load(str(HERE/'residence.sl'),'STUDIO')
 sc.display.render_aa='8';shade=sc.display.shading
 shade.light='STUDIO';shade.studio_light='residence.sl';shade.color_type='MATERIAL'
 shade.show_specular_highlight=False;shade.show_object_outline=False;shade.show_cavity=True;shade.cavity_type='BOTH'
 shade.show_shadows=True;shade.shadow_intensity=.27;sc.display.light_direction=(-.451,.481,-.843)
 sc.view_settings.view_transform='Standard'
 camera=bpy.data.objects.new('Group survey',bpy.data.cameras.new('Group survey'));sc.collection.objects.link(camera);sc.camera=camera
 sc.render.resolution_percentage=100;sc.render.resolution_x=1576;sc.render.resolution_y=994
 sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=95
 views={}
 def shot(key,eye,tgt,scale=None,previous=False,lens=36,crop=False):
  for ob in old:ob.hide_render=not previous
  for ob in all_new:ob.hide_render=previous
  camera.location=eye;camera.rotation_euler=(Vector(tgt)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
  c=camera.data;c.lens=lens;c.clip_start=.097;c.clip_end=700
  c.type='ORTHO'if scale else'PERSP';c.ortho_scale=scale or 145.
  c.shift_x=-71/568 if crop else 0;c.shift_y=190/568 if crop else 0
  sc.render.resolution_y=805 if crop else 994
  sc.render.image_settings.color_mode='BW' if crop or 'mass' in key else 'RGB'
  sc.render.filepath=str(GROUP/(key+'.jpg'));bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
  views[key]=dict(eye=eye,target=list(tgt),scale=scale,lens=lens)
 eye=Vector((372.50,427.11,161.65));az=3.18;pitch=.84
 aim=eye+Vector([math.sin(az)*math.cos(pitch),math.cos(az)*math.cos(pitch),-math.sin(pitch)])*230.
 for old_state,prefix in [(True,'A'),(False,'B')]:
  shot(prefix+'_match0712',list(eye),list(aim),previous=old_state,lens=940.01*36/568,crop=True)
  shot(prefix+'_mass', (427,126,90),(379,236,22),153.5,previous=old_state)
 shot('C_top',(377,235,225),(377,235,22),145.)
 shot('D_shared',(310,221,48),(330,226,21),44.)
 shot('E_turn',(404,278,29),(412,263,16.5),25.8)
 for n in [87,100,112]:
  s=Site(n);w=read(root(n)/'contacts_R172.json')
  for p in w['paths']:
   a=np.asarray(p['threshold_xyz']);b=np.asarray(p['toe_left_center_right_xyz'][1]);f=p['id']
   offset=-s.t if f=='S' else s.t
   loc=b[:2]+offset*4.59+s.e*(-2.1 if n!=100 else -1.93)
   tgt=.54*a+.46*b
   shot('F_'+str(n)+'_'+f,[*loc,b[2]+1.649],[*tgt[:2],tgt[2]+.63],lens=25.9)
 save(GROUP/'同机位.json',views)
if __name__=='__main__':main()
