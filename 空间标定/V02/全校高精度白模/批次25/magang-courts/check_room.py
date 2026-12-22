"""Independent, disabled-autoexec reopen. Read actual face triangles, stair noses and in-place entries."""
import sys,runpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
import bpy, mathutils,hashlib
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from collections import defaultdict
def area_tree(objects):
 points=[];poly=[];owner=[]
 for ob in objects:
  m=ob.data;T=ob.matrix_world;n=len(points);points.extend([T@v.co for v in m.vertices])
  poly.extend([[n+i for i in p.vertices]for p in m.polygons])
  owner.extend([ob.name]*len(m.polygons))
 bvh=BVHTree.FromPolygons(points,poly,all_triangles=False)
 def ray(a,b,dist=100):
  hit,normal,index,d=bvh.ray_cast(Vector(a),Vector(b),dist)
  return (None,None,None)if hit is None else(tuple(hit),owner[index],float(d))
 return ray
def meshkeys(objects):
 res={}
 for ob in objects:
  c=ob.get('component_id');assert c and c not in res
  m=ob.data;v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v)
  corners=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',corners)
  indices=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_start',indices)
  key=hashlib.sha256(np.asarray(ob.matrix_world,dtype='f').tobytes()+v.tobytes()+corners.tobytes()+indices.tobytes()).hexdigest()
  res[c]=(key,ob.get('assembly'),ob.get('room_id'))
 return res
def audit(n):
 s=Site(n);home=s.home;md=read(home/'model.json');contacts=read(home/'contacts_R172.json')
 bpy.ops.wm.open_mainfile(filepath=str(home/'model.blend'),load_ui=False)
 bpy.context.view_layer.update()
 meshes=list(bpy.data.collections['Campus_Model'].all_objects);ww=meshkeys(meshes)
 out=[o for o in meshes if o['assembly']=='out']
 ground=[o for o in bpy.context.scene.objects if o.name.startswith('Ref.R17.')]
 wall=[o for o in meshes if o.get('role')=='wall']
 plinth=[o for o in meshes if o.name.endswith('Footplate')];steps=[o for o in meshes if o.name.endswith('Entry.Stone')]
 assert ground and plinth and len(steps)==1
 G=area_tree(ground);P=area_tree(plinth);S=area_tree(steps);C=area_tree(meshes)
 def down(p,ray=G,h=.31):
  hit,k,d=ray((p[0],p[1],p[2]+h),(0,0,-1),h+5)
  if hit is None:raise AssertionError((p,'no support'))
  return hit[2]
 def actual_q(p,q,t):return [v+(l-v)*t for v,l in zip(p,q)]
 approach=md['approach'];errors=[];groundgap=[];incidents=defaultdict(list);clear=[];shoulder=0;foot_diff=[];nearest_wall=[]
 for j,p in enumerate(approach):
  # The last station terminates under the nose of step 1.
  if j==len(approach)-1:continue
  dx,dy,dz=np.subtract(approach[j+1],p);nrm=math.hypot(dx,dy)
  for side in [-.51,0,.51]:
   q=[p[0]+dy/nrm*side,p[1]-dx/nrm*side,p[2]]
   z=down(q)
   if not side:groundgap.append(abs(z-q[2]))
   test,owner,dist=C([*q[:2],z+.20],(0,0,1),1.66)
   if test:incidents['approach'].append([j,owner])
   shoulder+=1
 for face,x,y,z in md['footing_pairs']:
  m=down((x,y,z));p=down((x,y,z),P,.05)
  groundgap.append(abs(m-z));foot_diff.append((p-m))
 stepdiff=[];embed=[]
 for j,p in enumerate(contacts['treads']):
  a,b,c=p['edge_xyz'];q=p['center_xyz']
  for t in [.035,.25,.50,.75,.965]:
   e=actual_q(a,c,t);q0=[e[i]+.42*(q[i]-b[i])for i in range(3)]
   stepdiff.append(abs(down(q0,S)-q[2]))
   z=down(q0)
   pt,k,dist=S((q0[0],q0[1],z-1),(0,0,1),1.20)
   if not pt:incidents['step'].append([j,t])
   else:embed.append(z-pt[2])
 first=[]
 for p in contacts['toe_left_center_right_xyz']:
  z=down(p);groundgap.append(abs(p[2]-z));first.append(contacts['treads'][0]['center_xyz'][2]-z)
 pairs=[x for x in meshes if x.get('role')=='floor'and x.get('layer_id')=='L1'];F=area_tree(pairs)
 # Test ground against actual floor faces across the footprint.
 z0=md['levels'][0]['floor_z_m'];gaps=[]
 for x in np.arange(-md['frame']['E']+.04,md['frame']['E'],.213):
  for y in np.arange(-md['frame']['N']+.04,md['frame']['N'],.213):
   p=s.w(x,y,z0);floor=down(p,F);z=down(p,G,5.)
   gaps.append(floor-z)
   if floor-z<.015:incidents['ground'].append(p)
 for row in md['paths']:
  name=row['id'];points=row['points']
  for j,(a,b)in enumerate(zip(points,points[1:])):
   dx,dy,dz=np.subtract(b,a);L=math.hypot(dx,dy)
   if L<1.e-5:continue
   width=max(.198,float(row['clearance_m']))
   signs=(-width,0,width)
   for height in (.49,.94,1.52,1.80):
    for side in signs:
     test,owner,dist=C([a[0]+dy/L*side,a[1]-dx/L*side,a[2]+height],Vector((dx,dy,dz)).normalized(),math.dist(a,b))
     if test:incidents['side'].append([name,j,owner,height,round(side,3)])
   for k in np.linspace(0.,1.,max(2,int(math.ceil(L/.112)))):
    p=actual_q(a,b,k)
    for offset in signs:
     u=p[0]+dy/L*offset;v=p[1]-dx/L*offset
     # At a nosing the interpolated foot line can be 95 mm into the next tread.
     hit,owner,d=C((u,v,p[2]+.206),(0,0,1),3.2)
     clear.append(3.406 if d is None else d+.206)
     if d is not None and d+.206<1.84:incidents['headroom'].append([name,j,owner,round(d+.206,4)])
     h0,solid,d0=C((u,v,p[2]+.204),(0,0,-1),.435)
     if h0 is None:incidents['feet'].append([name,j,round(k,3),offset])
     elif abs(h0[2]-p[2])>.179 and '.ascend.'not in name:incidents['level'].append([name,j,solid])
 # Opening at shoulder height, sampled in its wall plane without using the modeled nominal clearance.
 widths=[]
 for q in md['portals']:
  a=q['xyz'];u,v=s.e if q['side']in ('S','N','X')else s.t
  def at(sign):return C((a[0],a[1],a[2]+1.174),(u*sign,v*sign,0),2.5)
  lo,hi=at(-1),at(1);width=lo[-1]+hi[-1]
  # Slide panels occupy distinct depth planes. Count each and include the nearest jamb at the throat.
  sizes=[width]
  for off in [-.158,-.127,-.087,-.06,-.033,-.018,0,.018,.033,.06,.087,.127,.158]:
   for test_z in [.527,.966,1.164,1.798]:
    point=(a[0]-v*off,a[1]+u*off,a[2]+test_z)
    ds=[C(point,(u*sign,v*sign,0),q['raw']*.57)[-1]for sign in [-1,1]]
    if all(d is not None for d in ds):sizes.append(sum(ds))
  widths.append(dict(level=q['level'],name=q['id'],type=q['kind'],wall_plane_m=round(width,5),throat_m=round(min(sizes),5),nominal_m=q['raw']))
  if min(sizes)<.70:incidents['door'].append([q['id'],lo[1],hi[1],round(min(sizes),3)])
 panels={o.name:o for o in meshes if '.Masonry.' in o.name}
 masonry={k:area_tree([ob])for k,ob in panels.items()};windows=[]
 for window in (o for o in meshes if '.Window.'in o.name):
  key=window.name.replace('.Window.','.Masonry.').rsplit('.',1)[0]
  side=key[-1];along=0 if side in 'NS'else 1
  origin=np.array(window.bound_box).mean(axis=0)
  orig=np.array(panels[key].bound_box)
  origin[1-along]=float(orig[:,1-along].mean())
  depth=float(np.ptp(orig[:,1-along]))
  vdir=np.array([*s.mat[along],0]);normal=np.array([*s.mat[1-along],0])
  p=np.array(s.w(*origin))
  check=masonry[key]
  if check(p-normal,normal,2.)[0]is not None:incidents['window_sealed'].append(window.name)
  horizontal=[check(p,vdir*sign,5.)[-1]for sign in [-1,1]]
  vertical=[check(p,(0.,0.,sign),4.)[-1]for sign in [-1,1]]
  if any(v is None for v in horizontal+vertical):incidents['window_return'].append(window.name);continue
  windows.append(dict(id=window.name,width_m=round(sum(horizontal),5),height_m=round(sum(vertical),5),thickness_m=round(depth,5)))
  if depth<.12 or min(sum(horizontal),sum(vertical))<.30:incidents['window_size'].append(window.name)
 rib_probes=[];vent_checks=[]
 for v in md.get('slope_checks',[]):
  if v['kind']=='vent':
   point,inside=v['outer'],v['inner'];vec=Vector(inside)-Vector(point)
   hit,ob,d=C(point,vec.normalized(),vec.length)
   vent_checks.append([v['key'],ob,round(vec.length,6)])
   if hit:incidents['vent'].append([v['key'],ob])
  if v['kind']=='pier':
   Q=area_tree([o for o in meshes if o.name.endswith(v['key'])])
   for p in v['probes']:
    z=down(p)
    hit,k,d=Q([p[0],p[1],z-.7],(0,0,1),.76)
    if not hit or z-hit[2]<.03:incidents['pier'].append([v['key'],p])
    else:rib_probes.append([v['key'],p,z-hit[2]])
 # Keep actual stats on the graphic openings, checked against the saved shell.
 start=sha(home/'model.blend');appear=sha(home/'scene.blend')
 bpy.ops.wm.open_mainfile(filepath=str(home/'scene.blend'),load_ui=False)
 bpy.context.view_layer.update()
 colls={k:bpy.data.collections[f'R172_{k}_{n:06d}'] for k in ['Out','In']}
 colored=[]
 for k,col in colls.items():
  for ob in col.all_objects:
   assert ob['assembly']==k.lower() and ob.type=='MESH' and ob['part_id']==md['part_id']
   colored.append(ob)
 assert len(colored)==len(bpy.context.scene.objects)
 assert meshkeys(colored)==ww and not bpy.data.libraries
 assert not any(im.filepath for im in bpy.data.images if im.source=='FILE')
 for m in bpy.data.materials:
  assert m.node_tree and any(nd.type=='BSDF_PRINCIPLED' for nd in m.node_tree.nodes),m.name
 result=dict(status='pass'if not incidents else'fix',part_id=md['part_id'],source_sha256=s.context['source_sha256'],model_sha256=start,scene_sha256=appear,profiles_equal=True,exterior_count=len(colls['Out'].all_objects),interior_count=len(colls['In'].all_objects),face_pairs=len(foot_diff),ground_distance_check_max=max(groundgap),
  foot_top_above_surface_m=[min(foot_diff),max(foot_diff)],exterior_step_points=len(stepdiff),max_nosing_z_error=max(stepdiff),stone_embed_m=[min(embed),max(embed)],first_rise=first,
  traversed_approach=shoulder,interior_floor_checks=len(gaps),min_floor_clearance_over_ground=min(gaps),max_floor_clearance_over_ground=max(gaps),overhead_checks=len(clear),minimum_overhead=min(clear),doorway_checks=len(widths),doorway_clear_min=min(x['throat_m']for x in widths),doorways=widths,windows=windows,window_checks=len(windows),rib_foundations=rib_probes,vent_gaps=vent_checks,incidents={k:v[:20]for k,v in incidents.items()})
 print({k:v for k,v in result.items()if k not in ('doorways','rib_foundations','vent_gaps','windows')})
 save(home/'独立网格复验.json',result)
 assert max(abs(x)for x in foot_diff)<.03 and max(stepdiff)<.03 and min(embed)>.03 and max(groundgap)<.006
 if incidents:raise RuntimeError('fix real geometry before acceptance')
if __name__=='__main__':
 for v in sys.argv[sys.argv.index('--')+1:]:audit(int(v))
