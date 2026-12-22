"""Filter intersecting furniture, shafts and open leaves for a visual follow-up. Exclude touch at floor."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from reference import *
from mathutils.bvhtree import BVHTree
def inspect(n):
 p=root(n)
 bpy.ops.wm.open_mainfile(filepath=str(p/'model.blend'),load_ui=False)
 objects=[o for o in bpy.data.collections['Campus_Model'].all_objects if o.get('role')in('wall','furniture','door','window','equipment','fixture','railing','canopy')]
 tests={'furniture','equipment','fixture'}
 low=np.array([tuple(o.bound_box[0])for o in objects]);high=np.array([tuple(o.bound_box[6])for o in objects])
 local={};summary={}
 for i,o in enumerate(objects):
  if o['role']not in tests:continue
  candidates=np.where(np.min(np.minimum(high,high[i])-np.maximum(low,low[i]),axis=1)>.007)[0]
  for j in candidates:
   t=objects[j]
   if t==o or (t['role']in tests and j<i):continue
   for obj in [o,t]:
    if obj.name not in local:local[obj.name]=BVHTree.FromPolygons([v.co for v in obj.data.vertices],[tuple(p.vertices)for p in obj.data.polygons])
   enc=local[o.name].overlap(local[t.name])
   if not enc:continue
   key='→'.join(['.'.join(m.name.split('.')[2:]) for m in (o,t)]);v=np.minimum(high[i],high[j])-np.maximum(low[i],low[j])
   if key not in summary:summary[key]=dict(geometry_pairs=len(enc),bbox_intersection_m=np.round(v,4).tolist(),levels=[])
   summary[key]['levels'].append(o['layer_id'])
 print(n,len(summary),'clusters')
 for k,v in summary.items():print(k,v['geometry_pairs'],v['bbox_intersection_m'],v['levels'][0])
 save(HERE/'private'/f'screen{n}.json',summary)
if __name__=='__main__':
 for num in sys.argv[sys.argv.index('--')+1:]:inspect(int(num))

