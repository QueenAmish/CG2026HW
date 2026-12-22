"""Identify complete R19.4 and R19.6 plants at the 305 apron. Do not slice through the leaf fans."""
from context199 import *
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
def make():
 d=np.load(T9/'ext294274.npz');v,e=d['v'],d['e']
 n,idx=connected_components(coo_matrix((np.ones(len(e)),e.T),shape=(len(v),len(v))),directed=False)
 a=frames[91].inv(np.array([b for k,b in read(report/'新植地被根位.json') if k=='91']))
 sizes=np.bincount(idx);ix=np.unique(idx,return_index=True)[1]
 assert np.all(np.isin(sizes,[7,8]))
 start=v[ix].copy()
 ii=np.flatnonzero(sizes==8)
 start[ii]=.50/.99*v[ix[ii]]+.49/.99*v[ix[ii]+1]
 dist,num=cKDTree(a).query(start)
 keep=(start[:,1]>5.12)&(start[:,1]<6.52)&(np.abs(start[:,0])<11.64)&(start[:,2]>20.49)&(start[:,2]<20.85)
 assert dist[keep].max()<.001,dist[keep].max()
 labels=np.where(keep,num,-1)[idx]
 b=np.array([[x,y,z]if n==91 else [-100,-100,-100] for n,x,y,z,h in readback('院内花木')])
 p=np.load(T9/'ext186660.npz')['v']
 assert len(p)==1020*len(b)
 g=np.repeat(np.arange(len(b)),1020);g[b[g,1]<0]=-1
 arr=[]
 for i,(tag,roots,lab,before)in enumerate([('斜坡与红楼边 · 带状细叶和阔叶',a,labels,v),('近檐带 · 501常绿木本和旧居叶层',b,g,p)]):
    ids=[];off=[];codes=[]
    for r in sorted(set(lab[lab>=0])):
        x,y,z=roots[r];loc=np.flatnonzero(lab==r)
        if y>6.431 or y<5.1 or abs(x)<2:continue
        pts=before[loc];lower=pts[pts[:,2]<20.789]
        if not len(lower):continue
        # A whole clump may arch over the kerb, but it cannot emerge through a slab.
        delta=max(0,5.757-lower[:,1].min(),5.936-y)
        if delta<=0:continue
        delta+=.025+.071*(.5+.5*np.sin(r*7.112))
        ids.extend(loc);off.extend([delta]*len(loc));codes.extend([int(r)]*len(loc))
        arr.append(dict(object=tag,anchor=int(r),source=[x,y,z],target=[x,y+delta],vertices=len(loc)))
    print('shift',tag,len(set(codes)),len(ids))
    np.savez_compressed(T9/f'shift{i}.npz',ix=ids,move=off,codes=codes)
 save9('散水旁原草丛',arr)
if __name__=='__main__':make()
