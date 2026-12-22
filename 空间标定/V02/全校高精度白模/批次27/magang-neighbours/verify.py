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
def inside(points,poly):
 q=np.asarray(points);want=np.zeros(len(q),bool)
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if a[1]==b[1]:continue
  j=(q[:,1]>min(a[1],b[1]))&(q[:,1]<=max(a[1],b[1]))
  at=(q[j,1]-a[1])/(b[1]-a[1])
  want[j]^=(q[j,0]<a[0]+(b[0]-a[0])*at)
 return want
def audit(n):
 s=Site(n);home=s.home;md=read(home/'model.json');contact=read(home/'contacts_R172.json')
 bpy.ops.wm.open_mainfile(filepath=str(home/'model.blend'),load_ui=False);bpy.context.view_layer.update()
 meshes=list(bpy.data.collections['Campus_Model'].all_objects);key=meshkeys(meshes)
 body=area_tree(meshes);ground=area_tree([o for o in bpy.context.scene.objects if o.name.startswith('Ref.R17.')])
 wall=area_tree([o for o in meshes if o['role']=='wall'])
 sole=area_tree([o for o in meshes if o['role']=='floor'])
 toe=area_tree([o for o in meshes if o.name.endswith('.Site.Toe')])
 steps=area_tree([o for o in meshes if '.Site.Step.'in o.name])
 faults=defaultdict(list)
 upper_parts=[o for o in meshes if o['role']in ('roof','chimney')or o.name.endswith('.RoofPlate')or 'Dormer.'in o.name]
 cover=area_tree(upper_parts)
 height=[];count=0;clear=[];earliest=[];nosing=[];paver=[];heads=[];day=[];lows=[];traces=0;doors=[]
 for side,x,y,z in md['footing_pairs']:
  land,_,_=ground((x,y,z+.3),(0,0,-1),.61)
  stone,_,_=toe((x,y,z+.23),(0,0,-1),.51)
  if land is None or stone is None:faults['exterior_footing'].append([side,x,y]);continue
  clear.append(stone[2]-land[2])
  if abs(z-land[2])>.01 or abs(stone[2]-land[2])>.03:faults['foot_gap'].append([side,x,y,stone[2]-land[2]])
 for path in md['approach_routes']:
  for p,q in zip(path,path[1:]):
   dx,dy,dz=np.subtract(q,p);L=math.hypot(dx,dy)
   for bias in [-.417,0,.417]:
    x=p[0]-bias*dy/L;y=p[1]+bias*dx/L
    terrain,_,_=ground((x,y,p[2]+.5),(0,0,-1),1.2)
    if terrain is None:faults['missing_public_surface'].append([x,y]);continue
    seen,who,_=body((x,y,terrain[2]+.203),(0,0,1),1.726)
    if seen:faults['front_path'].append([who,x,y])
    paver.append(terrain[2])
 for item in contact['paths']:
  for tread in item['treads']:
   edge=np.array(tread['edge_xyz']);q=np.array(tread['center_xyz']);direction=np.subtract(edge[2],edge[0]);v=np.array([direction[1],-direction[0],.0]);v/=np.linalg.norm(v)
   for a in np.linspace(.11,.89,7):
    x,y,z=edge[0]+a*direction-.078*v
    pt,who,_=steps((x,y,z+.05),(0,0,-1),.265)
    if pt is None or abs(pt[2]-z)>.03:faults['entry_step'].append([item['id'],tread['index'],a]);continue
    g=ground((x,y,z+.21),(0,0,-1),6.)[0]
    bottom=steps((x,y,g[2]-4),(0,0,1),4.68)[0]
    if bottom is None or g[2]-bottom[2]<.039:faults['embed'].append([who,x,y,g])
    else:earliest.append(g[2]-bottom[2]);nosing.append(abs(pt[2]-z))
 for path in md['paths']:
  seq=path['points'];margin=path['clearance_m']
  for j,(a,b)in enumerate(zip(seq,seq[1:])):
   delta=np.subtract(b,a);ll=math.hypot(*delta[:2])
   if ll<1e-6:continue
   v=np.array([-delta[1]/ll,delta[0]/ll,0])
   for off in [-margin,0,margin]:
    for h in [.487,.891,1.17,1.748]:
     pt,ob,d=body(np.asarray(a)+v*off+[0,0,h],delta/np.linalg.norm(delta),float(np.linalg.norm(delta)))
     if pt:faults['obstruction'].append([path['id'],j,ob,round(h,4)])
    for t in np.linspace(.013,.987,math.ceil(ll/.093)+1):
     x,y,z=a+t*delta+off*v
     foot,op,d=body((x,y,z+.203),(0,0,-1),.428)
     if not foot:faults['walk_sole'].append([path['id'],j,off,t]);continue
     head,k,dist=body((x,y,foot[2]+.201),(0,0,1),2.911)
     h=dist+.201 if dist is not None else 3.112
     if h<1.925:faults['head'].append([path['id'],j,k,round(h,4)])
     heads.append(h)
 for portal in md['portals']:
  p=portal['xyz'];axis=s.e if portal['side']in ['X','N','S']else s.t
  d=[]
  for z in [.74,1.073,1.531,1.81]:
   for ot in [0,.018,.036,.067,.116,-.018,-.036,-.067,-.116]:
    origin=(p[0]-axis[1]*ot,p[1]+axis[0]*ot,p[2]+z)
    hit=[body(origin,(*direction,0),portal['raw']*.651)[-1]for direction in (axis,-axis)]
    if all(t is not None for t in hit):d.append(sum(hit))
  if not d or min(d)<.61:faults['throat'].append([portal['id'],d[:2]])
  else:doors.append(min(d))
 plan=read(home/'构造放样.json');vox={};roof_ok=[]
 for lvl in md['levels']:
  z=lvl['floor_z_m'];tag=lvl['id'];p=plan['slabs'][tag];q=np.asarray(p['outline'])
  a,b=q.min(axis=0);A,B=q.max(axis=0)
  grid=np.mgrid[a+.05:A:.1693,b+.05:B:.1721].reshape(2,-1).T
  keep=inside(grid,p['outline'])
  if p['hole']:keep&=~inside(grid,p['hole'])
  grid=grid[keep];lower=[]
  for x,y in grid:
   px,py=s.w(x,y)
   pt,_,_=sole((px,py,z+.101),(0,0,-1),.19)
   if not pt or abs(pt[2]-z)>.014:faults['floor'].append([tag,x,y]);continue
   terrain,k,_=ground((px,py,z+6),(0,0,-1),35.)
   if terrain and terrain[2]>z+.01:
    # The clipped surface deliberately ends at the centreline of the underground walls.
    if tag=='B1' and not inside([[x,y]],md['cut_ground'])[0]:continue
    faults['intrusion'].append([tag,x,y,terrain[2]-z]);continue
   if terrain:lower.append(z-terrain[2])
   if tag=='L1':
    tile,k,d=cover((px,py,z+18),(0,0,-1),18.)
    if not tile:faults['roof'].append([x,y])
    else:roof_ok.append(tile[2])
  vox[tag]=dict(sampled=len(grid),min_ground_gap_m=min(lower)if lower else None,cleared_inside_wall_centre=len(grid)-len(lower))
 # Low-window centre rays from the actual masonry wall line. Open grilles and sills are checked separately.
 for w in [o for o in meshes if o['role']=='window'and 'Dormer.'not in o.name]:
  geom=np.asarray(w.bound_box)
  hi=geom.max(axis=0);lo=geom.min(axis=0);q=(hi+lo)/2
  direction=0 if hi[1]-lo[1]>hi[0]-lo[0]else 1
  axis=np.array([*s.mat[direction],0])
  center=np.array(s.w(*q))
  hit=wall(center-axis*.36,axis,.72)[0]
  if hit:
   # Deep sun-breakers/arched frames make the overall bounding-box centre differ from the centre of the opening.
   rec=[]
   for z in [-.22,.15,.32]:
    test=wall(center-axis*.36+[0,0,z],axis,.72)[0]
    if not test:rec.append(z)
   if not rec:faults['blocked_window'].append(w.name)
  if w['layer_id']=='B1':
   mid=(hi+lo)*.5
   sign=1 if mid[direction]>0 else -1
   out=center[:2]+sign*axis[:2]*.468
   grade=ground((*out,mid[2]+3),(0,0,-1),7.)[0]
   delta=float(lo[2]-grade[2])if grade else None
   lows.append(dict(id=w.name,outer_lower_edge_minus_land_m=delta))
   if delta is not None and delta<-.005:faults['below_grade_window'].append([w.name,round(delta,4)])
  day.append(w.name)
 end=dict(part_id=md['part_id'],white_sha256=sha(home/'model.blend'),scene_sha256=sha(home/'scene.blend'),land_sha256=md['ground_source_sha256'],readback_profiles=vox,
  footing_points=len(clear),toe_gap_m=[min(clear),max(clear)],door_steps=len(nosing),step_maximum_z_error_m=max(nosing),step_min_embed_m=min(earliest),approach_samples=len(paver),
  clear_route_samples=len(heads),lowest_overhead_m=min(heads),roof_samples=len(roof_ok),maximum_roof_surface_m=max(roof_ok),door_count=len(doors),minimum_door_clear_m=min(doors),window_count=len(day),low_windows=lows)
 end['highest_actual_roof_vertex_m']=max((o.matrix_world@v.co).z for o in upper_parts for v in o.data.vertices)
 bpy.ops.wm.open_mainfile(filepath=str(home/'scene.blend'),load_ui=False);bpy.context.view_layer.update()
 visible=[]
 for name in ('Out','In'):
  group=bpy.data.collections[f'R172_{name}_{n:06d}']
  assert all(o.get('assembly')==name.lower()for o in group.all_objects)
  visible.extend(list(group.all_objects));end[name]=len(group.all_objects)
 assert not bpy.data.libraries and len(visible)==len(bpy.context.scene.objects) and meshkeys(visible)==key
 assert all(m.node_tree and not any(x.type=='TEX_IMAGE'for x in m.node_tree.nodes)for m in bpy.data.materials)
 end['geometry_equal']=True;end['failures']={k:v[:11]for k,v in faults.items()};end['passed']=not faults
 print(n,'audit',end['passed'],{k:len(v)for k,v in faults.items()},end['failures'],flush=True)
 save(home/'保存版原位复核.json',end)
if __name__=='__main__':
 for n in sys.argv[sys.argv.index('--')+1:]:audit(int(n))

