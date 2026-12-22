"""Reopen all three appearance libraries against the corrected public mesh and paving.
The original 329 library is optional and kept private for the before/after comparison.
"""
from pathlib import Path
import sys,hashlib,math
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
from verify import area_tree,meshkeys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy
def tree(vertices,faces):
 v=BVHTree.FromPolygons(vertices.tolist(),faces)
 def z(xy,h=35.,d=30.):
  p=v.ray_cast(Vector((*xy,h)),Vector((0,0,-1)),d)[0]
  if p is not None:return p.z
 return z
def line_checks(s,edges,toe,ground):
 rows=[];faults=[]
 for i,(a,b)in enumerate(zip(edges,edges[1:]+edges[:1])):
  u=np.array(a);v=np.array(b);length=np.linalg.norm(v-u);e=(v-u)/length;outward=np.asarray([e[1],-e[0]])
  r=[];minmax=[]
  for j,t in enumerate(np.linspace(.006,length-.006,math.ceil(length/.038)+1)):
   point=u+t*e
   for dist in (.005,.044,.083):
    x,y=s.w(*(point+dist*outward));h=ground((x,y))
    assert h is not None,(i,t,dist)
    top=toe((x,y,h+.51),(0,0,-1),1.)[0];bottom=toe((x,y,h-.51),(0,0,1),1.)[0]
    if top is None or bottom is None:
     faults.append([i,t,dist,x,y,h]);continue
    measured=[t,dist,x,y,h,top[2],bottom[2],top[2]-h,h-bottom[2]]
    minmax.append(measured)
    if dist==.044 and j%6==0:r.append(np.round(measured,6).tolist())
  q=np.asarray(minmax);peak=q[np.argmax(q[:,7])]
  rows.append(dict(index=i,world_edge=[s.w(*a),s.w(*b)],length_m=length,samples=len(q),
   range_top_minus_terrain_m=[q[:,7].min(),q[:,7].max()],max_abs_m=float(np.abs(q[:,7]).max()),
   min_embed_m=q[:,8].min(),exposed_bottom=int((q[:,8]<-.0001).sum()),over_tolerance=int((np.abs(q[:,7])>.03).sum()),
   worst_point=peak.tolist(),middle_line_samples=r))
 return dict(edges=rows,without_bearing=faults[:12],station_count=sum(u['samples']for u in rows),max_abs_m=max(v['max_abs_m']for v in rows),
   min_embed_m=min(v['min_embed_m']for v in rows),exposed_bottom=sum(v['exposed_bottom']for v in rows),failed_points=sum(v['over_tolerance']for v in rows)+len(faults))
def head(path,steps,ground,pave):
 lead=path['treads'][0];edge=np.asarray(lead['edge_xyz']);center=lead['center_xyz'];v=edge[2,:2]-edge[0,:2]
 normal=np.array([-v[1],v[0]])/np.linalg.norm(v)
 if normal@(center[:2]-edge[1,:2])<0:normal=-normal
 records=[];clear=[];profiles=[];gaps=[]
 for t in np.linspace(.019,.981,19):
  p=edge[0,:2]+t*v;profile=[]
  for along in [-.391,-.251,-.147,-.079,-.034,-.012,.019,.087,.151]:
   xy=p+along*normal;z=ground(xy);k=pave(xy)
   assert z is not None
   level=max(z,k if k is not None else -1.)
   step=steps((*xy,edge[1,2]+.08),(0,0,-1),.34)[0]
   if along<0:
    assert step is None
    if along==-.012:clear.append(level)
    if k is not None:gaps.append(k-z)
   else:assert step is not None
   if along==.019:
    records.append(dict(position=t,step_xyz=step,surface_before=clear[-1],
     rise_m=step[2]-clear[-1],nominal_error_m=abs(step[2]-edge[1,2])))
   profile.append([along,z,k,step[2]if step else None,level])
  profiles.append(profile)
 heights=[p['rise_m']for p in records]
 return dict(entry=path['id'],width=lead['width_m'],top_errors_m=max(p['nominal_error_m']for p in records),
   first_rise_m=[min(heights),max(heights)],pave_minus_ground_m=[min(gaps),max(gaps)],points=records,profiles=profiles)
def read_old(home,ground,current):
 archive=HERE/'private/329_短坡踢脚修订前.zip'
 if not archive.exists():return None
 with TemporaryDirectory(dir=HERE/'private') as tmp,ZipFile(archive)as zip:
  old=Path(tmp)/'scene.blend';old.write_bytes(zip.read('scene.blend'));oldsha=sha(old)
  assert oldsha=='03ddb4152188c68a752827c8d6103d2e96d5b41fe377ed7561ce31d76c5d32a7'
  md=json.loads(zip.read('model.json'))
  bpy.ops.wm.open_mainfile(filepath=str(old),load_ui=False);bpy.context.view_layer.update()
  objects=list(bpy.context.scene.objects);key=meshkeys(objects)
  # Verify the terrain-only revision separately from the later fine-rod
  # work. The latter changes active fittings but must retain this exact toe.
  with ZipFile(HERE/'private/细杆专项前.zip')as lock:
   p=Path(tmp)/'aligned.blend';p.write_bytes(lock.read(home.name+'/scene.blend'))
  assert sha(p)=='f12db970d171cb42d51a2b5457f89077a82cb1f8720a1d92f3d3f702b469e3f8'
  toe=area_tree([o for o in objects if o.name.endswith('.Site.Toe')])
  status=line_checks(Site(100),md['outer_edges'],toe,ground)
  bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);bpy.context.view_layer.update()
  aligned=meshkeys(list(bpy.context.scene.objects))
  modified=sorted(k for k in key if aligned[k]!=key[k])
  assert modified==['M27.329.Site.Toe'] and set(aligned)==set(key)
  protected=[k for k in key if k.startswith('M27.329.Site.')and not '.Rail.'in k and not k.endswith('.Balusters')]
  assert all(current[k]==aligned[k]for k in protected)
  return dict(old_sha=oldsha,aligned_sha=sha(p),geometry_modified=modified,identical_other_components=len(key)-len(modified),
              retained_in_final=protected,**status)
def main():
 assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
 z=np.load(HERE/'private/site172.npz')
 q=z['tri'].reshape(-1,3);terrain=tree(q,np.arange(len(q)).reshape(-1,3).tolist())
 collective={}
 for n in [87,112,100]:
  s=Site(n);d=root(n);md=read(d/'model.json');entry=read(d/'contacts_R172.json')
  bpy.ops.wm.open_mainfile(filepath=str(d/'scene.blend'),load_ui=False);bpy.context.view_layer.update()
  obs=list(bpy.context.scene.objects)
  toe=area_tree([o for o in obs if o.name.endswith('.Site.Toe')])
  step=area_tree([o for o in obs if '.Site.Step.'in o.name])
  k='000100'if n==100 else '000087';pave=tree(z[k+'v'],[[int(t)for t in f if t>=0]for f in z[k+'f']])
  report=line_checks(s,md['outer_edges'],toe,terrain)
  approaches=[head(p,step,terrain,pave)for p in entry['paths']]
  rr=dict(part_id=md['part_id'],model_sha256=sha(d/'model.blend'),scene_sha256=sha(d/'scene.blend'),
    public_inputs=read(HERE/'原位公面依据.json')['sha256'],survey=report,entrances=approaches,
    fields_boundaries=['run_m','outward_m','E','N','terrain','toe_upper','toe_lower','upper_delta','embed'],
    fields_entrances=['normal_distance_from_nose_m','terrain','paving','step','highest_terrain_or_pave'])
  if n==100:
   rr['before']=read_old(d,terrain,meshkeys(obs))
  rr['passed']=report['failed_points']==0 and report['min_embed_m']>0 and all(row['top_errors_m']<=.03 and row['first_rise_m'][0]>0 and row['first_rise_m'][1]<.2 for row in approaches)
  print(n,rr['passed'],report['station_count'],report['max_abs_m'],report['min_embed_m'],[v['first_rise_m']for v in approaches],flush=True)
  save(d/'补地后全边与首级.json',rr)
  collective[n]=rr['passed']
 assert all(collective.values()),collective
if __name__=='__main__':main()
