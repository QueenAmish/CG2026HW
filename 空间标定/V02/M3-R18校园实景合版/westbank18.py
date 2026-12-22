from base18 import *
from join_audit172 import Site
import shapely as sh
from shapely.geometry import shape
from scipy.spatial import cKDTree
import plant_sites18 as P
from weave18 import reserve
P.st=Site();P.REC=P.st.surfaces
foot=reserve()[0]
reg=ROOT/'道路/运动场地/逐场地几何与证据.json'
rim=shape(read(reg)['zones'][0]['geometry'])
a=dict(np.load(ROOT/'园林/布局草案/layout_fields.npz'))
r,c=np.where((a['area']>0)&(a['hard']==0)&(a['water']==0)&(a['lawns']==0))
rng=np.random.default_rng(158724)
xy=np.c_[c+.5,r+.5]*[.85,-.85]+a['upper_left_xy_m']
near=sh.contains_xy(rim.buffer(19.5).difference(rim.buffer(1.35)),*xy.T)
height=a['chm_height_m'][r[near],c[near]];wc=a['esa_worldcover_class'][r[near],c[near]];xy=xy[near]+rng.uniform(-.24,.24,(sum(near),2))
x=CHECK/'林地与九点复核.npz';f=D/'prewest.npz'
if not f.exists():shutil.copyfile(x,f)
base=np.load(f);q=base['sites'];rays=base['rays']
prior=np.vstack([P.st.xyz[:,:2],q[q[:,3]<6,:2]])
dist=cKDTree(prior).query(xy)[0]
roof=sh.union_all([shape(v['geometry']).buffer(4.8)for v in read(TAGS/'全校部件XY.json')['features']])
clear=(~sh.contains_xy(foot.buffer(1.33),*xy.T))&(~sh.contains_xy(roof,*xy.T))
plant=np.where(clear&((height>2.0)|(wc==10))&(dist>3.7))[0]
chosen=[]
for m in plant[np.argsort(-height[plant].astype(float)+rng.normal(0,2.5,len(plant)))]:
 if chosen and np.min(np.sum((xy[chosen]-xy[m])**2,axis=1))<(5.2 if height[m]>5 else 4.25)**2:continue
 chosen.append(m)
dist2=cKDTree(np.vstack([prior,xy[chosen]])).query(xy)[0]
kinds=[int(rng.choice([0,1,2]) if height[i]>7 else rng.choice([3,4,5]))for i in chosen]
start=len(chosen)
for i in np.where(clear&(dist2>1.18)&(dist2<4.8)&(wc==10)&(rng.random(len(xy))<.21))[0]:
 chosen.append(i);kinds.append(int(rng.choice([6,7,8,9,10,11,14])))
theta=np.arange(8)*np.pi/4
tests=xy[chosen,None]+np.vstack(([0.,0.],np.c_[np.cos(theta),np.sin(theta)]*.76))
# Test just the relevant original tiles; nine highest-face samples per root.
g=P.st.fields(tests);h,ids=g.hit(tests.reshape(-1,2))
data=np.column_stack([h,g.values[ids,:4],np.linalg.norm(g.slopes[ids],axis=1)]).reshape(-1,9,6)
new=[];support=[]
for j,(i,k)in enumerate(zip(chosen,kinds)):
 u=data[j]
 if not (np.isfinite(u).all() and (u[:,4]==0).all() and u[:,5].max()<.34 and np.ptp(u[:,0])<.24):continue
 if not all('草' in P.REC[int(m[1])]['slots'][int(m[3])] for m in u):continue
 sc=rng.uniform(.9,1.12,3)
 if k<3:sc[2]*=np.clip(height[i]/12,.84,1.19)
 new.append([*xy[i],u[0,0],k,*sc,rng.uniform(-np.pi,np.pi),*u[0,1:4],height[i],1.33,dist[i],-1.])
 support.append(u)
print('west',start,len(new),flush=True)
p=np.vstack((q,new));data=np.vstack((rays,support));assert data.shape==(len(p),9,6)
np.savez_compressed(x,sites=p,rays=data)
d=read(CHECK/'林地净空.json')
count=collections.defaultdict(lambda:[0,0,0])
for x,y,z,k,*rest in p:count[P.group(x,y)][int(k>=6)+int(k>=9)]+=1
d.update(areas=count,confirmed_contact=len(p),west_perimeter=len(new),western_trees=sum(t[3]<6 for t in new),western_candidates=len(chosen))
write(CHECK/'林地净空.json',d)
