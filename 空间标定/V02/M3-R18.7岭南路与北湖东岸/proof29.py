from seat29 import *
import shapely as sh
from shapely.geometry import Polygon,box,LineString,Point
from functools import lru_cache
from collections import Counter
from interface22 import trun,triindex
raw=read(IN/'surround.json.gz')
study=box(401,271,457,309)
@lru_cache(None)
def data(i):
 row=raw['entries'][i];d=np.load(IN/row['file'])
 return d['t'].astype(float),d['mi'],d['iv'],d['index']
@lru_cache(None)
def polys(i,sel=None):
 t,m,iv,idx=data(i)
 ok=abs(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2])>1.e-7
 if sel is not None:ok&=np.isin(m,sel)
 return sh.polygons(t[ok,:,:2])
@lru_cache(None)
def area(i,sel=None):
 p=polys(i,sel)
 if not len(p):return Polygon()
 take=sh.intersects(p,study.buffer(1))
 return sh.union_all(p[take]).buffer(.00015,quad_segs=2).buffer(-.00015,quad_segs=2).intersection(study)
@lru_cache(None)
def graph(i,masks=None):
 t,m,iv,idx=data(i)
 if masks is not None:t=t[np.isin(m,masks)]
 return triindex(t)
def z(i,points,sel=None):return trun(graph(i,sel),np.asarray(points,float))
def desc():
 for i in (7,401,415,417):
    t,m,iv,idx=data(i)
    a=t.mean(1);sel=(a[:,0]>401)&(a[:,0]<455)&(a[:,1]>274)&(a[:,1]<307)&(a[:,2]<14.75)
    print(i,[(j,raw['entries'][i]['slots'][j][-18:],n)for j,n in Counter(m[sel].tolist()).items()if n>1])
 terrace=area(7,(17,));link=area(415)
 print('branch',sh.to_wkt(terrace.intersection(box(413,282,450,309)).simplify(.07),rounding_precision=2)[:590])
 print('link',sh.to_wkt(link.intersection(box(403,277,450,306)).simplify(.07),rounding_precision=2)[:490])
 print('intersect',link.intersection(terrace).area)
def plan():
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import matplotlib.patches as patches
 fig,ax=plt.subplots(figsize=(9,6),dpi=110)
 def fill(g,col):
    for piece in sh.get_parts(g):
        if piece.geom_type!='Polygon':continue
        ax.add_patch(patches.Polygon(np.array(piece.exterior.coords),fc=col,ec='none'))
        for ring in piece.interiors:ax.add_patch(patches.Polygon(np.array(ring.coords),fc='#eceadf',ec='none'))
 for j,k,c in [(401,(0,),'#99b99b'),(401,(5,),'#ccd99f'),(401,(10,),'#bad59a'),(401,(6,),'#abb8c8'),(415,None,'#ad9676'),(7,(17,),'#db7055'),(7,(9,10,18),'#4f555a')]:
    fill(area(j,k),c)
 for j in [7,8]:
    p=np.array(paths[j]['pts']);ax.plot(p[:,0],p[:,1],lw=.78,c='#201f1a')
 for row in raw['plants']:
    if row['role']!='tree_point_instances':continue
    v=np.array(row['pt']);ax.scatter(*v[:,:2].T,12,c='#17432e')
 for j in [3,4]:
    p=data(j)[0].reshape(-1,3);p=p[p[:,2]<p[:,2].min()+.19];ax.scatter(*p[:,:2].mean(0),40,marker='*',c='k')
 ax.set_xlim(401,456);ax.set_ylim(273,309);ax.grid(alpha=.35);ax.set_aspect('equal')
 fig.tight_layout();fig.savefig(IN/'hostmap.png')
if __name__=='__main__':desc();plan()
