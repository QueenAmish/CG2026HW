"""R2 design overlays in one V01 chart, with the four-column junction as its own inset."""
from position import *
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from pathlib import Path
def overlay():
 c=load('CAD原图量读.json');ct=load('contacts_R172.json')
 image=Image.new('RGB',(1920,1310),'#faf9f3');draw=ImageDraw.Draw(image)
 def text(x,y,s,pts=22,colour='#263944',anchor='la',stroke=0):
  draw.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',pts),fill=colour,anchor=anchor,stroke_width=stroke,stroke_fill='#faf9f3')
 text(40,21,'旧第二教学楼     部件 000050    /    R2  原位骨架与控制剖核',39)
 text(41,84,'V01  东 X 北 Y    ·    沿 336 北墙校正朝向    ·    首版只读封存    ·    单位 m',23)
 text(48,156,'①  冻结体量、首版和 2021 年总图',26)
 text(1006,156,'②  双侧短阶与单厅',26)
 def outline2(coord,ps,c,w=3,fill=None):
  a=[coord(*q)for q in ps]
  if fill:draw.polygon(a,fill)
  if c:draw.line(a+[a[0]],c,w,joint='curve')
 def world(x,y):
  a,b=xy(x,y);return 486+(a-OX)*28,642-(b-OY)*28
 def local(x,y):return 1442+x*30.8,567-y*30.8
 def annotate(view,pt,val,col='#254b4b',sz=17):text(*view(*pt),val,sz,col,'mm',2)
 def rect(view,x,u,y,v,col,fill=None,w=2):
  outline2(view,outline(x,u,y,v),col,w,fill)
 def line(view,pts,col,w=2):draw.line([view(*q) for q in pts],col,w)
 def arrow(view,p,q,col):
  a,b=np.array(view(*p)),np.array(view(*q));t=(b-a)/np.linalg.norm(b-a);r=np.array([-t[1],t[0]])
  draw.line([tuple(a),tuple(b)],col,4);draw.polygon([tuple(b),tuple(b-17*t+6*r),tuple(b-17*t-6*r)],col)
 masks=external_areas();old=[inv(x,y,FLOOR)[:2]for x,y in P]
 red='#be402f';green='#1b7569';blue='#235f89';gold='#ae8543';slate='#565f65'
 for view in [world,local]:
  rect(view,-13.33,13.33,-13.617,-15.12,slate,'#dedbd0')
  for x in [-12.20,-8.135,-4.069,-.002,4.064,8.13,12.197]:rect(view,x-1.023,x+1.023,-13.615,-13.907,blue,'#92afbd')
  for k,v in masks.items():
   if k=='eaves':continue
   outline2(view,v,green,3,'#eceee5' if k=='main'else'#d0e3d9')
  for side,d in STAIRS.items():
   for j in range(d['n']-1):
    z=d['lower']+j*(d['upper']-d['lower'])/(d['n']-1)
    line(view,[(d['x']-d['clear']/2,z),(d['x']+d['clear']/2,z)],slate)
  for x in [-1.25,1.25]:
   for y in [-10.902,-13.112]:rect(view,x-.145,x+.145,y-.145,y+.145,green,green)
  annotate(view,(-7.51,-14.475),'336 北墙 · 保持原窗','#313b3d',17)
 outline2(world,old,gold,3)
 outline2(world,outline(-10.27-DU,10.27-DU,-7.20-DV,7.20-DV),blue,3)
 outline2(world,[r['local_xy']for r in c['walls']],red,3)
 for obj in [c['link']]:
  outline2(world,[r['local_xy']for r in obj],red,3)
 for k,o in c['stair'].items():
  for ln in o['lines']:line(world,[p['local_xy']for p in ln],red,2)
 for entry in ct['paths']:
  uv=[inv(*p)[:2]for p in entry['polyline_xyz']]
  pts=[p for p in uv if abs(p[0])<14.3 and abs(p[1])<14.2]
  if len(pts)>1:line(world,pts,'#687982',2)
 annotate(world,(0,1.72),'CAD 单层 B     336 / 1956',red,22)
 annotate(world,(0,-.02),'主体  18.40 × 19.76',green,23)
 annotate(world,(0,-1.65),'首版  20.54 × 14.40',blue,21)
 annotate(world,(0,-3.11),'南端中段再出 0.651',green,18)
 annotate(world,(7.868,8.35),'原北门取消',blue,17)
 arrow(world,(-12.92,8.1),(-13.68,12.45),slate)
 annotate(world,(-13.68,13.1),'N',slate,19)
 for j,(col,label)in enumerate([(gold,'冻结 R001'),(blue,'R1 外墙'),(red,'2021 CAD'),(green,'本次墙、阶、廊')]):
  x=44+213*j;draw.line([(x,1171),(x+47,1171)],col,5);text(x+55,1153,label,20)
 rect(local,-4.88,4.88,7.327,9.553,'#8d6941','#d9c6a3')
 for sign in (-1,1):rect(local,PASS_Y*sign-.74,PASS_Y*sign+.74,6.983,7.396,'#8d6941','#d9c6a3')
 annotate(local,(0,8.483),'讲台和板书朝南','#66472c',19)
 for row,bank,seat,x,y in seat_points():
  rect(local,x-.219,x+.219,y-.215,y+.123,None,'#637578',1)
  rect(local,x-.219,x+.219,y+.19,y+.433,None,'#a4875c',1)
 for xx in [PASS_Y,-PASS_Y]:
  arrow(local,(xx,-7.835),(xx,6.882),green)
 for side in ['W','E']:
  d=STAIRS[side]
  arrow(local,(d['x'],d['lower']-.081),(d['x'],d['door']),red)
  arrow(local,(d['x'],d['door']),(-6.722 if side=='W'else 6.722,.791),red)
  annotate(local,(d['x']+(-1.49 if side=='W'else 1.47),2.845),('西 7 级'if side=='W'else'东 6 级'),red,17)
  annotate(local,(d['x']+(-1.49 if side=='W'else 1.47),2.013),'北上推定',red,16)
 annotate(local,(0,.742),'东西贯通  1.74',red,18)
 annotate(local,(0,-8.5),'16 + 7×20 + 4×21 = 240 席',green,19)
 annotate(local,(5.22,-12.24),'南廊两侧落地',green,17)
 text(1024,1065,'③   门位与柱廊交接',24)
 text(1024,1110,'西梯、东梯的北端未封线。CAD 未画上行箭头或门扇。',20)
 text(1024,1150,'单层连接体宽约 2.88。末端上盖高过窗头，柱脚按窗间墙线让位。',20)
 text(1024,1190,'南中接体正对 336 窗洞，四柱让开窗列，不设穿墙口。',20)
 text(44,1244,'配准取 5 座邻楼。中心残差 RMS 1.84 m。短阶处的红箭头表示方案上行方向。所绘仅为原位工程参考，不作测绘图。',21)
 image.save(HERE/'建造前骨架.png')
if __name__=='__main__':overlay()

