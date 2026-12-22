"""Disabled-autoexec tests. Use only coordinates and mesh indices reopened from the maker files."""
from reference import *
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from collections import defaultdict
from verify import area_tree
def inspect(n):
 s=Site(n);home=s.home;md=read(home/'model.json')
 bpy.ops.wm.open_mainfile(filepath=str(home/'model.blend'),load_ui=False)
 bpy.context.view_layer.update()
 objects=list(bpy.data.collections['Campus_Model'].all_objects)
 assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
 # The mesh coordinates share a single local frame. Check this before
 # rotating even one leaf, to keep millimetre clearances at a 400 m offset.
 ref=np.asarray(objects[0].matrix_world)
 assert all(np.allclose(ref,o.matrix_world,atol=1.e-6)for o in objects)
 live={o.name:o for o in objects}
 boxes=np.asarray([[tuple(v)for v in o.bound_box]for o in objects]);lo=boxes.min(1);hi=boxes.max(1)
 def candidates(i,j0,j1,tol):
  mask=np.min(np.minimum(hi,j1)-np.maximum(lo,j0),axis=1)>tol
  mask[i]=False
  return np.where(mask)[0]
 cache={}
 def get(i):
  if i not in cache:
   p=objects[i].data
   cache[i]=BVHTree.FromPolygons([v.co for v in p.vertices],[tuple(f.vertices)for f in p.polygons])
  return cache[i]
 impact=[];doors={};tests=0
 for i,ob in enumerate(objects):
  if ob['role']!='door':continue
  moves=json.loads(ob['leaves_json'])
  assert moves==md['leaves'][ob['component_id']]
  vertices=np.array([v.co[:]for v in ob.data.vertices])
  cycles=[]
  for j,row in enumerate(moves):
   a,b=row['verts'];base=vertices[a:b]
   polys=[(np.array(f.vertices)-a).tolist()for f in ob.data.polygons if a<=f.vertices[0]<b]
   assert min(min(p)for p in polys)>=0 and max(max(p)for p in polys)<len(base)
   xyz=[]
   for u in np.linspace(0,1,31):
    if 'angle' in row:
     angle=math.radians(row['angle']*u);c=math.cos(angle);v=math.sin(angle)
     pt=(base-row['pivot'])@np.array([[c,v,0],[-v,c,0],[0,0,1.]])+row['pivot']
    else:pt=base+u*np.array(row['shift'])
    xyz.append(pt)
   xyz=np.asarray(xyz)
   l=xyz.min((0,1));r=xyz.max((0,1));near=candidates(i,l,r,.0002)
   collisions={};other=[]
   for f,pts in enumerate(xyz):
    tree=BVHTree.FromPolygons(pts.tolist(),polys)
    for k in near:
     tests+=1
     if tree.overlap(get(k)):
      collisions.setdefault(objects[k].name,[]).append(f)
    for prev in cycles:
     if tree.overlap(prev[f]):other.append(f)
   cycles.append([BVHTree.FromPolygons(pts.tolist(),polys)for pts in xyz])
   if other:collisions['opposite leaf']=other
   key=ob.name+'.'+str(j+1)
   doors[key]=dict(sweep='0..90 deg'if 'angle'in row else 'slide',states=31,mesh_bvh_neighbours=len(near),hits=collisions)
   if collisions:impact.append([key,collisions])
 # Fixture-versus-fixture, partition, sash and circulation interference.
 fit=[];mounts=[];furniture={'equipment','furniture','fixture'}
 for i,o in enumerate(objects):
  if o['role'] not in furniture:continue
  for k in candidates(i,lo[i],hi[i],.0009):
   other=objects[k]
   if other['role'] in furniture and k<i:continue
   if other['role']in ('floor','site'):continue
   enc=get(i).overlap(get(k))
   if not enc:continue
   dist=(np.minimum(hi[k],hi[i])-np.maximum(lo[k],lo[i])).round(5)
   row=[o.name,other.name,len(enc),dist.tolist()]
   if {o.name.split('.')[-1],other.name.split('.')[-1]}=={'Table','Relief'}:
    # Coplanar contact is the intended bearing. Prove the touching faces
    # are only in the table plane, separate from the paper and stationery.
    axis=lambda ob,f:[ob.data.vertices[t].co.z for t in ob.data.polygons[f].vertices]
    def gap(p,q):
     x,y=axis(o,p),axis(other,q)
     return min(max(x),max(y))-max(min(x),min(y))
    if max(gap(a,b)for a,b in enc)<.00005:
     mounts.append(row);continue
   fit.append(row)
 # Geometric support of the actual fixtures on floor plates or balcony.
 floor=area_tree([o for o in objects if o['role'] in ('floor','balcony')])
 floor_stats={};floaters=[]
 for i,o in enumerate(objects):
  if o['role'] not in furniture or not o.get('room_id'):continue
  z0=next(d['floor_z_m'] for d in md['levels'] if d['id']==o['layer_id'])
  if abs(lo[i,2]-z0)>.011:continue
  base=np.asarray([v.co[:]for v in o.data.vertices if abs(v.co.z-z0)<.001])
  gaps=[]
  for x,y,z in base:
   pt,name,_=floor(s.w(x,y,z+.034),(0,0,-1),.079)
   if pt is None:floaters.append([o.name,float(x),float(y)]);continue
   gaps.append(abs(pt[2]-z))
  if gaps:floor_stats[o.name]=dict(bottom_vertices=len(gaps),gap_m=max(gaps))
 # Cover above assembly: exclude all tie beams and truss bed geometry.
 # Dormer faces and stacks are necessary to close the two real holes.
 if n==87:keys=['Hipped.Tiles','Low.Return']
 if n==100:keys=['Penn.Roof','Dormer.','Stack.','LowerWing.']
 if n==112:keys=['RoofPlate','Stepped.Parapet']
 roof=area_tree([o for o in objects if any(k in o.name for k in keys)])
 roof_miss=[];tested=0;minz=1000
 from verify import inside
 plan=md['outer_edges'];v=np.asarray(plan);a,b=v.min(0);c,d=v.max(0)
 grid=np.mgrid[a+.014:c:.0481,b+.012:d:.0467].reshape(2,-1).T
 for x,y in grid[inside(grid,plan)]:
  point,who,_=roof(s.w(x,y,37),(0,0,-1),17.)
  tested+=1
  if point is None:roof_miss.append([x,y]);continue
  minz=min(minz,point[2])
 stations=[]
 for k,row in enumerate(md['paths']):
  pts=row['points'];feet=[]
  for a,b in zip(pts,pts[1:]):
   if abs(a[2]-b[2])>.018:continue
   v=np.subtract(b,a);L=math.hypot(*v[:2])
   if L<.001:continue
   for side in [-1,0,1]:
    feet.append((np.asarray(a)+np.array([-v[1],v[0],0])*(side*row['clearance_m']/L)+[0,0,.061],v/L,L))
  stations.append([row['id'],feet])
 ankle=area_tree(objects);low_hits=[]
 for key,route in stations:
  for p,u,length in route:
   hit,who,dist=ankle(p,u,length)
   if hit:low_hits.append([key,who,hit])
 # Wall and ceiling attachments. Find the nearest real bearing point to
 # each fixture; a separate top contact is required for the teaching relief.
 suspended={};unseated=[]
 for i,o in enumerate(objects):
  if o['role']not in furniture or o.name in floor_stats:continue
  tag=o.name.split('.')[-1]
  if not o.get('room_id') and 'OutdoorAC.'not in o.name:continue
  nearby=candidates(i,lo[i],hi[i],-.035)
  fixed=[]
  for k in nearby:
   other=objects[k]
   if tag=='Relief':
    if not other.name.endswith('.Table'):continue
   elif tag in ('Lamp','ceiling','Globe','Pendant'):
    if other['role']not in ('floor','roof'):continue
   elif other['role']!='wall':continue
   gap=min(get(k).find_nearest(v.co)[-1] for v in o.data.vertices)
   fixed.append([gap,other.name])
  if not fixed or min(fixed)[0]>.003:unseated.append([o.name,fixed])
  else:suspended[o.name]=min(fixed)
 # Check every solid guard foot at the actual 3D bearing points, including
 # the oblique upper landing on the north of number 332.
 shoes={};faults=[]
 for o in objects:
  if '.Site.Rail.'not in o.name:continue
  key=o.name.rsplit('.',1)[1]
  step=next(j for j,t in enumerate(objects)if t.name.endswith('.Site.Step.'+key))
  for p in o.data.polygons:
   # The 71 mm bronze caps are not feet. Bearing shoes are 83 or 94 mm square.
   if len(p.vertices)!=4 or p.normal.z>-.999 or p.area<.006:continue
   gap=get(step).find_nearest(p.center)[-1]
   shoes.setdefault(key,[]).append(gap)
   if gap>.003:faults.append([o.name,tuple(p.center),gap])
 # Connect paths using short intermediate stations sampled from each
 # segment. The second route may start on the middle of the first one.
 roll=[];names=[]
 for entry in md['paths']:
  names.append(entry['id']);q=entry['points'];points=[q[0]]
  for p,v in zip(q,q[1:]):points.extend(np.linspace(p,v,max(2,math.ceil(math.dist(p,v)/.076)+1))[1:])
  roll.append(np.array(points))
 join=defaultdict(set)
 for a,pts in enumerate(roll):
  for b,row in enumerate(roll[:a]):
   if np.linalg.norm(np.maximum(0,np.maximum(pts.min(0)-row.max(0),row.min(0)-pts.max(0))))>.072:continue
   if np.min(np.linalg.norm(pts[:,None,:]-row[None,:,:],axis=2))<=.072:
    join[names[b]].add(names[a]);join[names[a]].add(names[b])
 seen={'L1.entry.N'}
 while True:
  wider=seen.union(*(join[k]for k in seen))
  if wider==seen:break
  seen=wider
 targets=[r['id'].split('.',2)[2]for r in md['rooms']if r['use']!='circulation']
 not_connected=sorted(set(names+targets)-seen)
 # Test both ends of all vertical masonry panels. The wall-top station
 # must hit the next plate above or the roof, never a decorative moulding.
 bearing=area_tree([o for o in objects if o['role']in ('floor','roof')])
 levels={k['id']:k['floor_z_m'] for k in md['levels']}
 seams=[];jointgaps=[]
 for i,o in enumerate(objects):
  if o['role']!='wall'or o['layer_id']not in levels:continue
  for f in o.data.polygons:
   if abs(f.normal.z)<.9999 or f.area<.001:continue
   sgn=1 if f.normal.z>0 else -1
   # The underside of the B1 foundation lies below the floor plate.
   # Its exposed perimeter is measured separately against public terrain.
   if sgn<0 and f.center.z<levels[o['layer_id']]-.16:continue
   if abs(f.center.z-(hi[i,2]if sgn==1 else lo[i,2]))>.0001:continue
   p=o.matrix_world@f.center
   pt,key,t=bearing((p.x,p.y,p.z-.018*sgn),(0,0,sgn),.135)
   gap=None if pt is None else abs(pt[2]-p.z)
   if gap is None or gap>.001:seams.append([o.name,tuple(p),sgn,key,gap])
   else:jointgaps.append(gap)
 print('wall panels',n,len(jointgaps),len(seams),seams[:5],flush=True)
 print('contacts',n,len(suspended),unseated[:5],len(faults),faults[:3],len(seen),not_connected,flush=True)
 print('crossings',n,'leaves',len(doors),impact[:9],'fit',len(fit),fit[:12],'floor',len(floaters),floaters[:3],'roof',len(roof_miss),roof_miss[:2],'ankle',len(low_hits),low_hits[:3],flush=True)
 save(home/'门扇与节点实网.json',dict(model_sha256=sha(home/'model.blend'),doors=doors,leaf_mesh_comparisons=tests,
  interferences=impact,fixture_interferences=fit,flush_table_contacts=mounts,base_contacts=floor_stats,
  base_failures=floaters[:40],roof_coverage=dict(tested=tested,miss=len(roof_miss),examples=roof_miss[:12],lowest_hit=minz,mesh_filter=keys),
  ankle_rays=sum(len(p[1])for p in stations),ankle_obstructions=low_hits,fixture_mounts=suspended,unsupported=unseated,
  guard_shoes=shoes,guard_failures=faults,connected_routes=sorted(seen),room_targets=targets,unconnected=not_connected,
  masonry_head_and_base=dict(contacts=len(jointgaps),max_gap_m=max(jointgaps),failures=seams),
  passed=not(impact or fit or floaters or roof_miss or low_hits or unseated or faults or not_connected or seams)))
