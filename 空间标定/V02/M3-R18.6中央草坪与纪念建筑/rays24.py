import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from angles24 import *
from verify23 import bvh
from mathutils import Vector
r=read(WD24/'routes.json.gz')
xyzs=[];ids=[];w=[]
for i,j in enumerate(r):
 a=np.array(j['z'],dtype=float)
 x=a[:,1:3];d=np.gradient(x,axis=0);n=np.c_[-d[:,1],d[:,0]];n/=np.maximum(.000001,np.linalg.norm(n,axis=1)[:,None])
 z0=a[:,3];zz=np.nan_to_num(z0,nan=0.);zz=np.where(zz==0,18,zz)
 for h in [-.34,0,.34]:
    xyzs.extend(np.c_[x+n*j['w']*h,zz]);ids.extend(np.c_[np.full(len(x),i),np.arange(len(x)),np.full(len(x),h)])
# Relative cross-section across the natural existing terrain, including each public tie-in.
for i,(o,axis,start,end,width) in enumerate([(S,R,-22.,22.8,.52),(S,N,2.12,21,.55),(P,N,-63.8,30.4,.872)]):
 for h in [-width,0,width]:
    u=np.arange(start,end,.082)
    x=o+np.outer(u,axis)+h*(N if axis is R else R)
    xyzs.extend(np.c_[x,np.full(len(x),18.55)]);ids.extend(np.c_[np.full(len(x),len(r)+i),np.arange(len(x)),np.full(len(x),h)])
a=np.array(xyzs,dtype=float);ids=np.array(ids);top=np.full(len(a),-100.);who=np.full(len(a),-1);keys=[]
s=op(CAMPUS);s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
for ob in s.objects:
 if ob.type!='MESH' or ob.hide_render:continue
 k=str(cid(ob))
 if not k.startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE/','CAMPUS/R05/PAVING/','CAMPUS/R17/EXTRA/','R18/NETWORK/LINK/','R18/NETWORK/KERB/','R182/FLAGS/','R185/PAVE/','R186/AXIS/paving','R186/AXIS/terrace','R186/AXIS/platform','R172/APPROACH/','R171/ROAD','R15/NORTH','R12/ROAD','R11/PAVING','CAMPUS/OPEN/','R18/NETWORK/WEST','R184/EDGE/')):continue
 if k in ['R186/AXIS/platform','R186/AXIS/terrace']:continue
 box=np.array([ob.matrix_world@Vector(v)for v in ob.bound_box]);lo=box.min(0);hi=box.max(0)
 select=np.flatnonzero(((a[:,:2]>=lo[:2]-.0001)&(a[:,:2]<=hi[:2]+.0001)).all(1)&(a[:,2]+2.8>lo[2])&(a[:,2]-3.<hi[2]))
 if not len(select):continue
 mesh=bvh(ob,dg)
 if mesh is None:continue
 for j in select:
    p=a[j];hit=mesh.ray_cast((p[0],p[1],p[2]+2.85),(0,0,-1),5.87)[0]
    if hit and hit[2]>top[j]:top[j]=hit[2];who[j]=len(keys)
 keys.append(k);del mesh
 if len(keys)%100==0:print('surface',len(keys),flush=True)
np.savez_compressed(WD24/'trace.npz',a=a,ids=ids,z=top,who=who)
write(CHECK24/'路面对象.json',keys)
print('hits',len(top),int((top>-100).sum()),len(keys),flush=True)
