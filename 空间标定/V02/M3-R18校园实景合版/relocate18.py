from weave18 import *
from scipy.spatial import cKDTree as Tree
from shapely.geometry import shape
import shapely as sh
P.st=Site();P.REC=P.st.surfaces
shape0=read(R09/'冻结空间索引.json')
areas=sh.union_all([shape(i['shape'])for i in shape0['mass_outlines']])
road=reserve()[0]
update={};trees=read(PLAN/'原位树冠草木172.json.gz')
added=np.load(CHECK/'林地与九点复核.npz')['sites']
plan={p['id']:p for p in trees['rows']}
keep=Tree(np.vstack([P.st.xyz[:,:2],added[added[:,3]<6,:2]]))
f=P.st.local([-189,-514,-53,-473])
for key,(props,way,width,before,tips)in read(D/'conflicts.json').items():
 if not key.startswith('R172'):continue
 origin=np.array(props['point'])
 rr,tt=np.meshgrid(np.arange(1.8,10.5,.22),np.arange(0.,2*np.pi,.086))
 xy=origin[:2]+np.c_[np.cos(tt.ravel()),np.sin(tt.ravel())]*rr.ravel()[:,None]
 d=sh.distance(road,sh.points(xy));b=sh.distance(areas,sh.points(xy));neigh=keep.query(xy)[0]
 mask=(d>(2.15 if tips else 1.32))&(neigh>3.3)&(b>max(3.05,plan[key]['crown_radius_m']*.93))
 if not mask.any():mask=(d>1.6)&(neigh>2.8)&(b>2.1)
 ring=np.arange(0,2*np.pi,np.pi/6)
 probes=np.vstack(([0,0],np.c_[np.cos(ring),np.sin(ring)]*(1.51 if tips else .72)))
 cand=xy[mask]
 if not len(cand):raise ValueError(key)
 z,ids=f.hit((cand[:,None]+probes).reshape(-1,2))
 z=z.reshape(-1,13);ids=ids.reshape(-1,13)
 ok=(ids.min(1)>=0)&(f.values[ids,3]==0).all(1)&(np.ptp(z,axis=1)<.35)
 score=np.linalg.norm(cand-origin[:2],axis=1)+np.ptp(z,axis=1)*7+np.abs(z[:,0]-origin[2])*.8-.1*np.minimum(neigh[mask],6)
 j=np.argmin(np.where(ok,score,1.e6));assert ok[j],(key,len(cand))
 dest=np.r_[cand[j],z[j,0]]
 patch=dict(before=origin,after=dest,way=way,was=before,road_edge=d[mask][j],neighbour=neigh[mask][j],support=f.values[ids[j,0]],apron=tips,root_controls=z[j])
 if tips:
    tr=f.tri
    rect=(np.max(tr[:,:,:2],axis=1)>dest[:2]-4).all(1)&(np.min(tr[:,:,:2],axis=1)<dest[:2]+4).all(1)
    patch['rays']=tr[rect]
 print(key,patch['road_edge'],patch['support'],np.round(dest,3),flush=True)
 update[key]=patch
 P.st.xyz[P.st.ids.index(key)]=dest
write(CHECK/'南区让行.json.gz',update)
_,new,coords,hit=reserve();drape(new,coords,hit)
