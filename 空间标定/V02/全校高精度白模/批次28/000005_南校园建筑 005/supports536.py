"""Reconnect individual solids inside furniture, joinery and rail objects from saved mesh data."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.dont_write_bytecode=True
from inspect536 import *

def islands(m):
    # Treat watertight shells as separate solids. Adjacent vertex-number ranges alone
    # are not enough to identify the disconnected turnings or cap rings.
    vv,ff=m
    ids=list(range(len(vv)))
    def root(i):
        while ids[i]!=i:
            ids[i]=ids[ids[i]]
            i=ids[i]
        return i
    for a,b,c in ff.tolist():
        r=root(a)
        ids[root(b)]=ids[root(c)]=r
    by=defaultdict(list)
    for i in range(len(vv)):by[root(i)].append(i)
    faces=defaultdict(list)
    for a,b,c in ff.tolist():faces[root(a)].append((a,b,c))
    for u,ix in by.items():
        lookup={v:i for i,v in enumerate(ix)}
        ft=np.array([[lookup[j] for j in face] for face in faces[u]],dtype=int)
        yield vv[ix],ft
def run():
    d,stamp=read_all('model.blend')
    oc={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
    conn=read('保存版构件接合.json')
    assert stamp['sha256']==conn['white_sha256']
    touch=conn['contacts']; tol=.0012
    flags={};stats={};ext={}
    def near(m,n,ts,tn):
        if ts.overlap(tn):return True
        if len(n[0])<len(m[0]):m,n,ts,tn=n,m,tn,ts
        return any(tn.find_nearest(p,tol)[0]is not None for p in m[0]) or (
            len(n[0])<768 and any(ts.find_nearest(p,tol)[0]is not None for p in n[0]))
    for key,mesh in d.items():
        o=oc[key]
        if o['role']not in ('furniture','equipment','window','door','rail','truss','chimney','stair','equipment_roof','roof_ridge','trim','eave'):continue
        solids=list(islands(mesh));n=len(solids)
        lo=np.array([a[0].min(0)for a in solids]);hi=np.array([a[0].max(0)for a in solids])
        trees=[index([m],.00005)for m in solids]
        links=[set()for _ in solids];seed=set()
        for i,s in enumerate(solids):
            for j in np.where(((lo[:i]<=hi[i]+tol)&(hi[:i]>=lo[i]-tol)).all(1))[0]:
                if near(s,solids[j],trees[i],trees[j]):links[i].add(int(j));links[j].add(i)
        for name in touch[key]:
            if name not in ext:ext[name]=(index([d[name]],.00005),d[name][0].min(0),d[name][0].max(0))
            tree,min0,max0=ext[name]
            for i in np.where(((lo<=max0+tol)&(hi>=min0-tol)).all(1))[0]:
                if i not in seed and near(solids[i],d[name],trees[i],tree):seed.add(int(i))
        while True:
            more=seed.union(*(links[i]for i in seed))
            if len(more)==len(seed):break
            seed=more
        stats[key]=n
        lost=sorted(set(range(n))-seed)
        if lost:
            flags[key]=[dict(solid=i,bounds_local_m=[lo[i].round(5).tolist(),hi[i].round(5).tolist()])for i in lost]
            print('loose',key,len(lost),flags[key][:2],flush=True)
    report('细件落座检查.json',dict(white_sha256=stamp['sha256'],tolerance_m=tol,
        note='独立重开逐联通壳检查家具、设施、门窗、栏杆、构架、烟囱、楼梯与屋脊。要求每片壳沿同件内接触链连接其他实体。检验几何接触，不代表受力验算。',
        components=len(stats),shells=sum(stats.values()),detached=flags,shells_per_component=stats))
    print('checked solids',sum(stats.values()),'flags',len(flags),flush=True)
if __name__=='__main__':run()
