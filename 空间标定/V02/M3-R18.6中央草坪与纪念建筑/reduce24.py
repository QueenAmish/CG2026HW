from sun24 import *
import fast_simplification as fs
import scipy.sparse as sp
from scipy.spatial import cKDTree
v,f=geom()
q=np.array([[.999934,.0115],[-.0115,.999934]])
v[:,:2]=(v[:,:2]-[.066,.019])@np.array([[0.,-1.],[1.,0.]])@q
print('base',np.percentile(v[v[:,2]<.03,:2],[0,100],axis=0))
x,y=fs.simplify(np.ascontiguousarray(v),np.ascontiguousarray(f),target_count=540000,agg=5)
a,b,c=y.T
g=sp.coo_matrix((np.ones(len(a)*2), (np.r_[a,b],np.r_[b,c])),shape=(len(x),)*2).tocsr()
n,co=sp.csgraph.connected_components(g,directed=False)
k=np.bincount(co);win=k.argmax()
print('islands',n,sorted(k)[-8:])
good=co==win;y=y[good[a]];y=good.cumsum()[y]-1;x=x[good]
# machine plinth only: level the bottom contact ring
x[x[:,2]<.007,2]=0.
e=np.sort(np.concatenate([y[:,[0,1]],y[:,[1,2]],y[:,[2,0]]]),axis=1)
ct=np.unique(e[:,0]*len(x)+e[:,1],return_counts=True)[1]
print('edges',np.unique(ct,return_counts=True),'foot',len(x[x[:,2]==0]))
np.savez(WD24/'bronze.npz',v=x.astype('f'),f=y.astype('i'))
write(CHECK24/'铜像处理.json',dict(task='0594eb1f-880c-49b6-8a6d-10f0757aec06',source='angle',date='2026-05-12',roi=[1728,1936,704,1152],shaInput=digest(WD24/'statue_roi.jpg'),shaGLB=digest(WD24/'0594eb1f.glb'),input_faces=len(f),display_faces=len(y),islands=int(n),discarded_points=int((~good).sum()),open_edges=int((ct==1).sum()),nonmanifold=int((ct>2).sum()),base_points=int((x[:,2]==0).sum()),version='Tripo H3.5, private geometry, 45 credits',method='fast-simplification 0.2.0, connected component, base leveled below .007 of height, metric in campus frame',status='photo_estimated · back inferred'))
print(x.min(0),x.max(0))
