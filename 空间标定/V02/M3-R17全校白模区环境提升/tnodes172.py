"""Reconcile split boundary vertices with their intact co-edges before float32 storage.
Unchanged neighbours are subdivided in their original plane only. R17.1 is always read-only."""
from approach172 import *
import numpy as np,hashlib
import shapely as sh
from collections import defaultdict
from pathlib import Path
T_REP=VER/'改坡边界同折复核.json'
HOLD=TEMP/'原位地表裁接底稿'
def row_id(pts):
    dst=np.asarray(pts,'f').copy()
    dst[dst==0.]=0.
    return np.ascontiguousarray(dst).reshape(-1,3).view('V12').reshape(-1)
def key(p,q):
    v=bytes(p);w=bytes(q)
    return (v,w) if v<w else (w,v)
def refine(terrain,record):
    path=PLAN/record['file']
    assert digest(path)==record['digest']
    if 'tjunctions'in record:return record['tjunctions']
    with np.load(path)as f:info={k:q.copy()for k,q in f.items()}
    index=int(record['field_index'])
    tri,labels,lo,hi=terrain.tile(index)
    original=info['raw'].astype('d')
    verts=info['new'].reshape(-1,3)
    exact,ix=np.unique(row_id(verts),return_index=True)
    xyz=verts[ix]
    sides=np.stack([original,np.roll(original,-1,axis=1)],axis=2).reshape(-1,2,3)
    start=row_id(sides[:,0]);end=row_id(sides[:,1])
    # An edge with two cut neighbours is already shared. We seek faces OUTSIDE the footprint.
    counts=Counter(key(a,b)for a,b in zip(start,end))
    candidates=np.array([i for i,(a,b)in enumerate(zip(start,end))if counts[key(a,b)]==1],int)
    lines=sh.linestrings(sides[candidates,:,:2])
    a,b=sh.STRtree(lines).query(sh.points(xyz[:,:2]),predicate='dwithin',distance=2.e-6)
    groups=defaultdict(dict)
    for p,n in zip(a,candidates[b]):
        edge=sides[n];v=edge[1]-edge[0];w=xyz[p]-edge[0]
        if v[:2]@v[:2]<1e-10:continue
        f=(w[:2]@v[:2])/(v[:2]@v[:2])
        if not 0.<f<1. or abs(f*v[2]-w[2])>.00005:continue
        if min(np.linalg.norm(w[:2]),np.linalg.norm(xyz[p,:2]-edge[1,:2]))<.00005:continue
        label=key(start[n],end[n])
        if bytes(exact[p])in label:continue
        groups[label][bytes(exact[p])]=xyz[p]
    src_old=info['original_faces'];listed=set(int(x)for x in src_old)
    replacement=[];moved=[];source=[];ids=[];held=set();lost=[];drift=0.;splits=0;tiny=0
    if groups:
        candidates=np.where(((lo<original.max((0,1))[:2]+.005)&(hi>original.min((0,1))[:2]-.005)).all(1)&~np.isin(labels[:,3],src_old))[0]
        keys=row_id(tri[candidates]).reshape(-1,3)
        for j,i in enumerate(candidates):
            roots=keys[j]
            plane=tri[i].astype('d')
            ring=[]
            for a in range(3):
                b=(a+1)%3;p=plane[a];q=plane[b];ring.append(p)
                u=q-p;den=max(u@u,1.e-18);identifier=key(roots[a],roots[b])
                if identifier not in groups:continue
                cut=sorted(groups[identifier].values(),key=lambda point:(point-p)@u)
                held.add(identifier)
                for point in cut:
                    drift=max(drift,float(np.linalg.norm(point-p-u*((point-p)@u/den))))
                    ring.append(point)
            if len(ring)<=3:continue
            pt=plane.mean(0)
            owner=len(original)+len(replacement);replacement.append(plane);ids.append(int(labels[i,3]))
            for a in range(len(ring)):
                p=ring[a-1];q=ring[a]
                if np.linalg.norm(np.array(p,'f')-np.array(q,'f'))<1.e-9:
                    tiny+=1;continue
                moved.append(np.array([pt,p,q]));source.append(owner)
            splits+=len(ring)-3
    assert not listed.intersection(ids)
    signature=record['digest']
    if replacement:
        info['raw']=np.concatenate([info['raw'],np.asarray(replacement)])
        info['original_faces']=np.r_[info['original_faces'],ids].astype('i')
        info['source_triangle']=np.r_[info['source_triangle'],source].astype('i')
        info['owners']=np.r_[info['owners'],np.zeros(len(moved),'i')]
        info['new']=np.concatenate([info['new'],np.asarray(moved)])
        dest=PLAN/(path.stem+'_同边.npz')
        np.savez_compressed(dest,**info)
        record.update(file=dest.name,digest=digest(dest),old=len(info['raw']),new=len(info['new']))
    result=dict(inherited=signature,refined=record['digest'],halves=len(held),new_attachments=splits,unchanged_neighbour_subdivisions=len(ids),micro_dupes=tiny,
        planar_change_m=drift,number_of_external_contours=len(groups)-len(held),changed_old_vertices=0)
    record['tjunctions']=result
    assert drift<.00006
    print(index,'coedges',len(held),'insertions',splits,'unchanged_faces',len(ids),'change',drift,'open_sectors',len(groups)-len(held),flush=True)
    return result
def run():
    terrain=au.PublicField();q=read(CAVITY);r=read(CONTACT)
    assert r['chambers']==digest(CAVITY)
    HOLD.mkdir(exist_ok=True)
    for p in (CONTACT,CAVITY):
        target=HOLD/(digest(p)[:12]+'_'+p.name)
        if not target.exists():shutil.copy2(p,target)
    checks={k:refine(terrain,r)for k,r in q['changes'].items()}
    write(CAVITY,q);r['chambers']=digest(CAVITY);write(CONTACT,r)
    write(T_REP,dict(source=BASE_SHA172,controls=checks,unchanged_parent=True,
        reason='场地细分与相邻原三角形共用所有边界顶点，防止单精度存储导致的窄缝。所有新增顶点均按原邻面插值。'))
if __name__=='__main__':run()
