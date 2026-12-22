"""Southeast shoulder outside Grantham: local apron transition. Preserve existing centre stones."""
from top20 import *
from pavers20 import polygons_rect,splitpack,pack,part
from scipy.spatial import cKDTree
def run():
 origin=np.array([149.45562780485488,3.489284561481327])
 A=np.array([213.01765028736554,-7.499136528000236])-origin;A/=np.linalg.norm(A)
 B=A[::-1]*[-1,1];basis=np.array([A,B])
 def local(q):return (q-origin)@basis.T
 def world(q):return np.array(q)@basis+origin
 south=Polygon(world([[4.1,-2.56],[8.3,-2.18],[44.,-2.18],[51.8,-2.61],[52.4,-12.],[4.8,-12.]])).buffer(-1.).buffer(1.)
 south=south.difference(BLOCKS.buffer(1.35)).difference(WATER.buffer(1.))
 # Preserve clearance at the existing administration path. No fake road extending across the side lawn.
 poses=[];src=[];targets=[];palette=[]
 for i in (276,309):
    t,mi,*_=mesh(i);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    xy=t[:,:,:2].mean(1);offset=local(xy)
    v=(offset[:,0]>-8)&(offset[:,0]<67)&(abs(offset[:,1])<24)&(abs(n[:,2])>.00002)&(np.linalg.norm(n[:,:2],axis=1)<.205*abs(n[:,2]))
    sel=np.where(v)[0];rows=t[sel];q=sh.polygons(rows[:,:,:2])
    ids=np.where(sh.intersects(south,q))[0]
    targets.extend(rows[ids]);src.extend([i]*len(ids))
    valid=np.isin(mi[sel], [3,17,18]if i==309 else [5,9,10])
    poses.extend(rows[valid])
 T=np.array(targets,dtype=float);S=np.array(poses,dtype=float)
 frags=sh.get_parts(sh.constrained_delaunay_triangles(south))
 x,l=splitpack(frags,T,np.tile([30,1,1],(len(frags),1)))
 f=field(south.bounds)
 d=sample(f,x[:,:,:2].mean(1));keep=np.isin(d[:,1],src)&(abs(d[:,0]-x[:,:,2].mean(1))<.001)
 patch=x[keep];out=pack(3,patch,l[keep],.0036,TMP/'caps')
 # A tapered run of paving in the existing hard apron. Keep out of frontage grass.
 plate=Polygon(world([[4.,1.63],[9.,1.63],[48.,1.63],[49.9,2.33],[49.,4.16],[10.,7.52],[7.,6.72],[4.,3.58]])).buffer(-.5).buffer(.5).difference(BLOCKS.buffer(.05))
 mat=[];reg=[];rng=np.random.default_rng(8453)
 for j in range(14):
    for k in range(55):
        x0=k*.86+3+.43*(j%2);y0=1.65+j*.43
        a=Polygon(world([[x0,y0],[x0+.853,y0],[x0+.853,y0+.423],[x0,y0+.423]])).intersection(plate)
        if a.area<.001:continue
        for t in sh.get_parts(sh.constrained_delaunay_triangles(a)):
            mat.append([rng.integers(8,12),j*100+k,1]);reg.append(t)
 cut,mi=splitpack(np.array(reg),S,np.array(mat))
 top=field(plate.bounds);g=sample(top,cut[:,:,:2].mean(1))
 keep=np.isin(g[:,1],[276,309])&(abs(g[:,0]-cut[:,:,2].mean(1))<.00032)
 hard=pack(4,cut[keep],mi[keep],.00352,TMP/'caps')
 x,y,X,Y=south.bounds
 b=rng.uniform((x,y),(X,Y),(int(south.area*12.5),2));b=b[sh.contains_xy(south.buffer(-.22),*b.T)]
 # Independent sampled soil and grass. A denser break at the old geometric apron edge.
 cloud=au.TriangleField(patch)
 h,n=cloud.hit(b)
 ok=(n>=0)&np.isfinite(h);b=b[ok];h=h[ok]+.0036
 z=local(b);rag=np.cos(z[:,0]*.88)+np.sin(z[:,1]*2.3)+np.sin((z[:,0]+z[:,1])*.35)
 ty=np.where((rag>1.34)&(z[:,1]<-3.1),rng.choice([1,4,5,6,7],len(z)),rng.choice([9,10,11,11,11],len(z)))
 e=np.c_[b,h,ty,rng.uniform(.54,.93,len(b)),rng.uniform(-3.14,3.14,len(b)),np.full(len(b),-2),n[ok]]
 np.save(TMP/'lingnan.npy',e)
 print('forecourt',hard,out,len(e))
 write(QC/'岭南路转接.json',dict(way='way/301016481',stone=hard,soil=out,grass=len(e),basis=basis,origin=origin,adjacent='000003',evidence='inferred',extent=mapping(south)))
if __name__=='__main__':run()
