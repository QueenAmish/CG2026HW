from stage23 import *
from interface22 import trun,triindex
def improve():
 d=np.load(WORK/'green.npz');a=d['spawn']
 T=np.load(WORK21/'grow.npz');v=T['v'];tr=v[T['f']];h=np.array([28.,-124])
 tr=tr[(np.linalg.norm(tr.mean(1)[:,:2]-h,axis=1)<40)]
 q,_=raw(126);surface0=triindex(np.concatenate([tr,solid(q)]))
 hard=geo('addedhard');pts=[];rng=np.random.default_rng(129)
 for s in [-1,1]:
    # Discrete banks of low shrubs at the wing corners and the back of each tree pocket.
    for x,y in [(13.2,1.18),(13.7,1.16),(14.3,1.05),(14.99,.62),(15.2,2.0),(15.8,2.77),(16.4,3.47),(16.8,4.17),(17.6,4.72),(17.9,5.28),(18.53,5.9)]:
        px=xy([x*s,y]);pts.append([*px,1,rng.uniform(1.12,1.51)])
    for x,y in [(6.97,.82),(5.07,.93),(8.42,.88),(11.3,.86)]:
        p=xy([x*s,y]);pts.append([*p,2,.92])
    for i in range(75):
        x=rng.uniform(13.25,19.75);y=rng.uniform(.1,10.8);p=xy([s*x,y]);pts.append([*p,int(rng.choice([1,2,4,5,7])),rng.uniform(.73,1.22)])
 # Taller and broader evergreen crowns in the gaps on each side, with real root support.
 for x,y in [(-17.49,8.81),(16.04,3.0),(-14.99,-2.36),(16.73,-3.41)]:
    p=xy([x,y]);pts.append([*p,20,1.04])
 p=np.array(pts);h=trun(surface0,p[:,:2]);ok=(~sh.contains_xy(hard.buffer(.39),*p[:,:2].T))&(~sh.contains_xy(BLOCKS.buffer(.28),*p[:,:2].T))&(h>16.2)
 old=cKDTree(roots()[:,:2]);ok&=old.query(p[:,:2])[0]>np.where(p[:,2]>=20,2.82,.61)
 add=np.c_[p[:,:2],h,p[:,2:],rng.uniform(.86,1.03,len(p)),rng.uniform(0,6.283,len(p)),np.ones(len(p))][ok]
 print('frame',len(add),sum(add[:,3]>=20),flush=True)
 write(QA/'广场两肩.json',dict(total=len(add),trees=int(sum(add[:,3]>=20)),inferred=True))
 np.savez_compressed(WORK/'fullgreen.npz',spawn=np.vstack((a,add)),feet=d['feet'])
if __name__=='__main__':improve()
