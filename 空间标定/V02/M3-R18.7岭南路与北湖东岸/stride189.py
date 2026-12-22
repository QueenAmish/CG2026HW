import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

"""Read-only audit of the 23 outdoor trajectories at pedestrian height on the final installed assembly."""
from sites28 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import runpy,time
from collections import defaultdict
s=op(MASTER);s.view_layers[0].update()
routes=runpy.run_path(str(RELEASE/'校园巡览.py'))['ROADS'][:23]
index=defaultdict(list);xyz0=[];who=[];direction=[];mask=[]
for idx,r in enumerate(routes):
 p=np.array(r['pts'],float);n=len(p)
 for j in range(n):
    a=p[j];b=p[j+1]if j<n-1 else p[j]+(p[j]-p[j-1])*.003
    loc=np.floor(a[:2]/12.).astype(int)
    index[tuple(loc.tolist())].append(len(xyz0));xyz0.append(a);direction.append(b-a);who.append((idx,j));mask.append(j<n-1)
pts=np.array(xyz0);d=np.array(direction);n=len(pts);left=np.c_[-d[:,1],d[:,0],np.zeros(n)]
left/=np.maximum(.0000001,np.linalg.norm(left,axis=1))[:,None]
clear=np.ones((n,3),bool);hits=[];foot=np.full(n,-100.,float);below=np.full(n,'',dtype=object);trees=[];stats={}
for t0,o in enumerate(s.objects):
 if o.type!='MESH' or o.hide_render or not len(o.data.vertices):continue
 k=str(cid(o))
 if o.get('r17_garden_role') in ('tree_point_instances','ground_point_instances'):
    if o.get('r17_garden_role')=='tree_point_instances':
        size=o.data.attributes.get('plant_scale')
        for j,p in enumerate(xyz(o)):
            if size and size.data_type=='FLOAT_VECTOR'and size.data[j].vector.length<.05:continue
            for dx in [-1,0,1]:
                for dy in [-1,0,1]:
                    plot=index.get((math.floor(p[0]/12)+dx,math.floor(p[1]/12)+dy))
                    if not plot:continue
                    a=np.array(plot)
                    terr=np.linalg.norm((pts[a]-p)[:,:2],axis=1)
                    if min(terr)<.7 and abs(pts[a[terr.argmin()],2]-p[2])<.83:
                        trees.append(dict(route=who[a[terr.argmin()]][0],station=who[a[terr.argmin()]][1],dist=float(terr.min()),key=k,index=j))
    continue
 if len(o.data.polygons)==0 or o.hide_render or k in ['R171/TURF/DISPERSION','R183/TURF']:continue
 if k.startswith(('R185/MASK','R18/PLANTS','R171/GREEN/','R186/BEYOND/')):continue
 bounds=np.array([o.matrix_world@Vector(q)for q in o.bound_box]);lo=bounds.min(0)-[.87,.87,2.0];hi=bounds.max(0)+[.87,.87,.58]
 if lo[2]>28 or hi[2]<-2:continue
 pi=np.floor(lo[:2]/12.).astype(int);pf=np.floor(hi[:2]/12.).astype(int)
 candidates=[]
 if np.prod(pf-pi+1)>1800:
    a=np.arange(len(pts))
 else:
    for x in range(pi[0],pf[0]+1):
        for y in range(pi[1],pf[1]+1):candidates.extend(index.get((x,y),[]))
    if not candidates:continue
    a=np.array(candidates)
 q=pts[a];sel=(q>lo).all(1)&(q<hi).all(1)
 if not sel.any():continue
 a=a[sel];mesh=o.data
 if len(mesh.vertices)>2400000:
    print('skipped extensive',k,len(a),flush=True);continue
 mesh.calc_loop_triangles();f=np.empty((len(mesh.loop_triangles),3),'i');mesh.loop_triangles.foreach_get('vertices',f.ravel())
 v=xyz(o)
 if len(f)>55000:
    low=pts[a].min(0)-[.91,.91,.64];high=pts[a].max(0)+[.91,.91,2.23]
    cells=v[f];pick=(cells.min(1)<high).all(1)&(cells.max(1)>low).all(1)
    f=f[pick]
    if not len(f):continue
    z,fx=np.unique(f,return_inverse=True);v=v[z];f=fx.reshape(-1,3)
 tree=BVHTree.FromPolygons(v,f,all_triangles=True);stats[k]=len(a)
 for j in a:
    pt=pts[j];u=d[j]
    contact=tree.ray_cast((pt[0],pt[1],pt[2]+.38),(0.,0.,-1.),.92)[0]
    if contact and abs(contact.z-pt[2])<abs(foot[j]-pt[2]):
        foot[j]=contact.z;below[j]=k
    if not mask[j]:continue
    for b0,(c,h)in enumerate([(0.,1.63),(-.212,1.43),(.212,1.43)]):
        eye=pt+left[j]*c+[0,0,h]
        h0=tree.ray_cast(eye,u,float(np.linalg.norm(u)+.0001))[0]
        if not h0:continue
        clear[j,b0]=False
        hits.append(dict(route=who[j][0],station=who[j][1],view=b0,key=k,point=list(h0)))
 if len(stats)%100==0:print(len(stats),k[:40],len(hits),flush=True)
 del tree
routes_out=[];diff=abs(foot-pts[:,2])
for i,r in enumerate(routes):
 ids=np.asarray([j for j in range(n)if who[j][0]==i]);bad=ids[diff[ids]>.03]
 routes_out.append(dict(road=r['title'],stations=len(ids),positions=pts[ids].tolist(),metres=(len(ids)-1)*.5,eye_blocked=int(sum(~clear[ids,0])),left_blocked=int(sum(~clear[ids,1])),right_blocked=int(sum(~clear[ids,2])),max_offset=float(diff[ids].max()),excess=[dict(n=who[j][1],error=float(diff[j]),z=float(foot[j]),object=below[j])for j in bad],key=i))
 print('road',i,r['title'],len(bad),int(sum(~clear[ids,0])),round(diff[ids].max(),3),flush=True)
write(TALK/'实走独立读验.json',dict(scene=digest(MASTER),cases=routes_out,static_tests=len(stats),hits=hits,near_trees=trees,scope='以路面中心的保存高度对照静态承托，眼高1.63m，左右各偏0.212m、高1.43m。临近树干用点位初筛。诊断未把动态枝叶、贴图或人物视作实体碰撞。'))
print('station audit',len(stats),len(hits),len(trees),len(pts),flush=True)
