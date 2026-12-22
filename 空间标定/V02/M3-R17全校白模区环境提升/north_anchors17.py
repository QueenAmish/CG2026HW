"""Continuous spatial controls taken from saved geometry instead of the simplified mass polygon."""
from north_road17 import *
def report():
    geo,rec,data,shore,wet,locks=setup()
    reg,roads=gathers(data,rec)
    nz=surface(rec,data,np.load(D/'地表转接.npz'))
    a=read(WORK/'外观构件索引.json.gz')
    report={};controls=[]
    for b in ['000011','000049','000289']:
        lst=[];q=np.load(WORK/'场地与脚点'/(b+'.npz'))
        for key in q.files:
            o=a[b][int(key)]
            if o['bounds'][0][2]>11 or o['role']not in ['site','site_path','foundation','floor','stair','site_detail','paving','threshold','entrance','foundation_wall','column']:continue
            g=q[key];pts=np.unique(np.concatenate([g[:,:,:2].reshape(-1,2),g.mean(1)[:,:2]]),axis=0)
            if not len(pts):continue
            h,z=reg.sample(pts)[0],nz.sample(pts)[0];valid=np.isfinite(h)&np.isfinite(z)
            if not valid.any():continue
            delta=z[valid]-h[valid]
            row=dict(slot=int(key),component=o['id'],tested=int(valid.sum()),low=float(delta.min()),high=float(delta.max()))
            if b=='000049' and key=='227':
                v=g.mean(1);height,idx=nz.sample(v[:,:2])
                assert np.all(idx>=0)
                row['exposure']=[float(min(v[:,2]-height)),float(max(v[:,2]-height))]
                row['count']=len(v)
                controls.append(dict(part=b,name=o['id'],centres=v,probes=height))
            lst.append(row)
        report[b]=lst
    from east_entry17 import p
    steps=[]
    for s0,s1,topz in [(.005,.456,7.156663),(.462,.914,7.29332),(.922,1.37,7.43),(-7.915,1.361,None)]:
        u,s=np.mgrid[0.:15.596:151j,s0:s1:22j]
        if topz is None:u=-1.695+u*(1.690/15.6)
        xy=p(s.ravel(),u.ravel());h=nz.sample(xy)[0];old=reg.sample(xy)[0]
        zz=topz if topz else 7.02+.04405*(s.ravel()+7.93)
        clearance=zz-h
        support=h-(6.88 if topz else 6.72)
        steps.append(dict(s=s0,probes=len(xy),buried=int((clearance<=0.).sum()),minimum_clearance=min(clearance),min_support=min(support),prior_buried=int(((zz-old)<=0.).sum())))
    print('treads',[[round(float(k),4) for k in [s['minimum_clearance'],s['min_support']]]for s in steps],flush=True)
    planters=[]
    for s0,s1,u0,u1 in [(-1.07,7.61,-6.23,-4.21),(.75,8.87,16.04,17.67)]:
        s,u=np.meshgrid(np.linspace(s0,s1,90),np.linspace(u0,u1,24))
        xy=p(s.ravel(),u.ravel());z=nz.sample(xy)[0];prior=reg.sample(xy)[0]
        planters.append(dict(probed=len(z),min_support=float(z.min()-6.97),min_exposure=float(7.59-z.max()),prior_covered=int((prior>7.59).sum()),minmax=[z.min(),z.max()]))
    print('planters',planters)
    top=max(abs(z[h])for b,l in report.items()for z in l for h in ['low','high']if b!='000289'or z['slot']not in [1502,1507])
    safe=all(min(z['centres'][:,2]-z['probes'])>.006 for z in controls) and all(s['minimum_clearance']>.002 and s['min_support']>.006 for s in steps)
    proof=dict(passed=top<.003 and safe,probes=sum(z['tested']for l in report.values()for z in l),delta_m=top,regions=report,controls=controls,source=digest(D/'地表转接.npz'))
    proof['east_stair']=steps
    proof['planter_bounds']=planters
    proof['passed']=proof['passed'] and all(x['min_support']>.003 and x['min_exposure']>.045 for x in planters)
    write(D/'三栋门坪与墙脚复验.json',proof)
    print('regression',top,safe,proof['probes'],[(z['component'], round(z['low'],4),round(z['high'],4))for l in report.values()for z in l if max(abs(z['low']),abs(z['high']))>.003])
    assert proof['passed']
if __name__=='__main__':report()
