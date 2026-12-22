from top20 import *
from garden20 import reserve
r=np.random.default_rng(340051)
def run():
 xyz=[];styles=[];scale=[]
 excludes=reserve().buffer(.16).union(SQUARE.buffer(.27)).union(BLOCKS.buffer(.78)).union(WATER.buffer(.23)).union(bufferedkeep().buffer(.17))
 for k in ('000284','000295','000296','000004','000220','000288'):
    p=np.load(TMP/(k+'.npz'))
    for v in read(TMP/(k+'.json')):
        if v['role']in ('site','stair','foundation')and v['lo'][2]<26.:
            xyz0=p[v['num']]
            if v['role']=='foundation':continue
            excludes=excludes.union(sh.convex_hull(sh.multipoints(xyz0[:,:,:2].reshape(-1,2))).buffer(.25))
 for key,name,kind,x,w in routes():
    L=LineString(x)
    if L.length<4:continue
    hot=name in ('园东路','康乐路','逸仙路','岭南路','松园路') or key in ('way/1554041543','way/301016493','way/301016488')
    stride=.39 if hot else .86
    s=np.arange(.41,L.length-.33,stride);s+=r.uniform(-.35,.35,len(s))*stride
    p=sh.get_coordinates(sh.line_interpolate_point(L,s));a=sh.get_coordinates(sh.line_interpolate_point(L,s+.22))-p
    b=a[:,::-1]*[-1,1]/np.maximum(.0001,np.linalg.norm(a,axis=1)[:,None])
    for side in [-1,1]:
        rng0=r.uniform(-pi,pi) if False else r.uniform(-3,3)
        field=np.sin(.4*s+rng0)+.65*np.cos(.217*s+2*rng0)+.46*np.cos(.83*s)
        dense=(field>.42)&hot
        dist=np.where(dense,r.uniform(.89,1.63,len(p)),r.uniform(.385,.92,len(p)))
        mask=r.random(len(p))<np.where(dense,.95,.70 if hot else .50)
        q=p+side*b*(w/2+dist)[:,None]
        xyz.extend(q[mask])
        styles.extend(np.where(dense,r.choice([0,1,4,5,6,7],len(s)),r.choice([8,9,10,10,11,11,11],len(s)))[mask])
        scale.extend(np.where(dense,r.uniform(.66,1.09,len(s)),r.uniform(.45,.92,len(s)))[mask])
 x=np.array(xyz);z=np.array(styles);size=np.array(scale)
 sh.prepare(excludes)
 v=np.load(TMP/'plantfinal.npz')['v'];prev=np.load(QA19/'林地与九点复核.npz')['sites']
 near=cKDTree(np.vstack((trees()[:,:2],v[v[:,3]>=20,:2])))
 low=cKDTree(np.vstack((v[v[:,3]<20,:2],prev[prev[:,3]>5,:2])))
 ok=(~sh.contains_xy(excludes,*x.T))&(near.query(x)[0]>.49)&(low.query(x)[0]>.28)
 x=x[ok];z=z[ok];size=size[ok];print('desired',len(x),flush=True)
 angle=np.arange(6)*np.pi/3;off=np.vstack(([0,0],np.c_[np.cos(angle),np.sin(angle)]))
 span=size*np.where(z<=3,.56,np.where(z<10,.36,.228))
 test=x[:,None]+off[None]*span[:,None,None]
 h=allhits(test.reshape(-1,2)).reshape(-1,7,6)
 good=(h[:,:,4]==1).all(1)&(h[:,:,5].max(1)<.27)&(np.ptp(h[:,:,0],axis=1)<.18)
 pts=np.c_[x,h[:,0,0],z,size,r.uniform(-math.pi,math.pi,len(x)),h[:,0,1:3]][good]
 np.savez_compressed(TMP/'sweep.npz',v=pts,rays=h[good])
 print(len(pts),collections.Counter(pts[:,3]),flush=True)
if __name__=='__main__':run()
