"""Conforming subdivision of the existing paving. Only refine where contact with a new support needs it."""
from north_road17 import *
def gap(mesh,xy):
    h,f=mesh.sample(xy)
    # The source is stored in float32 tiles. Re-read each unresolved boundary
    # immediately to both sides before classifying a point as unsupported.
    for radius in [.000065,.00028,.0012,.004,.012]:
        fail=~np.isfinite(h)
        if not fail.any():break
        probe=xy[fail,None,:]+np.array([[1,0],[-1,0],[0,1],[0,-1]])[None]*radius
        rec=mesh.sample(probe.reshape(-1,2))[0].reshape(-1,4)
        h[fail]=rec.max(1)
    return h
def move(p,old,new,field):
    z=p[:,2].copy()
    use=(p[:,1]>426)&(p[:,1]<646)&(p[:,0]>78)&(p[:,0]<238)
    xy=p[use,:2]
    a=gap(old,xy);b=gap(new,xy)
    good=np.isfinite(a)&np.isfinite(b)
    d=np.zeros(len(a));d[good]=b[good]-a[good]
    if not good.all():
        orig=p[use,2][~good]
        d[~good]=field(xy[~good],orig)-orig
    z[use]+=d
    return z
def split(v,f,xyz,mats,owner,old,new,field,project=None):
    fn=move if project is None else project
    tri=v[f]
    a=xyz[f,2]-tri[:,:,2]
    q=np.any(abs(a)>.00001,axis=1)
    if project is not None:q|=abs(fn(tri.mean(1),old,new,field)-tri.mean(1)[:,2])>.00001
    qq=np.flatnonzero(q)
    edges=np.stack([f[qq],np.roll(f[qq],-1,axis=1)],axis=2)
    unique,idx=np.unique(np.sort(edges.reshape(-1,2),axis=1),axis=0,return_inverse=True)
    idx=idx.reshape(-1,3)
    p=v[unique].mean(1)
    target=fn(p,old,new,field)
    distance=np.abs(xyz[unique,2].mean(1)-target)
    length=np.linalg.norm(v[unique[:,0],:2]-v[unique[:,1],:2],axis=1)
    midpoint=tri[qq].mean(1)
    error=abs(fn(midpoint,old,new,field)-xyz[f[qq],2].mean(1))
    decision=(distance>.00098)&(length>.064)
    decision[idx[error>.00165].ravel()]=True
    decision &=length>.05
    split_ids=np.flatnonzero(decision)
    if not len(split_ids):return v,f,xyz,mats,owner,0
    primary=p[split_ids]
    after=primary.copy();after[:,2]=target[split_ids]
    nv=np.concatenate([v,primary]);nz=np.concatenate([xyz,after])
    # Placing the same midpoint on every incident face preserves the slab sides.
    ii,jj=unique[split_ids].T
    keys=ii*int(len(v))+jj
    left=f;right=np.roll(f,-1,axis=1)
    table=np.minimum(left,right)*int(len(v))+np.maximum(left,right)
    ix=np.searchsorted(keys,table)
    mask=keys[np.minimum(ix,len(keys)-1)]==table
    mid=np.where(mask,ix+len(v),-1)
    count=mask.sum(1)
    r=[];parents=[]
    def put(a,b,c):r.append(np.column_stack((a,b,c)));parents.append(selected)
    for case in [0,1,2,3]:
        selected=np.flatnonzero(count==case)
        if not len(selected):continue
        if case in [0,3]:
            a,b,c=f[selected].T;d,e,h=mid[selected].T
            if not case:put(a,b,c)
            else:
                put(a,d,h);put(d,b,e);put(e,c,h);put(d,e,h)
        elif case==1:
            col=mask[selected].argmax(1)
            order=(col[:,None]+np.arange(3))%3
            a,b,c=np.take_along_axis(f[selected],order,axis=1).T
            h=mid[selected,col]
            put(a,h,c);put(h,b,c)
        else:
            col=(~mask[selected]).argmax(1)
            order=(col[:,None]+np.arange(3))%3
            a,b,c=np.take_along_axis(f[selected],order,axis=1).T
            _,e,h=np.take_along_axis(mid[selected],order,axis=1).T
            put(c,h,e);put(b,e,h);put(a,b,h)
    remap=np.concatenate(parents)
    result=np.concatenate(r)
    return nv,result,nz,mats[remap],owner[remap],len(split_ids)
def build():
    geo,rec,data,shore,wet,locks=setup();reg,roads=gathers(data,rec)
    field=Field(shore,locks,np.load(H/'微地形场.npz')['h'])
    fp=D/'地表转接.npz';d=np.load(fp);out={k:d[k]for k in d.files}
    new=surface(rec,data,out)
    status=read(D/'地表转接记录.json')
    check={};whole={};controls=[]
    for k in ('P00','P01','P02','P03','P04','P05','P06','P07'):
        v=data[k+'v'];f=data[k+'f'].astype(np.int64)
        orig=v.copy()
        z=v.copy();z[:,2]=move(v,reg,new,field)
        m=data[k+'mi'];src=np.arange(len(f))
        split_count=[]
        for rep in range(5):
            v,f,z,m,src,n=split(v,f,z,m,src,reg,new,field)
            split_count.append(n)
            if not n:break
        tri=v[f];newtri=z[f]
        rawtri=orig[data[k+'f']]
        def areas(xyz):return np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])[:,2]/2
        old_proj=areas(rawtri);proj=areas(tri)
        area_err=np.max(abs(np.bincount(src,weights=proj,minlength=len(old_proj))-old_proj))
        assert area_err<.00001
        use=(proj>1e-5)&(abs(newtri[:,:,2]-tri[:,:,2]).max(1)>.00001)
        top=tri[use].mean(1);current=newtri[use].mean(1)
        h=gap(reg,top[:,:2]);g=gap(new,current[:,:2])
        ok=np.isfinite(h)&np.isfinite(g)
        start=top[:,2]-h;end=current[:,2]-g
        with np.errstate(invalid='ignore'):delta=abs(end-start)
        emerging=ok&(start>.0003)
        missing=ok&(start>.0003)&(end<-.0017)
        floating=ok&(start<.016)&(end>.022)
        msk=np.flatnonzero(emerging&(end>.0005))
        for i in np.linspace(0,len(msk)-1,min(len(msk),101),dtype=int):
            j=msk[i];controls.append({'key':k,'xyz':current[j],'old':start[j],'expected':end[j]})
        check[k]=dict(steps=split_count,vertices=len(v),original=len(orig),faces=len(f),min_z_change=float((z[:,2]-v[:,2]).min()),
          max_z_change=float((z[:,2]-v[:,2]).max()),xy_projection_diff_m2=float(area_err),
          tested=int(ok.sum()),exposed=int(emerging.sum()),recessed=int(missing.sum()),overhang=int(floating.sum()),
          unpaired=int((~ok).sum()),contact_change=np.quantile(delta[ok],[.5,.95,.99,1]),source=rec[k]['cid'])
        print(k,'added',split_count,'test',ok.sum(),'fail',missing.sum(),floating.sum(),'unpaired',(~ok).sum(),'diff',np.round(check[k]['contact_change'],5),flush=True)
        whole[k+'v']=z;whole[k+'f']=f.astype('i');whole[k+'m']=m;whole[k+'p']=src.astype('i')
    target=D/'原石板随坡.npz'
    np.savez_compressed(target,**whole)
    write(D/'原石板随坡.json',dict(source=digest(fp),asset=digest(target),changes=check,controls=controls,
        methodology='保留原铺装每个面在 XY 的投影。按原始地面与修订地面的局部高差沿共享边成对剖分，保留原有压顶厚度、分缝与侧壁。'))
if __name__=='__main__':build()
