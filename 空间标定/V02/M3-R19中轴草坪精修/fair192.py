from base19 import *
import numpy as np
S=np.array([53.63302785,-1.35117353]);P=np.array([66.86174555,80.35397017]);N=(P-S)/np.linalg.norm(P-S);E=np.array([N[1],-N[0]])
def uv(v,c=S):return (np.array(v)[:,:2]-c)@np.array([E,N]).T
d=TMP/'R192';qa=QA/'R192'
pts=np.array(read(TMP/'routes.json')[3]['pts'])[:,:2]
t0=uv(pts)[:,1];x0=uv(pts)[:,0]
def off(t):return np.interp(t,t0,x0)
def xy(t,u=0):return S+t*N+E*(off(t)+u)
from scipy.sparse import coo_matrix,diags
from scipy.sparse.csgraph import connected_components
rows=read(qa/'树干与次枝对应.json')
checks=[]
for j in range(9):
 r=rows[str(j)];q=np.load(d/f'collar{j}.npz');v=q['v'].astype(float);f=q['f']
 center=np.array(r['base']);x,y,z=(v-center).T
 active=(z>.64)&(z<3.99)&(np.hypot(x,y)<2.03)
 edges=np.c_[f.ravel(),np.roll(f,-1,axis=1).ravel()]
 mat=coo_matrix((np.ones(len(edges)),edges.T),shape=(len(v),len(v))).tocsr()
 mat=diags(1/np.maximum(1,np.asarray(mat.sum(1)).ravel()))@mat
 idx=np.flatnonzero(active);m=mat[idx];R=m[:,idx];init=v.copy()
 rhs=m@v-R@v[idx]
 p=v[idx].copy()
 z0=z[idx]
 rho=np.sqrt(x[idx]**2+y[idx]**2)
 weight=np.clip((z0-.64)/.62,0.,1.)*np.clip((3.66-z0)/.93,0.,1.)*np.clip((1.91-rho)/.89,0.,1.)
 for i in range(230):
    p+=.62*weight[:,None]*(R@p+rhs-p)
 # Relax only the abrupt collar, then restore the larger-scale, irregular bark relief.
 v[idx]=init[idx]+(p-init[idx])*.84
 def cross(q):return np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])
 a=cross(init);b=cross(v);flips=(a*b).sum(axis=1)<=0
 # Reduce locally at very sharp outer edges to preserve original face orientation.
 n=0
 while flips.any()and n<25:
    ids=np.unique(f[flips]);v[ids]=.75*v[ids]+.25*init[ids];b=cross(v);flips=(a*b).sum(axis=1)<=0;n+=1
 if flips.any():v=init+.41*(v-init)
 b=cross(v)
 print('junction',j,len(p),round(float(np.linalg.norm(v-init,axis=1).max()),3),'zero',int((np.linalg.norm(b,axis=1)<1.e-11).sum()),'flip',int(((a*b).sum(axis=1)<0).sum()),flush=True)
 np.save(d/f'seated{j}.npy',v.astype('f'))
# Continue the same paving up to the end of the existing south course, rather than terminating across the entrance.
data=np.load(d/'flags00.npz');v=data['v'];f=data['f'];p=uv(v);t=p[:,1];u=p[:,0]-(.02625689*t+23.41407782)
nc,L=connected_components(coo_matrix((np.ones(f.size),(f.ravel(),np.roll(f,-1,axis=1).ravel())),shape=(len(v),len(v))),directed=False)
def mid(q):return np.bincount(L,weights=q)/np.bincount(L)
w=mid(u);h=mid(t)
print('width',np.percentile(w,[0,5,25,75,95,100]))
slot=np.select([w<-1.8,w<-.62,w>1.8],[0,1,0],default=2)*3+np.random.default_rng(19209).integers(0,3,nc)
ix=np.full(int(data['i'].max())+1,-1,'i')
ix[data['i']]=slot[L[f[:,0]]]
np.save(d/'lanesouth.npy',ix)
