from entry_fit17 import *
from north_stone17 import gap
from scipy.spatial import cKDTree
def surfaces():
    x=np.load(STEP_FIT);tab=read(FIT_LOG);cfg,values=source()
    ready=[]
    for key,row in cfg['objects'].items():
        t=row['tag'];base=values[t+'tri']
        if t in tab['tiles']:
            sel=~np.isin(values[t+'poly'],x[t+'_indices'])
            ready.append(base[sel]);ready.append(x[t+'_new'])
        else:ready.append(base)
    return Mesh(np.concatenate(ready))
def affected(c,xy):
    touched=np.zeros(len(xy),bool)
    for it in tables():
        if c!=it['b']:continue
        touched|=sh.contains_xy(it['foot'],*xy.T)
    return touched
def compute_plates():
    old,_=grid();new=surfaces();out={};log={}
    names=read(WORK/'外观构件索引.json.gz')
    for b,k in [('135',158),('220',39),('220',48),('290',0)]:
        tr=local(b)[k];key=b+'_'+str(k)
        p0,inv=np.unique(tr.reshape(-1,3),axis=0,return_inverse=True);inv=inv.reshape(-1,3)
        xy=p0[:,:2];y0=gap(old,xy);y1=gap(new,xy)
        active=affected(b,xy);valid=np.isfinite(y1)&np.isfinite(y0)
        assert valid[active].all(),(b,k,int(sum(~valid&active)))
        h=np.zeros(len(p0));h[active]=(y1[active]-y0[active])
        present=abs(h)>.00005
        if not present.any():continue
        p1=p0.copy();p1[:,2]+=h
        q=p0[inv];qnew=p1[inv]
        area=projected(q)
        avg=q.mean(1)
        mask=affected(b,avg[:,:2])&(abs(area)>1.e-6)
        # Independent as-saved top instead of the bottom of closed paver boxes.
        own=Mesh(q)
        mask&=abs(own.sample(avg[:,:2])[0]-avg[:,2])<.00009
        select=np.flatnonzero(mask)
        xy=avg[select,:2]
        z0=gap(old,xy);z1=gap(new,xy)
        g0=avg[select,2]-z0;g1=qnew[select,:,2].mean(1)-z1
        changed=mask.copy()
        print(key,present.sum(),len(select),np.round(np.quantile(g0,[0,.1,.5,.9,1]),4),np.round(np.quantile(g1,[0,.1,.5,.9,1]),4),'diff',np.round(np.quantile(abs(g1-g0),[.5,.90,.99,1]),4),'cover',sum((g0>.0003)&(g1<-.0001)),flush=True)
        intended=select[g0>.001]
        e=[]
        for ix in intended:
            cut=grid()[0]
            e.append(qnew[ix].mean(0))
        out[key+'original']=p0[present];out[key+'z']=p1[present,2]
        out[key+'allxyz']=p1;out[key+'index']=inv
        log[key]=dict(key=key,b=b,idx=k,component=names['000'+b][k]['id'],modified_vertices=int(sum(present)),displacement=[float(h.min()),float(h.max())],
          n=len(select),max_delta=float(max(abs(g1-g0)))if len(select)else 0.,sampled_contacts=e[::max(1,len(e)//48)],
          surface_delta_p95=float(np.quantile(abs(g1-g0),.95)),buried=int(sum((g0>.001)&(g1<-.0001))),max_z_gap=float(max(g1))if len(g1)else 0.)
    np.savez_compressed(DST/'原台阶邻接面.npz',**out)
    write(DST/'实铺保留清单.json',dict(plans=log,sha=digest(DST/'原台阶邻接面.npz')))
if __name__=='__main__':compute_plates()
