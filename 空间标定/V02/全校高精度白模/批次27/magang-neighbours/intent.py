"""Independent setting out of the three household sites. Coordinates in surveyed local frames."""
from reference import *
def ring(x,X,y,Y):return [(x,y),(X,y),(X,Y),(x,Y)]
def setting(num):
 if num==87:
  return dict(name='惠师礼屋',body=[(-7.55,-6.79),(7.15,-6.79),(7.15,7.345),(1.46,7.345),(1.46,5.965),(-7.13,5.965),(-7.55,5.27),(-11.04,5.27),(-11.04,-1.199),(-7.55,-1.199)],
   levels={'B1':16.435,'L1':19.113,'L2':22.658},eaves=[ring(-8.285,7.956,-7.589,8.08),ring(-11.512,-7.55,-1.681,5.802)],cut=ring(1.598,7.008,-6.648,7.203),
   stairs=[dict(key='N',door=[-.056,5.965],width=1.466,number=7,depth=.306,head=[-1.05,7.323],away=[-.824,.56658],landing=[(-1.865,5.965),(1.16,5.965),(1.16,7.862),(-.656,7.927),(-1.459,6.722)],approach=[(-4.57,17.807),(-4.12,11.334)]),
    dict(key='S',door=[-.319,-6.79],width=1.855,number=7,depth=.311,head=[-.319,-8.063],away=[0,-1],landing=ring(-1.419,.781,-8.063,-6.79),approach=[(-1.041,-14.281),(-.319,-11.733)])],
   W=7.15,D=7.345,T=.28,uid='WH',use='教学科研办公及小型研讨')
 if num==100:
  return dict(name='威林宾屋',body=[(-9.686,-4.416),(-6.687,-4.416),(-6.687,-5.36),(6.687,-5.36),(6.687,-4.416),(9.686,-4.416),(9.686,4.416),(6.687,4.416),(6.687,5.36),(-6.687,5.36),(-6.687,4.416),(-9.686,4.416)],
   levels={'B1':13.397,'L1':16.328,'L2':19.841},cut=[(-9.526,-4.256),(-6.527,-4.256),(-6.527,-5.20),(6.527,-5.20),(6.527,-4.256),(9.526,-4.256),(9.526,4.256),(6.527,4.256),(6.527,5.20),(-6.527,5.20),(-6.527,4.256),(-9.526,4.256)],
   eaves=[ring(-7.418,7.418,-6.161,6.161),ring(-10.276,-6.687,-5.17,5.17),ring(6.687,10.276,-5.17,5.17),ring(-2.48,1.336,5.34,8.023)],
   stairs=[dict(key='N',door=[-.611,5.36],width=1.627,number=10,depth=.329,head=[-2.337,6.743],away=[-1,0],landing=ring(-2.337,1.143,5.36,7.867),approach=[(-12.373,28.388),(-10.645,17.355),(-8.207,12.148),(-6.21,8.627),(-6.041,6.743)])],
   gallery=ring(1.143,9.126,4.416,7.182),W=9.686,D=5.36,T=.318,uid='WP',use='历史教学人员住宅展示')
 if num==112:
  return dict(name='马岗顶328栋教工住宅',body=[(-10.061,-3.218),(-6.72,-3.218),(-6.72,-4.714),(6.72,-4.714),(6.72,-3.218),(10.061,-3.218),(10.061,3.218),(6.72,3.218),(6.72,4.652),(-6.72,4.652),(-6.72,3.218),(-10.061,3.218)],
   levels={'L1':18.197,'L2':21.124,'L3':24.011,'L4':26.903,'R':29.788},cut=None,eaves=[[(-10.29,-3.456),(-6.956,-3.456),(-6.956,-4.949),(6.956,-4.949),(6.956,-3.456),(10.29,-3.456),(10.29,3.456),(6.956,3.456),(6.956,4.891),(-6.956,4.891),(-6.956,3.456),(-10.29,3.456)]],
   stairs=[dict(key='N',door=[-.036,4.652],width=1.784,number=3,depth=.313,head=[-.036,6.104],away=[0,1],landing=ring(-1.102,1.03,4.652,6.104),approach=[(.62,-31.512),(1.116,-22.562),(11.881,-15.916),(12.464,8.532),(7.224,11.639),(-.153,11.779)])],
   W=10.061,D=4.652,T=.243,uid='MG328',use='教工公寓')
def layout(d):
 a=np.array(d['away'],float);a/=np.linalg.norm(a);e=np.asarray([-a[1],a[0]])
 head=np.array(d['head']);reach=(d['number']-1)*d['depth']
 span=d['width']*.5
 P=lambda t,u:(head+t*a+u*e).tolist()
 toe=P(reach,0);end=[P(0,-span),P(0,span)]
 landing=d['landing']
 if d['key']=='N'and a[0]<-.2 and a[1]>.2:landing=landing[:3]+[end[0],end[1]]
 return a,e,P,reach,span,toe,landing
def outputs(n):
 import shapely as sh
 s=Site(n);info=setting(n);L1=info['levels']['L1'];target=s.home
 geo=[];variant=[];trees=np.load(R17/'全图推进/乔冠与场地过渡/现行实例树位.npz')['plants']
 def hull(k,coords,**props):
  poly=sh.Polygon([s.w(*p)for p in coords]);assert poly.is_valid,(k,coords)
  geo.append(dict(type='Feature',geometry=sh.geometry.mapping(poly),properties=dict(kind=k,code=f'{n:06}',school=s.school,**props)))
 hull('main',info['body'])
 if 'gallery'in info:
  g=sh.Polygon(info['gallery']).difference(sh.Polygon(info['body']))
  hull('flight',list(g.exterior.coords)[:-1],role='portico')
 for i,h in enumerate(info['eaves']):hull('eaves',h,segment=i)
 for d in info['stairs']:
  a,e,P,reach,span,toe,plat=layout(d)
  q=[P(0,-span),P(reach,-span),P(reach,span),P(0,span)]
  hull('flight',q,role=d['key']+'.steps');hull('flight',plat,role=d['key']+'.landing')
  xyz=lambda p:s.w(*p,s.z(*p))
  start=xyz(d['approach'][0])
  rise=(L1-s.z(*toe))/d['number']
  path=d['approach']+[toe]
  if n==87 and d['key']=='S':
   f=setting(112)['stairs'][0]['approach'];u=Site(112)
   path=[s.loc(*u.w(*p))for p in f]+[toe]
   start=xyz(path[0])
  run=s.route(path);g=s.rd[s.sample(*path[0])[1]]
  tree_gap=min(sh.distance(sh.points(trees[:,:2]),sh.LineString([s.w(*p)for p in path])))
  print(n,d['key'],'road',g,'toe',np.round(toe,2),'rise',round(rise,3),'edges',np.round([L1-rise*(d['number']-1)-s.z(*P(reach,v))for v in [-span,0,span]],3),'clear tree',round(tree_gap,3),'slope',round(max(abs(a[2]-b[2])/math.dist(a[:2],b[:2])for a,b in zip(run,run[1:])),3))
  widths=[];treads=[]
  for j in range(d['number']):
   r=reach-j*d['depth'];h=L1-rise*(d['number']-1-j)
   point=P(r-d['depth']*.5,0)if j<d['number']-1 else sh.Polygon(plat).centroid.coords[0]
   treads.append(dict(index=j+1,center_xyz=s.w(*point,h),edge_xyz=[s.w(*P(r,v),h)for v in [-span,0,span]],rise_m=rise,width_m=d['width']))
  variant.append(dict(id=d['key'],road_xyz=start,existing_ground_only_xyz=[xyz(p)for p in path],toe_left_center_right_xyz=[xyz(P(reach,v))for v in [-span,0,span]],threshold_xyz=s.w(*d['door'],L1),treads=treads,apron_width_m=d['width'],entry_face=d['key'],road_ok=bool(g)))
 save(target/'原位有效占地.geojson',dict(type='FeatureCollection',features=geo,coordinates='EPSG32649 V01 local m'))
 save(target/'contacts_R172.json',dict(**variant[0],paths=variant,part_id=s.src['part_id'],school_number=s.school,source_sha=s.context['source_sha256'],supplied_public_path=False,supplied='只附着地梯和本体廊，公面步道由全图装配。'))
 if info['cut']:
  hull('cut',info['cut'],source_component='B1.Plate',stop_z_m=round(info['levels']['B1']-.16,4),upper_z_m=L1-.17,reason='半地下层位于外墙芯内。母地形不变，单独显示裁地。',coordinates='V01 local metres EPSG:32649')
  save(target/'地下层墙芯裁地.geojson',dict(type='FeatureCollection',features=geo[-1:]))
if __name__=='__main__':
 for n in [87,100,112]:outputs(n)

def skeleton(n):
 p=setting(n)
 if n==87:
  c=(1.70,4.68,.82,4.591,2.263)
  rooms=[('B1','A','西侧档案分类','archive'),('B1','B','地理资料库','archive'),
   ('L1','E','地理研讨室','seminar'),('L1','W','工作室','study'),('L1','N','教师办公室','office'),('L1','A','西附房阅览','reading'),('L1','T','盥洗','bath'),
   ('L2','E','区域研究会商','seminar'),('L2','W','资料整编','study'),('L2','N','研究室','office'),('L2','T','盥洗','bath')]
  slabs={'B1':ring(1.46,7.15,-6.79,7.345),'L1':p['body'],'L2':p['body'][:7]}
  return c,rooms,slabs
 if n==100:
  c=(-1.662,1.431,-4.978,-.963,-3.332)
  # Entry vestibule along north, two ground-floor uses, a study at the west end.
  rooms=[('B1','W','家政储藏','archive'),('B1','E','修理间','work'),('B1','NW','炊事间','kitchen'),('B1','NE','洗衣房','laundry'),
   ('L1','W','西翼书房','study'),('L1','E','餐室','dining'),('L1','NW','客厅','lounge'),('L1','NE','阅报室','reading'),
   ('B1','Bath','淋浴和盥洗','bath'),('L2','W','西卧房','sleep'),('L2','E','东卧房','sleep'),('L2','NW','写作室','study'),('L2','NE','起居','lounge'),('L2','Bath','盥洗间','bath')]
  return c,rooms,{k:p['body']for k in p['levels']}
 c=(-1.52,1.448,-.325,3.095,.911)
 rooms=[(f'L{i}',k,t,u)for i in range(1,5)for k,t,u in [('WB','西卧','sleep'),('WK','西厨','kitchen'),('WL','西厅','lounge'),('WT','西卫','bath'),('EB','东卧','sleep'),('EK','东厨','kitchen'),('EL','东厅','lounge'),('ET','东卫','bath')]]
 return c,rooms,{k:p['body']for k in p['levels']}

