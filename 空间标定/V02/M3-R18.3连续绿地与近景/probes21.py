from grass21 import *
import shapely as sh
from shapely.geometry import shape
from shapely.strtree import STRtree
def check():
 from top20 import BLOCKS,WATER
 data=np.load(WORK21/'probes.npz');fields=np.load(WORK21/'field.npz')
 result={}
 vec=np.load(TMP/'footmask.npz')
 r=sh.union_all(sh.polygons(vec['v'][vec['f']][:,:,:2]))
 d=np.load(WORK21/'grow.npz');f=d['f'];v=d['v']
 beds=sh.union_all(sh.polygons(v[f[d['bed']==1]][:,:,:2]))
 r=r.difference(beds)
 arr=[r,BLOCKS,WATER]
 keys=['road','buildings','water']
 for a in arr:sh.prepare(a)
 # Independently solve barycentric support from source triangles at the new instance positions.
 tri=v[f].astype(float)
 low=tri[:,:,:2].min(1);high=tri[:,:,:2].max(1)
 for k in data.files:
    c=data[k]
    mn=c[:,:2].min(0);mx=c[:,:2].max(0)
    crop=tri[np.all((high>mn-.01)&(low<mx+.01),axis=1)]
    tree=STRtree(sh.polygons(crop[:,:,:2]))
    i,j=tree.query(sh.points(c[:,:2]),predicate='intersects')
    z=crop[j]
    n=np.cross(z[:,1]-z[:,0],z[:,2]-z[:,0]);dz=abs(np.sum((c[i,:3]-z[:,0])*n,axis=1)/n[:,2])
    e=np.full(len(c),np.inf);np.minimum.at(e,i,dz)
    cnt={q:int(sh.contains_xy(b,c[:,0],c[:,1]).sum())for q,b in zip(keys,arr)}
    stats=dict(instances=len(c),by_bank=np.bincount(c[:,3].astype(int),minlength=7).tolist(),footprint_inside=cnt,unsolved=int(sum(~np.isfinite(e))),z_over_3mm=int(sum(e>.003)),max_error_solved=float(np.max(e[np.isfinite(e)])))
    print(k,len(c),cnt,stats['unsolved'],stats['z_over_3mm'],stats['max_error_solved'],flush=True)
    result[k]=stats
 write(QC21/'草脚与硬地.json',result)
if __name__=='__main__':check()
