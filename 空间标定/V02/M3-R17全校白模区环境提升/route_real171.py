"""Check the old walking records against every returned, saved public face in the clear height band.
Keep stale approach geometry distinct from current accessible paths. Neither scanning nor rerouting amends the source.
"""
from floor_after171 import *
from collections import Counter,defaultdict
from functools import lru_cache
from scipy.spatial import cKDTree
SOURCE=read(INDEX)['detailed']
DISC=TEMP/'全路坐标'
DISC.mkdir(exist_ok=True)
RK=VER/'路点逐栋'
RK.mkdir(exist_ok=True)
def itinerary(b):
    r=next(v for v in SOURCE if v['part_id'].endswith(b))
    if not r.get('manifest'):return None
    src=V02.parents[1]/r['manifest']
    data=read(src)
    info=[(q['id'],q.get('level',''),q['points'])for q in data.get('paths',[])]
    pts=np.array([v for k,f,seq in info for v in seq],dtype=float)
    code=np.repeat(np.arange(len(info)),[len(seq)for k,f,seq in info])
    return r,str(r['manifest']),digest(src),info,pts,code
def all_hit(g,xy,starts,high=1.83):
    i,j=g.space.query(sh.points(xy),predicate='intersects')
    start=g.xyz[j,0]
    ht=start[:,2]-((xy[i]-start[:,:2])*g.n[j,:2]).sum(1)
    diff=ht-starts[i]
    check=(diff>.03000001)&(diff<high)
    j=j[check];i=i[check];diff=diff[check]
    d=np.zeros(len(xy));hit=np.full(len(xy),-1,'i')
    np.maximum.at(d,i,diff)
    choose=d[i]<=diff+1.e-8;hit[i[choose]]=j[choose]
    return d,hit
def plaque(b,pts):
    meta,t,ids,fixtures,kinds,n,z,hz,levels=components(b)
    mask=(abs(n[:,2])>.0001)&np.isin(kinds,['slab','step','bearing','door'])
    pp=t[mask]
    vv=n[mask];vv/=vv[:,2:3]
    i,j=sh.STRtree(sh.polygons(pp[:,:,:2])).query(sh.points(pts[:,:2]),predicate='intersects')
    start=pp[j,0]
    ht=start[:,2]-((pts[i,:2]-start[:,:2])*vv[j,:2]).sum(1)
    diff=ht-pts[i,2]
    valid=(diff>-.04)&(diff<.04)
    support=np.zeros(len(pts),bool);support[i[valid]]=True
    who=np.full(len(pts),-1,'i');who[i[valid]]=ids[mask][j[valid]]
    names=np.array([m['id']for m in meta['parts']]+[''])
    return support,names[who]
def review(k,raw=False):
    state=itinerary(k)
    if not state:return
    plan,src,stamp,info,pts,code=state
    lo=pts[:,:2].min(0)-.8;hi=pts[:,:2].max(0)+.8
    s=Ground((lo,hi))
    upper,index=s.sample(pts[:,:2]);motion,owner=all_hit(s,pts[:,:2],pts[:,2])
    keys=[u['key']for u in probe.INDEXED['objects']]
    m=motion>.03
    if raw:
        np.savez_compressed(DISC/(k+'原路点.npz'),motion=motion,up=upper)
        return
    valid,names=plaque(k,pts)
    q=np.load(DISC/(k+'原路点.npz'));m0=q['motion']>.03
    impacts=np.flatnonzero(m)
    risk=[]
    for i in impacts:
        hit=owner[i];desc=keys[s.obj[hit]]
        risk.append([int(i),int(code[i]),info[code[i]][0],info[code[i]][1],*pts[i],motion[i],desc, int(s.code[hit]),bool(valid[i]),str(names[i]),bool(m0[i])])
    np.savez_compressed(DISC/(k+'合并路点.npz'),xyz=pts,seq=code,motion=motion,up=upper,valid=valid)
    top=(abs(upper-pts[:,2])<.04)
    rec=dict(code=k,name=plan['name'],source=src,sha256=stamp,ground=probe.INDEXED['parent'],before=INDEXED['parent'],
        routes=len(info),points=len(pts),held_by_published_slab_or_tread=int(sum(valid)),held_by_public_or_slab=int(sum(top|valid)),
        pre_intrusion=int(m0.sum()),post_intrusion=int(m.sum()),removed=int(sum(m0&~m)),new=int(sum(m&~m0)),
        active_slab_intrusion=int(sum(m&valid)),new_slab_intrusion=int(sum(m&~m0&valid)),
        exposed_to_clearance=int(sum(motion>.15)),fields=['point_index','route','route_key','level','x','y','base','height_over_base_m','public_owner','surface_code','supported_by_current_slab_or_tread','component','also_before_correction'],details=risk)
    write(RK/(k+'.json'),rec)
    if len(risk):print(k,plan['name'],len(pts),m0.sum(),len(risk),int(sum(m&valid)),int(sum(m&~m0)),flush=True)
def summary():
    items=[read(q)for q in sorted(RK.glob('??????.json'))]
    keys=['routes','points','pre_intrusion','post_intrusion','removed','new','active_slab_intrusion','new_slab_intrusion','exposed_to_clearance','held_by_published_slab_or_tread','held_by_public_or_slab']
    total={k:sum(v[k]for v in items)for k in keys}
    print('matrix',len(items),total,flush=True)
    write(VER/'历史路线对现有公共面筛查.json',dict(summary=total,buildings=len(items),excluded=['000003'],groups=[{k:v[k]for k in ['code','name',*keys]}for v in items],
         current=read(AFTER/'场地索引.json')['parent'],criterion='回看既有分栋路线原坐标。脚面以上0.03至1.83米的任一原生实面进入候选，保留当年旧台阶的记录。建筑外单栋独立地表已换全校场地，筛点不能直接计为阻断。只核录入点，通行净宽及两点间需另判。'))
def main(args):
    cases=[r['part_id'][-6:]for r in SOURCE if r.get('manifest')]
    requested=[u for u in args if u in cases]or cases
    if 'old'in args:
        for b in requested:review(b,True)
    if 'live'in args:
        set_mode(False)
        for b in requested:review(b,False)
        summary()
if __name__=='__main__':main(sys.argv[1:])
