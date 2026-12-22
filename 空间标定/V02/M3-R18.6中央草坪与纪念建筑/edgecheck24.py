import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
from mathutils.bvhtree import BVHTree
s=op(OUT24/'装配/日照与远岸.blend');s.view_layers[0].update()
by={str(cid(o)):o for o in s.objects if str(cid(o)).startswith('R186/BEYOND/')}
ob=by['R186/BEYOND/地面与街巷']
a=xyz(ob)
m=ob.data;m.calc_loop_triangles()
f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
neg=(np.cross((a[f[:,1]]-a[f[:,0]]).astype(float),(a[f[:,2]]-a[f[:,0]]).astype(float))[:,2]<=0)
b=BVHTree.FromPolygons(a.tolist(),f.tolist(),all_triangles=True)
edge=np.load(WD24/'bound.npy')
edge=edge[edge[:,1]<604.9];d=[]
from mathutils.kdtree import KDTree
t=KDTree(len(a))
for i,(x,y,z)in enumerate(a):t.insert((x,y,0.),i)
t.balance()
for x,y,z in edge:
 q,j,g=t.find((x,y,0.));d.append([g,abs(z-a[j,2]),x,y,z,a[j,2]])
d=np.array(d);r=dict(total=len(d),max_plan=float(d[:,0].max()),max_z=float(d[:,1].max()),worst=d[d[:,1].argmax()].tolist(),degenerate=int(neg.sum()),ground=len(m.polygons),at='R18.2 sampled boundary vs R18.6 context mesh, y below 604.9')
write(CHECK24/'校界接边.json',r);print(r,flush=True);assert r['max_plan']<.01 and r['max_z']<.003
