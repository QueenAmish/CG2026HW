"""World-coordinate profile of the saved body, its shoulders and all attachments to the public terrain."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readback import *
def measure():
 d,w=read_all('model.blend')
 objlist=list(bpy.data.collections['Campus_Model'].all_objects)
 extra=[get_mesh(o)for o in bpy.context.scene.objects if o.get('read_only')]
 ground=index(extra);sheets=index([m for k,m in d.items()if k.startswith(('roof.bed.','ridge.','tiles.','gallery.cover'))])
 walk=index([d[o['component_id']]for o in objlist if o.get('walk_role')in ['support','both']])
 structure=index([v for k,v in d.items()if k.startswith(('fabric.','bearing.','grip.','gallery.','west.','east.','south_west.','south_east.','porch.','ac.outdoor.','pier.','dressed.','fallpipe.'))])
 face=read('原位有效占地.geojson');adjacent=[];sections={}
 marks=[]
 def profile(name,start,end,n):
  points=[]
  for x,y in np.linspace(start,end,n):
   z=down(ground,x,y,3.,6.);floor=walk.ray_cast((x,y,.43),(0,0,-1),1.90)[0]
   tile=sheets.ray_cast((x,y,8.97),(0,0,-1),7.1)[0]
   points.append([float(x),float(y),float(orig[2]+z),None if floor is None else float(orig[2]+floor.z),None if tile is None else float(orig[2]+tile.z)])
  sections[name]=points
 profile('lateral',(-14,.773),(14,.773),566)
 profile('length',(1.133,12.5),(1.133,-14.396),679)
 profile('gallery',(-5.4,-11.956),(5.4,-11.956),556)
 profile('west',(-10.383,-3.722),(-10.383,2.862),421)
 profile('east',(11.139,-3.478),(11.139,2.391),433)
 profile('gallery_pier',(-1.25,-10.313),(-1.25,-13.634),352)
 conflicts=[]
 trees=read('原位入口预核.json')['trees'];treepos=np.array([p['uv']for p in trees])
 for ent in contact['paths']:
  centers=local(ent['centreline_ground_xyz'])
  seg=np.diff(centers[:,:2],axis=0);lengths=np.linalg.norm(seg,axis=1);dists=np.r_[0.,np.cumsum(lengths)]
  basis=seg/lengths[:,None];facing=np.vstack([basis[0],basis[:-1]+basis[1:],basis[-1]]);facing/=np.linalg.norm(facing,axis=1)[:,None]
  normals=np.stack([-facing[:,1],facing[:,0]],axis=1)
  span=(ent['start_width_m']*.5+(.5*(ent['end_width_m']-ent['start_width_m']))*dists/dists[-1])
  q=[]
  for sign in [-1.,-.5,0.,.5,1.]:
   pts=centers[:,:2]+sign*span[:,None]*normals
   z=[]
   for i,(x,y)in enumerate(pts):
    h=down(ground,x,y,3.08,6.2);z.append(h)
    if i==len(pts)-1:continue
    check=structure.ray_cast((x,y,h+.197),(0,0,1),1.837)
    if check[0]is not None:
     conflicts.append([ent['id'],i,sign,round(float(check[2]),4)])
   z=np.array(z)
   gaps=np.linalg.norm(pts[:,None,:]-treepos[None,:,:],axis=2)
   q.append(dict(half_span_factor=sign,n=len(z),edge_xyz=world([*pts[-1],z[-1]]).tolist(),largest_step_between_samples_m=float(abs(np.diff(z)).max()),
      approach_to_tree_position_min_m=float(gaps.min()),terrain_z_m=np.round(z+orig[2],5).tolist(),
      initial_rise_m=float(ent['outer_top_xyz'][2]-orig[2]-z[-1])))
  adjacent.append(dict(route=ent['id'],surface=ent['start_material'],length_m=round(float(dists[-1]),4),profile=q))
 # Measure the six attributed footprints against vertices actually present in the final save.
 for feature in face['features']:
  if feature['properties']['scope']!='ground_footprint':continue
  key=feature['properties']['kind']
  prefixes={'main':['bearing.bed','bearing.south'],'south_link':['gallery.pavement'],'west_flight':['west.granite.'],
      'east_flight':['east.granite.'],'south_west':['south_west.granite.'],'south_east':['south_east.granite.']}[key]
  idx=np.concatenate([m[0]for x,m in d.items()if x.startswith(tuple(prefixes))])
  vertices=world(idx)[:,:2]
  deltas=[float(np.linalg.norm(vertices-np.array(xy),axis=1).min())for xy in feature['geometry']['coordinates'][0][:-1]]
  marks.append(dict(shape=key,at_saved_corner_delta_m=deltas,max_m=max(deltas)))
 print('approach conflicts',len(conflicts),conflicts[:7])
 print('footprints',[(r['shape'],r['max_m'])for r in marks])
 report('保存版测线.json',dict(model_sha256=w['sha256'],source_surface=contact['ground_sha256'],footprints=marks,route_shoulder_overlap=conflicts,approach=adjacent,section_cols=['u_m','v_m','public_z_m','standing_z_m','roof_z_m'],sections=sections))
 assert not conflicts and max(t['max_m']for t in marks)<.01
if __name__=='__main__':measure()

