from edition26base import *
import shapely as sh
from scipy.spatial import cKDTree
from plan22 import height
from interface22 import trun,triindex
def test():
 a=np.load(DATA/'bed.npz');b=np.load(DATA/'kerb.npz')
 bed=a['v'][a['f'][:int(a['top'])]].astype(float)
 p=triindex(bed)
 t=b['v'][b['f'][:int(b['top'])]].astype(float)
 v=np.vstack([t.mean(1),t.reshape(-1,3)]);z=trun(p,v[:,:2])
 misses=v[z<-10]
 sites,match,offset=[],[],[]
 polys=sh.polygons(bed[:,:,:2]);pts=sh.points(misses[:,:2])
 for i,s in enumerate(pts):
    ix=p[0].nearest(s);xy=sh.get_coordinates(sh.shortest_line(s,polys[ix]))[-1]
    r=height(bed[[ix]],xy[None,:])[0]
    sites.append(dict(p=misses[i],xy=xy,z=float(r),delta_h=float(misses[i,2]-r),distance=float(np.linalg.norm(misses[i,:2]-xy))))
 result=dict(exact_missing=len(sites),max_distance=max(r['distance'] for r in sites),min_delta=min(r['delta_h']for r in sites),max_delta=max(r['delta_h'] for r in sites),samples=sites)
 write(CHECK/'边界计量.json',result);print(str(result)[:202])
if __name__=='__main__':test()
