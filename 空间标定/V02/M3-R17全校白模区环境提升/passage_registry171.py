"""Current public approaches and first treads, against signed support geometry.
Keep the old level labels. Only the public approach is re-profiled and kept in the display route table.
"""
from thresholds171 import *
from scipy.spatial import cKDTree
import re,math
def to_axis(poly):
    return np.array(poly)
def live(code):
    v=np.load(DISC/(code+'补取实板.npz'))
    a=read(DISC/(code+'补取实板.json'))
    assert digest(DISC/(code+'补取实板.npz'))==a['cache_sha']and digest(LIBS/(code+'.blend'))==a['assembly']
    return {k:v[k]for k in v.files}
def paths():
    spec=read(PRE/'一教坡面与压边.json.gz')['axis']
    org=np.array(spec['toe'])
    def curve(t,offset):
        # Main approach stays south of the tactile end of the grade-return cap. 
        # The swing is entirely on the walking side and enters the proven central bicycle-free strip.
        u=-3.30*ease((t+1.79)/4.74)
        return org+t[:,None]*np.array(spec['s'])+(u+offset)[:,None]*np.array(spec['u'])
    old=np.array(next(q[2]for q in itinerary('000011')[3]if q[0]=='main-east-road-and-lobby'))
    a=old[0,:2];e=old[17,:2]-a;le=np.linalg.norm(e);e/=le
    def east(t,offset):
        return a+t[:,None]*e+offset*np.array([-e[1],e[0]])
    return dict(
       **{'000011':dict(curve=east,ts=np.linspace(0,le,913),height=9.04,source='main-east-road-and-lobby',width=1.5,
           support='伍沾德堂 · 逸仙路边到东侧门坪，按 N01 重开铺装调节高度',before=13.93,risers=9)},
       **{'000291':dict(curve=curve,ts=np.linspace(5.8,-5.385,671),height=18.06,source='yixian_west_forecourt_to_open_portico',width=1.40,
           support='一教 · 逸仙路西门实走方案，南偏绕过挡边，穿过原车位中央净空至西廊',before=-2.68,risers=6)})
class Top(Walk):
    def __init__(self,code,lines,ceiling):
        data=live(code)
        hard=Ground((lines.min((0,1))-1.,lines.max((0,1))+1.))
        cur=data['tri'].astype('d')
        keep=cur.max((1,2))>-3000
        n=np.cross(cur[:,1]-cur[:,0],cur[:,2]-cur[:,0])
        z=cur[:,:,2].mean(1)
        # Top and bottom surfaces from closed stone or slab bodies. Choose the highest under the reach plane.
        j=(np.abs(n[:,2])>.00001)&(z<ceiling)
        campus=np.array([probe.INDEXED['objects'][v]['key']for v in hard.obj])
        self.xyz=np.vstack([hard.xyz,cur[j]])
        self.names=np.concatenate([campus,data['names'][data['ids'][j]]])
        self.prepare()
        tree=data['obstacle'].astype('d')
        self.obstacle=np.empty((0,3,3))
        if len(tree):
            cand=tree.max((1,2))>-2000
            cond=(tree[:,:,2].max(1)>16.7)&(tree[:,:,2].min(1)<19.95)
            self.obstacle=tree[cond]
def sample(code,x):
    ts=x['ts']
    count=17
    lanes=np.stack([x['curve'](ts,shift)for shift in np.linspace(-.5*x['width'],.5*x['width'],count)])
    ground=Top(code,lanes,x['height'])
    h,i=ground.sample(lanes.reshape(-1,2));h=h.reshape(len(lanes),-1);i=i.reshape(h.shape)
    hits=ground.names[i]
    assert np.isfinite(h).all()and np.all(i>=0),('missing',np.where(i<0))
    change=np.diff(h,axis=1);large=change>.064
    bad=(abs(change)>.195)|(change<-.048)
    all_steps=[int(sum(t))for t in large]
    body_clearance=None
    if len(ground.obstacle):
        # Compare the actual parked cycles and rails, not a point at the cycle hub.
        trace=sh.Polygon(np.vstack([lanes[0],lanes[-1][::-1]]))
        proj=sh.polygons(ground.obstacle[:,:,:2])
        lo=ground.obstacle.min(1)[:,:2];hi=ground.obstacle.max(1)[:,:2]
        a,b,c,d=trace.bounds
        overlaps=(lo[:,0]<c+.4)&(lo[:,1]<d+.4)&(hi[:,0]>a-.4)&(hi[:,1]>b-.4)
        touching=sh.intersects(proj[overlaps],trace)
        body_clearance=dict(overlap=int(np.sum(touching)),observed_shapes=len(proj),within_40cm_bbox=int(sum(overlaps)))
    material=dict(Counter(hits[count//2].tolist()))
    center=count//2
    print('approx travel',code,all_steps,float(change.min()),float(change.max()),'miss',int(bad.sum()),body_clearance,material,flush=True)
    warnings=[]
    for u,v in np.column_stack(np.where(bad))[:7]:
        warnings.append([int(u),int(v),float(ts[v]),change[u,v],str(hits[u,v]),str(hits[u,v+1])])
    print('alerts',warnings[:4],flush=True)
    screen=bool(not bad.any()and min(all_steps)>=x['risers']and max(all_steps)==x['risers']and (not body_clearance or not body_clearance['overlap']))
    route=np.c_[lanes[center],h[center]]
    stations=np.c_[ts,h.min(0),h[center],h.max(0)]
    np.savez_compressed(DISC/(code+'实路点.npz'),xy=lanes,z=h,station=ts,names=hits)
    return dict(code=code,description=x['support'],source_path=x['source'],width_tested_m=x['width'],rows=count,locations=int(i.size),
        passed=screen,errors=warnings,step_counts=all_steps,peak_up_m=float(change.max()),peak_down_m=float(-change.min()),
        sampled_crossfall_max_range_m=float(np.max(np.ptp(h,axis=0))),minimum_step_free_error_m=float(np.max(abs(change[~large]))),
        centerline_support=material,known_accessories=body_clearance,world_path_local_xyz=route)
def legacy():
    source=read(VER/'格兰堂原路径与实模配准.json')
    assert source['capture_hash']==digest(LIBS/'000003.blend')
    data=live('000003')
    p=np.asarray([pt for q in source['routes']for pt in q['points']])
    g=Ground((p[:,:2].min(0)-2,p[:,:2].max(0)+2))
    a=data['tri'].astype('d');n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
    tree=sh.STRtree(sh.polygons(a[:,:,:2]));i,j=tree.query(sh.points(p[:,:2]),predicate='intersects')
    z=a[j,0,2]-((p[i,:2]-a[j,0,:2])*n[j,:2]).sum(1)/n[j,2]
    er=np.abs(g.sample(p[:,:2])[0]-p[:,2]);np.minimum.at(er,i,abs(z-p[i,2]))
    crossed,_=all_hit(g,p[:,:2],p[:,2])
    return dict(code='000003',routes=len(source['routes']),samples=len(p),physical_support_max_m=float(er.max()),covered=int(np.sum(crossed>.03)),
               passed=bool(np.max(er)<.03 and np.max(crossed)<.0301))
def main():
    assert AFTER.name in ['下沉梯回读','总装前通路复核']
    set_mode(False)
    a={k:sample(k,q)for k,q in paths().items()}
    old=legacy()
    print(old,flush=True)
    proof=read(VER/'历史路线对现有公共面筛查.json')
    outstanding=[r['code']for r in proof['groups'] if r['post_intrusion']]
    assert set(outstanding)==set(a)
    archive=proof['summary']
    result=dict(passed=old['passed']and all(t['passed']for t in a.values()),display_version=probe.INDEXED['parent'],
         grant=old,route_count=archive['routes']+old['routes'],original_sample_count=archive['points']+old['samples'],
         earlier_floor_screen=archive,updated_approaches=a,
         notes='旧线伍沾德堂五点和一教一点沿用单楼坐标时仍与现地坪冲突，按已接回的门坪与现行挡边重查。此结果只核查地面对通行的影响，不表示所有房间无障碍、开放或现况实测。')
    write(VER/'现行入口路线复读.json',result)
    assert result['passed']
if __name__=='__main__':main()
