"""Inspect actual disconnected mesh islands, common rings, collars, seats and saddle fit.
All geometric measurements use reopened mesh data, never the sweep constructor.
"""
from reference import *
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter,defaultdict
def unit(v):return np.asarray(v)/np.linalg.norm(v)
def make(arr,faces):
 return BVHTree.FromPolygons(arr.tolist(),faces)
def audit(n):
 home=root(n);md=read(home/'model.json')
 bpy.ops.wm.open_mainfile(filepath=str(home/'model.blend'),load_ui=False)
 bpy.context.view_layer.update()
 assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
 objects={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
 prim={};part=[];topology=[];fit=[];faults=[];test_rims=[];angles=[];receivers=defaultdict(list)
 for k,entries in md['fittings'].items():
  ob=objects[k];m=ob.data
  assert json.loads(ob['fittings_json'])==entries
  v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v);v=v.astype('d').reshape(-1,3)
  faces=[tuple(f.vertices)for f in m.polygons];treated=set()
  for j,r in enumerate(entries):
   name=k+'/'+str(j);a=r['first'];s=r['n'];q=r['rings'];L=r['face0'];closed=r.get('closed',False)
   R=L+((s*q) if closed else (q-1)*s+2);f=faces[L:R];treated.update(range(L,R))
   arr=v[a:a+s*q].reshape(q,s,3);ctr=arr.mean(1)
   edges=Counter((min(x,y),max(x,y))for face in f for x,y in zip(face,face[1:]+face[:1]))
   bad=sum(1 for c in edges.values()if c!=2)
   euler=s*q-len(edges)+len(f)
   if bad or euler!=(0 if closed else 2):faults.append([name,'boundary',bad,euler])
   if not closed and not(len(f[-1])==s and len(f[-2])==s and all(len(g)==4 for g in f[:-2])):faults.append([name,'unexpected cap'])
   if np.min(np.linalg.norm(np.roll(arr,-1,axis=1)-arr,axis=2))<.00001:faults.append([name,'degenerate section'])
   if r['label'] in ('entry-return','landing-to-landing','saddle-post'):
    receivers[r['label']].append((arr,[(np.array(z)-a).tolist()for z in f]))
   part.append((name,k,r,arr,ctr))
   for desc in r['bends']:
    if desc['kind']=='mitre':
     z=desc['at'];u=unit(ctr[z]-ctr[z-1]);w=unit(ctr[z+1]-ctr[z]);xy=arr[z]-ctr[z]
     plane=np.max(abs(xy@unit(u+w)));rad=max(np.max(abs(np.linalg.norm(np.cross(xy,d),axis=1)-r['r']))for d in (u,w))
     if max(plane,rad)>.00008:faults.append([name,'mitre plane',plane,rad])
     angles.append([name,'mitre',plane,rad])
    else:
     z=desc['first'];count=desc['segments']
     u=ctr[z:z+count+1]
     if len(u)!=count+1:faults.append([name,'missing arc']);continue
     ds=np.diff(u,axis=0)
     angles0=[math.degrees(math.acos(np.clip(unit(p)@unit(v0),-1,1)))for p,v0 in zip(ds,ds[1:])]
     radial=np.linalg.norm(arr[z:z+count+1]-u[:,None,:],axis=2)
     deviation=float(np.abs(radial-r['r']).max())
     if max(angles0)>8.0 or deviation>.00003:faults.append([name,'bend',max(angles0),deviation])
     angles.append([name,'radius',max(angles0),deviation])
   topology.append([name,r['label'],s*q,len(f),bad,euler])
  plain=[f for i,f in enumerate(faces)if i not in treated]
  if plain:prim[k]=make(v,plain)
 hosts={}
 for label,data in receivers.items():
  arr=[];faces=[]
  for geom,idx in data:
   offset=len(arr);arr.extend(list(geom.reshape(-1,3)))
   faces.extend([[v+offset for v in p]for p in idx])
  hosts[label]=make(np.asarray(arr),faces)
 inserts=[];freed=[]
 for name,k,r,arr,ctr in part:
  label=r['label'];port_ids=set()
  for port in r['ports']:
   last=port['end'];idx=-1 if last else 0;port_ids.add(idx)
   axis=unit(port['axis']);center=np.asarray(port['center']);host=port['radius']
   radial=np.linalg.norm(np.cross(arr[idx]-center,axis),axis=1)
   ref='saddle-post'
   if label=='saddle-post':
    ref='entry-return'if '.Site.Rail.'in k else'landing-to-landing'
   if label=='entry-end-socket'and last:ref='entry-return'
   tree=prim[k]if label=='washboard-bar'else hosts[ref]
   actual=[tree.find_nearest(Vector(p))for p in arr[idx]]
   distances=[hit[-1]for hit in actual]
   outward=[(Vector(p)-pt).dot(normal) for p,(pt,normal,j,d)in zip(arr[idx],actual)]
   d=float(max(distances))
   if d>.00135 or min(radial)<host*.89 or max(radial)>host+.00001 or max(outward)>.00012:
    faults.append([name,'saddle',last,d,max(outward),min(radial),host])
   fit.append([name,last,ref,d,max(outward),min(radial),host])
   test_rims.extend(distances)
  if r.get('closed') or label in ('flower-return',):continue
  for idx,near in [(0,1),(-1,-2)]:
   if idx in port_ids:continue
   rad=float(np.linalg.norm(arr[idx]-ctr[idx],axis=1).mean())
   if rad<.13*r['r']:
    freed.append([name,idx,rad]);continue
   if k not in prim:faults.append([name,'no possible seat']);continue
   tangent=unit(ctr[near]-ctr[idx])
   # A terminal socket surrounds the end ring. Probe from the end plane
   # inward along its own axis until leaving the seat and crossing its skin.
   p,normal,j,d=prim[k].ray_cast(Vector(ctr[idx]),Vector(tangent),.184)
   if p is None or d<.00025:
    faults.append([name,'end support',idx,d]);continue
   inserts.append([name,idx,d])
 seats=[]
 for k,parts in md['stanchions'].items():
  ob=objects[k];assert json.loads(ob['stanchions_json'])==parts
  mesh=ob.data;ignore=set(t for start,face in parts for t in range(face,face+6))
  v=np.asarray([vert.co[:]for vert in mesh.vertices])
  host=make(v,[tuple(f.vertices)for f in mesh.polygons if f.index not in ignore])
  for j,(begin,_)in enumerate(parts):
   name=k+'/'+str(j);arr=v[begin:begin+8]
   for end,quad in enumerate((arr[:4],arr[4:])):
    mid=quad.mean(0);dir=(0,0,1 if not end else -1)
    samples=np.vstack((mid,.87*quad+.13*mid))
    distances=[host.ray_cast(Vector(p),Vector(dir),.172)[-1] for p in samples]
    if any(t is None or t<.001 for t in distances):
     faults.append([name,'stanchion',end,distances]);continue
    seats.append([name,end,min(distances),max(distances)])
 result=dict(model_sha256=sha(home/'model.blend'),library_sha256=sha(home/'scene.blend'),
  methods='单管分量逐边计数，弯管连续共环。斜切椭圆对两轴验半径。鞍口端环逐点回测相接构件实面。安装端沿轴向反测套座深度。单位 m。',
  fittings=dict(Counter(r['label']for _,_,r,_,_ in part)),sweeps=len(part),turns=len(angles),
  topological_tests=topology,elbows=angles,saddle_samples=len(test_rims),saddle_seams=len(fit),saddles=fit,
  maximum_saddle_distance_m=max(test_rims),fixed_ends=inserts,rounded_ends=freed,
  square_end_seats=seats,square_end_sample_count=len(seats)*5,issues=faults,passed=not faults)
 print(n,'pipe',len(part),'turns',len(angles),'saddles',len(fit),max(test_rims),'ends',len(inserts),'issues',len(faults),faults[:8],flush=True)
 save(home/'细杆实网复验.json',result)
