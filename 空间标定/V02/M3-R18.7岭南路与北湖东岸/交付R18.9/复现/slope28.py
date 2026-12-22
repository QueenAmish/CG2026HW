import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=op(MASTER);s.view_layers[0].update()
def arrays(m):
 m.calc_loop_triangles()
 f=np.empty((len(m.loop_triangles),3),'i');idx=np.empty(len(f),'i');mi=np.empty(len(f),'i')
 m.loop_triangles.foreach_get('vertices',f.ravel());m.loop_triangles.foreach_get('polygon_index',idx);m.loop_triangles.foreach_get('material_index',mi)
 return f,idx,mi
entries=[];plants=[];excluded=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render or not len(o.data.vertices):continue
 k=str(cid(o));lib='local'if not o.library else Path(bpy.path.abspath(o.library.filepath)).name
 bounds=np.array([o.matrix_world@Vector(p)for p in o.bound_box]);lo=bounds.min(0);hi=bounds.max(0)
 if lo[0]>472 or lo[1]>289 or hi[0]<420 or hi[1]<238 or hi[2]<10.65 or lo[2]>16:continue
 v=xyz(o);local=tolocal(v[:,:2]);near=(np.abs(local[:,0])<23)&(np.abs(local[:,1])<12)&(v[:,2]>9.5)&(v[:,2]<16.4)
 if not local.size or not near.any():continue
 if not o.data.polygons:
    plants.append(dict(k=k,name=o.name,role=o.get('r17_garden_role'),lib=lib,idx=np.flatnonzero(near),pt=v[near],users=o.data.users));continue
 if len(v)>2350000 or (len(v)>750000 and 'TERRAIN'not in k):
    excluded.append([k,len(v)]);continue
 f,idx,mi=arrays(o.data)
 ids=(near[f].any(1))
 r=local[f[ids].ravel()];u=v[f[ids].ravel()]
 row=dict(k=k,name=o.name,lib=lib,file='ob%03d.npz'%len(entries),lo=r.min(0),hi=r.max(0),z0=float(u[:,2].min()),z1=float(u[:,2].max()),faces=int(ids.sum()),users=o.data.users,mods=[m.name for m in o.modifiers],slots=[m.name if m else ''for m in o.data.materials])
 np.savez_compressed(SR/row['file'],index=idx[ids],mi=mi[ids],t=v[f[ids]],iv=f[ids])
 entries.append(row)
 print('S',len(entries)-1,k[:50],lib[:13],len(v),int(ids.sum()),np.round(r.min(0),2),np.round(r.max(0),2),np.round(row['z0'],2),np.round(row['z1'],2),flush=True)
print('excluded',excluded,'instances',len(plants),flush=True)
write(SR/'surround.json.gz',dict(source=digest(MASTER),entries=entries,plants=plants,excluded=excluded))
