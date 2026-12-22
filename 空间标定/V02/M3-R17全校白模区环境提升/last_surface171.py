"""Compose follow-up threshold triangles on their real signed ancestor cells, not on a fresh interpolated surface."""
from thresholds171 import *
import register_merge171 as merge
from pathlib import Path
CLOSURE=SPACE/'净空复验裁接'
CLOSURE.mkdir(exist_ok=True,parents=True)
INCLUDE={
 '000129':(38,ROOT/'道路/怀士堂校友侧下沉梯/场地038_怀士堂南下梯_216fc469.npz','ede562689fb984e7d61d48b9161c59cfbaca38391fe9266b2fc8c984c316b89f'),
 '000130':(79,ROOT/'道路/东区168首层阳台/168首层阳台落地替换.npz','a636bc1d927d6dbd2b43e8b0844aead7c7d5f690d77f4bd9e15a1b0634f7e7d2'),
 '000113':(5,ROOT/'建筑/科技园二期覆土/000113-六井裁接216fc469.npz','efa9059f91c5e3ba0df7f2144fa380c169aad3a8eb8bf7f81103b6d3eb7291de'),
 '000012':(42,TARGET/'000012-候选.npz',read(TARGET/'两处入口收口控制.json')['000012']['sha256']),
 '000139':(38,TARGET/'000139-候选.npz',read(TARGET/'两处入口收口控制.json')['000139']['sha256'])
}
def resolve(base,update,src):
    # npz row IDs are not transferable after a save. Resolve each ancestor by all three XYZ codes.
    extra=merge.arr(update)
    keys=packed(extra['raw'])
    now=packed(base['new']);before=packed(src[0]);entered=packed(base['raw'])
    touched=np.isin(keys,now)
    changed_input=np.flatnonzero(touched);unchanged_input=np.flatnonzero(~touched)
    row=np.zeros(len(extra['raw']),'i')
    retire=np.ones(len(base['new']),bool)
    if any(touched):
        earlier=match(base['new'],extra['raw'][touched])
        retire[earlier]=False;row[changed_input]=base['source_triangle'][earlier]
    if len(unchanged_input):
        assert not np.any(np.isin(keys[unchanged_input],entered))
        ancestor=match(src[0],extra['raw'][unchanged_input])
        row[unchanged_input]=np.arange(len(unchanged_input))+len(base['raw'])
        base['raw']=np.concatenate([base['raw'],src[0][ancestor].astype('d')])
        base['ids']=np.r_[base['ids'],src[1][ancestor]].astype('i')
    result_owners=extra['owners'].copy()
    if any(touched):
        inherit=np.zeros(len(keys),'i');inherit[changed_input]=base['owners'][earlier]
        result_owners=np.where(result_owners==0,inherit[extra['source_triangle']],result_owners)
    rt=np.r_[base['source_triangle'][retire],row[extra['source_triangle']]].astype('i')
    base.update(new=np.concatenate([base['new'][retire],extra['new']]),owners=np.r_[base['owners'][retire],result_owners].astype('i'),
                source_triangle=rt,indices=base['ids'][rt])
    return dict(registered_over_intermediate=len(changed_input),registered_over_untouched=len(unchanged_input),
                replaced_triangles=len(keys),descendants=len(extra['new']),derived_sha=digest(update))
def go():
    baseline()
    d=read(merge.JOURNAL)
    d.update(first_verified_mesh=SITE_INPUT,first_verified_plan=digest(merge.JOURNAL),late_contacts={})
    stats=defaultdict(lambda:np.zeros(5))
    for row in d['tiles']:
        src=merge.FINAL/row['file'];dst=CLOSURE/row['file']
        data=merge.arr(src)
        original=original_land(row['tile'])
        for b,(i,update,stamp)in INCLUDE.items():
            if not row['key']==probe.INDEXED['objects'][i]['key']:continue
            assert digest(update).startswith(stamp)
            check=merge.arr(update)
            current=probe.land(i)
            ids=match(current[0],check['raw'])
            assert np.array_equal(current[1][ids],check['ids'])
            new=resolve(data,update,original)
            d['late_contacts'][b]=new|dict(tile=row['key'],input=probe.INDEXED['objects'][i]['sha'])
            print(b,new,flush=True)
        origin=match(original[0],data['raw'])
        assert np.array_equal(original[1][origin],data['ids'])
        assert np.array_equal(data['ids'][data['source_triangle']],data['indices'])
        t=data['raw'];w=data['new'];cross=lambda t:np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]*.5
        ar=cross(w);lost=np.abs(np.bincount(data['source_triangle'],weights=ar,minlength=len(t))-cross(t))
        assert np.max(lost)<.00035 and np.min(ar)>0.
        dz=merge.height(t[data['source_triangle']],w)-w[:,:,2]
        values={}
        for k in set(data['owners'])-{0}:
            j=data['owners']==k
            values[str(k).zfill(6)]=[int(j.sum()),float(sum(ar[j])),float(ar[j]@dz[j].mean(axis=1)),float(np.max(dz[j])),int(sum(np.ptp(dz[j],axis=1)>.045))]
        row.update(peak_xy_area_error=float(np.max(lost)),owners=values,incoming=len(t),outgoing=len(w),split=int(sum(np.bincount(data['source_triangle'])>1)),
                   old_counts={str(k):int(v)for k,v in Counter(original[3][origin]).items()},polygons_with_additional_triangles=len(t)-len(np.unique(data['ids'])))
        np.savez_compressed(dst,**data)
        row['digest']=digest(dst)
        for b,u in values.items():
            c=stats[b];c[:3]+=u[:3];c[3]=max(c[3],u[3]);c[4]+=u[4]
    assert set(stats)==set(CHOICE)and set(d['late_contacts'])==set(INCLUDE)
    d['case_summary']=dict(stats)
    d['notes']+=' 第二次复读后增加两座西南侧下沉梯、哲生堂南门、168二处阳台与科技园二期六个电梯井的独立限界。操作仅改变独立试显面。'
    write(CLOSURE/'逐面改动.json',d)
    print('source',len(stats),len(d['late_contacts']),max(t['peak_xy_area_error']for t in d['tiles']))
if __name__=='__main__':go()
