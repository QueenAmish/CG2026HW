"""CAD-derived layout plus the readback of the two actual road surfaces. Offsets are in building coordinates."""
from position import *
from survey import query,world,local,G,matidx,DIR,site,read_bodies
import numpy as np,shapely as sh,gzip
CAD=load('CAD原图量读.json')
WST=[(-30.12,-2.546),(-24.12,-3.53),(-18.324,-4.172),(-15.248,-7.643)]
EST=[(8.319,18.35),(8.627,12.788),(11.234,11.282),(12.069,10.823),(12.71,9.947),(12.787,7.834),(12.888,3.122),(12.854,-3.194)]
WAY={
 'W':WST+[(-13.694,-7.438),(-12.608,-5.537),(-11.859,-3.513),(-11.031,-2.814),(-10.383,-2.688),(-10.383,-1.686)],
 'E':EST+[(11.971,-3.674),(11.139,-3.105),(11.139,-1.939)],
 'S-W':WST+[(-14.064,-8.089),(-11.112,-11.956),(-7.404,CROSS),(-2.944,CROSS)],
 'S-E':[(24.532,-4.79),(21.376,-9.906),(17.713,-11.869),(13.15,-11.956),(9.148,-11.956),(6.512,CROSS),(2.653,CROSS)]}
WIDTHS={'W':(2.62,1.185),'E':(1.53,1.366),'S-W':(2.62,1.368),'S-E':(1.53,1.368)}
def ground(x,y):return float(query([[x,y]])[0][0])
def pin(x,y):return coord(x,y,ground(x,y))
def source_masses():
 items=read_bodies()
 return next(d for d in items if d['part_id']==ID['part_id'])
def surface_trees():
 p=DIR/'全图推进/乔冠与场地过渡/现行实例树位.npz'
 index=json.loads(p.with_suffix('.json').read_text(encoding='utf8'))
 assert index['environment_sha256']==SURFACE and index['data_sha256']==sha(p)
 with np.load(p)as f:
  arr=f['plants'];uv=local(arr[:,:2])
  ix=(uv[:,0]>-35)&(uv[:,0]<24)&(abs(uv[:,1])<24)
  return [dict(id=str(i),form=str(g),xyz=v[:3].tolist(),uv=u.tolist(),radius_m=float(v[3]),height_m=float(v[4]))for i,g,v,u in zip(f['id'][ix],f['form'][ix],arr[ix],uv[ix])]
def walkroute(k,vertices,trees):
 start,end=WIDTHS[k]
 d=STAIRS.get(k)
 toe=vertices[-1];z0=ground(*toe)
 if d:
  n=d['n'];width=d['clear'];display='west'if k=='W'else'east';orientation=1 if k=='E'else-1
  def edge(j,q):return [d['x']-q,d['lower']+(d['upper']-d['lower'])*min(j,n-1)/(n-1)]
  threshold=[orientation*X,d['door']]
  dat=[(d['x'],d['lower']+(d['upper']-d['lower'])*(j+.5)/(n-1))for j in range(n-1)]+[(d['x'],d['door'])]
 else:
  x,sign,n,width=GATES[k];display='south_west' if k=='S-W'else'south_east'
  def edge(j,q):return [x-sign*(abs(x)-G_WIDTH)*min(j,n)/n,CROSS-sign*q]
  threshold=[0,-YS]
  dat=[(x-sign*(abs(x)-G_WIDTH)*(j+.5)/n,CROSS)for j in range(n)]
 assert math.dist(edge(0,0),toe)<1.e-5
 rise=(FLOOR-z0)/n
 steps=[]
 for j,(u,v) in enumerate(dat):
  top=FLOOR-rise*(n-j-1)
  steps.append(dict(source_component=display+'.granite.%02d'%(j+1),top_z=top,center_xyz=coord(u,v,top),front_edge_xyz=[coord(*edge(j,q),top)for q in [width/2,0,-width/2]]))
 points=[]
 for a,b in zip(vertices,vertices[1:]):
  points+=np.linspace(a,b,max(2,math.ceil(math.dist(a,b)/.118)),endpoint=False).tolist()
 points.append(vertices[-1]);h,ii=query(points);assert np.isfinite(h).all()
 road=matidx(ii[0]);assert '路水'in road,road
 w3=np.c_[world(points),h];diff=np.diff(w3,axis=0);grades=abs(diff[:,2])/np.linalg.norm(diff[:,:2],axis=1)
 edge_zs=query([edge(0,q)for q in np.linspace(-width/2,width/2,51)])[0]
 first_rises=steps[0]['top_z']-edge_zs
 line=sh.LineString(vertices)
 other_ids=[p['id'] for p in trees if line.distance(sh.Point(p['uv']))<1.05]
 left=pin(*edge(0,end*.5));right=pin(*edge(0,-end*.5))
 vec=np.subtract(left[:2],right[:2])/end
 start_width=WIDTHS[k][0]
 return dict(id=k,code='000050',start_xyz=w3[0].tolist(),end_xyz=w3[-1].tolist(),start_width_m=start_width,end_width_m=end,left_width_m=[start_width*.5,end*.5],right_width_m=[start_width*.5,end*.5],
  left_vector_xy=vec.tolist(),left_edge_xyz=left,right_edge_xyz=right,threshold_xyz=coord(*threshold,FLOOR),
  source_component=steps[0]['source_component'],outer_top_xyz=coord(*toe,steps[0]['top_z']),
  polyline_xyz=[pin(*v)for v in vertices],centreline_ground_xyz=w3.tolist(),flight=steps,steps_count=n,first_rise_m=round(rise,7),entry_width_m=width,
  first_rise_range_m=[round(float(min(first_rises)),6),round(float(max(first_rises)),6)],peak_terrain_slope=round(float(max(grades)),5),total_route_m=line.length,
  tree_point_min_m=min(line.distance(sh.Point(p['uv']))for p in trees),tree_clusters=other_ids,
  start_material=road,public_paving='仅到梯脚，路线各段为公共面推定短径，不含新地坪。两条南侧路径只到本楼南接体，未推定进入336。')
def plan():
 trees=surface_trees();m=source_masses();areas=external_areas()
 print('min MAX')
 for k,p in areas.items():
  q=sh.Polygon(p);a,b,c,d=q.bounds
  grid=np.mgrid[a:c:.09,b:d:.09].reshape(2,-1).T;grid=grid[sh.intersects_xy(q,*grid.T)]
  z=query(grid)[0]
  print(k,q.area,round(float(z.min()),4),round(float(z.max()),4),round(float(FLOOR-z.max()),3))
 masks={k:sh.Polygon(p)for k,p in areas.items()}
 f=[]
 for k,xy0 in areas.items():
  props=dict(**ID,revision=REV,kind=k,scope='eaves_only'if k=='eaves'else'ground_footprint',evidence_state='inferred',area_m2=round(masks[k].area,5))
  f.append({'type':'Feature','properties':props,'geometry':{'type':'Polygon','coordinates':[[xy(*q)for q in xy0+[xy0[0]]]]}})
 total=sh.union_all([g for k,g in masks.items()if k!='eaves'])
 for t in trees:
  g=sh.Point(t['uv']);t.update(footprint_distance=total.distance(g),eave_distance=masks['eaves'].distance(g))
  if t['eave_distance']<1.3:print(t['id'],t['uv'],t['eave_distance'])
 d=dict(type='FeatureCollection',coordinate_convention=C['coordinates'],note='V01项目相对米坐标。主墙、南接体、东西阶及南接体左右侧阶均是独立多边形，檐口仅作投影用。',footprint_area_m2=total.area,features=f)
 write('原位有效占地.geojson',d)
 paths=[walkroute(k,v,trees)for k,v in WAY.items()]
 for v in paths:print(v['id'],v['start_xyz'],v['end_xyz'],v['threshold_xyz'],v['first_rise_range_m'],v['peak_terrain_slope'],v['tree_point_min_m'])
 ctr=dict(**ID,code='000050',scene='scene.blend',display_revision=REV,crs='V01 / EPSG:32649 / EGM2008 display, metre',
  origin_local_xyz=[OX,OY,FLOOR],azimuth_ccw_from_east_deg=math.degrees(ALPHA),ground_sha256=SURFACE,original_mesh_fingerprint=m['geometry_fingerprint'],paths=paths,
  cut_geojson=None,footprint_geojson='原位有效占地.geojson',widths='左右以沿最后一段前进方向划分。S-W 与 W 共享部分公共路径，去重后入图。无北侧门。')
 ctr['placement_sha256']=hashlib.sha256(json.dumps(ctr,sort_keys=True,ensure_ascii=False).encode('utf8')).hexdigest()
 write('contacts_R172.json',ctr)
 write('原位入口预核.json',dict(coords=C['coordinates'],trees=trees,placement_sha256=ctr['placement_sha256']))
if __name__=='__main__':plan()

