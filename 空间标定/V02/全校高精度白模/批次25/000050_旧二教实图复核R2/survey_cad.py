"""Read CAD *vector* records on the source page, taking /Rotate 270 into account. PNGs are only orientation aids."""
from position import *
import numpy as np, math,gzip
ROOT=HERE.parents[2]
source=ROOT/'九栋待验工作-20261203/私有取证-347348/逸仙路东侧原图.pdf'
sites=ROOT/'M3-R17全校白模区环境提升/实景精修/台账/全校部件XY.json'
points={43:(265.407,1106.095),47:(375.569,312.844),39:(629.477,724.760),52:(712.196,551.983),42:(793.749,385.270)}
def transform():
 import shapely as sh
 geo={int(f['properties']['part_id'][-6:]):sh.geometry.shape(f['geometry'])for f in json.loads(sites.read_text(encoding='utf8'))['features']}
 mat=[];tgt=[]
 for n,(x,y) in points.items():
  u=(830+x/6.5-835)*12;v=(760+y/6.5-828)*12
  mat+=[[1,0,u,v],[0,1,-v,u]]
  tgt.extend(list(geo[n].centroid.coords[0]))
 tfm=np.linalg.lstsq(np.asarray(mat),np.array(tgt),rcond=None)[0]
 err=(np.asarray(mat)@tfm-np.array(tgt)).reshape(-1,2)
 return tfm,np.linalg.norm(err,axis=1)
def extract():
 import fitz
 assert sha(source)==load('撤回首版与改版依据.json')['sha256']
 doc=fitz.open(source);pg=doc[0];ds=pg.get_drawings();assert pg.rotation==270
 tfm,err=transform()
 center_x,center_y,a,b=tfm
 def conv(p):
  x,y=p*pg.rotation_matrix;u=(x-835)*12;v=(y-828)*12
  Xw=center_x+a*u+b*v;Yw=center_y+b*u-a*v
  return dict(page_xy=[x,y],raster_uv=[u,v],v01_xy=[Xw,Yw],local_xy=inv(Xw,Yw,FLOOR)[:2])
 def line(n):
  record=ds[n];pairs=[]
  for item in record['items']:
   if item[0]=='l':pairs.append([conv(item[1]),conv(item[2])])
   if item[0]=='qu':
    q=item[1];ps=[q.ul,q.ur,q.lr,q.ll]
    pairs+=[[conv(u),conv(v)]for u,v in zip(ps,ps[1:]+ps[:1])]
  return pairs
 def loop(n):
  pairs=line(n)
  return [x[0]for x in pairs]
 red=loop(56642);small=loop(56834)
 def measure(q):return round(float(math.dist(q[0]['v01_xy'],q[1]['v01_xy'])),4)
 body_sizes=[measure(q)for q in line(56642)]
 stair={}
 for k,indices in [('W',range(30917,30925)),('E',range(30907,30914))]:
  edges=[q for i in indices for q in line(i)]
  stair[k]=dict(records=list(indices),lines=edges,internal_lines=len(edges)-3,bar_length_mean_m=float(np.mean([measure(q)for q in edges[:-3]])),jamb_lengths_m=[measure(edges[-3]),measure(edges[-1])],north_end_open=True,arrow_visible=False,uphill='inferred south to north to landing')
 cols=[line(n)[0][0]for n in [35224,35225,35226,35227]]
 cal=dict(file_sha256=sha(source),url='https://zwc.sysu.edu.cn/article/377',sheet_index=0,rotation=pg.rotation,
  mapping='Rotate PDF to the displayed orientation, then u=12(x-835), v=12(y-828). X=tx+a*u+b*v, Y=ty+b*u-a*v; 1 sheet point is approximately 0.941 m.',coefficients_tx_ty_a_b=tfm.tolist(),registration_control_source='5 building centroids on the V01 chart and 5 manually read centroids on the 6.5 px/pt mapRef (offset 830,760) provided by part 045',image_controls=points,radial_residual_m=err.tolist(),RMS_m=float(np.sqrt(np.mean(err**2))),hall_record=56642,walls=red,wall_edges_m=body_sizes,stair=stair,link_record=56834,link=small,link_edges_m=[measure(q)for q in line(56834)],corner_centres=cols,
  site_note='B single-storey family on the road-construction base. The cyan 336 and green 1956 are associations on the source sheet; no asserted as-built number or construction date.',adoption='Align long body and short flight directions with the fixed north wall of 336. Closure moves by less than the map registration RMS at principal corners.')
 write('CAD原图量读.json',cal)
 print('tfm',tfm,'residual',err,'sz',body_sizes,'link',cal['link_edges_m'])
 print('local ext',np.round([x['local_xy']for x in red],3));print('posts',np.round([x['local_xy']for x in cols],3))
 return cal
if __name__=='__main__':extract()

