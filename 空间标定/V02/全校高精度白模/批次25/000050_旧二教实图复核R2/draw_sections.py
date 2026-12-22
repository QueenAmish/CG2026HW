"""Measured chair spacing, reception at building 336, and four public ground approach profiles."""
from position import *
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from collections import Counter
m=load('保存版原位专项回读.json');assert m['white']['sha256']==sha(HERE/'model.blend')
chairs=load('240席逐座量读.json');links=load('336窗间墙逐线复核.json');grades=load('contacts_R172.json')
DARK='#1e3847';GREY='#4c616c';PAPER='#fbfaf5';RED='#a34526';MINT='#1d786a';BLUE='#37659d';PANEL='#e6ece9';GOLD='#ac7341'
OUT=HERE/'visual';OUT.mkdir(exist_ok=True)
def start(title,subtitle):
 global im,d
 im=Image.new('RGB',(1840,1280),PAPER);d=ImageDraw.Draw(im)
 t((42,27),title,41);t((44,99),subtitle,22,GREY)
 d.line((40,154,1800,154),MINT,3)
def t(p,txt,size=20,c=DARK,align='la'):
 d.text(tuple(p),txt,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),fill=c,anchor=align)
def rect(v,x,X,y,Y,col,edge=None,width=2):d.rectangle((v(x,Y),v(X,y)),col,edge,width)
def path(v,ps,col=MINT,width=3):d.line([v(*p)for p in ps],col,width,joint='curve')
def dot(v,x,y,r=6,col=MINT):
 a,b=v(x,y);d.ellipse((a-r,b-r,a+r,b+r),fill=col)
def save(n):
 d.line((40,1180,1800,1180),GREY,1)
 t((44,1213),'旧第二教学楼   /   B25-050-LH-R2     ·     1 BU = 1 m     ·     V01 / EPSG:32649',19,GREY)
 t((1790,1223),'保存件  '+m['white']['sha256'][:20],18,GREY,'rm')
 im.save(OUT/n)
def seats():
 start('240 席    /    横向离席与幕面视线','逐席取保存版椅座中心、最邻近的通道边和幕布前表面。画面数字是模型回读值，不代表现场座位表。')
 p=lambda x,y:(505+x*46.5,671-y*46.5)
 rect(p,-8.88,8.88,-9.56,9.56,'#edf0ea',DARK)
 rect(p,-4.88,4.88,7.33,9.54,'#d4c4ae',GOLD)
 rect(p,-1.779,1.779,8.958,9.048,DARK)
 t(p(-2.725,8.544),'讲台',17,GREY,'mm')
 rect(p,1.463,3.04,7.39,8.22,GOLD)
 for x in [-3.626,3.626]:path(p,[(x,-8.096),(x,6.943)],MINT,5)
 for x in [-7.657,7.657]:path(p,[(x,-8.096),(x,6.641)],MINT,4)
 for y in [-8.096,.74,6.642]:path(p,[(-7.657,y),(7.657,y)],MINT,4)
 edges=[]
 for row in chairs['seat_records']:
  x,y,_=inv(*row['xyz']);dist=row['distance_to_aisle_edge_m']
  col=MINT if dist<.79 else BLUE if dist<1.75 else GOLD if dist<=2.528 else RED
  rect(p,x-.235,x+.235,y-.201,y+.174,col)
  rect(p,x-.235,x+.235,y+.239,y+.407,'#a38a77')
  if row['row']==1:edges.append(x)
 for x in [min(edges),max(edges)]:
  path(p,[(x,5.686),(0,9.048)],RED,2);dot(p,x,5.686,4,RED)
 for q in chairs['rows']:t(p(-9.37,q['seat_centers_y_m']),f"{q['row']:02d}",16,GREY,'mm')
 for q in [(-6.66,'西侧边道'),(-3.625,'内纵道'),(3.625,'内纵道'),(6.66,'东侧边道')]:t(p(q[0],-8.799),q[1],18,DARK,'mm')
 t((995,205),'逐排实测',29)
 stats=m['visual_sweep']
 labels=['排次','席数','座前净带','纵道净宽','出排最大横距']
 positions=[1015,1116,1267,1451,1673]
 for x,u in zip(positions,labels):t((x,294),u,19,GREY,'mm')
 for row in chairs['rows']:
  i=row['row'];group=[s for s in chairs['seat_records']if s['row']==i]
  y=340+(i-1)*41
  if i%2==1:d.rectangle((977,y-20,1774,y+20),PANEL)
  if i==6:d.line((977,y-20,1774,y-20),MINT,3)
  for x,u in zip(positions,[str(i),str(len(group)),f"{row['front_free_m']:.3f}",f"{min(row['longitudinal_aisle_clear_m']):.3f}",f"{max(s['distance_to_aisle_edge_m']for s in group):.3f}"]):t((x,y),u,19,DARK,'mm')
 t((991,845),'末四排中区各增加一席，首排外端退让。',21,GREY)
 t((991,915),'按座位横向至通道边的距离分色',21)
 for x,k,u in [(1006,MINT,'< 0.79 m'),(1192,BLUE,'< 1.75 m'),(1382,GOLD,'≤ 2.53 m'),(1575,RED,'≤ 3.06 m')]:
  d.rectangle((x,970,x+22,992),k);t((x+33,980),u,18,k,'lm')
 t((991,1033),'首排最外端水平偏角 %.1f°，最大仰角 %.1f°。'%(stats['front_max_offaxis_deg'],stats['front_max_vertical_deg']),20)
 t((991,1078),'固定构件未挡住 3,600 条座位至幕面的抽样线。',20)
 t((991,1121),'按 1.174 m 坐姿眼高，未模拟前排真实观众。',20,GREY)
 save('240席通道与视线.png')
def junction():
 start('南接廊    /    与 336 中窗的实际关系','按保存实体、真实北墙和逐点射线绘制。四柱独立承托，上盖收口在窗头上方。下图将 336 北墙投影到接廊后排。')
 p=lambda x,z:(500+196*x,1088-196*z)
 J=m['junction'];a,b=J['window_edges_x_m'];lo,hi=J['sill_head_trim_above_floor'];L,R=J['rear_post_inner_x'];bottom=J['cover_underside_m']
 rect(p,-2.033,2.033,-.14,4.424,'#edefeb','#b5c3c0')
 rect(p,a,b,lo+.058,hi-.076,'#acc7d4',BLUE,4)
 for x in [(2*a+b)/3,(a+2*b)/3]:path(p,[(x,lo+.058),(x,hi-.497)],BLUE,4)
 path(p,[(a,hi-.497),(b,hi-.497)],BLUE,6)
 rect(p,a-.076,b+.076,lo,lo+.067,BLUE);rect(p,a-.084,b+.084,hi-.076,hi,BLUE)
 for x,inner in [(-1.25,L),(1.25,R)]:
  rect(p,x-.134,x+.134,.317,3.269,MINT)
  rect(p,x-.18,x+.18,0,.312,MINT);rect(p,x-.182,x+.182,3.259,3.598,MINT)
  rect(p,x-.118,x+.118,3.598,bottom,'#3f6664')
 rect(p,-1.437,1.437,-.126,0,GOLD);rect(p,-1.465,1.465,bottom,bottom+.115,GOLD)
 path(p,[(-1.465,bottom+.139),(0,4.231),(1.465,bottom+.139)],GOLD,9)
 rect(p,-1.295,1.295,.903,.956,GREY)
 for x in np.linspace(-1.145,1.145,17):rect(p,x-.0095,x+.0095,.01,.903,GREY)
 t(p(.0,2.497),'336 中窗',25,DARK,'mm')
 t(p(.0,1.411),'挡顶至窗台 %.3f m'%J['clearance_below_sill_m'],22,GREY,'mm')
 for z in [0,.956,lo,hi,bottom,4.231]:
  path(p,[(-2.071,z),(-1.965,z)],GREY,2)
  if z!=hi:t(p(-2.105,z),'%.3f'%z,15,GREY,'rm')
 t((972,225),'与既有窗列的核对',29)
 txt=[('北墙有效窗洞宽',f'{b-a:.3f} m'),('西侧柱头退让',f'{L*-1+a:.3f} m'),('东侧柱头退让',f'{R-b:.3f} m'),
      ('窗头至接廊盖板底',f'{bottom-hi:.3f} m'),('窗台至后挡顶',f'{J["clearance_below_sill_m"]:.3f} m'),
      ('上部构造缝','%.1f–%.1f mm'%tuple(v*1000 for v in J['upper_joint_gap_m'])),('穿过接廊的开窗抽样',str(J['window_test_rays'])+' 条'),('窗口遮挡 / 邻栋相交','0 / 0')]
 for j,(k,v)in enumerate(txt):
  y=326+67*j;d.line((970,y+34,1745,y+34),'#b4bdb8',1);t((976,y),k,23,DARK,'lm');t((1721,y),v,24,MINT,'rm')
 t((973,900),'初拟按窗框端点判断中部为实墙。重开实网后发现',22)
 t((973,943),'这里恰有一组窗，随即把四柱外移、抬高廊盖和灯具。',22)
 t((973,1005),'廊门只通旧二教及两侧院落。原墙、窗口和邻楼文件',22)
 t((973,1048),'保持原样，模型不表达进入 336 的权限。',22)
 t((973,1112),'左图为量读示意，实际剖切见 gallery_section.png。',18,GREY)
 save('336窗接点量读.png')
def grades_drawing():
 start('四组入厅短阶    /    纵断面和公面高差','纵轴为 V01 显示标高，横轴为每跑自阶前起算的进深。上行方向、踏数及南廊侧阶均属推定，脚点从保存网格复测。')
 surface=m['surface']['steps'];tags={'W':'西侧主梯','E':'东侧短梯','S-W':'南廊西侧','S-E':'南廊东侧'}
 for i,entry in enumerate(grades['paths']):
  sample=surface[i];assert sample['id']==entry['id']
  index=i%2;row=i//2
  ox=102+index*889;oy=490+row*503
  t((ox-20,oy-289),tags[entry['id']],25,DARK);t((ox+722,oy-262),f"{len(entry['flight'])} 级",21,MINT,'rm')
  xx,yy=entry['end_xyz'][:2];arr=entry['flight'];a=np.array(arr[0]['front_edge_xyz'][1][:2])
  stops=np.array([np.linalg.norm(np.array(s['front_edge_xyz'][1][:2])-a)for s in arr])
  end=stops[-1]+2*math.dist(arr[-1]['center_xyz'][:2],arr[-1]['front_edge_xyz'][1][:2])
  p=lambda x,z:(ox+692*x/end,oy-(z-18.90)*194)
  for z in [18.90,19.10,19.35,19.60,19.85]:
   path(p,[(0,z),(end,z)],'#bfcac6',1);t(p(-.02*end,z),f'{z:.2f}',15,GREY,'rm')
  steps=sample['actual_tread_top_m'];lower=entry['end_xyz'][2]
  for j,(l,r,h)in enumerate(zip(stops,list(stops[1:])+[end],steps)):
   rect(p,l+.002,r,lower-.012,float(h)+FLOOR,'#cedbd4',MINT,2)
  path(p,[(0,lower),(end,lower)],GOLD,3)
  t((ox,oy+40),'首级实面升高 %.3f–%.3f m     踏面高程最大偏差 %.2f mm'%(*sample['first_cardinal_grade_rise_m'],sample['top_delta_m']*1000),18)
  t((ox,oy+86),'公共面起点 Z %.3f       阶前 Z %.3f       入厅 Z %.3f'%(entry['start_xyz'][2],lower,FLOOR),18,GREY)
 t((92,1136),'色块下沿仅为起步点等高基准。实体底面逐点入土，不以此线作基础。南廊两侧踏数按原坡分别设计。',20,GREY)
 save('四阶纵断量读.png')
if __name__=='__main__':seats();junction();grades_drawing()

