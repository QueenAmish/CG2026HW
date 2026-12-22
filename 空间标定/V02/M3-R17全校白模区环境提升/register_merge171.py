"""Authorise only the real return surfaces needed for each extant building and the signed special cases."""
from floor_after171 import *
FINAL=SPACE/'层位整合'
FINAL.mkdir(exist_ok=True)
JOURNAL=FINAL/'逐面改动.json'
SCIENCE=ROOT/'建筑/科技园二期覆土/000113-单瓦片裁接.npz'
SPORTS=ROOT/'道路/新馆底板与步口/场地056_277板底断开候选.npz'
def arr(path):
    with np.load(path)as n:return {k:n[k]for k in n.files}
def subset(v,raw):
    inc=np.flatnonzero(raw)
    passed=raw[v['source_triangle']]
    q={k:v[k][raw]for k in ['raw','ids']}
    for k in ['new','owners','indices']:q[k]=v[k][passed]
    q['source_triangle']=np.searchsorted(inc,v['source_triangle'][passed]).astype('i')
    return q
def fresh113(v):
    meta=read(SCIENCE.parent/'000113-专用承托区.json')
    assert digest(SCIENCE)==meta['patch_sha256']
    u=arr(SCIENCE)
    assert len(u['raw']) and meta['no_original_source_faces_shared_with_000102']
    keep=np.unique(v['source_triangle'][v['owners']==102])
    q=subset(v,np.isin(np.arange(len(v['raw'])),keep))
    assert not np.intersect1d(u['ids'],q['ids']).size
    assert set(q['owners'])<={0,102}
    u['owners']=np.where(u['zone']=='preserved',0,113).astype('i')
    u['source_triangle']+=len(q['raw'])
    return {k:np.concatenate([q[k],u[k]])for k in q}
def height(original,p):
    n=np.cross(original[:,1]-original[:,0],original[:,2]-original[:,0])
    return original[:,0:1,2]-((p[:,:,:2]-original[:,0:1,:2])*(n[:,:2]/n[:,2:3])[:,None,:]).sum(2)
def sports_and_porch(v):
    assert digest(SPORTS)=='604c5d59470f573c487ff8c34c698417bd7cd841dcebcbe85b43435d9434ac5f'
    u=arr(SPORTS)
    # The gym leaves 274.84 square metres of the original grade within the overhead concrete slab.
    # The 371 porch is a thin board. Use the actual board inset, preserving the confirmed 9.494 m approach.
    p=u['new'];ids=u['owners']
    for k in [274,287]:
        assert np.array_equal(v['new'][v['owners']==k],p[ids==k])
    mark=(ids==274)
    old=height(u['raw'][u['source_triangle']],p)
    porch=next(t for t in read(VOLUME)['floors']if t['code']=='000274'and t['z']==9.5)
    edge=shape(porch['outer'])
    pos=sh.points(p[mark,:,:2])
    here=sh.dwithin(edge,pos,.00001)
    zz=p[mark,:,2].copy();before=old[mark]
    eligible=here&(before>zz+.000001)&(zz<9.496)
    w=np.clip((before-zz)/np.maximum(1.e-7,before-porch['stop']),0.,1.)
    zz[eligible]=(before-np.maximum(before-9.496,0)*w)[eligible]
    p[mark,:,2]=zz
    # Discard cuts whose original surface was already entirely below the deck contacts.
    down=old-p[:,:,2]
    ids[mark&np.all(down<.000002,axis=1)]=0
    u['owners']=ids
    active=np.isin(np.arange(len(u['raw'])),u['source_triangle'][ids>0])
    return subset(u,active)
def count(u):
    src=u['raw'][u['source_triangle']];p=u['new'];dz=height(src,p)-p[:,:,2]
    area=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])[:,2]*.5
    original=u['raw']
    a=np.cross(original[:,1]-original[:,0],original[:,2]-original[:,0])[:,2]*.5
    projected=np.bincount(u['source_triangle'],weights=area,minlength=len(a))
    err=float(abs(projected-a).max())
    assert err<.000005 and np.min(area)>0.,(err,np.min(area))
    result={}
    for b in set(u['owners'])-{0}:
        hit=u['owners']==b
        result[str(b).zfill(6)]=[int(sum(hit)),float(area[hit].sum()),float((area[hit]*dz[hit].mean(1)).sum()),float(dz[hit].max()),int(sum(np.ptp(dz[hit],axis=1)>.045))]
    return result,err
def merge():
    doc=read(EDITS)
    doc['parent_edits']=digest(EDITS)
    doc['source_details']={'000113':digest(SCIENCE),'000277':digest(SPORTS),'000274':'9.496 m 试显收边只进栈台薄板，保护踏步下9.494 m既有地表。'}
    doc['notes']='本文件取代整板测试稿。科技园二期只在下行坡口和内梯延入B2，主区回至B1板厚。新体育馆保留在主层实板内部的原土顶。'
    units=defaultdict(lambda:np.zeros(5))
    for d in doc['tiles']:
        q=arr(SPACE_OUT/d['file'])
        if '000113'in d['owners']:q=fresh113(q)
        if '000277'in d['owners']:q=sports_and_porch(q)
        d['scoped_from']=d['digest']
        dest=FINAL/d['file']
        np.savez_compressed(dest,**q)
        d.update(digest=digest(dest),incoming=len(q['raw']),outgoing=len(q['new']))
        d['owners'],d['peak_xy_area_error']=count(q)
        rows=original_land(d['tile'])
        ix=match(rows[0],q['raw'])
        d['old_counts']={str(k):int(v)for k,v in Counter(rows[3][ix]).items()}
        assert np.array_equal(rows[1][ix],q['ids'])
        d['polygons_with_additional_triangles']=len(ix)-len(np.unique(q['ids']))
        d['split']=int(sum(np.bincount(q['source_triangle'])>1))
        print('reconciled',d['file'],len(ix),d['peak_xy_area_error'],flush=True)
        for k,u in d['owners'].items():
            val=units[k];val[:3]+=u[:3];val[3]=max(val[3],u[3]);val[4]+=u[4]
    doc['case_summary']=dict(units)
    doc['affected']=len(units);doc['unresolved']=sorted(set(CHOICE)-units.keys())
    assert not doc['unresolved']
    write(JOURNAL,doc)
    print('unified',len(units),digest(JOURNAL))
if __name__=='__main__':merge()
