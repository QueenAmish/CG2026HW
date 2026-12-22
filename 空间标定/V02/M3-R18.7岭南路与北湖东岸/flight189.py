import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import runpy
src=runpy.run_path(str(RELEASE/'校园巡览.py'))
routes=src['ROADS'][:23];s=op(MASTER);s.view_layers[0].update()
pts=[];direction=[];which=[];valid=[]
for idx,q in enumerate(routes):
 p=np.asarray(q['pts']);n=len(p)
 pts.extend(p);direction.extend(np.diff(p,axis=0));direction.append(np.array([0.,0.,0.]))
 which.extend([(idx,j)for j in range(n)]);valid.extend([True]*(n-1)+[False])
pts=np.array(pts);d=np.array(direction);valid=np.array(valid)
hits=[];separations=[np.full(len(pts),3.0) for i in range(2)]
witnesses=[]
count=0
for o in s.objects:
 if o.type!='MESH' or o.hide_render or len(o.data.polygons)<1:continue
 k=str(cid(o))
 if k in ['R171/TURF/DISPERSION','R183/TURF']or o.get('r17_garden_role'):continue
 b=np.array([o.matrix_world@Vector(p)for p in o.bound_box]);lo=b.min(0);hi=b.max(0)
 if hi[2]<29. or lo[2]>76.:continue
 q=np.flatnonzero((pts[:,0]>lo[0]-3.5)&(pts[:,0]<hi[0]+3.5)&(pts[:,1]>lo[1]-3.5)&(pts[:,1]<hi[1]+3.5)&(pts[:,2]+46.5>lo[2])&(pts[:,2]+28.5<hi[2]))
 if not len(q):continue
 m=o.data;m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
 v=xyz(o)
 bound=pts[q]
 if len(f)>53000:
    sub=v[f];sel=(sub.min(1)<bound.max(0)+[3.5,3.5,46.5]).all(1)&(sub.max(1)>bound.min(0)+[-3.5,-3.5,28.5]).all(1)
    if not sel.any():continue
    z,idx=np.unique(f[sel],return_inverse=True);v=v[z];f=idx.reshape(-1,3)
 tree=BVHTree.FromPolygons(v,f,all_triangles=True);count+=1
 for n,height in enumerate((32.,43.)):
    for i in q:
        p=pts[i]+[0.,0.,height]
        if p[2]>hi[2]+3.5 or p[2]<lo[2]-3.5:continue
        if valid[i] and (pt:=tree.ray_cast(p,d[i],float(np.linalg.norm(d[i]))+.0001)[0])is not None:
            hits.append(dict(height=height,point=pt[:],station=which[i],key=k))
        near=tree.find_nearest(p,3.)
        if near[0]is not None:
            witnesses.append(dict(height=height,index=int(i),position=pts[i].tolist(),station=which[i],key=k,closest=near[0][:],offset=float(near[3])))
            separations[n][i]=min(separations[n][i],near[3])
 del tree
result=dict(master=digest(MASTER),samples=len(pts),segments=int(valid.sum()),objects=count,hits=hits,low_32=int((separations[0]<3.).sum()),normal_43=int((separations[1]<3.).sum()),minimum=[float(a.min())for a in separations],routes=len(routes))
write(TALK/'低空近距点.json',witnesses)
print('flight',str(result)[:452]);write(TALK/'低空路径实测.json',result)
