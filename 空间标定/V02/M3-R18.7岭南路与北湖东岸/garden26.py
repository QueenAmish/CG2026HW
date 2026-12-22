from stone26 import *
import collections
from shapely import affinity
def ground_patches():
 # plant masks include stone returns, entrance stairs, building footprints and the small round basin
 cover=union([base('closed'),quiet,ring(cp,4.61)])
 safe=union([cover,pond,hard])
 s=read(CHECK/'树池与入口.json');chosen=s['retire'].copy()
 foot=[];old=[];cnt=collections.Counter()
 for i,d in enumerate(data['points']):
    role=d.get('role')
    if role not in ('ground_point_instances','tree_point_instances'):continue
    p=tod(d['v']);tree='tree' in role
    keep=sh.intersects_xy(box(-23,-20,86,98),*p.T)
    if not keep.any():continue
    for j in np.flatnonzero(keep):
        if tree:
            if any(d['k']==q['key'] and d['idx'][j]==q['index'] for q in chosen):continue
            foot.append(p[j]);continue
        if cover.distance(Point(p[j]))<.338:
            cnt[d['lib']]+=1
            chosen.append(dict(key=d['k'],name=d['n'],index=d['idx'][j],lib=d['lib'],xy=p[j],pos=d['v'][j]))
        else:old.append(p[j])
 for n,dist in [(0,.114),(1,.301)]:
    shape=world(cover.buffer(dist,quad_segs=9).simplify(.004))
    tri=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(shape))).reshape(-1,4,2)[:,:3].reshape(-1,2)
    v,f=np.unique(tri.astype('f'),axis=0,return_inverse=True)
    np.savez(DATA/('mask%d.npz'%n),v=np.c_[v,np.full(len(v),-4.)].astype('f'),f=f.reshape(-1,3)[:,::-1])
 write(CHECK/'退植.json',chosen)
 rng=np.random.default_rng(286108)
 rows=[];stored=[]
 # The west elevation is in broken shade in both aerial years. Maintain the northern belvedere and parking sightlines.
 anchor=[(-9.72,2.4,21),(-7.61,9.01,20),(-10.32,26.11,22),(-6.94,34.01,21),(-11.95,40.,20),(-7.13,51.52,22),(-13.88,56.51,21),(-7.1,60.57,23),
         (15.,33.11,24),(20.92,35.86,24),(21.86,17.35,24),(45.45,33.61,24),
         (48.008,40.951,23),(53.951,40.87,24),(67.65,39.1,22),(58.25,32.982,24),(68.54,6.43,23),
         (24.35,-5.289,24),(38.539,-4.541,24),(56.,-2.71,23),(10.66,58.18,23)]
 for x,y,k in anchor:
    xy=np.array([x,y]);radius=4.75 if k in (20,21,22)else 2.28
    if safe.distance(Point(x,y))<1.1 or buildings.distance(Point(x,y))<radius or np.linalg.norm(np.array(foot)-xy,axis=1).min()<radius:continue
    if x>20 and x<31 and y>16 and y<36:continue
    z=sampled(np.array([xy]))[0]
    if z<0:continue
    a=rng.uniform(.94,1.204) if k<23 else rng.uniform(.73,.9)
    rows.append([x,y,z,k,a,rng.uniform(.827,1.087),rng.uniform(-pi,pi)])
    foot.append(xy);stored.append([x,y,z,k])
 # Short fern drifts around clustered roots, and low clipped shrubs at the service entrance only.
 blocked=safe.buffer(.29);d0=cKDTree(foot);d1=cKDTree(old)
 centers=rng.uniform([-18,-8],[80,89],size=(3700,2));centers=centers[~sh.contains_xy(blocked,*centers.T)]
 seeds=rng.choice(len(centers),len(centers),replace=False);used=set()
 x=np.repeat(centers[seeds],rng.integers(4,13,size=len(seeds)),axis=0)
 x+=rng.normal(0,1,size=x.shape)*[1.2,.74]
 near=d0.query(x)[0]
 valid=~sh.contains_xy(blocked,*x.T)&sh.contains_xy(soft,*x.T)&(d1.query(x)[0]>.395)&(near>.52)
 valid&=(near<6.17)|((x[:,0]>16)&(x[:,0]<59)&(x[:,1]>14)&(x[:,1]<44))|((x[:,1]>72)&(x[:,1]<91))
 q=x[valid];zs=sampled(q)
 for pt,z in zip(q,zs):
    if z<=0:continue
    cell=tuple(np.floor(pt/.419).astype(int))
    if cell in used:continue
    used.add(cell);x,y=pt
    k=int(rng.choice([4,4,5,6,6,7,8,8,9,9,10,11,0,1]))
    if y>72:k=int(rng.choice([1,2,2,2,3,5,6]))
    if safe.distance(Point(x,y))<.491:k=int(rng.choice([6,9,10,11]))
    rows.append([x,y,z,k,rng.uniform(.52,.94),rng.uniform(.8,1.1),rng.uniform(-pi,pi)])
 p=np.array(rows);p[:,:2]=tow(p)
 np.savez_compressed(DATA/'plants.npz',p=p)
 write(CHECK/'新植.json',dict(zone='NE286',total=len(p),trunks=stored,groundcover=len(p)-len(stored),retired=len(chosen),avoid_by_lib=dict(cnt),status='inferred · actual aerial grouping constrained to final soil'))
 print('hold',cnt,'points',len(p),'trees',len(stored),'existing',len(old),flush=True)
if __name__=='__main__':ground_patches()
