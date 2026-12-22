from sites28 import *
import shapely as sh
from shapely.geometry import Polygon,LineString,Point,box
from scipy.spatial import cKDTree
from collections import Counter
from interface22 import triindex,trun
from plan22 import height
from functools import lru_cache
b=read(SR/'surround.json.gz')
@lru_cache(None)
def parts(j):
 meta=b['entries'][j]
 d=np.load(SR/meta['file']);t=d['t'].astype(float).copy()
 t[:,:,:2]=tolocal(t[:,:,:2])
 return t,d['mi'],d['iv'],d['index']
@lru_cache(None)
def ix(j):return triindex(parts(j)[0])
def Z(j,q):return trun(ix(j),np.asarray(q))
if __name__=='__main__':
 for j in [3,7,8,10,12]:
    t,m,iv,idx=parts(j);s=t.mean(1)
    ok=(s[:,0]>-12)&(s[:,0]<12)&(s[:,1]>=-4)&(s[:,1]<6.8)&(s[:,2]<13.5)
    print(j,[(k,b['entries'][j]['slots'][k][-19:],n)for k,n in Counter(m[ok].tolist()).items()if k<len(b['entries'][j]['slots'])])
 print('    353 / soil / link / panels')
 for x in range(-8,9):
    q=np.c_[np.full(7,x),[-2.,-1.,0.,1.,2.,3.,4.5]]
    print(x,*[' '.join('%3d'%round(100*(a-12))if a>5 else '  .'for a in Z(j,q))for j in [3,7,10,12]],sep='|')
