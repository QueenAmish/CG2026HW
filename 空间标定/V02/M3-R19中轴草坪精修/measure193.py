from base193 import *
import numpy as np
meta=read(cache/'surface.json')
def region(bb,groups=None,nums=None,idsfilter=None):
    v=[];m=[];q=[];f=[]
    for j,r in enumerate(meta):
        if (groups and r['type']not in groups)or(nums and r['pid']not in nums)or not intersects(r['bbox'],bb)or(idsfilter and j not in idsfilter):continue
        raw=np.load(cache/('ground%d.npz'%j));t=raw['v']
        choose=((t[:,:,:2].min(1)<=np.array(bb[2:])).all(1)&(t[:,:,:2].max(1)>=np.array(bb[:2])).all(1))
        if not choose.any():continue
        v.append(t[choose]);m.append(raw['m'][choose]);q.append(np.full(int(choose.sum()),j,'i'));f.append(raw['f'][choose])
    if not v:return None
    return tuple(np.concatenate(z)for z in [v,m,q,f])
def sampler(a,xyz,ceiling):
    t,m,j,f=a
    v=t.astype(float);x,y=v[:,:,:2].min(1).T;X,Y=v[:,:,:2].max(1).T
    A,B,C=v.transpose(1,0,2);d=B-A;e=C-A;det=d[:,0]*e[:,1]-d[:,1]*e[:,0]
    results=[]
    for (u,w),c in zip(xyz,np.broadcast_to(ceiling,len(xyz))):
        k=np.flatnonzero((x<=u)&(y<=w)&(X>=u)&(Y>=w)&(abs(det)>1e-10))
        if not k.size:results.append([]);continue
        i=u-A[k,0];h=w-A[k,1]
        p=(i*e[k,1]-h*e[k,0])/det[k];s=(h*d[k,0]-i*d[k,1])/det[k]
        z=A[k,2]+p*d[k,2]+s*e[k,2]
        results.append(sorted([(float(z[jj]),int(j[kk]),int(m[kk]),int(f[kk]))for jj,kk in enumerate(k)if p[jj]>=-1e-6 and s[jj]>=-1e-6 and p[jj]+s[jj]<=1.000001 and z[jj]<=c],reverse=True))
    return results
def samples(xyz,pid=None,upper=1.15):
    xyz=np.asarray(xyz)
    bb=(*xyz[:,:2].min(0)-.02,*xyz[:,:2].max(0)+.02)
    t=region(bb,['building'],[pid])if pid else region(bb,['soil','road'])
    if t is None:return [[]for p in xyz]
    return sampler(t,xyz[:,:2],xyz[:,2]+upper)
def entries():
    m=read(cache/'entries.json');out={}
    for i,t in m.items():
        sel=[p for p in t['paths']if re.search('APPROACH-|south_forecourt|plaza_to|exterior|site-to-L1|south_lane|court-monument|main path|into the real|SOUTH-CAMPUS|HALL-THROUGH|entry|north-porch|白模|门|校道|white-walk',p['id'],re.I) and 'room' not in p['id']]
        for r in sel[:5]:
            xyz=np.array(r['points'])[:42,:3];b=samples(xyz,int(i));g=samples(xyz,None,4.)
            rows=[]
            for p,bb,gg in zip(xyz,b,g):
                bro=min(bb,key=lambda q:abs(q[0]-p[2]))if bb else None
                rows.append(dict(pt=p,b=bro,g=gg[0]if gg else None))
            out[i+'_'+r['id']]=rows
    log('入口首测.json',out)
if __name__=='__main__':entries()
