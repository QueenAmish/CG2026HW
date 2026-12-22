from stage23 import *
from interface22 import trun,triindex
from scipy.ndimage import gaussian_filter
def protection():
 hards=sh.union_all([geo('plaza'),*(geo('path'+k)for k in ['472','485','495'])])
 savegeo('addedhard',hards)
 for j,eps in enumerate([.108,.294]):
    p=hards.buffer(eps,quad_segs=5).simplify(.004)
    tr=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(p))).reshape(-1,4,2)[:,:3]
    v,f=np.unique(tr.reshape(-1,2).astype('f'),axis=0,return_inverse=True)
    np.savez(WORK/f'exclude{j}.npz',v=np.c_[v,np.full(len(v),-4)].astype('f'),f=f.reshape(-1,3).astype('i'))
 d=np.load(QC/'根脚定版.npz');p=d['xyz'];ix=np.flatnonzero(sh.contains_xy(hards.buffer(.37),p[:,0],p[:,1]))
 assert not np.any(d['kind'][ix]>=20)
 np.save(WORK/'hide23.npy',ix)
 print('retire ground',len(ix),flush=True)
def vegetation():
 rng=np.random.default_rng(1845129);r=rng.uniform
 live=geo('protected');newhard=geo('addedhard');allhard=sh.union_all([live,newhard.buffer(.43)])
 fixed=np.array([o[:3] for o in read(WD/'trunk.json.gz')]);prior=cKDTree(fixed[:,:2])
 ex=np.load(WORK21/'grow.npz');a=ex['v'][ex['f']]
 z=np.load(WORK/'addbeds.npz')['t']
 def restrict(t):
    p=t.mean(1)
    keep=((p[:,0]>538)&(p[:,0]<725)&(p[:,1]>10)&(p[:,1]<334))|((p[:,0]>-133)&(p[:,0]<302)&(p[:,1]>-179)&(p[:,1]<323))
    return t[keep]
 field=np.concatenate([restrict(a),z]).astype(float)
 tf=triindex(field)
 # Preserve basketball fields and venue forecourts, and the centre of the historic lawn.
 clear=sh.union_all([BLOCKS.buffer(2.85),allhard.buffer(.55),toworld(box(-14.9,-10,14.9,62)),box(557,311,707,340)])
 sh.prepare(clear);sh.prepare(allhard)
 q=[]
 for col in [601,655]:
    for y in [61,89,116,151,176,212,244,274,302]:
        for j in range(8):
            q.append([col+(j-3.5)*6.18+r(-1.15,1.15),y+r(-3.2,3.2)])
 q.extend([[x+r(-2.1,2.1),y]for y in np.arange(47,307,6.37)for x in (577+.00048*(y-105)**2,641,688)])
 q.extend(r([563,32],[706,311],(13700,2)))
 # Photographic tree pockets on either side frame the portico, leaving an uncluttered axis.
 q.extend(xy([[-14.7,3.4],[15.4,4.2],[-16.86,12.9],[17.3,7.4],[20.4,20.3],[-18.5,21.5],[-16.3,31.3],[18.5,37.3]]))
 q.extend(r([-88.,-2.],[276.,290.],(9100,2)))
 q=np.asarray(q)
 d0=prior.query(q)[0];allowed=(~sh.contains_xy(clear,q[:,0],q[:,1])) & (d0>3.84)
 isle=geo('beds');crown=sh.union_all([box(560,36,711,310),toworld(box(-24,2,24,46)),isle.intersection(box(-100,3,297,301)).difference(box(55,34,124,268))])
 allowed&=sh.contains_xy(crown,q[:,0],q[:,1])
 q=q[allowed];h=trun(tf,q);pos=[];entries=[];footrecords=[]
 areas=[box(*v) for v in [(556,31,712,314),(-7,-131,70,-66),(-100,2,290,308)]]
 zone=np.full(len(q),2)
 for j,p in enumerate(areas):zone[sh.contains_xy(p,*q.T)]=j
 # Minimum tree separation reflects canopy size. Avoid evicting significant old trees.
 sizes=r(.86,1.16,len(q))
 for i,(x,y) in enumerate(q):
    if h[i]<0:continue
    d=prior.query(q[i])[0];z0=int(zone[i])
    if z0==2 and not any(j.contains(Point(x,y))for j in [box(-94,104,57,302),box(134,125,274,275),box(165,48,276,142),box(80,5,213,33)]):continue
    if z0==1 and (abs(local(q[i])[0])<14.45 or local(q[i])[1]<1.):continue
    spacing=4.8*sizes[i] if z0==0 else 6.3*sizes[i]
    if d<spacing:continue
    if pos and np.min(np.sum((np.array(pos)[:,:2]-q[i])**2,axis=1))<spacing**2:continue
    if z0==2 and d>13.3 and not isle.contains(Point(x,y)):continue
    tests=q[i]+.32*np.array([[1,0],[-1,0],[0,1],[0,-1],[.7,.7],[-.7,-.7],[.7,-.7],[-.7,.7]])
    z1=trun(tf,tests)
    if max(abs(z1-h[i]))>.086:continue
    ds=Point(x,y).distance(BLOCKS)
    typ=int(rng.choice([20,21,22,23,24],p=[.26,.21,.17,.24,.12]))if ds>5.3 else int(rng.choice([21,23,24]))
    if z0==1:typ=20 if x>29 else 22
    height=r(.90,1.21)if z0==0 else r(.86,1.06)
    if typ in [20,21,22]:height*=r(.95,1.11)
    if z0==1:height=1.08
    if typ==24:height*=.88
    ratio=min(1.,(ds-1.15)/4.2)*r(.85,1.15)
    a0=[x,y,h[i]]
    pos.append(a0)
    entries.append([*a0,typ,height,ratio,r(0,6.283),z0])
    footrecords.append([*a0,float(z1.min()),float(z1.max())])
 print('trees',Counter(t[7]for t in entries),flush=True)
 addcount=len(entries)
 # Groups of 3 to 12 shrubs and ground plants follow light gaps and the curved edges.
 foot=np.vstack([fixed[:,:2],np.array(pos)[:,:2]])
 distance=cKDTree(foot)
 pole=np.load(WORK/'old-points.npy');points=pole[pole[:,3]>=43,:2]
 shrub=cKDTree(points)
 centers=np.vstack([r([557.,33.],[714.,315.],(3750,2)),r([-82.,-2.],[276.,290.],(2650,2)),xy(r([-19.,.4],[19.,23.],(330,2)))])
 centers=centers[sh.contains_xy(crown.union(toworld(box(-19.5,.2,19.5,24))),*centers.T)]
 centers=centers[(distance.query(centers)[0]<6.35)&(shrub.query(centers)[0]>.57)]
 cent=np.repeat(centers,rng.integers(4,14,len(centers)),axis=0)
 cloud=cent+rng.normal(0,1.,(len(cent),2))*[1.26,.93]
 # Clip random clumps first, then close them into irregular mounds, not rows across entrances.
 free=~sh.contains_xy(allhard.buffer(.19),*cloud.T)&(distance.query(cloud)[0]>.62)&(shrub.query(cloud)[0]>.395)
 cloud=cloud[free];a=local(cloud)
 cloud=cloud[~((abs(a[:,0])<14.5)&(a[:,1]>1.4)&(a[:,1]<40.))]
 ring=[]
 for x in [-1,1]:
    for d in np.arange(4.4,13.78,.42):
        ring.append([x*d,r(.61,1.33)])
    for _ in range(120):ring.append([x*r(14.25,19.9),r(.41,10.7)])
 ring=xy(ring);ring=ring[~sh.contains_xy(newhard.buffer(.48),*ring.T)&(distance.query(ring)[0]>.63)&~sh.contains_xy(BLOCKS.buffer(.35),*ring.T)]
 cloud=np.vstack([ring,cloud]);hh=trun(tf,cloud)
 tiles=set()
 for i,(x,y) in enumerate(cloud):
    if hh[i]<0:continue
    loc=tuple(np.floor(cloud[i]/.364).astype(int))
    if loc in tiles:continue
    tiles.add(loc)
    zone=0 if x>500 else 2 if y>0 else 1
    if i<len(ring):
        typ=int(rng.choice([1,2,3,4,6],p=[.25,.44,.06,.11,.14]));height=r(.67,1.08)
    else:
        typ=int(rng.choice([0,1,2,3,4,5,6,7,8,9,10,11],p=[.075,.14,.088,.044,.148,.13,.074,.086,.061,.085,.04,.029]));height=r(.55,1.12)
    entries.append([x,y,hh[i],typ,height,r(.69,1.12),r(0.,6.283),zone])
 a=np.array(entries)
 write(QA/'新植与退让.json',dict(existing=len(fixed),new_trees=addcount,totals=[int(np.sum(a[:,7]==i))for i in range(3)],trees=[int(np.sum((a[:,7]==i)&(a[:,3]>=20)))for i in range(3)],understory=len(entries)-addcount,site='inferred',tree_support=int(len(footrecords)),clearance=float(min(Point(pt).distance(BLOCKS)for pt in pos))))
 np.savez_compressed(WORK/'green.npz',spawn=a,feet=np.array(footrecords));print('ground',len(entries)-addcount)
if __name__=='__main__':protection();vegetation()
