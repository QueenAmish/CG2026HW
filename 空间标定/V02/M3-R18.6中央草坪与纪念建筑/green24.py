from verge24 import *
from interface22 import trun,triindex
from scipy.spatial import cKDTree
def build():
 reserve=np.load(WD24/'reserve.npz')
 p=reserve['x'];n=int(reserve['n']);r=np.random.default_rng(186112);U=r.uniform
 d=np.load(WORK21/'grow.npz')
 field=np.concatenate([d['v'][d['f']],np.load(WORK/'addbeds.npz')['t']]).astype(float)
 # Clip queries to a single tile, retaining the triangles crossing the boundaries.
 print('field',len(field),flush=True)
 offsets=np.array([[0.,0.],[1.,0.],[0.,1.],[-1.,0.],[0.,-1.],[.7,.7],[-.7,.7],[.7,-.7],[-.7,-.7]])
 q=p[:,None,:]+offsets[None,:,:]*np.where(np.arange(len(p))<n,.426,.132)[:,None,None]
 z=np.full(q.shape[:2],-100.)
 lo=field[:,:,:2].min(1);hi=field[:,:,:2].max(1)
 tiles=np.floor(p/180).astype(int)
 for key in np.unique(tiles,axis=0):
    here=(tiles==key).all(1)
    a=key*180;b=a+180
    local=field[((lo<b+1.)&(hi>a-1.)).all(1)]
    z[here]=trun(triindex(local),q[here].reshape(-1,2)).reshape(-1,9)
 v=np.c_[p,z[:,0]];sl=np.max(abs(z-z[:,:1]),1)
 free=(z.min(1)>.02)&(sl<np.where(np.arange(len(p))<n,.109,.053))
 # Inspect actual minimum distance to all vetted route centre lines.
 paths=read(WD24/'routes.json.gz')
 xy=np.concatenate([np.c_[a['x'],np.full(len(a['x']),a['w']/2)]for a in paths])
 dist,ids=cKDTree(xy[:,:2]).query(p,k=8);dist=(dist-xy[ids,2]).min(1)
 free&=(dist>np.where(np.arange(len(p))<n,2.76,.56))
 # Competition between already proposed stems, including adjacent routes.
 used={};kept=[];recs=[];areas=Counter();taxa=Counter()
 for i in np.flatnonzero(free):
    x,y,h=v[i];w=dist[i];shade=reserve['shade'][i]/205.;soil=reserve['soil'][i]/255.;damp=reserve['humidity'][i]/255.;iway=int(reserve['ways'][i])
    ch=reserve['height'][i]
    if i<n:
        k=int(r.choice([20,21,22]if ch>=12 else [22,23,24]));a=np.clip((ch/14)**.61,.78,1.2)*U(.92,1.08);rad=min(1.06,w/4.)*U(.81,1.02)
    else:
        gx,gy=math.floor(x/.55),math.floor(y/.55)
        if any((x-u)**2+(y-t)**2<.246 for j in [-1,0,1]for l in [-1,0,1]for u,t in used.get((gx+j,gy+l),[])):continue
        used.setdefault((gx,gy),[]).append((x,y))
        # Keep the public shoulder low. Allow flowering plants and ferns in the light gaps behind.
        if w<1.12:k=int(r.choice([5,6,9,10,11]))
        elif shade>.43 or ch>10:k=int(r.choice([0,4,4,5,6,7,7,8,9,10]))
        else:k=int(r.choice([0,1,1,3,6,7,8,9,10,11]))
        a=U(.59,.98)*(.98+.14*damp-.08*soil)
        if k in (0,1,3):a*=.84
        rad=U(.87,1.22)
    kept.append([x,y,h,k,a,rad,U(0,math.tau),iway]);recs.append([*z[i],w,ch]);taxa[k]+=1;areas[iway]+=1
 arr=np.array(kept);ver=np.array(recs)
 np.savez_compressed(WD24/'vegetation.npz',p=arr,test=ver)
 stats=dict(count=len(arr),branches=sum(j for k,j in taxa.items()if k>=20),route_count=len(areas),rows={str(k):v for k,v in areas.items()},types={str(k):v for k,v in taxa.items()},contact_samples=9*len(kept),min_margin=float(min(ver[:,9])),closest_canopy_root=float(min(ver[arr[:,3]>=20,9])),status='inferred',source='R18.3/5 saved plantable triangles + R17 canopy height, reserved lawns, old avenue, water, roads, athletics, buildings and new footpaths excluded')
 write(CHECK24/'路侧群落.json',stats);print(len(kept),len(areas),taxa,flush=True)
if __name__=='__main__':build()
