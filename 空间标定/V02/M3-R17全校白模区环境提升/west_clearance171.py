"""The earlier 609 grove predates the walk seen along the high bank.
Re-plant displaced small plants on the nearest qualified soil with the original form, size and heading.
"""
from thresholds171 import *
from shapely.geometry import shape,LineString,mapping
from scipy.spatial import cKDTree
BELT=ROOT/'道路/西湖东北临水步道实景'
PATH=BELT/'西湖北岸步道与护岸限界.json'
MASK=BELT/'西湖北岸新近步面排草.geojson'
STAMP='81d5d25b467547bb79d6b2d390cb73bab063523c4162b31dd943e837d8bbd238'
PRINT=VER/'园西湖北岸通路林下避让.json'
def design():
    assert AFTER.name=='下沉梯回读' and digest(PATH)==STAMP
    assert digest(MASK)=='97dd98270a016a526bbf09fd29650ee21d06c3d0c5ba7fe5083421d2613403c6'
    set_mode(False)
    data=read(PATH)
    shape0=shape(data['hard_geometry'])
    ring=data['distances_and_avoidance']['shrub_placement_intersections']
    static=read(PLAN/'西湖植被机会.json')
    excluded=set(read(VER/'西湖补冠与沿岸避让.json')['excluded'])
    earlier=[r for r in static['entries']if r['id']not in excluded]
    active=[r for r in earlier if r['type']=='shrub']
    losers=sorted([r for r in active if shape0.distance(Point(r['xyz'][:2]))<r['radius'][0]+.085],key=lambda t:-t['radius'][0])
    allowed=set(p['id']for p in losers)
    assert not set(r['id']for r in ring)-allowed
    trees=[v['xyz'][:2] for v in earlier if v['type']=='tree']
    retained=[v['xyz'][:2]for v in active if v['id']not in allowed]
    mp=read(R09/'冻结空间索引.json')
    doors=[shape(m['geometry_local']).buffer(2.09 if m['osm_id']=='way/301319408'else 1.45)for m in mp['roads']
          if shape(m['geometry_local']).distance(shape0)<13. and shape(m['geometry_local']).geom_type=='LineString']
    banned=[shape0,Point(-480,-338).buffer(1.21)]
    for f in (ROOT/'道路/西湖桥头步路').glob('*.geojson'):
        banned.extend(shape(t['geometry']).buffer(.28) for t in read(f)['features'])
    banned.extend(doors);ref=sh.union_all(banned)
    x0,y0,x1,y1=shape0.bounds
    s=Ground((np.array([x0-11,y0-11]),np.array([x1+11,y1+11])))
    rng=np.random.default_rng(60910208)
    tx,ty=np.meshgrid(np.arange(x0-8,x1+8,.122),np.arange(y0-8,y1+8,.122))
    p=np.c_[tx.ravel(),ty.ravel()];p+=rng.normal(0,.035,p.shape)
    h,f=s.sample(p)
    keep=np.array([i>=0 and '土草'in probe.INDEXED['objects'][s.obj[i]]['slots'][s.mat[i]]for i in f])
    keep&=(h>12.72)&(h<13.92)&(np.linalg.norm(s.n[f,:2],axis=1)<.29)
    p=p[keep];h=h[keep];f=f[keep]
    same=np.asarray([probe.INDEXED['objects'][s.obj[k]]['key']for k in f])
    clearance=sh.distance(sh.points(p),ref)
    foot=cKDTree(trees).query(p)[0]
    gap=cKDTree(retained).query(p)[0]
    notes=[];status=[]
    phi=np.arange(12)*math.tau/12
    for r in losers:
        old=np.array(r['xyz'])
        dis=np.linalg.norm(p-old[:2],axis=1)
        span=r['radius'][0]
        candidates=(clearance>span+.091)&(foot>.84)&(gap>max(.79,span*.94))&(dis<7.5)&(abs(h-old[2])<.51)&(same==r['component'])
        live=np.flatnonzero(candidates)
        if not len(live):raise ValueError(('shrub fails reserve',r['id'],np.min(dis)))
        cost=dis+.43*abs(h-old[2])-.055*np.minimum(gap,1.62)+.12*abs(clearance-span-.21)
        for i in live[np.argsort(cost[live])]:
            root=p[i]+.17*np.c_[np.cos(phi),np.sin(phi)]
            z,ix=s.sample(root)
            if np.min(ix)<0 or max(abs(z-h[i]))>.062:continue
            if any('土草'not in probe.INDEXED['objects'][s.obj[j]]['slots'][s.mat[j]]for j in ix):continue
            new=[p[i,0],p[i,1],h[i]]
            notes.append(dict(id=r['id'],from_xyz=old,to_xyz=new,distance=float(dis[i]),soil=same[i],grade_delta_m=float(h[i]-old[2]),source_reach=span,
                edge_spare_m=float(clearance[i]-span),other_stems_m=float(gap[i]),woody_clearance_m=float(foot[i]),fixed=r['id']in [u['id']for u in ring]))
            gap=np.minimum(gap,np.linalg.norm(p-p[i],axis=1))
            break
        else:raise ValueError(('no basal soil',r['id']))
    moved={v['id']:v['to_xyz']for v in notes}
    contour=[shape0.distance(Point(moved.get(v['id'],v['xyz'])[:2]))-v['radius'][0]for v in active]
    assert min(contour)>.082
    rec=dict(passed=True,geometry=digest(PATH),plant_input=digest(PLAN/'西湖植被机会.json'),controls=notes,root_hits=len(ring),variants=len(notes),kept=len(active)-len(notes),
       minimum_crown_spare_m=min(contour),maximum_relocation_m=max(t['distance']for t in notes),source=probe.INDEXED['parent'],observed='实际步道和树冠层次来自同址图。逐株偏移为推定，保护旧干和完整通行宽。')
    write(PRINT,rec)
    print('moved',rec['root_hits'],len(notes),rec['kept'],min(contour),rec['maximum_relocation_m'])
if __name__=='__main__':design()
