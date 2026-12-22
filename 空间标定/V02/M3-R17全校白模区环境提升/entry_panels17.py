"""Refine seats and infill of *already modelled* arrival paving. No new room or footprint.
For 135 and 220 retain the existing offsets of the tread plates. In 290 part of an access path
ran across the bottom landing, retain its world XY and settle only that run below the landing.
"""
from entry_stones17 import *
from north_stone17 import split
def projection(pts,before,after,kind):
    b,k=kind;xy=pts[:,:2]
    changed=affected(b,xy)
    z=pts[:,2].copy()
    if not changed.any():return z
    q=xy[changed]
    h0=gap(before,q);h1=gap(after,q)
    if not (np.isfinite(h0).all()and np.isfinite(h1).all()):raise ValueError((b,k,len(q),sum(~np.isfinite(h1))))
    z[changed]+=h1-h0
    if b=='290':
        fr=frame('290',562)
        s,u=sr(fr,xy)
        roll=ease((s+1.59)/.515)*ease((.62-s)/.54)*ease((fr[3]+.44-abs(u))/.39)
        point=np.minimum(z,11.932-.005*np.maximum(s,0.))
        z+=roll*(point-z)
    return z
def assemble():
    a=read(WORK/'外观构件索引.json.gz');old=grid()[0];new=surfaces();out={};plan={}
    for b,k in [('220',39),('220',48),('135',158),('290',0)]:
        tr=local(b)[k];token='b'+b+'_'+str(k)
        v,inv=np.unique(tr.reshape(-1,3),axis=0,return_inverse=True)
        f=inv.reshape(-1,3);z=v.copy();z[:,2]=projection(v,old,new,(b,k))
        moves=np.flatnonzero(abs(v[:,2]-z[:,2])>.000025)
        if not len(moves):continue
        flags=np.arange(len(f));orig_v=len(v);owner=flags.copy();steps=[]
        for step in range(6):
            v,f,z,flags,owner,n=split(v,f,z,flags,owner,old,new,(b,k),project=projection)
            steps.append(n)
            if not n:break
        a1=projected(v[f]);a0=projected(tr);a2=projected(z[f])
        delta=np.abs(np.bincount(owner,weights=a1,minlength=len(tr))-a0)
        assert delta.max()<.000005 and (a1==a2).all()
        ctr=v[f].mean(1);h0=gap(old,ctr[:,:2]);h1=gap(new,ctr[:,:2])
        good=affected(b,ctr[:,:2])&(abs(a1)>1.e-6)&np.isfinite(h0)&np.isfinite(h1)
        deck=Mesh(v[f])
        top=deck.sample(ctr[:,:2])[0]
        good&=(abs(top-ctr[:,2])<.0001)
        above=good&(ctr[:,2]>h0+.001)
        oldgap=ctr[:,2]-h0;newgap=z[f].mean(1)[:,2]-h1
        excess=np.abs(newgap[above]-oldgap[above])
        q=above&(newgap<-.001)
        low=np.where(q)[0]
        note=dict(code='000'+b,source_index=k,component_id=a['000'+b][k]['id'],candidate_source=a['000'+b][k]['coords_and_faces'],
            token=token,added_samples=steps,moved_vertices=len(moves),original_unique=orig_v,source_triangles=len(tr),total_triangles=len(f),tested=int(sum(above)),
            projection_area_error_m2=float(delta.max()),clearance=np.quantile(newgap[above],[0,.05,.5,.95,1.]),deviation=np.quantile(excess,[.5,.95,1.]),
            newly_buried=int(q.sum()),max_shift=float(abs(z[:,2]-v[:,2]).max()),controls=[int(ix)for ix in np.flatnonzero(above)[::max(1,sum(above)//55)]])
        out[token+'v']=z;out[token+'f']=f.astype('i');out[token+'m']=owner.astype('i')
        out[token+'src']=tr
        plan[token]=note
        print(token,steps,int(sum(above)),q.sum(),'z',np.round(note['clearance'],4),'diff',np.round(note['deviation'],4),flush=True)
    # Confirm overlap with the original east landing is covered by it, not protruding through.
    tile='b290_0'
    idx=out[tile+'f'];tr=out[tile+'v'][idx]
    fr=frame('290',562)
    u,t=np.mgrid[-.958:-.022:64j,-.83:.83:60j]
    pos=p(fr,u.ravel(),t.ravel())
    h,_=Mesh(tr).sample(pos)
    hits=np.isfinite(h)
    plan[tile]['under_landing']=dict(n=int(hits.sum()),highest=float(h[hits].max()),minimum_reveal=float(fr[-1]-h[hits].max()))
    print('290',plan[tile]['under_landing'])
    path=DST/'原独立铺装随坡.npz'
    np.savez_compressed(path,**out)
    write(DST/'原独立铺装随坡.json',dict(source=digest(STEP_FIT),assets=digest(path),objects=plan))
if __name__=='__main__':assemble()
