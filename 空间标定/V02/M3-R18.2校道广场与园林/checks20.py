from top20 import *
def check():
 assert digest(CAMPUS)==META['master']==LOCK['master']
 check=read(QA19/'重开/0.json')
 assert check['passed']and check['sha256']==LOCK['master']and len(check['mapped_by_code'])==115
 assert all(digest(BASE0/r['file'])==r['sha']for r in F)
 # Screen outer apron intersections on all 165 at-grade ways separately from the checks on the bridge, passages and plaza.
 b=np.load(QA19/'道路采样.npz')
 xy=b['xy'];new=allhits(xy.reshape(-1,2)).reshape(-1,3,6)
 x,y=xy[:,1].T
 mask=sh.contains_xy(BOUND.buffer(-.002),x,y)
 report=collections.Counter(F[int(a)]['key'].split('/')[0] for a in new[np.isfinite(new[:,1,1]),1,1])
 assert not np.any(mask&~np.isfinite(new[:,1,0]))
 pts=read(QA19/'成品实面交接.json')['pending']
 notsteps=[v for v in pts if v['osm_id']!='way/301016488']
 for d in notsteps:
    p=np.array(d['xy']);match=np.argmin(np.linalg.norm(xy[:,1]-p,axis=1))
    hit=new[match]
    d['hit']=[dict(z=round(a[0],4),key=F[int(a[1])]['key'],slot=F[int(a[1])]['slots'][int(a[3])],slope=a[5])if np.isfinite(a[0])else None for a in hit]
    d['on_endpoint']=shape(next(z['geometry_local']for z in GIS['roads']if z['osm_id']==d['osm_id'])).boundary.distance(Point(p))<.002
    d['support']='三线有承托'if np.isfinite(hit).all() else '侧线缺测'
    d['photo_state']='unverified_terminal'if d['on_endpoint']else'unverified_interface'
    d['note']='保留登记线位，不按未知去向延路'
 np.savez_compressed(TMP/'stations.npz',xy=xy,hit=new,route=b['id'])
 write(QC/'原位预审.json',dict(stage=META['master'],terrain='V01 EPSG:32649 / H0=0 display only',immutable_assets=check['libraries'],objects_tested=len(F),before_shoulder=report,inside_no_support=int(np.sum(mask&~np.isfinite(new[:,1,0]))),junctions=notsteps,road_total=len(set(b['id'])),crosssections=len(new),open_zones=[r['osm_id'] for r in GIS['roads'] if r['name']and '广场'in r['name']],evidence='实拍、项目留存影像与现有工程回读分列。原审批不变。'))
 print(report,len(notsteps),flush=True)
if __name__=='__main__':check()
