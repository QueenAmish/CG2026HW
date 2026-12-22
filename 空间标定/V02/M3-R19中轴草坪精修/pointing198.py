"""In the assembled display variant only, bring the normal setback closer to the shallow joints of the 501 photo."""
from pathlib import Path
import sys,re,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context198 import *
def profile(o):
 k=key(o);m=o.data
 p=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',p.ravel())
 indices=np.arange(len(p));side=k.split('-')[1]
 d=1 if side in 'NS'else 0;sign=1 if side in 'NE'else -1
 if k.startswith('pier-N-'):
    # Use only the laid brick submeshes, skipping the band, lintel and mortar.
    col=[n for n,t in enumerate(m.materials) if t.name=='R193 · 红褐旧砖']
    indices=np.unique([x for t in m.polygons if t.material_index in col for x in t.vertices]).astype(int)
 q=p[indices,d]*sign
 return p,indices,d,sign,q
def changed(k):
 return re.fullmatch('brick-[NSEW]-L[123]|pier-N-[0-9]+',k) is not None
def work(s):
 report=[]
 for o in s.objects:
    if o.type!='MESH'or pid(o)!=81 or not changed(key(o)):continue
    assert o.data.users==1
    p,i,d,sign,z=profile(o)
    delta=z.max()-z.min()
    assert .016<delta<.020,(key(o),delta)
    base=z.min()+.004+(.0005 if key(o).startswith('pier-')else 0.)
    ix=i[z>base+.009];before=z[z>base+.009]-base
    p[ix,d]-=sign*.00946
    o.data.vertices.foreach_set('co',p.ravel());o.data.update()
    after=p[ix,d]*sign-base
    report.append(dict(key=key(o),object=o.name,vertices=len(ix),base=float(base),min_pre=float(before.min()),max_pre=float(before.max()),min_post=float(after.min()),max_post=float(after.max())))
 assert len(report)>=12
 return report
