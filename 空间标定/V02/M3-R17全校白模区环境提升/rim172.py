"""Resolve each disputed edge against both sides of the real terrain, including cut lines."""
from focus172 import *
import shapely as sh
from shapely.geometry import Polygon,LineString
from collections import defaultdict
sys.path.insert(0,str(DEV/'体量与公共面接合'))
import audit_massing as au
MASS=DEV/'体量与公共面接合/198体量保存网格.json'
TOES=PLAN/'地缝剖面172.json'
RISKS=DEV/'体量与公共面接合/198体量接地预审.json'
DIST=np.array([-.55,-.12,-.03,0.,.03,.12,.3,.85,1.7])
def examine():
    table=read(RISKS)
    models={row['part_id'][-6:]:row for row in read(MASS)['objects']}
    roots=read(DEV/'实际建筑与母地形.json')['buildings']
    allkeys=list(roots)
    shapes=[shape(roots[k]['shape'])for k in allkeys]
    tree=sh.STRtree(shapes);field=au.PublicField()
    detailed={};strips=[]
    for r in table['statuses']:
        if r['decision']=='within_contact_band':continue
        k=r['part_id'][-6:]
        base,outline,segments=au.mass_rim(models[k])
        local=field.near(outline.buffer(2.5).bounds)
        rows=[];spans=[]
        for seg,(a,b)in enumerate(segments):
            delta=b[:2]-a[:2];length=np.linalg.norm(delta)
            if length<.0005:continue
            n=np.array([delta[1],-delta[0]])/length
            mid=(a[:2]+b[:2])*.5
            if outline.contains(Point(mid+.007*n)):n=-n
            if outline.contains(Point(mid+.007*n)):continue
            nstep=max(1,int(np.ceil(length/.12)))
            fractions=np.linspace(0.,1.,nstep+1)
            cnt=fractions.size
            p=a+(b-a)*fractions[:,None]
            query=p[:,None,:2]+DIST[None,:,None]*n
            z,own=local.hit(query.reshape(-1,2))
            z=z.reshape(cnt,-1);own=own.reshape(cnt,-1)
            gap=p[:,2,None]-z
            miss=~np.isfinite(z[:,3])
            scores=gap[:,3:7]
            geom_miss=miss&~np.isfinite(z[:,4])
            needs=(np.nan_to_num(gap[:,3],nan=0)>.029)|(np.nan_to_num(gap[:,4],nan=0)>.047)
            fields=np.array([3,4,2,5,1,6])
            ix=np.argmax(np.isfinite(z[:,fields]),axis=1)
            zmate=z[np.arange(cnt),fields[ix]]
            samples=np.where(needs|miss)[0]
            if not len(samples):continue
            nb=tree.query(LineString([a[:2],b[:2]]).buffer(2.4),predicate='intersects')
            adj=[allkeys[t]for t in nb if allkeys[t]!=k]
            rows.append(dict(idx=seg,start=a,end=b,normal=n,resolution=length/nstep,other_buildings=adj,
                evidence=[dict(i=int(ix),p=p[ix],z=[round(h,4)if np.isfinite(h)else None for h in z[ix]],source=
                [int(local.values[y,0])if y>=0 else None for y in own[ix]])for ix in samples],
                samples=int(len(samples)),absent=int(miss.sum()),absent_both=int(geom_miss.sum()),needing=int(np.count_nonzero(needs))))
            for front,back in zip(range(cnt-1),range(1,cnt)):
                if not (needs[front]or needs[back]):continue
                if not np.isfinite(zmate[front]+zmate[back]):continue
                sec=[]
                for ind in (front,back):
                    qs=[p[ind][2]]
                    for j in [2,3,4]:
                        if np.isfinite(z[ind,j]):
                            qs.append(z[ind,j])
                    zs=min(qs)
                    sec.append((p[ind],zs))
                if min(v for _,v in sec)<min(t[2]for t,_ in sec)-.003:
                    spans.append([*sec,n])
        total=sum(x['samples']for x in rows)
        both=sum(x['absent_both']for x in rows)
        detailed[k]=dict(issues=total,unknown_both=both,sections=rows,source_risk=r['hold_causes'],added=len(spans))
        if spans:strips.append(dict(k=k,segments=spans))
        print(k,total,'no grade outside',both,'strips',len(spans),'neighbours',set(y for x in rows for y in x['other_buildings']),flush=True)
    rec=dict(source_sha=table['terrain_source_sha256'],distances=DIST,checks=detailed,skirts=strips)
    write(TOES,rec)
if __name__=='__main__':examine()
