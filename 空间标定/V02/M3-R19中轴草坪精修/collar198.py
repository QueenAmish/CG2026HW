from context198 import *
label='逸仙路 · 右岸横展 · 主干'
base=np.array([68.54100037,-65.1969986,18.29005432])
def smooth(t):
 a=np.clip(t,0,1);return a*a*(3.-2.*a)
def adjust(raw,ids,start):
 # Use the existing surface adjacency. Smooth along the axis and preserve the radial component of the curvature of the trunk.
 v=raw.copy().astype(float);p=v-base;z=p[:,2]
 fall=smooth((z-.19)/.21)*smooth((1.175-z)/.282)
 end=np.roll(ids,-1);end[np.r_[start[1:]-1,len(ids)-1]]=ids[start]
 F=np.flatnonzero(fall[ids]>0)
 i,j=ids[F],end[F];a,inv=np.unique(i,return_inverse=True);nt=np.bincount(inv)
 r=np.sqrt((p[:,0])**2+(p[:,1]-.137*z)**2)
 for q in range(58):
    d=v[j]-v[i]
    w=.24+.76*(d[:,2]**2/(1.e-10+(d*d).sum(1)))
    u=np.stack([np.bincount(inv,weights=w*t)for t in d.T],1)/np.bincount(inv,weights=w)[:,None]
    v[a]+=u*(fall[a]*.619)[:,None]
 d=v-base;theta=np.arctan2(d[:,1]-.14*d[:,2],d[:,0])
 rr=(.0111*np.sin(theta*7+.765*z)+.0097*np.cos(theta*5-1.073*z)+.0071*np.cos(11*theta+3*z)+.0087)*fall
 v[:,:2]+=np.stack([np.cos(theta),np.sin(theta)],1)*rr[:,None]
 return v.astype('f')
def compare(raw,new,ids,st):
 assert np.all(raw[(raw[:,2]<base[2]+.19)|(raw[:,2]>base[2]+1.175)]==new[(raw[:,2]<base[2]+.19)|(raw[:,2]>base[2]+1.175)])
 ends=np.roll(ids,-1);ends[np.r_[st[1:]-1,len(ids)-1]]=ids[st]
 a=ids[ids<ends];b=ends[ids<ends]
 def profile(v):
    out=[];d=v-base
    for z in np.arange(.24,1.12,.02):
        C=d[a,2]-z;D=d[b,2]-z;sel=(C*D<0);r=C[sel]/(C[sel]-D[sel])
        cross=d[a[sel],:2]*(1-r[:,None])+d[b[sel],:2]*r[:,None]
        out.append([z,*np.min(cross,0),*np.max(cross,0)])
    return np.array(out)
 def normals(v):
    p=v[ids[st]];a=v[ids[st+1]]-p;b=v[ids[st+2]]-p
    n=np.cross(a,b);return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-9)
 motion=np.linalg.norm(new-raw,axis=1);changed=motion>.000001
 before,after=profile(raw),profile(new)
 delta=lambda a:float(np.abs(np.diff(a[:,1:],axis=0)).max())
 dot=(normals(raw)*normals(new)).sum(1)
 return dict(affected=int(np.sum(changed)),peak=float(motion.max()),before=before,after=after,prior_jump=delta(before),jump=delta(after),reversed=int((dot<0).sum()),min_dot=dot.min(),held=int((~changed).sum()))
if __name__=='__main__':
 q=np.load(T8/'geo0.npz');v,ix,st=q['v'],q['loop'],q['st']
 a=compare(v,adjust(v,ix,st),ix,st);print({k:q for k,q in a.items()if k not in ['before','after']})
