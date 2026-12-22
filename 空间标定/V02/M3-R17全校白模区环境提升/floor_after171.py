"""Independent projected slab screen. Initial screen doubles as source, not as proof of finished work."""
from grade_relief_plan171 import *
import room_probe171 as probe
import sys
VER_ACTUAL=VER/'公共地表重开逐栋'
SIM=SPACE/'切分预估'
AFTER=SPACE/('总装前通路复核'if 'current'in sys.argv else '下沉梯回读'if 'final'in sys.argv or 'final-live'in sys.argv else '合并后回读')
paths={it['tile']:it for it in read(EDITS)['tiles']}
original_land=probe.land
def packed(x):
    seq=np.lexsort((x[:,:,2],x[:,:,1],x[:,:,0]),axis=1)
    t=np.ascontiguousarray(np.take_along_axis(x,seq[:,:,None],axis=1),dtype='f4')
    t[t==0]=0.
    return t.reshape(-1,9).view('V36').reshape(-1)
def match(original,raw):
    keys=packed(original)
    sort=keys.argsort()
    r=packed(raw)
    indices=sort[np.searchsorted(keys[sort],r)]
    assert np.all(keys[indices]==r)
    if len(np.unique(indices))==len(indices):return indices
    pool=defaultdict(list)
    for i,k in enumerate(keys):pool[bytes(k)].append(i)
    return np.array([pool[bytes(k)].pop()for k in r])
@lru_cache(maxsize=6)
def mock(n):
    old=original_land(n)
    if n not in paths:return old
    d=paths[n]
    t,f,m,c=old
    plan=np.load(SPACE_OUT/d['file'])
    sel=match(t,plan['raw'])
    keep=np.ones(len(t),bool);keep[sel]=False
    src=sel[plan['source_triangle']];p=plan['new'].astype('f')
    p1=p.astype('d')
    good=np.cross(p1[:,1]-p1[:,0],p1[:,2]-p1[:,0])[:,2]>2.e-6
    vals=src[good]
    return (np.concatenate([t[keep],p[good]]),*(np.r_[u[keep],u[vals]]for u in [f,m,c]))
@lru_cache(maxsize=6)
def actual(n):
    meta=probe.INDEXED['objects'][n]
    p=AFTER/(meta['file']+'.npz')
    if not p.exists()or digest(p)!=meta['sha']:raise ValueError(p)
    with np.load(p)as m:return m['tri'],m['face'],m['mat'],m['code']
def set_mode(test):
    if test:
        probe.land=mock
        probe.INCIDENTS=probe.OUT=SIM
    else:
        probe.INDEXED=read(AFTER/'场地索引.json')
        probe.land=actual
        probe.INCIDENTS=AFTER
        probe.OUT=VER_ACTUAL
    for d in [probe.OUT,probe.INCIDENTS]:d.mkdir(exist_ok=True,parents=True)
def run(test,ar):
    set_mode(test)
    keys=ar or (list(CHOICE)if test else [p.stem for p in sorted(LIBS.glob('??????.blend'))])
    for b in keys:probe.produce(b)
    out=[]
    for b in keys:
        initial=read(OUT/(b+'.json'));new=read(probe.OUT/(b+'.json'))
        out.append([b,initial['incidents'],new['incidents'],new['over_90mm'],new['over_320mm'],new['labelled_occupied']])
    print('rows',len(out),'sum',np.array([u[1:]for u in out],dtype='i').sum(0),flush=True)
    print([item for item in out if item[2]or item[5]],flush=True)
if __name__=='__main__':run(sys.argv[1]=='simulate',[v for v in sys.argv[2:]if v.isnumeric()])
