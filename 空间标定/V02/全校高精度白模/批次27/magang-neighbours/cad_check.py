"""Read-only comparison in V01. No fitting to the 331 or 327 footprints.
python -B cad_check.py --extract reads the original local PDF. An installed
copy of that PDF is intentionally not required to inspect the output.
"""
from reference import *
import shapely as sh
from shapely.geometry import LineString,Polygon,Point,box,mapping,shape
from shapely.affinity import affine_transform
from PIL import Image,ImageDraw,ImageFont
import sys
DEST=HERE/'只读复核'
SRC=HERE.parents[2]/'九栋待验工作-20261203/私有取证-347348/逸仙路东侧原图.pdf'
SIG='7fe6d14e17e4d158d4d77a14d5a575f7378c5432b2cfa2e6dd6982bb74fc64f5'
CAL=HERE.parents[1]/'批次25/000050_旧二教实图复核R2/CAD原图量读.json'
URL='https://zwc.sysu.edu.cn/article/377'
ROAD=[25527,25533,25572,25580,25581,25582,25585,25586,25589,25590,25592,25593,25594,25595,25613,25614,25616,25617]
REDS={53:56571,54:56575,87:56597,112:56574,55:56572,56:56576}
def extract():
 import fitz
 assert sha(SRC)==SIG
 doc=fitz.open(SRC);page=doc[0];assert page.rotation==270
 d=page.get_drawings();data=read(CAL);tx,ty,a,b=data['coefficients_tx_ty_a_b']
 def world(p):
  x,y=p*page.rotation_matrix;u,v=(x-835)*12,(y-828)*12
  return [float(tx+a*u+b*v),float(ty+b*u-a*v)]
 controls=dict(source_sha256=SIG,source_url=URL,calibration_file_sha256=sha(CAL),
  controls=data['image_controls'],coefficients=[tx,ty,a,b],rms_m=data['RMS_m'],
  page_index=0,rotation=270,units='V01 local EPSG:32649 m',world_offset_m=[734809.838419,2556389.194633],
  formula='Rotate page 270 deg. u=(x-835)*12, v=(y-828)*12. E=tx+a*u+b*v. N=ty+b*u-a*v.')
 out={}
 for i in ROAD+list(REDS.values()):
  drawing=d[i];raw=[];coords=[]
  for j in drawing['items']:
   assert j[0]=='l',(i,j[0])
   p,q=world(j[1]),world(j[2])
   raw.append([list(j[1]),list(j[2])])
   if coords:assert math.dist(coords[-1],p)<.00001
   else:coords.append(p)
   coords.append(q)
  out[str(i)]=dict(rgb=list(drawing['color']),world_xy=coords,pdf_points=raw)
 save(HERE/'private'/'2021原始图元.json',dict(**controls,drawings=out))
 return controls,out
def transform(poly,center,axes):
 e,t=axes;return affine_transform(poly,[e[0],t[0],e[1],t[1],*center])
def baseline():
 rec=read(HERE/'private'/'2021原始图元.json');d=rec.pop('drawings')
 coords=lambda k:np.asarray(d[str(k)]['world_xy'])
 f=[];plans={};lines={}
 def add(kind,geom,**info):
  f.append(dict(type='Feature',geometry=mapping(geom),properties=dict(layer=kind,**info)))
 for n,k in REDS.items():
  p=coords(k);isopen=n in (55,56)
  geom=LineString(p)if isopen else Polygon(p)
  add('CAD_red_line'if not isopen else 'CAD_partial_red_line',geom,drawing=k,school=SCHOOL[n],part=f'{n:06d}',state='documented',projection='photo_estimated',raw_nodes=len(p))
  if isopen:continue
  assert geom.is_valid
  u=max((q for q in np.diff(p,axis=0) if abs(q[0])>abs(q[1])),key=np.linalg.norm);u=u*np.sign(u[0])/np.linalg.norm(u);v=np.array([-u[1],u[0]]);axes=np.array([u,v])
  uv=p@axes.T;c=(uv.min(0)+uv.max(0))*.5;ctr=c@axes
  md=read(root(n)/'model.json');origin=np.array(md['frame']['origin'])
  angle=np.degrees(np.arctan2(u[1],u[0]));me=np.array(md['frame']['axes'][0])
  plans[str(n)]=dict(school=SCHOOL[n],drawing=k,cad_center=ctr.tolist(),old_center=origin.tolist(),delta_center=(ctr-origin).tolist(),offset_m=float(np.linalg.norm(ctr-origin)),cad_x_angle_deg=float(angle),old_x_angle_deg=float(np.degrees(np.arctan2(me[1],me[0]))),cad_axes=axes.tolist(),local_xy=(uv-c).tolist(),world_xy=p.tolist(),cad_box_size_m=np.ptp(uv,axis=0).tolist(),area_m2=geom.area)
  add('original_frozen',sh.geometry.shape(read(root(n)/'campus_input.json')['frozen_plan']),school=SCHOOL[n],state='measured')
  add('origin_to_cad_centre',LineString([origin,ctr]),school=SCHOOL[n],state='photo_estimated')
 for k in ROAD:
  g=LineString(coords(k));lines[k]=g
  add('CAD_road_boundary',g,drawing=k,rgb=d[str(k)]['rgb'],state='documented',projection='photo_estimated')
 def pair(a,b,n=25):
  p,q=LineString(a),LineString(b)
  return np.asarray([[(loc.x,loc.y) for loc in [p.interpolate(u,normalized=True),q.interpolate(u,normalized=True)]]for u in np.linspace(0,1,n)])
 def centre(name,ids,pairs):
  width=np.linalg.norm(pairs[:,0,:]-pairs[:,1,:],axis=1)
  add('paired_edge_midline',LineString(pairs.mean(1)),name=name,drawings=ids,state='inferred',pair_min_m=float(width.min()),pair_max_m=float(width.max()),pair_median_m=float(np.median(width)))
 centre('北侧东西向道路', [25527,25533],pair(coords(25527)[::-1],coords(25533)))
 centre('331 入户支路',[25580,25581],pair(coords(25580)[2:],coords(25581)[3::-1]))
 centre('东西排间南北支路北段',[25582,25593],pair(coords(25582)[4:11],coords(25593)[5:11]))
 centre('东西排间南北支路南段',[25586,25595],pair(coords(25586)[6:8],coords(25595)[12:14]))
 centre('327 入户支路',[25582,25595],pair(coords(25582)[-2:],coords(25595)[1::-1]))
 centre('327 入户支路横段',[25582,25595],pair(coords(25582)[16:18],coords(25595)[7:5:-1]))
 centre('328 北侧东西向小路',[25572,25613],pair(coords(25572)[2:5],coords(25613)[:3]))
 centre('328 连接北排',[25572,25614],pair(coords(25572)[5:],coords(25614)[2:]))
 centre('328 北门短段',[25613,25614],pair(coords(25613)[-2:],coords(25614)[1::-1]))
 for n in [53,54,87,112]:
  data=read(root(n)/'contacts_R172.json')
  for j,row in enumerate(data.get('paths',[data])):
   add('model_approach_input',LineString([p[:2]for p in row['existing_ground_only_xyz']]),school=SCHOOL[n],state='inferred',face=row['entry_face'])
   add('model_door_threshold',Point(row['threshold_xyz'][:2]),school=SCHOOL[n],face=row['entry_face'],z_m=row['threshold_xyz'][2],state='inferred')
   if n in (53,54):
    ia,ib=(25580,25581)if n==53 else(25582,25595)
    ends=np.array([coords(ia)[-1],coords(ib)[0]]);mid=ends.mean(0)
    add('CAD_end_segment',LineString(ends),school=SCHOOL[n],drawings=[ia,ib],state='inferred')
    r=plans[str(n)]
    r['north_walk']=dict(ends=ends.tolist(),midpoint=mid.tolist(),end_gap_m=math.dist(*ends),old_threshold=row['threshold_xyz'],old_to_cad_end_delta_m=(mid-row['threshold_xyz'][:2]).tolist(),distance_m=math.dist(mid,row['threshold_xyz'][:2]))
    add('old_door_to_cad_end',LineString([row['threshold_xyz'][:2],mid]),school=SCHOOL[n],state='inferred')
    p=np.asarray(r['local_xy'])
    ids=[(1,2,3),(5,6,4)]if n==53 else[(12,13,14),(16,17,15)]
    r['south_projections']=proj=[]
    for side,(i,j,base)in zip(('SW','SE'),ids):
     a=p[i];b=p[j];x,X=sorted([a[0],b[0]]);depth=p[base,1]-(a[1]+b[1])*.5
     node=coords(REDS[n])
     proj.append(dict(side=side,vertex_indices=[i,j],x_min=x,x_max=X,mid_x=(x+X)/2,width_m=X-x,front_length_m=math.dist(a,b),depth_m=depth,centre_world=((node[i]+node[j])/2).tolist()))
     add('CAD_south_edge',LineString([node[i],node[j]]),school=SCHOOL[n],label=side,drawing=REDS[n],state='photo_estimated',width_m=X-x,depth_m=depth)
    north_ids=[(16,17),(14,15),(12,13),(10,11),(8,9)] if n==53 else [(9,10),(7,8),(5,6),(3,4),(1,2)]
    r['north_runs_west_to_east']=[dict(indices=[i,j],x_range=sorted([p[i,0],p[j,0]]),width_m=abs(p[i,0]-p[j,0]),ordinate_m=(p[i,1]+p[j,1])/2)for i,j in north_ids]
 rec.update(scope='红线平面仅能定位外挑，功能、构造和逐层开间另核。道路中线为边线弧长内插中点，转弯和交汇未接线。各楼落位均未改动。',plans=plans)
 return rec,f,add
def compare(rec,add):
 data=read(DEST/'既有实网局部量测.json');result={}
 for n in ('53','54'):
  p=rec['plans'][n];m=data[n];school=p['school'];o=np.array(m['frame']['origin']);axes=np.array(m['frame']['axes'])
  assert m['scene_sha256']==sha(root(int(n))/'scene.blend')
  samples=[u for u in m['walls'] if u['level']=='L1']
  west=min(t['x'][0]for t in samples);east=max(t['x'][1]for t in samples)
  south=min(t['surface_y']for t in samples);north=max(t['surface_y']for t in samples)
  body=transform(box(west,south,east,north),o,axes)
  add('B25_outer_wall_readback',body,school=school,state='measured')
  terraces=[];values=[]
  for row in sorted([u for u in m['balconies'] if u['level']=='L1'],key=lambda r:r['mid_x']):
   tr=Polygon(row['outline_world']);terraces.append(tr)
   add('B25_balcony_slab',tr,school=school,label=row['component_id'],state='measured')
   if row['side']=='N':continue
   entry=p['south_projections'][len(values)]
   at=np.mean(row['slab_world_front'],axis=0);there=np.array(entry['centre_world']);dif=there-at
   delta=dict(side=entry['side'],component_id=row['component_id'],cad_width_m=entry['width_m'],old_plate_width_m=row['slab_width'],delta_width_m=entry['width_m']-row['slab_width'],
    cad_depth_m=entry['depth_m'],old_plate_depth_m=row['projection'],delta_depth_m=entry['depth_m']-row['projection'],
    cad_x_m=entry['mid_x'],old_x_m=row['mid_x'],delta_local_x_m=entry['mid_x']-row['mid_x'],
    cad_front_xy=there.tolist(),old_front_xy=at.tolist(),delta_world_xy_m=dif.tolist(),displacement_m=float(np.linalg.norm(dif)))
   add('B25_to_CAD_front',LineString([at,there]),school=school,label=row['component_id'],state='photo_estimated')
   values.append(delta)
  cad=Polygon(p['world_xy']);model=sh.union_all([body,*terraces])
  back=sorted([u for u in m['balconies']if u['side']=='N' and u['level']=='L1'],key=lambda v:v['mid_x'])
  steps=[]
  for row in p['north_runs_west_to_east']:
   mid=np.mean(row['x_range']);filtered=[j for j in back if j['x'][0]<mid<j['x'][1]]
   old=north+max([0.]+[j['projection']for j in filtered])
   steps.append(dict(**row,old_outer_m=old,delta_local_y_m=row['ordinate_m']-old))
  result[n]=dict(part_id=m['part_id'],school=school,drawing=p['drawing'],scene_sha256=m['scene_sha256'],
    cad_reference_centre=p['cad_center'],B25_reference_centre=m['frame']['origin'],delta_centre_world=p['delta_center'],angular_delta_deg=p['cad_x_angle_deg']-p['old_x_angle_deg'],
    reference_axis_angle_deg=p['cad_x_angle_deg'],old_axis_angle_deg=p['old_x_angle_deg'],cad_total_width_m=p['cad_box_size_m'][0],
    old_wall_width_m=east-west,delta_width_m=p['cad_box_size_m'][0]-east+west,old_wall_depth_m=north-south,
    cad_area_m2=cad.area,old_wall_with_slab_area_m2=model.area,symmetric_difference_m2=cad.symmetric_difference(model).area,overlap_iou=cad.intersection(model).area/cad.union(model).area,
    south=values,north=steps,north_walk=p['north_walk'],old_apertures_m=samples,
    level_count=len(set(b['level']for b in m['balconies'])),actual_shelf_count=len(m['balconies']))
 save(DEST/'331与327旧网格差值.json',dict(sign='CAD − 批次25；局部差按各自原点和长边对齐，世界差不平移不旋转。',registration_rms_m=rec['rms_m'],source_sha256=SIG,comparisons=result))
 doc=['# 马岗顶 331、327 栋的施工图与原位网格','',
  '本次只读 2021 年图纸和批次 25 已保存的两座建筑。未改原楼、旧台账或公共面。图上红廓能说明平面进退，未标阳台功能、窗洞尺寸或楼层之间的变化。','',
  f'[总务部 2021 年逸仙路东侧原图]({URL}) 首张，页转角 270°。沿用旧二教复核的五点相似参数，控制点均方根误差 {rec["rms_m"]:.3f} m。原图指纹 `{SIG}`。私人原件及页内原始点留在工作站。','',
  '![V01 原位叠图](原位对照.png)','',
  '红为 2021 年图纸红线。蓝为已保存实体墙外线，棕为挑台结构板，紫为图纸道路边线。虚线是按对应边线等弧长比例取中点的支路参考，不代表路权或道路现状。外挑端中点的位移线保持 V01 原坐标。','',
  '差值统一用图纸减去已建值。外挑宽度沿各自楼长边量读，进深从相邻南墙退进段算起。局部中心差按各自建筑原点比较，原位偏移另列。路线原线与接路位置只作预审，没有直接套到总图。','']
 for n,v in result.items():
  a,b=v['delta_centre_world'];w=v['north_walk']
  doc.extend([f'## {v["school"]} 栋　图元 {v["drawing"]}','',
   f'标记为 1982、C4。图纸长向总宽 {v["cad_total_width_m"]:.3f} m，旧墙外宽 {v["old_wall_width_m"]:.3f} m。图纸包络中心相对旧楼原点的东、北分量为 {a:+.3f}、{b:+.3f} m。长轴从正东逆时针量起，图纸 {v["reference_axis_angle_deg"]:.2f}°，旧网格 {v["old_axis_angle_deg"]:.2f}°。旧外墙加挑板与红线平面的原位交并比为 {v["overlap_iou"]:.3f}。','',
   '| 南面外挑 | 图宽 / 旧板宽 m | 宽差 m | 图深 / 旧板深 m | 深差 m | 局部中心 x 差 m | 原位端中点差 E, N m |','|---|---:|---:|---:|---:|---:|---:|'])
  for item in v['south']:
   dx,dy=item['delta_world_xy_m'];label='西部'if item['side']=='SW'else'东部'
   doc.append(f'| {label} | {item["cad_width_m"]:.3f} / {item["old_plate_width_m"]:.3f} | {item["delta_width_m"]:+.3f} | {item["cad_depth_m"]:.3f} / {item["old_plate_depth_m"]:.3f} | {item["delta_depth_m"]:+.3f} | {item["delta_local_x_m"]:+.3f} | {dx:+.3f}, {dy:+.3f} |')
  widths='、'.join(f'{u["width_m"]:.3f}'for u in v['north']);heights='、'.join(f'{u["delta_local_y_m"]:+.3f}'for u in v['north'])
  doc.extend(['',f'北面从西到东五个外轮廓段投影宽依次为 {widths} m。五段中点对旧墙或旧挑板的局部北向差为 {heights} m。入户路边线端距 {w["end_gap_m"]:.3f} m，端中点到旧门槛中心相距 {w["distance_m"]:.3f} m，不能直接作为搬移实楼的控制量。','',
   ('旧楼南挑位于中段，图纸的外挑靠两个端头。建议复核南面通廊、分户关系及入口偏东的梯核。'if n=='53'else'南面两端都有外挑，中心和进深需另核。北面旧有两端工作阳台，而图纸两端最靠南，中部最靠北。不能据红线确定挑台用途或外封情况。'),''])
 doc.extend(['## 复算','',
  '禁脚本重开批次 25 的现场库，直接读出四层南北通长实墙，在各楼面上 1.343 m 取剖线再用横射线判定洞口。挑板取结构底面相对楼面 −0.144 m，排除滴水和栏片。几何量见 [既有实网局部量测](既有实网局部量测.json)。','',
  '图纸原点、控制点、投影与全部端点见 [图纸量读](331与327图纸量读.json)。[旧网格差值](331与327旧网格差值.json) 和 [红线及路网](2021原位红线和路网.geojson) 使用 V01 平移后的 EPSG:32649 米制坐标，GIS 读入时东、北分别加 734809.838419 和 2556389.194633 m。图纸接近右页边的 330、326 两栋按线段截断，不补合。',''])
 (DEST/'读图及差值.md').write_text('\n'.join(doc),encoding='utf8')
def draw(f):
 im=Image.new('RGB',(1800,1510),'#f7f6ef');canvas=ImageDraw.Draw(im)
 def txt(x,y,s,k=21,c='#183c47',anchor=None):canvas.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',k),fill=c,anchor=anchor)
 # Uniform XY scale. The outline extends beyond the left frame to include the 328 corner.
 def pt(p):return ((p[0]-308)*19.91+81,1338-(p[1]-205)*19.91)
 for x in range(310,390,10):
  u,v=pt([x,205]);canvas.line((u,130,u,1363),'#dee1d9',1);txt(u,1379,str(x),18,'#5c7374','mt')
 for y in range(210,270,10):
  u,v=pt([308,y]);canvas.line((80,v,1691,v),'#dee1d9',1);txt(63,v,str(y),18,'#5c7374','rm')
 stages=['CAD_road_boundary','paired_edge_midline','model_approach_input','B25_outer_wall_readback','B25_balcony_slab','CAD_red_line','CAD_partial_red_line','B25_to_CAD_front','CAD_end_segment']
 colours=['#9877b9','#997bb7','#679c90','#1f728e','#a66f2a','#ce4a36','#ce4a36','#785d39','#503892']
 clip=box(308,203.9,388.8,265.5)
 for i,layer in enumerate(stages):
  for row in f:
   props=row['properties']
   if props['layer']!=layer:continue
   g=shape(row['geometry'])
   if g.geom_type=='Polygon':g=g.exterior
   for part in sh.get_parts(g.intersection(clip)):
    if part.is_empty or part.length<.001:continue
    pts=[pt(p) for p in part.coords]
    if layer=='paired_edge_midline':
     for s in np.arange(0,part.length,.66):canvas.line([pt(part.interpolate(t).coords[0])for t in (s,s+.34)],colours[i],2)
    else:canvas.line(pts,colours[i],[3,2,3,5,6,5,4,3,7][i],joint='curve')
    if layer=='B25_to_CAD_front':
     for x,y in pts:canvas.ellipse((x-5,y-5,x+5,y+5),fill=colours[i])
 canvas.rectangle((0,0,1800,112),'#f7f6ef')
 txt(78,21,'马岗顶 331 与 327    图纸红线与旧网格',38)
 txt(80,78,'V01 原位米制     北向上     图纸五点配准 RMS 1.839 m     原始红线和道路边线均未吸附',21)
 for x,y,v in [(325,239,'332'),(355,242.3,'331'),(360,220.3,'327'),(330,211.4,'328'),(381,248,'330'),(384,224,'326')]:
  u,t=pt([x,y]);txt(u,t,v,34,'#183c47','mm')
 for i,(key,col)in enumerate([('施工图外线',colours[5]),('旧实墙',colours[3]),('旧挑板',colours[4]),('施工图路缘',colours[0]),('原有入户引线',colours[2]),('端中点位移',colours[7])]):
  x=82+i*240;canvas.line((x,1456,x+46,1456),col,6);txt(x+59,1455,key,21,anchor='lm')
 canvas.line((1550,1456,1749.1,1456),'#20363a',5)
 for x in [1550,1649.55,1749.1]:canvas.line((x,1446,x,1466),'#20363a',4)
 txt(1650,1430,'10 m',18,anchor='mm')
 im.save(DEST/'原位对照.png')
def main():
 DEST.mkdir(exist_ok=True)
 if '--extract' in sys.argv:extract()
 rec,f,add=baseline()
 if (DEST/'既有实网局部量测.json').exists():compare(rec,add)
 draw(f)
 save(DEST/'2021原位红线和路网.geojson',dict(type='FeatureCollection',reference=rec['units'],source=rec['source_url'],features=f))
 save(DEST/'331与327图纸量读.json',rec)
 print(len(f),'features',flush=True)
if __name__=='__main__':main()
