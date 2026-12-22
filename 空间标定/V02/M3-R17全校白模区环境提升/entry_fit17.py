"""Unify individual public shoulders with existing building-side landings. Display derivation only."""
from entry_data17 import *
from scipy.interpolate import PchipInterpolator
from north_solve17 import parts
from shapely import affinity
from functools import lru_cache
from collections import Counter
from shapely.geometry import mapping,box
from scipy.spatial import cKDTree
STEP_FIT=DST/'调坡片.npz'
FIT_LOG=DST/'门前弧坡与平接.json'
def ease(t):
    a=np.clip(t,0.,1.)
    return a*a*(3.-2.*a)
PARAM={
 ('010',45):(-3.84,6.91,3.40,.170,'荷载台与主阶','R16.1 西缘支承 / 伍舜德图书馆'),
 ('037',158):(-3.16,1.49,1.28,.055,'B座圆端与侧门','R16.1 原侧门、门廊实体及脚点'),
 ('037',159):(-4.,1.33,1.25,.052,'B座南侧小阶','B 座下层门槛及反坡落差'),
 ('135',161):(-2.49,3.21,1.42,.014,'东侧低位平台','梁銶琚堂双跑阶与 R09 预留石板'),
 ('220',40):(-2.05,3.80,1.02,.021,'中门底板','中山楼中央宽阶及原接砖'),
 ('220',41):(-2.11,4.00,.98,.021,'北侧门坪','中山楼北侧支阶及原接砖'),
 ('220',42):(-2.08,3.99,1.03,.021,'南侧门坪','中山楼南侧支阶及原接砖'),
 ('220',46):(-2.18,2.73,1.04,.0,'北门踏步','北门下站及引道'),
 ('290',562):(-1.91,1.11,1.03,.026,'南侧住宿入口','春晖园外梯下口与独立旧步带')}
@lru_cache(maxsize=None)
def tables():
    out=[]
    for (b,i),(low,high,extra,allow,label,src) in PARAM.items():
        q=frame(b,i);c,n,t,w,dep,height=q
        a=np.array([[low,-w-extra],[high,-w-extra],[high,w+extra],[low,w+extra]])
        poly=Polygon(p(q,a[:,0],a[:,1]))
        out.append(dict(code='000'+b,b=b,idx=i,label=label,evidence=src,allow=allow,frame=q,extent=[low,high,extra],foot=poly))
    return out
def controls(it,xy,z0):
    b=it['b'];i=it['idx'];q=it['frame'];c,n,t,w,d,h=q
    s,u=sr(q,xy);low,high,extra=it['extent']
    z=z0.copy()
    include=(s>=low)&(s<=high)&(abs(u)<=w+extra)
    if not include.any():return z
    s=s[include];u=u[include];base=z0[include]
    a=ease((w+extra-abs(u))/(extra-.16))
    if b=='010':
        # The existing west corridor precision patch controls the datum of this library.
        # Reconstruct a flat landing before the lowest course while keeping both cheek walls seated.
        original,ix=ref().sample(xy[include])
        goal=h-.17+.083*np.clip(s,-1.85,4.)
        keep=np.isfinite(original)&(abs(original-goal)<.42)
        adjusted=np.where(keep,original,goal)
        alpha=ease((s-.36)/3.8)
        grade=(1.-alpha)*goal+alpha*adjusted
        k=ease((s-low)/1.82)*ease((high-s)/3.45)
    elif b=='037':
        total=(.39 if i==158 else .85)
        run=(2.61 if i==158 else 3.30)
        grade=h-.079+np.clip((-s-d+.032)/(run-d+.15),0.,1.)*total
        grade=np.minimum(base,grade)
        k=ease((s-low)/.55)*ease((high-s)/1.16)
    elif b=='290':
        # Recess the projecting walkway underneath the actual bottom landing.
        grade=h-.045+.008*np.minimum(s,0.)
        k=ease((s-low)/.78)*ease((high-s)/.89)
    else:
        # In 135 and 220 the first strip is a landing at grade (see signed stair_strip).
        # Keep this plane. Fit pavers and the support below them together.
        grade=h-it['allow']-.008-.01*np.maximum(s,0.)
        k=ease((s-low)/min(1.27,-low-d-.18))*ease((high-s)/(high-.28))
    z[include]=base+a*k*(grade-base)
    return z
def drape(xy,base,ops=None):
    z=base.copy()
    for it in ops if ops is not None else tables():
        z=controls(it,xy,z)
    return z
def triangulate(tri,source_idx,op):
    extent=op['foot'];old=sh.polygons(tri[:,:,:2])
    deltas=controls(op,tri.reshape(-1,3)[:,:2],tri[:,:,2].ravel())-tri[:,:,2].ravel()
    raw=sh.area(old)
    hot=sh.intersects(old,extent)&(raw>1.e-10)
    if not hot.any():return None
    candidate=tri[hot];selected=np.flatnonzero(hot)
    boxstrip=extent.buffer(.012,join_style='mitre')
    sub=old[selected]
    clipped,own=parts(sh.intersection(sub,boxstrip),selected)
    left,parent=parts(sh.difference(sub,boxstrip),selected)
    o=op['frame'];low,high,margin=op['extent'];span=o[3]+margin
    # Cut a grid aligned to the step rather than the cardinal axes. Include the exact step edge.
    dy=.177 if op['b']=='010'else .18
    dx=.115 if op['b']in ['290','037']else .188
    x=np.unique(np.r_[np.linspace(low-.08,high+.08,2+int((high-low)/dx)),[0.,-.01,-o[4],.08,.264]])
    y=np.unique(np.r_[np.linspace(-span-.08,span+.08,3+int(2*span/dy)),[-o[3],o[3]]])
    cells=[];px,py=np.meshgrid(x,y)
    corner=p(o,px,py)
    rectangles=np.stack([corner[:-1,:-1],corner[:-1,1:],corner[1:,1:],corner[1:,:-1]],2).reshape(-1,4,2)
    rr=sh.polygons(rectangles)
    e,v=sh.STRtree(rr).query(clipped,predicate='intersects')
    shards,piece=parts(sh.intersection(clipped[e],rr[v]),own[e])
    final,oo=parts(sh.constrained_delaunay_triangles(np.r_[left,shards]),np.r_[parent,piece])
    xy=sh.get_coordinates(final).reshape(-1,4,2)[:,:3,:]
    prev=tri[oo]
    norm=np.cross(prev[:,1]-prev[:,0],prev[:,2]-prev[:,0])
    z=prev[:,:1,2]-np.einsum('ijk,ik->ij',xy-prev[:,:1,:2],norm[:,:2])/norm[:,2,None]
    rz=controls(op,xy.reshape(-1,2),z.ravel()).reshape(-1,3)
    tri2=np.dstack([xy,rz]);a=projected(tri2);rev=a<0;tri2[rev]=tri2[rev][:,[0,2,1]]
    change=(rz-z).mean(1);area=abs(a)
    area_loss=float(raw[selected].sum()-area.sum());assert abs(area_loss)<.0005,(op['code'],op['idx'],area_loss)
    return dict(drop=source_idx[selected],pos=tri2,parent=source_idx[oo],xy_coverage_difference=area_loss,
          cut_m3=float(np.sum(-np.minimum(0.,change)*area)),fill_m3=float(np.sum(np.maximum(0.,change)*area)),
          max_cut=float(np.max(z-rz)),max_fill=float(np.max(rz-z)))
def compute():
    allobj,arr=source();changes=[];out={};checks=[];regions=[];summary={}
    # Cut the union of adjacent entrances once per tile. Adjacent slivers may share a source triangle,
    # so later cuts consume the actual result of the first cut rather than duplicating that source.
    for key,ob in allobj['objects'].items():
        token=ob['tag'];old=arr[token+'tri']
        tr=old.copy();idx=np.arange(len(old));history=[];retired=set()
        for op in tables():
            bb=op['foot'].bounds
            yes=np.where((tr[:,:,0].min(1)<bb[2])&(tr[:,:,0].max(1)>bb[0])&(tr[:,:,1].min(1)<bb[3])&(tr[:,:,1].max(1)>bb[1]))[0]
            if not len(yes):continue
            q=triangulate(tr[yes],yes,op)
            if not q:continue
            parent=idx[q['parent']]
            mask=np.ones(len(tr),bool);mask[q['drop']]=False
            for n in idx[~mask]:retired.add(int(n))
            tr=np.concatenate([tr[mask],q['pos']]);idx=np.r_[idx[mask],parent]
            history.append(dict(b=op['code'],i=op['idx'],**{k:v for k,v in q.items()if k not in ['drop','pos','parent']}))
        if not retired:changes.append(tr);continue
        cut=np.array(sorted(retired));new=np.isin(idx,cut)
        replacements=tr[new];src=idx[new]
        active=abs(projected(replacements))>2.e-9
        replacements=replacements[active];src=src[active]
        # Exactly represent each source triangle outside of the actual local patch.
        checksum=float(abs(projected(old[cut])).sum()-abs(projected(replacements)).sum())
        assert abs(checksum)<.0005
        out[token+'_replaced']=old[cut]
        out[token+'_indices']=arr[token+'poly'][cut]
        out[token+'_new']=replacements
        out[token+'_slot']=arr[token+'mat'][src]
        out[token+'_source_slot']=arr[token+'mat'][cut]
        summary[token]=dict(source=key,count=len(cut),replacement=len(src),matched_area_error=checksum,interventions=history)
        changes.append(tr)
    new_mesh=Mesh(np.concatenate(changes))
    for op in tables():
        b=op['b'];i=op['idx'];q=op['frame'];s,u=sr(q,np.array(op['foot'].exterior.coords))
        xx=np.linspace(-q[4]+.015,-.01,11);yy=np.linspace(-q[3]+.02,q[3]-.02,101)
        x,y=np.meshgrid(xx,yy);pt=p(q,x.ravel(),y.ravel())
        old=grid()[0].sample(pt)[0];after=new_mesh.sample(pt)[0]
        assert np.all(np.isfinite(after))
        checks.append(dict(part=op['code'],idx=i,label=op['label'],evidence=op['evidence'],projection=mapping(op['foot']),frame=q,
            height=q[-1],n=len(pt),before_covered=int(sum(old>q[-1]+.002)),after_covered=int(sum(after>q[-1]+.002)),exposure_min_max=[float(min(q[-1]-after)),float(max(q[-1]-after))]))
        print(b,i,checks[-1]['before_covered'],checks[-1]['after_covered'],np.array(checks[-1]['exposure_min_max']).round(4),flush=True)
    np.savez_compressed(STEP_FIT,**out)
    write(FIT_LOG,dict(source=allobj['source'],file=digest(STEP_FIT),tiles=summary,checks=checks,
           methods='按原踏面及外部平台确定局部轴，沿入口方向加密原面并以连续权重渐接。伍舜德东阶另对照 R16.1 西缘支承；下部支承与踏脚表面分开。'))
if __name__=='__main__':compute()
