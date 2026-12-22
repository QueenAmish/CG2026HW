import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
from mathutils import Vector
post='after' in sys.argv
s=op(CAMPUS if post else MAIN);s.view_layers[0].update();rows=[]
d=read(HALL/'model.json')['design_representation']['campus_basis_transform']
A=np.array([d['x_hat'],d['y_hat']]);O=np.array(d['origin'])
for o in s.objects:
 if o.hide_render or o.type!='MESH':continue
 k=str(cid(o));vv=np.array([o.matrix_world@Vector(c)for c in o.bound_box]);lo=vv.min(0);hi=vv.max(0)
 hall=o.name.startswith('R17_Out_000129_') or k.startswith('R185/129/tower')
 if not hall and (hi[1]<-119 or lo[1]>141 or hi[0]<16 or lo[0]>99 or lo[2]>20 or hi[2]<12):continue
 if len(o.data.vertices)==0 or (not hall and max(hi-lo)<3):continue
 v=xyz(o);m=o.data
 if hall: keep=(abs(((v[:,:2]-O)@A.T)[:,1])<.51)&(v[:,2]>21.5)
 else:
    keep=(abs(v[:,0]-53.-.161*v[:,1])<26)&(v[:,1]>-119)&(v[:,1]<141)&(v[:,2]<24)
 if not keep.any():continue
 m.calc_loop_triangles()
 t=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',t.ravel())
 if not len(t):continue
 face=np.empty(len(t),'i');m.loop_triangles.foreach_get('polygon_index',face)
 sel=keep[t].any(1);t=t[sel];face=face[sel]
 if not len(t):continue
 name=('post' if post else 'pre')+str(len(rows))
 np.savez_compressed(WD24/(name+'.npz'),t=v[t],face=face)
 rows.append(dict(k=k,lib=o.library.filepath if o.library else 'local',name=o.name,data=name,count=len(t),bounds=[lo,hi]))
 print('element',name,o.name,k[:42],len(t),flush=True)
write(WD24/('post.json' if post else 'pre.json'),rows)
print('done',len(rows),flush=True)
