import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
from mathutils.bvhtree import BVHTree
def bvh(tr):
 s=tr.reshape(-1,3)
 return BVHTree.FromPolygons(s.tolist(),np.arange(len(s)).reshape(-1,3).tolist(),all_triangles=True,epsilon=.00003)
def check(tag):
 tri=np.load(WORK/(tag+'-seat.npz'))
 info=read(WORK/(tag+'-seat.json.gz'));wood=read(WORK/(tag+'-wood.json'))
 lib=dict(np.load(WORK/(tag+'-wood.npz')))
 scans=[];bad=[];near=[]
 for k in (*range(8,20),22,23):
    r=info['seats'][k];t=tri[r['index']];tr=bvh(t)
    lo=np.min(t,axis=(0,1));hi=np.max(t,axis=(0,1));n=0
    for q in wood:
        M=np.array(q['matrix']);c=M[:3,3]
        if np.any(c[:2]<lo[:2]-6)or np.any(c[:2]>hi[:2]+6):continue
        x=lib[q['data']]@M[:3,:3].T+c
        keep=x[(x.min(1)<hi+.0005).all(1)&(x.max(1)>lo-.0005).all(1)]
        pairs=tr.overlap(bvh(keep))if len(keep)else []
        pt=tr.ray_cast((*c[:2],38.),(0.,0.,-1.),40.)[0]
        if not pairs and not pt:continue
        n+=1;bad.append(dict(seat=r['name'],base=c.tolist(),parent=q['parent'],faces=len(pairs),hit=pt.z if pt else None,data=q['data']))
    scans.append(dict(name=r['name'],triangles=len(t),trunks=n))
    for q in info['anchors']:
        for j,a,b,c in q['points']:
            if not lo[0]-.25<a<hi[0]+.25 or not lo[1]-.25<b<hi[1]+.25:continue
            hit=tr.ray_cast((a,b,45.),(0.,0.,-1.),50.)[0]
            if not hit:continue
            near.append(dict(name=q['name'],key=q['k'],base=[a,b,c],j=j,seat=r['name'],height=hit.z,lib=q['lib']))
 write(QA/(tag+'-看台读数.json'),dict(instances=len(wood),checked=scans,crossings=bad,controls=near))
 print('hit',len(bad),'controls',len(near),sum(t['faces']for t in bad),flush=True)
 for z in bad[:14]:print(z['seat'],np.round(z['base'],2),z['faces'],z['parent'][:60])
if __name__=='__main__':check(sys.argv[-1])
