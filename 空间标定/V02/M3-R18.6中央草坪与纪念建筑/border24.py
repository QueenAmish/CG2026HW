from edges24 import *
from scipy.spatial import cKDTree
import collections
def boundary():
 path=BOUND.boundary
 print('loc',BOUND.geom_type,path.length, str(BOUND.wkt)[:115])
 # Select only existing edge vertices, regardless of source segmentation. Match both elevations on the same XY.
 edge=[]
 for i,t in enumerate(F):
    if not t['key'].startswith('CAMPUS/TERRAIN/')or t['key'].split('/')[4]not in ('0','1'):continue
    d=np.load(BASE0/t['file']);v=d['v'].astype(float)
    pt=v[sh.dwithin(sh.points(v[:,:2]),path,.002)]
    if len(pt):edge.extend(pt)
 edge=np.array(edge);print('matched',len(edge),edge.min(0),edge.max(0))
 p=sh.get_coordinates(path);dist,ix=cKDTree(edge[:,:2]).query(p)
 print('gap',np.percentile(dist,[0,50,90,100]),p[dist>.2][:8])
 np.save(WD24/'bound.npy',edge)
 cnt=collections.Counter()
 for q,g in shapeosm():
    t=q['tags']
    if g.intersects(BOUND)or 'building'not in t:continue
    cnt[(t['building'],bool(t.get('building:levels')or t.get('height')))]+=1
 print(cnt)
 print('geo',[(p.name,p.stat().st_size)for p in HOME.parent.glob('M3-R16*/复核/远景数据.json')])
 print('bounds',BOUND.bounds)
if __name__=='__main__':boundary()
