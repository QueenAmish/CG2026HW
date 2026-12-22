"""Run before geometry. Short paths to be surfaced only by the master scene."""
from reference import *
starts={
 54:(9.55,5.43,17.995,(-.04,'N',1.58,3,1.387,.313),[(18.232305,11.53874),(6.4,11.64),(-.04,9.43)]),
 55:(9.63,5.39,17.611,(-1.02,'N',1.47,3,1.304,.304),[(-17.55,9.73),(-7.44,9.73),(-1.02,9.11)]),
 56:(9.84,5.237,17.033,(-.70,'N',1.569,5,1.400,.304),[(-14.545,11.86),(-5.841,11.86),(-.70,10.32)]),
 57:(9.60,4.947,16.591,(.584,'N',1.49,2,1.363,.306),[(-45.72791,15.39051),(-37.02391,15.39049),(-31.88291,13.85048),(-25.18,16.041),(-14.635,15.33),(-11.96,10.435),(-3.53,9.41),(.584,8.32)]),
 58:(8.822,5.111,16.348,(-.93,'N',1.44,3,1.546,.298),[(-44.71,9.84),(-14.34,9.84),(-4.66,9.76),(-.93,9.38)])
}
def outline(n):
 s=Site(n);w,d,F,entry,points=starts[n]
 x,_,ew,ns,land,dep=entry;hw=ew/2+.34
 reach=land+(ns-1)*dep
 toe=[(u,d+reach,s.z(u,d+reach))for u in [x-hw,x,x+hw]]
 rise=(F-toe[1][2])/ns
 route=points+[(x,d+reach)]
 road=s.route(route)
 line=0.;mx=0
 for p,q in zip(road,road[1:]):
  distance=math.dist(q[:2],p[:2])
  mx=max(mx,abs(q[2]-p[2])/distance);line+=distance
 def wpt(p):return s.w(*p)
 result=dict(part_id=s.src['part_id'],school_number=s.school,source_sha=s.context['source_sha256'],road_xyz=wpt(road[0]),existing_ground_only_xyz=[wpt((u,v,s.z(u,v)))for u,v in route],
   supplied_public_path=False,supplied='只含紧贴建筑的门阶、平台及勒脚，未铺支路至起步点之间的短径。',entry_face='N',toe_left_center_right_xyz=[wpt(t)for t in toe],
   treads=[],threshold_xyz=wpt((x,d,F)),entry_clear_width_m=round(ew-.216,3),apron_width_m=2*hw)
 for j in range(ns):
  z=F-rise*(ns-1-j);hi=reach-j*dep;lo=hi-dep if j<ns-1 else 0
  result['treads'].append(dict(index=j+1,center_xyz=wpt((x,d+(lo+hi)*.5,z)),edge_xyz=[wpt((u,d+hi,z))for u in [x-hw,x,x+hw]],width_m=2*hw,depth_m=hi-lo,rise_m=rise))
 result['first_rise_range_m']=[min(toe[1][2]+rise-t[2]for t in toe),max(toe[1][2]+rise-t[2]for t in toe)]
 from shapely.geometry import LineString,shape
 line=LineString([wpt(p)[:2]for p in road])
 tree=np.load(R17/'全图推进/乔冠与场地过渡/现行实例树位.npz')['plants']
 import shapely as sh
 print(n,'road',s.rd[s.sample(*road[0][:2])[1]],'range',np.round(result['first_rise_range_m'],3),'floor delta',round(F-max(s.z(u,v)for u in [-w,w]for v in [-d,d]),3),'route m/mx/clear tree/building',round(line.length,2),round(mx,3),round(min(sh.distance(line,sh.points(tree[:,:2]))),2),min((round(line.distance(shape(g)),2),k)for k,g in s.context['footprints'].items()if k!=str(n)))
 print([np.round(q,3).tolist()for q in result['existing_ground_only_xyz']])
 if '--write'in sys.argv:
  file=s.home/'contacts_R172.json'
  assert not (s.home/'model.blend').exists()
  result['status']='定位预案，实体生成后以同文件更新'
  save(file,result)
if __name__=='__main__':
 import sys
 for n in starts:outline(n)

