import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
from mathutils import Vector
s=op(MASTER);s.view_layers[0].update()
a=[]
for obj in s.objects:
 if obj.type!='MESH' or obj.hide_render:continue
 k=str(cid(obj));box=np.array([obj.matrix_world@Vector(p)for p in obj.bound_box])
 lo,hi=box.min(0),box.max(0)
 if hi[0]<451 or lo[0]>538 or hi[1]<-283 or lo[1]>-234 or hi[2]<14 or lo[2]>21:continue
 v=xyz(obj);ids=np.where((v[:,0]>452)&(v[:,0]<538)&(v[:,1]>-282)&(v[:,1]<-231.5)&(v[:,2]>12.6)&(v[:,2]<21))[0]
 if not len(ids):continue
 lib=Path(bpy.path.abspath(obj.library.filepath)).name if obj.library else 'local'
 r=dict(key=k,n=len(v),members=len(ids),label=obj.name,lib=lib,zmin=float(v[ids,2].min()),zmax=float(v[ids,2].max()),kind=obj.get('r17_garden_role'))
 if len(obj.data.polygons)==0:
    r['idx']=ids;r['pts']=v[ids]
 else:
    print(k[:53],lib,len(ids),np.round(v[ids].min(0),2),np.round(v[ids].max(0),2),flush=True)
 a.append(r)
write(SR/'sportNeighbors.json.gz',a)
print('loaded',len(a),flush=True)
