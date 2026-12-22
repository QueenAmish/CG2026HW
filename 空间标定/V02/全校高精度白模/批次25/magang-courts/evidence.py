"""Create evidence cards and V01 overlay before the first mesh is made."""
from reference import *
from types import SimpleNamespace
from PIL import Image,ImageDraw,ImageFont
import sys,runpy
records=[
 ('MAP24','documented','2024年10月制校图，数学学院会议手册第10页','https://math.sysu.edu.cn/sites/default/files/2024-12/China%20Southeastern%20AG%20Symposium_Conference%20Handbook.pdf#page=10','北上。松涛园以南、泳池以北，北排由西向东332、331、330、329，中排328、327、326、325，最低一排324、323。黄色图例为宿舍公寓。图符作相对定位，不据此取施工尺寸。'),
 ('MAP25','documented','2025年复试考点底图','https://bus.sysu.edu.cn/mba/sites/default/files/inline-files/%E9%99%84%E4%BB%B63%EF%BC%9A%E5%A4%8D%E8%AF%95%E5%AE%89%E6%8E%92_1.pdf#page=7','北上。330、326、325、323、327间支路折点互证，北侧图例有遮挡。'),
 ('STAFF','documented','中山大学网络与信息中心 2021-04-23《南校园马岗顶教工楼网络维护》','https://inc.sysu.edu.cn/node/97?page=35','动态页码可能后移。公告直接列出323、325、326、327、328、330、331为教工楼。'),
 ('RES','documented','中山大学计算机学院 2021年家属办证通知','https://cse.sysu.edu.cn/article/1352','马岗顶教师公寓存在教工家属居住。仅作使用性质证据。'),
 ('HIST','documented','中大新闻网《红楼谱之二》','https://www.sysu.edu.cn/news/info/1961/246961.htm','邻座332、329及324为惠师礼屋、威林宾屋及白德理屋。勿用邻座年代和旧屋形式解释本栋。'),
 ('A21','photo_estimated','2021南校园航拍 05:37、05:41、05:43','https://www.bilibili.com/video/BV1Y3411i7wY/?t=337','以松涛园的弧边、春晖园和室外双池为共轭点。相机由上空斜向东至东北，西南一侧可辨灰色低坡或平顶、外挑短线和部分南面层间暗带。树冠遮住底部门窗。'),
 ('B21','photo_estimated','同片 07:11.2–07:12.65','https://www.bilibili.com/video/BV1Y3411i7wY/?t=432','自松涛园上空斜向南，图左偏东。前排331、330屋面有局部方形凸起，后排327、326可辨赭色中段、窄窗与两侧暗栏廊。东端325、323体量融于树冠，屋顶明暗及短边可读。各栋交接与近景分列。'),
 ('A24','photo_estimated','2024南校园航片 02:36–02:45','https://www.bilibili.com/video/BV12mydYWE2o/?t=156','视野偏东区宿舍和园东湖，树冠遮挡。只作分区参照。'),
 ('ORTHO','photo_estimated','同点双底图','', 'Esri World Imagery z19 与 Google 卫星 z20，单幅采集日期不详。按EPSG:32649与3857转换对位。屋檐、阴影、树冠和斜视位移会影响读数。图幅名称及指纹见本条。'),
 ('R17','documented','公共面与邻体量重开读数','','R17.1 正式地表，场地索引与真实三角网。世界米制标高只表示工程显示值。旧体量与树位只用于定位和碰撞复核。'),
 ('DES','inferred','本栋显示推定','','未找到可明确对应单栋的各向近照、户型图、室内照片、门牌细节或层高表。平面、户门、窗分格、层数、层高和机电点位结合本栋卫星可见尺度、冠下通行及家属居住需求设计。')
]
def diagram(s,a):
 viz=Image.new('RGB',(1600,980),'#f7f6f1');d=ImageDraw.Draw(viz)
 def label(x,y,msg,size=20,ink='#223645',anchor='la'):
  d.text((x,y),msg,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),fill=ink,anchor=anchor)
 label(40,28,f'{s.school}栋    马岗顶教工住宅     /     部件 {s.n:06}',36)
 label(40,91,'V01 同坐标定位 · 北向上',24);label(845,91,'本栋平面骨架 · 局部北向上',24)
 def loc(q):return 421+12*(q[0]-s.o[0]),465-12*(q[1]-s.o[1])
 def here(x,y):return loc(s.w(x,y))
 # The drawn public mesh is read-only. This is a plan view for comparison.
 import shapely as sh
 frame=sh.box(s.o[0]-31,s.o[1]-24,s.o[0]+31,s.o[1]+26)
 for tri in s.xyz[s.rd]:
  p=sh.Polygon(tri[:,:2]).intersection(frame)
  if p.geom_type=='Polygon' and not p.is_empty:d.polygon([loc(q) for q in p.exterior.coords],'#c3dfe3')
 for k,v in s.context['footprints'].items():
  k=int(k)
  if k==s.n:continue
  p=sh.geometry.shape(v).intersection(frame)
  if p.geom_type=='Polygon'and not p.is_empty:
   d.polygon([loc(q)for q in p.exterior.coords],'#e9e6dc')
   label(*loc(p.centroid.coords[0]),str(SCHOOL.get(k,k)),17,anchor='mm')
 old=[here(*q)for q in s.geom]
 w,h=a.W,a.D
 d.line(old+[old[0]],'#b47734',4)
 def perimeter(u,v,x,y,style,outline=None):
  d.polygon([here(i,j)for i,j in [(u,v),(x,v),(x,y),(u,y)]],style,outline,width=2)
 perimeter(-w,-h,w,h,'#ccd9d1','#28665c')
 for x,y,z in a.TERRACES:perimeter(x,-h,y,-h-z,'#669884')
 for x,y,z in getattr(a,'BACK',[]):perimeter(x,h,y,h+z,'#669884')
 for x,y,z in getattr(a,'SIDE',[]):perimeter(-w-z,x,-w,y,'#669884')
 c,f,t,_,_=a.CORE;perimeter(c,t,f,h,'#8aada4')
 ex,side,ew,ns,land,dep=a.ENTRY;sgn=1 if side=='N'else -1
 perimeter(ex-ew/2,sgn*h,ex+ew/2,sgn*(h+land+(ns-1)*dep),'#904b32')
 d.line([here(*q)for q in a.ACCESS],'#994230',4)
 label(*here(-2,-1),str(s.school),25,anchor='mm')
 for u,v in [(-w,h),(w,h),(-w,-h),(w,-h)]:
  x,y=here(u,v);label(x,y-18 if v>0 else y+17,f'{s.z(u,v):.2f}',17,anchor='mm')
 def p(x,y):return 1195+34*x,439-34*y
 def rect(x,y,u,v,bg):
  d.rectangle([p(x,v),p(u,y)],fill=bg,outline='#466861',width=2)
 rect(-w,-h,w,h,'#e9e5d9')
 for name,cn,typ,(x,u,y,v)in a.ROOMS:
  rect(x,y,u,v,{'bath':'#dbe3e6','kitchen':'#c8dcda','lounge':'#e9ccaf'}.get(typ,'#d6dfd6'))
  m,n=p((x+u)/2,(y+v)/2);label(m,n,cn.replace('起居餐厅','厅'),15,anchor='mm')
 rect(c,t,f,h-a.T,'#99b2aa')
 label(*p((c+f)/2,(t+h)/2),'折返梯',16,anchor='mm')
 for x,y,z in a.TERRACES:rect(x,-h-z,y,-h,'#c2d5cf')
 for x,y,z in getattr(a,'BACK',[]):rect(x,h,y,h+z,'#c2d5cf')
 for x,y,z in getattr(a,'SIDE',[]):rect(-w-z,x,-w,y,'#c2d5cf')
 pt=p(ex,sgn*h);d.line([pt,p(ex,sgn*(h+land))],'#914932',9)
 label(845,704,'剖面层位  /  以公共地表为基准',20)
 xx=860
 for i,z in enumerate(np.cumsum([a.Z]+a.FLOORS)):
  label(xx+i*136,753,('屋顶' if i==len(a.FLOORS)else f'L{i+1}')+f'  {z:.2f}',18)
 label(39,796,'棕线为冻结边界，绿色为墙身与外挑，蓝带为支路。红线是公共实面上推定的入口步行路线。',21)
 label(39,844,'房间位置、层数、标高与朝向为可复核显示推定。此图为施工前比对，保存后构造及门洞以分层水平剖视为准。',20)
 label(39,902,'EPSG:32649     /     V01     /     1 BU = 1 m     /     R17.1     '+s.context['source_sha256'][:14],18)
 viz.save(s.home/'原位骨架.png')
def make(n):
 s=Site(n);a=SimpleNamespace(**runpy.run_path(str(s.home/'architecture.py')))
 diagram(s,a)
 data=[dict(id=i,state=st,title=nm,url=u,note=comment)for i,st,nm,u,comment in records]
 for entry in data:
  if entry['id']=='ORTHO':
   import pyproj
   t=pyproj.Transformer.from_crs(32649,3857,always_xy=True)
   xy=[t.transform(x+734809.838419,y+2556389.194633)for x,y in s.src['frozen_plan']['coordinates'][0]]
   for key,z in [('esri',19),('google',20)]:
    info=read(HERE/f'{key}{z}.json')
    idx=list(dict.fromkeys(f'{key}_{z}_{int((1-y/20037508.342789)*2**(z-1))}_{int((1+x/20037508.342789)*2**(z-1))}.jpg'for x,y in xy))
    entry[key]=[dict(url=info[k][0],sha256=info[k][1])for k in idx if k in info]
  if entry['id']=='R17':
   entry.update(source_sha256=s.context['source_sha256'],mesh_sha256=sha(HERE/'context.npz'),old_mesh=s.old['geometry_fingerprint'],anchor=s.o.tolist(),axes=s.mat.tolist())
  if entry['id']=='DES':
   entry.update(body=a.BODY,facade=a.FACADES,roof=a.ROOF,rooms=a.ROOMS,inside=a.INSIDE,levels=np.cumsum([a.Z]+a.FLOORS).round(4).tolist(),access=a.ACCESS)
 data[8]['reading']=a.BASIS
 vf=round(sum(a.FLOORS)+a.Z,4);old=float(s.src['display_roof_z_m']);i=n-53
 data.append(dict(id='H21',state='photo_estimated',url='https://www.bilibili.com/video/BV1Y3411i7wY/?t=432',title='07:12 俯拍投影',method='BV1Y3411i7wY 07:12 at 1280 × 720, approximate rooftop-centre perspective constrained by the three western massing estimates. See fit_photo.py.',image_centres_px=[[702,158],[657,105],[568,185],[543,126],[391,157],[401,104]],related=[53,54,55,56,57,58],local_bay_m=[2*a.W,2*a.D],constrained_z_reference_m=[29.51,29.01,29.33,28.81,26.30,27.75][i],design_main_roof_slab_m=vf,old_mass_top_m=old,change_m=round(vf-old,3),note='树冠遮挡，屋面中心有多像素误差并依赖前三栋高程先验。仅作相对层位校对，绝对标高和层数均推定。'))
 doc={'part_id':s.src['part_id'],'entity_id':s.src['entity_id'],'geometry_revision':s.src['geometry_revision'],'school_number':s.school,'nearby':a.ADDRESS,'period':a.PERIOD,'records':data,'rights':'原始照片、航片及底图只供本机查证，公开包不附。'}
 save(s.home/'evidence.json',doc)
 md=f"""# 马岗顶教工楼 {s.school} 栋

## 身份、时相与取舍

{a.ADDRESS} {a.PERIOD} 对应 {s.src['part_id']} 和 {s.src['osm_id']}。2024 年彩色校图按宿舍公寓标注本栋，2021 年校方公告列入马岗顶教工楼。教工家属居住用途有佐证，现居人和真实户内信息不作判断。

{a.BASIS} {a.BODY}

冻结轮廓面积 {s.src['frozen_plan_area_m2']:.2f} m²，体量候选高 {s.src['nominal_relative_display_height_m']:.3f} m。其来源状态为 {s.src['height_display_method']}。本片六栋 OSM 轮廓宽深相同，卫星可见的长宽、退进及屋面设备存在差别。原点和轮廓保留，只在单独显示库区分外墙、檐边与阳台边界。旧新方案同坐标叠图见 [原位骨架](原位骨架.png)。机位相对方向、板边解读及图幅指纹登记在 [evidence.json](evidence.json)。

## 高度对照

07:12 画面以 1280×720 像素、左上角为原点，选择六处可见顶面中心。用前三栋冻结高程邻域约束透视拟合，见分片脚本 fit_photo.py。该栋中心约 {data[-1]['image_centres_px'][i]}，弱约束顶面参考 Z 约 {data[-1]['constrained_z_reference_m']:.2f} m。主屋面板面取 {vf:.3f} m，与冻结平顶 {old:.3f} m 相差 {vf-old:+.3f} m，女儿墙和梯亭另计。相机参数、屋顶识别、树冠遮挡及偏移使这一估计仅适于核对相对层数，不能作为测绘高程。对照留在同坐标工程中，冻结输入未改。

## 墙身、门窗、勒脚和屋面

"""
 for code,direction in zip('NSEW','北南东西'):md+=f'- {direction}面{a.FACADES[code]}\n'
 md+=f"""
{a.ROOF}

07:12 可辨砖色与浅色板边，细部近看采用砖缝、窗台滴水、上眉、分扇、空调托座和雨水立管。建筑外观中被树冠遮住的细部、阳台开合、设备种类及新旧程度为推定。白模实体与着色库使用同一套顶点。机位图的南北东西为建筑正交方向，原位图保持真北向上。

## 各层与通行

{a.INSIDE} 本栋独立平面尺寸见 architecture.py，屋面小间上口与通往屋面的实体门纳入通行。每层房间和陈设由 model.json 的稳定 ID 对应保存网格。未找到可确认单栋门口、住户内部、竣工构造或室内设备型号的照片，室内及门位全部按推定处理。

| 住层 | 完成面 m | 使用设计 |
|---|---:|---|
"""
 for j,z in enumerate(np.cumsum([a.Z]+a.FLOORS)[:-1]):md+=f"| L{j+1} | {z:.3f} | "+'、'.join(q[1]for q in a.ROOMS)+" |\n"
 md+=f"""
卧室配置床具、衣柜和床头家具，书房配置桌椅与资料架，客厅配坐具、桌和矮柜，湿区分设洁具、炊事台与收纳。实际数量逐室复验，室内摆设不代表住户现状。

原位控制中心为 V01 ({s.o[0]:.5f}, {s.o[1]:.5f})，取自同栋四角均值。实际接地取自 R17.1 总装前通路复核的重开三角面，墙脚、临路转角、门阶保留 V01 坐标。公共地表不作挖填，住宅外的草地为原地形。步行测试覆盖从硬路跨越院内现状表面到入口的路径，不等于已证实相同位置存在铺路。

## 证据索引

"""
 for e in data:
  if e['url']:md+=f"- [{e['title']}]({e['url']})。{e['note']}\n"
  elif e['id']=='ORTHO':
   md+='- '+e['note']+' '+' · '.join(f'[{k}]({e[k][0]["url"]})' for k in ['esri','google'] if e[k])+'\n'
 md+='\n所有未获明确转载授权的原始影像留在本地。\n'
 (s.home/'资料与建模依据.md').write_text(md,encoding='utf8')
if __name__=='__main__':
 for n in sys.argv[1:]:make(int(n))

