from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from touch193 import *
s=openfile(original)
h=Surface(s)
for i in [91]:
 shape=np.array(ids[i]['shape']['coordinates'][0])
 x0,y0=np.floor(shape.min(axis=0)-11);x1,y1=np.ceil(shape.max(axis=0)+11)
 tri=[];kinds=[]
 for ob,k,b,_ in h.sources:
    if not intersects(b,[x0,y0,x1,y1]):continue
    m=ob.data;m.calc_loop_triangles()
    f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
    t=xyz(ob)[f];mi=t.min(1);ma=t.max(1)
    t=t[(ma[:,0]>x0)&(ma[:,1]>y0)&(mi[:,0]<x1)&(mi[:,1]<y1)]
    if len(t):
        tri.append(t);kinds.extend([k]*len(t))
 t=np.vstack(tri);a=t[:,1]-t[:,0];b=t[:,2]-t[:,0];ok=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])>1e-9
 np.savez_compressed(job/f'site{i:03}.npz',tri=t[ok],kind=np.array(kinds)[ok])
 print(i,len(t),flush=True)
