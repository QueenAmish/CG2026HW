from sun24 import *
import manifold3d as mf
d=np.load(WD24/'bronze.npz')
m=mf.Manifold(mf.Mesh(d['v'],d['f'].astype('uint32')))
assert m.status()==mf.Error.NoError
t=m.to_mesh()
v=np.asarray(t.vert_properties).astype(float);f=np.asarray(t.tri_verts).astype('i')
v*=2.5/v[:,2].max()
# Use the rectangular bronze shoe as bearing face. Keep the true sides.
a=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[0,2]]]),axis=1).astype('int64')
counts=np.unique(a[:,0]*len(v)+a[:,1],return_counts=True)[1]
assert counts.min()==counts.max()==2
d=read(CHECK24/'铜像处理.json')
d.update(repaired_faces=len(f),edges=len(counts),edge_faults=0,vertices=len(v),mass_volume=m.volume()*2.5**3,process='manifold3d 4.0.0 split shared edges',foot_nodes=int((v[:,2]==0.).sum()),heel=v[v[:,2]<.02].min(0),toe=v[v[:,2]<.02].max(0))
write(CHECK24/'铜像处理.json',d)
np.savez(WD24/'statue.npz',v=v.astype('f'),f=f)
print('done',len(f),d['foot_nodes'])
from ground24 import *
t=read(WD/'trunk.json.gz')
for p in [P,S]:
 print('trunks',[(pt(row[:2],p).round(2).tolist(),r)for r,row in enumerate(t)if np.linalg.norm(p-row[:2])<14.])
 x=np.load(WORK/'finalplants.npz')['spawn']
 print('plants',Counter(x[np.linalg.norm(p-x[:,:2],axis=1)<12,3].tolist()))
