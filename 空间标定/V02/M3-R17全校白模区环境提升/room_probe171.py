"""Screen the signed campus for real upward ground triangles in the occupied interval of each floor."""
from phase171 import *
from walk171 import Walk
import numpy as np,shapely as sh,math
from functools import lru_cache
from collections import Counter,defaultdict
from pathlib import Path
SPACE=TEMP/'分栋查地'
OUT=VER/'室内与公共地表'
OUT.mkdir(exist_ok=True,parents=True)
INCIDENTS=SPACE
CAPTURE=SPACE/'场地索引.json'
INDEXED=read(CAPTURE)
@lru_cache(maxsize=10)
def land(n):
    d=INDEXED['objects'][n]
    f=SPACE/(d['file']+'.npz');m=np.load(f)
    return m['tri'],m['face'],m['mat'],m['code']
class Ground(Walk):
    def __init__(self,box):
        a,b=box;self.entries=[];parts=[];obj=[];mats=[];faces=[];codes=[]
        for i,d in enumerate(INDEXED['objects']):
            if any(x>y for x,y in zip(d['minimum'][:2],b)) or any(x<y for x,y in zip(d['maximum'][:2],a)):continue
            tri,face,mat,src=land(i)
            keep=(tri[:,:,0].max(1)>=a[0])&(tri[:,:,0].min(1)<=b[0])&(tri[:,:,1].max(1)>=a[1])&(tri[:,:,1].min(1)<=b[1])
            if not keep.any():continue
            self.entries.append(d['key'])
            parts.append(tri[keep]);obj.append(np.full(int(keep.sum()),i,'i'));mats.append(mat[keep]);faces.append(face[keep]);codes.append(src[keep])
        self.xyz=np.concatenate(parts).astype('d')
        self.obj=np.concatenate(obj)
        self.mat=np.concatenate(mats);self.face=np.concatenate(faces);self.code=np.concatenate(codes)
        area=np.cross(self.xyz[:,1]-self.xyz[:,0],self.xyz[:,2]-self.xyz[:,0])[:,2]
        if not np.all(area>1.e-9):
            # The original library rounded some needle-thin slopes to lines when stored in float32.
            # They have no upward area and are never counted as a support.
            keep=area>1.e-9
            for k in ['xyz','obj','mat','face','code']:setattr(self,k,getattr(self,k)[keep])
        self.prepare()
def files(b):
    return SPACE/(b+'.json'),SPACE/(b+'.npz')
def data(b):
    desc,path=files(b);desc=read(desc);d=np.load(path)
    tri=d['tri'].astype('d');owner=d['owner'];fixtures=d['anchors']
    case=np.array([q['kind']for q in desc['parts']])
    return desc,tri,owner,fixtures,case[owner]
def components(b):
    desc,v,ids,fixtures,cases=data(b)
    n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
    z=v[:,:,2].mean(1)
    horizontal=np.ptp(v[:,:,2],axis=1)<.018
    mask=(cases=='slab')&horizontal
    a=n[:,2]*.5
    levels={}
    for positive in [True,False]:
        good=mask&((a>.00014)if positive else(a<-.00014))
        heights,back=np.unique(np.round(z[good],2),return_inverse=True)
        area=np.bincount(back,weights=abs(a[good]))
        for h,total in zip(heights,area):
            if total<3.:continue
            key=next((k for k in levels if abs(k-h)<.042),float(h))
            if not positive and any(.0<=k-h<.5 for k in levels):continue
            levels[key]=levels.get(key,0.)+total
        if levels:break
    if not levels:raise ValueError('No floor plane '+b)
    return desc,v,ids,fixtures,cases,n,z,horizontal,levels
def produce(b,increment=.44):
    meta,v,ids,fixtures,cases,n,z,hz,raw=components(b)
    slab=hz&(cases=='slab')
    if np.any(n[slab,2]>0):slab&=n[:,2]>0.
    deck=v[slab]
    a=deck.min((0,1))[:2]-.12;bnd=deck.max((0,1))[:2]+.12
    # The local lattice is anchored to the global origin, irrespective of the building rotation.
    x,y=np.meshgrid(np.arange(math.floor(a[0]/increment),math.ceil(bnd[0]/increment)+1)*increment+.00733,
                    np.arange(math.floor(a[1]/increment),math.ceil(bnd[1]/increment)+1)*increment+.0026)
    xy=np.c_[x.ravel(),y.ravel()]
    surface=Ground((a,bnd))
    h,which=surface.sample(xy)
    top=float(np.max(h));two=sh.points(xy)
    cover=hz&np.isin(cases,['cover','slab'])&(abs(n[:,2])>.003)&(z<=max(top+6.9,min(raw)+7.))
    mask=sh.polygons(v[cover,:,:2])
    covers=sh.STRtree(mask)
    ra,ca=covers.query(two,predicate='intersects')
    hcover=z[cover][ca]
    sections=[];risk=[];coord=[];support=[];categories=Counter();scar=0
    for current,total in sorted(raw.items()):
        if current>top+.38 and sections:break
        face=slab&(abs(z-current)<.042)
        if not face.any():continue
        ring=sh.STRtree(sh.polygons(v[face,:,:2]))
        u,j=ring.query(two,predicate='intersects')
        if not len(u):continue
        floor=np.full(len(xy),-np.inf)
        np.maximum.at(floor,u,z[face][j])
        focus=np.isfinite(floor)
        next_z=np.full(len(xy),np.inf)
        next_hits=hcover>current+1.44
        np.minimum.at(next_z,ra[next_hits],hcover[next_hits])
        gap=h-floor
        measured=focus&np.isfinite(h)
        inside=measured&(gap>.0295)&(h<next_z-.014)&(gap<6.55)
        conflict=inside&(gap>.09)
        alarm=inside&(gap>.32)
        valid=np.flatnonzero(inside)
        activity=[]
        if len(fixtures):
            pts=fixtures[:,0:2]
            p=fixtures[(fixtures[:,5]>current-.085)&(fixtures[:,5]<current+1.16)]
            if len(p):
                ga,o=surface.sample(p[:,:2])
                valid_pts=ga>p[:,5]+.041
                footprint,ptindex=ring.query(sh.points(p[:,:2]),predicate='intersects')
                occupancy=np.zeros(len(p),bool);occupancy[np.unique(footprint)]=True
                selected=np.flatnonzero(valid_pts&occupancy)
                activity=np.c_[p[selected,:2],p[selected,5],ga[selected]].tolist()
        def tally(c):
            return {str(k):int(value)for k,value in Counter(c.tolist()).most_common(12)}
        fids=sorted(set(ids[face].tolist()))
        stats=dict(z=float(current),part_keys=[meta['parts'][i]['id'] for i in fids[:7]],floor_points=int(sum(focus)),
             land_under=int(sum(measured)),intruding=len(valid),over_90mm=int(sum(conflict)),over_320mm=int(sum(alarm)),
             inferred_interior_m2=round(len(valid)*increment**2,2),coverage=round(float(inside.sum()/focus.sum()),5),
             peak_ground_over_floor_m=round(float(max(gap[valid],default=0.)),5),median_when_above_m=float(np.median(gap[valid]))if len(valid)else None,
             confirmed_ceiling_above=int(sum(inside&np.isfinite(next_z))),over_fixture_anchor=len(activity),occupied_probe=activity[:6],
             public_surfaces=tally(np.array([INDEXED['objects'][int(q)]['key']for q in surface.obj[which[valid]]])),
             original_tags=tally(surface.code[which[valid]]),samples=[[*xy[q],floor[q],h[q],next_z[q]if np.isfinite(next_z[q])else None]for q in valid[::max(1,len(valid)//8)][:9]])
        if len(valid):
            support.append(np.c_[xy[valid,:],floor[valid],h[valid],next_z[valid],surface.obj[which[valid]],surface.face[which[valid]]])
        sections.append(stats)
    if not sections:raise ValueError('empty lower sample '+str(b))
    packet=dict(part_id=b,mesh_digest=meta['input'],field_digest=INDEXED['parent'],
        test_pitch_m=increment,levels=len(raw),low_levels=sections,lowest=min(raw),highest=max(raw),samples=sum(p['floor_points']for p in sections),
        incidents=sum(p['intruding']for p in sections),over_90mm=sum(p['over_90mm']for p in sections),over_320mm=sum(p['over_320mm']for p in sections),
        labelled_occupied=sum(p['over_fixture_anchor']for p in sections),apparent_area_m2=round(sum(p['inferred_interior_m2']for p in sections),2))
    write(OUT/(b+'.json'),packet)
    alarms=INCIDENTS/(b+'原穿入筛点.npz')
    if support or INCIDENTS!=SPACE:np.savez_compressed(alarms,samples=np.concatenate(support)if support else np.empty((0,7),'d'))
    print(b,'n',packet['samples'],'risk',packet['incidents'],packet['over_90mm'],packet['over_320mm'],packet['apparent_area_m2'],flush=True)
    return packet
def main(cases):
    order=['000272','000004','000098','000291','000278','000102','000282','000091','000289','000137']
    subject=[q.stem for q in sorted(SPACE.glob('??????.npz')) if q.stem.isnumeric()]
    seq=cases or [x for x in order if x in subject]+[x for x in subject if x not in order]
    errors=[]
    for b in seq:
        try:produce(b)
        except Exception as e:
            errors.append((b,str(e)))
            print('FAILED',b,repr(e),flush=True)
    print('number',len(seq),'errors',errors,flush=True)
if __name__=='__main__':main(sys.argv[1:])
