from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ground17 import *
bpy.ops.wm.open_mainfile(filepath=str(PROJ),load_ui=False,use_scripts=False)
ts=terrain(bpy.context.scene)
o=ts['CAMPUS/TERRAIN/0/1/1'];m=o.data;P=m.polygons
face=pull(P,'normal','f',3)
corners=pull(m.corner_normals,'vector','f',3);vid=pull(m.loops,'vertex_index','i')
v=pull(m.vertices,'co','f',3)[vid].reshape(-1,3,3).astype(float)
n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);ar=abs(n[:,2])*.5
n/=np.maximum(1.e-18,np.linalg.norm(n,axis=1))[:,None]
mism=np.einsum('ijk,ik->ij',corners.reshape(-1,3,3),face)
dn=(corners[:,2].reshape(-1,3).min(1)<-.005)
flaws=(ar>1e-7)&(face[:,2]>.25)&(dn|(mism.min(1)<.12))
ix=np.flatnonzero(flaws);print('rank',len(ix),ar[ix].sum(),ar[ix].max(),sum(P[int(i)].use_smooth for i in ix))
for i in list(ix[:4]):
 f=P[int(i)]
 print('ISSUE',i,ar[i],f.use_smooth,face[i].round(3),n[i].round(3),corners.reshape(-1,3,3)[i].round(4).tolist(),v[i].round(7).tolist())
