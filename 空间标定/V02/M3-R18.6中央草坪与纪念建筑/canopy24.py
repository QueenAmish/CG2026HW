from routes24 import *
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree
from angles24 import S,P,N,R
def main():
 d=canopy_safe()
 height=maximum_filter(d['chm_height_m'],size=5).astype(float)
 def sample(a):
    i,j=np.floor((a-d['upper_left_xy_m'])/[.85,-.85]).astype(int).T
    return height[j.clip(0,1528),i.clip(0,1981)]
 r=read(WD24/'routes.json.gz')
 pts=np.vstack([np.c_[t['x'],np.full(len(t['x']),t['w']/2)]for t in r])
 tree=cKDTree(pts[:,:2])
 # Preserve row rhythm, lawn openings and lightwells. Adjust only existing supplementary edge trees.
 old=np.load(QC/'根脚定版.npz');p=old['xyz'];custom=old['kind']
 a=np.stack([np.arange(len(p)),custom],1)[(custom>=20)&(custom<=24)];x=p[a[:,0].astype(int),:2]
 h=sample(x);dist,j=tree.query(x);sep=dist-pts[j,2]
 db=sh.distance(sh.points(x),BLOCKS);water=sh.distance(sh.points(x),WATER)
 t=(x-S)@np.array([R,N]).T
 lane=(abs(t[:,0])>14.)&(abs(t[:,0])<36.)&(t[:,1]>-102)&(t[:,1]<205)
 flags=sh.from_wkb((WORK/'athletics.wkb').read_bytes()).buffer(9.)
 protected=sh.contains_xy(flags,*x.T)|sh.contains_xy(bufferedkeep().buffer(1.),*x.T)
 ok=(~protected)&(sep>1.13)&(sep<17)&(db>7.)&(water>2.)&((h>=9)|lane)
 e=np.random.default_rng(186504);ix=np.flatnonzero(ok)
 alpha=np.clip((h[ix]-7)/12.,0,1)
 radial=np.clip(.97+alpha*.269+.201*lane[ix]+e.normal(0,.079,len(ix)),.91,1.398)
 axial=np.clip(.973+alpha*.224+.122*lane[ix]+e.normal(0,.065,len(ix)),.935,1.328)
 # Avoid any new crown reach into the facade. Preserve tall clear stems in the public corridor.
 size0=old['scale'][a[ix,0].astype(int)]
 bound=np.minimum(1.415,(db[ix]-1.11)/np.maximum(2.0,size0*5.76))
 radial=np.maximum(.96,np.minimum(radial,bound))
 out=np.c_[a[ix,0],h[ix],db[ix],sep[ix],radial,radial*e.uniform(.93,1.045,len(ix)),axial,lane[ix]]
 np.save(WD24/'canopy.npy',out);print(len(x),len(out),np.sum(lane[ix]),np.percentile(h,[0,20,50,90,100]),np.percentile(size0,[1,50,99]))
if __name__=='__main__':main()
