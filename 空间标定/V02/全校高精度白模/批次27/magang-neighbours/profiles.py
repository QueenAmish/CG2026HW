"""First party measured diagrams. No photography or raster underlay is redistributed."""
from reference import *
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import Polygon,LineString,box,shape
import shapely as sh
import functools
@functools.lru_cache(None)
def typeface(size):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
def figure(n):
 s=Site(n);h=s.home;md=read(h/'model.json');profile=read(h/'补地后全边与首级.json')
 initial=read(h/'原位有效占地.geojson')['features']
 cad=read(HERE/'只读复核/331与327图纸量读.json')['plans'].get(str(n))
 group=read(HERE/'组验/三栋与六邻楼同坐标回读.json')['approach']
 slope=profile['survey'];entry=profile['entrances']
 bg='#f8f7f2';ink='#183a45';muted='#587077';line='#cfd8d7';ochre='#ac7024';blue='#22567a';green='#087b64';red='#bd4338';violet='#8b5791'
 im=Image.new('RGB',(1800,1350),bg);d=ImageDraw.Draw(im)
 def label(x,y,t,sz=23,col=ink,anchor='lm'):d.text((x,y),t,font=typeface(sz),fill=col,anchor=anchor)
 def wire(p,c,w):d.line(p,c,w,joint='curve')
 label(68,62,f'{s.school}   {md["school_name"].replace("328栋","")}    /    轮廓与脚点',38)
 label(1732,63,'R17.2     B27     ·     V01  世界坐标     ·     m',23,muted,'rm')
 wire([(68,110),(1732,110)],ink,2)
 label(69,148,'平面位置',29)
 X,Y=s.o
 def xy(p):return 486+(p[0]-X)*27.1,531-(p[1]-Y)*27.1
 clip=box(X-15.25,Y-12.14,X+15.25,Y+12.14)
 for a in range(int(X-15)//5*5,int(X+16),5):
  u=xy([a,Y])[0]
  if 73<u<903:wire([(u,201),(u,864)],line,1);label(u,891,str(a),17,muted,'mm')
 for b in range(int(Y-12)//5*5,int(Y+13),5):
  v=xy([X,b])[1]
  if 200<v<860:wire([(73,v),(902,v)],line,1);label(64,v,str(b),17,muted,'rm')
 def plot(poly,color,w=3,fill=None):
  if fill:d.polygon([xy(p)for p in poly.exterior.coords],fill)
  g=poly.exterior if poly.geom_type=='Polygon'else poly
  for g1 in sh.get_parts(g.intersection(clip)):
   if not g1.is_empty and g1.length>0:wire([xy(p)for p in g1.coords],color,w)
 for p in initial:
  kind=p['properties']['kind']
  if kind=='main':plot(shape(p['geometry']),green,5,'#dce9df')
  if kind=='eaves':plot(shape(p['geometry']),'#899797',2)
  if kind=='flight':plot(shape(p['geometry']),blue,3,'#d5e3ed')
 plot(shape(md['source_outline']),ochre,4)
 if cad:plot(Polygon(cad['world_xy']),red,4)
 for k,v in group.items():
  if not k.startswith(f'{n:06d}'):continue
  plot(LineString(v['plan_xy']),blue,4)
 for path in read(h/'contacts_R172.json')['paths']:
  for p in path['treads']:wire([xy(c)for c in p['edge_xyz']],blue,2)
  u,v=xy(path['threshold_xyz']);d.ellipse((u-6,v-6,u+6,v+6),fill=blue)
 for row in slope['edges']:
  a,b=[np.asarray(t)for t in row['world_edge']];dv=b-a
  mid=(a+b)*.5+np.array([-dv[1],dv[0]])*(.483/np.linalg.norm(dv));u,v=xy(mid)
  label(u,v,str(row['index']),16,green,'mm')
 label(862,232,'N',23,ink,'mm');d.polygon([(862,257),(851,304),(862,297),(873,304)],ink)
 wire([(98,835),(233.5,835)],ink,5)
 for x in (98,233.5):wire([(x,828),(x,842)],ink,3)
 label(166,810,'5 m',17,ink,'mm')
 for j,(col,txt)in enumerate([(green,'模型墙脚'),(ochre,'冻结轮廓'),(blue,'台阶与引道'),('#899797','檐口'),(red,'2021 图元'if cad else'')]):
  if txt:
   u=72+j*166;wire([(u,939),(u+33,939)],col,5);label(u+43,939,txt,19)
 if not cad:label(738,939,'施工图东缘截断',17,red)
 label(964,148,'外沿与公共地形的竖向差',29)
 samples=[];old=[];distance=0.
 for row in slope['edges']:
  samples.extend([[distance+p[0],p[7]*1000]for p in row['middle_line_samples']])
  if profile.get('before'):
   old.extend([[distance+p[0],p[7]*1000]for p in profile['before']['edges'][row['index']]['middle_line_samples']])
  distance+=row['length_m']
 def chart(x,y,w,h,domain,limits,lines):
  lo,hi=limits;L,R=domain
  pt=lambda a,b:(x+(a-L)/(R-L)*w,y+h-(b-lo)/(hi-lo)*h)
  for t in np.linspace(lo,hi,5):
   v=pt(L,t)[1];wire([(x,v),(x+w,v)],line,1);label(x-13,v,str(round(t)),18,muted,'rm')
  for t in np.linspace(L,R,6):
   u=pt(t,lo)[0];wire([(u,y),(u,y+h)],line,1);label(u,y+h+23,str(round(t,1)),17,muted,'mm')
  for data,col,width in lines:
   if data:wire([pt(a,b)for a,b in data],col,width)
 label(965,202,'mm',17,muted)
 y=max(40,180 if old else 40)
 chart(1034,215,655,216,(0,distance),(0,y),[([(0,30),(distance,30)],violet,2),(old,red,3),(samples,green,4)])
 label(1687,491,'沿墙周长  /  m',18,muted,'rm')
 label(970,503,'核验限值 30 mm',19,violet)
 if old:label(1196,503,'红线为修订前构件叠加新坡',19,red)
 label(962,565,'铺装至首级踏面的横断面',29)
 label(968,616,'mm',17,muted)
 lines=[]
 for i,e in enumerate(entry):
  data=[(p['position']*100,p['rise_m']*1000)for p in e['points']]
  lines.append((data,blue if not i else ochre,4))
 chart(1034,631,655,183,(0,100),(100,180),lines)
 label(1690,867,'横向位置  /  %',18,muted,'rm')
 for i,e in enumerate(entry):
  low,high=e['first_rise_m']
  label(966,900+i*34,f'{"北"if e["entry"]=="N"else"南"}入口   {e["width"]:.3f} m 宽      首级高差  {low*1000:.1f} 至 {high*1000:.1f} mm',21,blue if not i else ochre)
 wire([(68,976),(1732,976)],ink,2)
 label(69,1020,'回读范围',28)
 label(69,1075,f'墙脚全长 {distance:.3f} m，共 {len(slope["edges"])} 段。在外沿 5、44 和 83 mm 处测量，共 {slope["station_count"]:,} 点。上图取中列，统计取全部。',23)
 label(69,1122,f'表面差最大 {slope["max_abs_m"]*1000:.2f} mm。最小落地埋深 {slope["min_embed_m"]*1000:.2f} mm。首级宽向共 19 列，在踏鼻外 12 mm 处量取铺装或地面。',23)
 if cad:note=f'施工图元 {cad["drawing"]} 保留原始配准位置。与原点的差值为东 {cad["delta_center"][0]:+.3f} m、北 {cad["delta_center"][1]:+.3f} m，五点配准 RMS 为 1.839 m。'
 else:note='总务部施工图在邻栋处截断，329 栋据 V01 及历史影像推定。红色曲线对照同一新地形上原构件的偏差。'
 label(69,1172,note,22)
 label(69,1237,'工程一致性检查。V01 为 EPSG:32649 平移坐标，Z 采用项目 EGM2008 显示口径。高度与用途需实地复核。',21,muted)
 label(69,1295,'scene.blend    '+profile['scene_sha256'],19,muted)
 im.save(h/'轮廓与坡脚.png')
if __name__=='__main__':
 for n in [87,100,112]:figure(n)
