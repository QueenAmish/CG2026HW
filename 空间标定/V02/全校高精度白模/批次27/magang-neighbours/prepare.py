"""Superpose individual evidence and cut only the diagnostic extract at the true underground wall core."""
from intent import *
import shapely as sh
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import Polygon
records=[
 ('MAP','documented','https://math.sysu.edu.cn/sites/default/files/2024-12/China%20Southeastern%20AG%20Symposium_Conference%20Handbook.pdf#page=10','2024年10月校图。北排332、331、330、329由西向东，南一排328、327、326、325。'),
 ('CAD','documented','https://zwc.sysu.edu.cn/article/377','2021年逸仙路东侧围蔽图，北上。332标1924，F2中、F3东、F西。328标1982、C4。右缘在330截断，不据它改画329。'),
 ('ALBUM','documented','https://www.sysu.edu.cn/news/info/1961/246961.htm','校方《红楼谱之二》。第19幅惠师礼屋，旧49号，1924–1925。第9幅威林宾屋，旧54号，1914。题注年份表示建成时期，原片拍摄日待核。'),
 ('A21','photo_estimated','https://www.bilibili.com/video/BV1Y3411i7wY/?t=341','2021 05:41–05:43西南向东北，松涛园与泳池之间。以树冠围合、成组屋脊和相邻屋顶相对位置对齐。'),
 ('B21','photo_estimated','https://www.bilibili.com/video/BV1Y3411i7wY/?t=432','07:12 松涛园向南。画面右为西，惠师礼屋在前右树下，328为后右，329在左前方可见北坡浅突。不可由此计数树下窗。'),
 ('STAFF','documented','https://inc.sysu.edu.cn/node/97?page=35','网络与信息中心2021年4月23日通知单列328为教工楼。'),
 ('RES','documented','https://cse.sysu.edu.cn/article/1352','马岗顶有教职工家属居住，仅作普通住宅用途参照。'),
 ('DEPT','documented','https://gp.sysu.edu.cn/article/4318','地理科学与规划学院2024年返校活动指引列332栋。活动与院系使用有据，房间分配待核。'),
 ('REPAIR','documented','https://zwc.sysu.edu.cn/article/811','总务部公告确认332为惠师礼屋，修缮计划期2025-11-05至2026-01-03，竣工日及修后形制未确认。'),
 ('ORTHO','photo_estimated','','Esri z19及卫星z20同点，两图源成像日不详，按V01转EPSG:3857重叠定位。'),
 ('R17','measured','','R17.1禁脚本重开场地索引和不可修改母地，测量仅指数字工程。'),
 ('DES','inferred','','门位、梯向、室内尺寸、用途细分、家具和设备均以使用设计推定，未采集住户私人信息。')]
des={
87:['位于331以西、328以北。2021总图与2024校图互证。采用2024教学科研使用示意，外观以校史实照及修缮前轮廓建立。','南面取校史照片转角右段为候选，照片可辨上下两个大开口、二层弧顶、窄侧窗、两扇一层拱窗、下部低窗、过梁水平带。东侧F3解释为同檐下的半地下与两个主层。西面取照片左段的转折屏廊，单层西附屋按CAD。北侧按总图转梯与东翼后出，南侧另有短阶标记。现状省级文物修缮后的构造未证实。','四坡覆瓦，转角斜脊，主脊、檐檩、椽头、两座歇顶小气楼和西部较低接檐。照片方向按CAD的东端低层窗、左翼退段推定。','北转梯进中廊，南侧可经屏廊入厅。楼梯设在东翼，东翼下层为推定资料空间，两个主层容纳研讨、办公室和阅览。'],
100:['处于330东侧、325北面，松涛园东南。校图与旧54号住宅记载对上。按1914年建成后教职工住宅的历史用途展示。','校史实照可辨主部、低翼、两端烟囱、居中的木支架山花门廊、面向照片左侧有栏露台、两层砖券窗和半地下室方窗。以同址卫星北坡两处突窗推定照片朝北。北侧按长露台和错列窗组，西端开高窗和低翼，东端延伸附门，南面按同栋层带与室内采光补全。','长主脊、大瓦坡、北向两组四格老虎窗与双端烟囱。两翼檐口低于中央，屋面开口、山墙轮廓和两坡交接按可见关系。无可证使用阁层。','主门在北，西侧高坡转入廊下，南半折返楼梯串联半地下、主层和卧层。坡地遮住地下层南侧，上层开口及家具为推定。'],
112:['在332以南、327以西。2021图与校方楼网通知均明确，标记1982和C4。采用2021–2024教工住宅展示。','总图显示南北中段凸出、东西尽端退回，两端及窄接面独立开窗。07:12后右为树遮下的短灰顶和侧墙层带。北侧有支路，循中部梯核进门。南面中央突出段分户，短墙卧室双侧采光。窗列、栏片和砖材为用途推定。','按树间灰面及卫星屋顶轮廓作压顶平屋面，保留独立梯亭、通气管与收边。','四住层以中央楼梯和短入户走道分成两户，按缩进端间安排卧室、中段布置客厅和湿区。']}
def triangles(poly):
 return [list(map(list,g.exterior.coords))[:-1] for g in sh.get_parts(sh.constrained_delaunay_triangles(poly))if g.area>1.e-9]
def prep(n):
 s=Site(n,bend=n==100);a=setting(n);home=s.home
 c,rooms,pl=skeleton(n)
 cut=Polygon(a['cut'])if a['cut']else None
 # One cut bounded by the wall thickness; preserve original Z for each subdivided vertex.
 span=51.
 if n==87: # Southern approach follows the existing 328 alignment from the public road.
  controls=read(s.home/'contacts_R172.json')['paths']
  span=max(span,max(abs(t) for row in controls for p in row['existing_ground_only_xyz'] for t in s.loc(*p[:2]))+2.)
 mask=(s.lo<span).all(1)&(s.hi>-span).all(1);v=[];road=[];old=[]
 for i in np.where(mask)[0]:
  q=s.local[i];orig=s.xyz[i];old.append(orig);geom=Polygon(q[:,:2])
  if cut and geom.intersects(cut)and geom.area>1.e-9:
   for tri in triangles(geom.difference(cut)):
    u=np.cross(q[1]-q[0],q[2]-q[0]);z=lambda x,y:q[0,2]-((x-q[0,0])*u[0]+(y-q[0,1])*u[1])/u[2]
    if not Polygon(tri).exterior.is_ccw:tri=tri[::-1]
    v.append([s.w(x,y,z(x,y))for x,y in tri]);road.append(bool(s.rd[i]))
  else:v.append(orig);road.append(bool(s.rd[i]))
 np.savez_compressed(home/'R17_window.npz',tri=np.array(v,'f'),road=np.array(road),raw=np.array(old,'f'))
 x,X,y,f,b=c
 aperture=Polygon(ring(x+.07,X-.07,y+.07,f))
 slabs={}
 for j,(k,outline) in enumerate(pl.items()):
  sh0=Polygon(outline)
  poly=sh0.difference(aperture)if j else sh0
  assert poly.is_valid and np.isfinite(poly.area)
  slabs[k]=dict(outline=outline,tris=triangles(poly),hole=list(aperture.exterior.coords)[:-1]if j else[],area=poly.area)
 save(home/'构造放样.json',dict(slabs=slabs,core=c,rooms=rooms,frame=[s.o.tolist(),s.mat.tolist()]))
 doc=[dict(id=i,state=status,url=url,note=note)for i,status,url,note in records]
 if n!=112:doc[2]['same_object']=read(HERE/'校史同物取证.json')['18' if n==87 else '8']
 from pyproj import Transformer
 T=Transformer.from_crs(32649,3857,always_xy=True)
 img=doc[9];cache=HERE.parents[1]/'批次25/magang-courts'
 for server,z in [('google',20),('esri',19)]:
  store=read(cache/f'{server}{z}.json');keys=[]
  for vx,vy in [s.o,*s.src['frozen_plan']['coordinates'][0][:-1]]:
   Xp,Yp=T.transform(734809.838419+vx,2556389.194633+vy)
   label=f'{server}_{z}_{int((1-Yp/20037508.342789)*2**(z-1))}_{int((1+Xp/20037508.342789)*2**(z-1))}.jpg'
   if label in store and label not in keys:keys.append(label)
  img[server]=[store[k]for k in keys]
 doc[10].update(surface_sha256=s.context['source_sha256'],extract_sha256=sha(home/'R17_window.npz'))
 if n==100:doc.append(dict(id='BEND',state='measured',url='',source='R17 工作/精修/显示计算/329坡脚连续过渡.npz',
     sha256=read(HERE/'原位公面依据.json')['sha256']['329坡脚连续过渡.npz'],extract_sha256=sha(HERE/'329原位坡脚.npz'),
     note='工程显示面。以下四面原位替换为 7280 三角面，主楼、入口和基床保持。'))
 ev=dict(part_id=s.src['part_id'],entity_id=s.src['entity_id'],geometry_revision=s.src['geometry_revision'],school=s.school,records=doc,scope=des[n],plan=a,distribution='照片与临时图只作工作站核验，不纳入公开交付。')
 save(home/'evidence.json',ev)
 text=f'# {s.school}栋 {a["name"]}\n\n'+'\n\n'.join('## '+k+'\n\n'+v for k,v in zip(['身份与时期','四面和入口','屋面','层位与通行'],des[n]))+'\n\n'
 text+=f'冻结轮廓 {s.src["frozen_plan_area_m2"]:.2f} m²，候选相对高 {s.src["nominal_relative_display_height_m"]:.3f} m。V01 中心 {s.o[0]:.4f}、{s.o[1]:.4f}。本案按同一原点对比独立显示轮廓，见 [原位骨架](原位骨架.png)。总图分层和室内均按推定处理，实照片、施工底图与所示年代分列。\n\n'
 if n!=112:text+='原地形不写入。仅在地下层外墙芯范围裁去会穿入室内的显示面。[内部裁地](地下层墙芯裁地.geojson)与独立重开使用的同版三角面同时存档。地面过渡仍归全图处理。\n\n'
 for k,z in a['levels'].items():text+=f'- {k} 取 {z:.3f} m。'+('、'.join(row[2]for row in rooms if row[0]==k)or '屋顶到达层')+'。\n'
 text+='\n## 来源索引\n\n'
 for r in doc:
  if r['url']:text+=f'- [{r["id"]}]({r["url"]}) {r["note"]}\n'
  if 'same_object'in r:text+='- [校史同物实照]('+r['same_object']['url']+')。\n'
 for server in ['google','esri']:
  if img[server]:text+='- ['+server+' 同点屋面]('+img[server][0][0]+') 图幅日期不详，指纹另见证据表。\n'
 (home/'资料与建模依据.md').write_text(text,encoding='utf8')
 im=Image.new('RGB',(1280,945),'#f6f5ef');dr=ImageDraw.Draw(im)
 def label(pt,t,size=18,clr='#213b47'):dr.text(pt,t,fill=clr,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size))
 label((51,21),f'{s.school}   {a["name"]}      部件 {n:06d}',32);label((56,87),'局部北向上，原 V01 建筑轴    /    沙色冻结，墨绿显示，粉色裁地，蓝色门阶',20)
 def pt(q):return (444+30*q[0],539-30*q[1])
 def poly(ps,col,bg=None):
  pts=list(map(pt,ps))
  if bg:dr.polygon(pts,bg)
  dr.line(pts+[pts[0]],fill=col,width=3)
 for ge in a['eaves']:poly(ge,'#959895')
 poly(a['body'],'#236755','#d4e4d8')
 if a['cut']:poly(a['cut'],'#a4464d')
 for d in a['stairs']:
  _,_,P,reach,span,_,plate=layout(d)
  poly(plate,'#236b8c','#d4e7ea');poly([P(0,-span),P(0,span),P(reach,span),P(reach,-span)],'#236b8c','#d4e7ea')
 poly(list(aperture.exterior.coords),'#213b47','#94aba6')
 poly(s.geom.tolist(),'#bf8037')
 label((833,182),'立面与屋顶控制',26);label((833,236),a['use'],21)
 for j,(key,z)in enumerate(a['levels'].items()):label((833,305+j*76),f'{key}   Z {z:.3f} m',23)
 for j,st in enumerate(a['stairs']):label((833,726+j*48),f'{st["key"]}  {st["number"]}级   净宽 {st["width"]:.3f} m',21)
 label((52,894),'显示轮廓与层位推定，实际网格和接地须独立重开回读。',18)
 im.save(home/'原位骨架.png')
if __name__=='__main__':
 import sys
 for n in (list(map(int,sys.argv[1:]))or [87,100,112]):prep(n)

