
from pathlib import Path
from math import cos, sin, radians, ceil
from PIL import Image, ImageDraw, ImageFont
import gzip, json

ROOT=Path(__file__).parent
FROZEN=ROOT/'campus_input.json'
plan=json.loads((ROOT/'骨架与通行草图.json').read_text(encoding='utf-8'))
campus=json.loads(FROZEN.read_text(encoding='utf-8'))
with gzip.open(FROZEN.parent/'terrain_input.json.gz','rt',encoding='utf-8') as stream:
    terrain=json.load(stream)
p0=plan['anchor_v01_xy']
a=radians(plan['axis_local_x_from_east_deg'])
u=(cos(a),sin(a))
v=(-sin(a),cos(a))
outline=[(row[1],row[2]) for row in plan['outline_local']]
paper,ink,muted,rule='#f4f1eb','#202b33','#53646a','#d7d8ce'
white,steel,accent,teal='#fbf9f4','#58646d','#a34837','#24776e'
frozen,neighbor,site='#45608a','#cbd2d1','#c5a91d'
W,H=1640,1180

def f(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)

def label(draw,xy,message,size=20,fill=ink,bold=False,anchor=None):
    draw.text(xy,message,font=f(size,bold),fill=fill,anchor=anchor)

def line(draw,pts,fill=ink,width=2):
    draw.line(pts,fill=fill,width=width,joint='curve')

def arrow(draw,a,b,fill=teal,width=3,head=11):
    line(draw,[a,b],fill,width)
    dx,dy=b[0]-a[0],b[1]-a[1]
    l=(dx**2+dy**2)**0.5
    if l>0:
        qx,qy=b[0]-dx/l*head,b[1]-dy/l*head
        draw.polygon([b,(qx+dy/l*head*.55,qy-dx/l*head*.55),(qx-dy/l*head*.55,qy+dx/l*head*.55)],fill=fill)

def dash(draw,p1,p2,fill=accent,width=2,dashes=8):
    for i in range(dashes):
        k0,k1=i/dashes,(i+.52)/dashes
        q=[(p1[0]*(1-k)+p2[0]*k,p1[1]*(1-k)+p2[1]*k) for k in (k0,k1)]
        line(draw,q,fill,width)

def world(pt):
    return tuple(p0[i]+pt[0]*u[i]+pt[1]*v[i] for i in (0,1))

def level_at(xy):
    x,y=xy
    for face in terrain['faces']:
        for i in range(1,len(face)-1):
            p,q,r=[terrain['vertices'][j] for j in [face[0],face[i],face[i+1]]]
            det=(q[1]-r[1])*(p[0]-r[0])+(r[0]-q[0])*(p[1]-r[1])
            if abs(det)<1e-9: continue
            lam=((q[1]-r[1])*(x-r[0])+(r[0]-q[0])*(y-r[1]))/det
            mu=((r[1]-p[1])*(x-r[0])+(p[0]-r[0])*(y-r[1]))/det
            nu=1-lam-mu
            if min(lam,mu,nu)>-1e-7:
                return p[2]*lam+q[2]*mu+r[2]*nu
    raise ValueError(xy)

def sheet(title,sub,code):
    bg=Image.new('RGB',(W,H),paper)
    d=ImageDraw.Draw(bg)
    d.rectangle((45,34,73,122),fill=teal)
    label(d,(96,32),title,49,bold=True)
    label(d,(97,94),sub,19,muted)
    label(d,(1590,44),code,19,muted,bold=True,anchor='rt')
    line(d,[(46,139),(1594,139)],rule,2)
    return bg,d

def panel(d,box,title,sub=None):
    d.rounded_rectangle(box,18,fill=white,outline=rule,width=2)
    label(d,(box[0]+24,box[1]+15),title,24,bold=True)
    if sub:
        label(d,(box[0]+24,box[1]+51),sub,16,muted)

img,d=sheet('107 栋同坐标体量与接地','V01 米制轮廓、屋面分片、拟建开间和入口剖面','预审 D01  /  2026-12-04')
panel(d,(44,159,825,690),'同坐标平面','冻结 532.17 m²  ·  红线为直交墙脚候选，扩展入口构造另示')
gx,gy,scale=91,249,9.45
def g(pt): return (gx+(pt[0]-652)*scale,gy+(-10-pt[1])*scale)
def lxy(p): return g(world(p))
for x in range(660,731,10):
    line(d,[g((x,-54)),g((x,-11))],rule,1)
    label(d,g((x,-55)),str(x),14,muted,anchor='mt')
for y in (-50,-40,-30,-20,-10):
    line(d,[g((652,y)),g((729,y))],rule,1)
    label(d,(93,g((652,y))[1]),str(y),14,muted,anchor='rm')
map_parent=d
map_img=Image.new('RGBA',img.size)
d=ImageDraw.Draw(map_img)
for obj in campus['nearby_buildings']:
    if obj['part_id'][-6:]=='000279':
        for ring in obj['shape']['coordinates'][:1]:
            q=[g(p) for p in ring]
            line(d,q,neighbor,4)
    if obj['part_id'][-6:]=='000062':
        for ring in obj['shape']['coordinates']:
            q=[g(p) for p in ring]
            d.polygon(q,fill=neighbor)
    if obj['part_id'][-6:]=='000031':
        for ring in obj['shape']['coordinates']:
            line(d,[g(p) for p in ring],neighbor,2)
for obj in campus['nearby_roads']:
    line(d,[g(p) for p in obj['geometry_local']['coordinates']],site,3)
shell=[lxy(p) for p in outline]
d.polygon(shell,fill='#efe4cf')
line(d,[g(p) for p in campus['frozen_plan']['coordinates'][0]],frozen,6)
line(d,[*shell,shell[0]],accent,2)
ra=[(-4.65,-.34),(0,-.34),(0,-10.55),(-3.2,-10.55),(-4.65,-8.9)]
d.polygon([lxy(p) for p in ra],fill='#cfebe3',outline=teal)
st=[(-2.75,-6.2),(-1.3,-6.2),(-1.3,-12.9),(-2.75,-12.9)]
d.polygon([lxy(p) for p in st],fill='#79aaa1',outline=teal)
for x in (15.9,22.3,28.45):
    line(d,[lxy((x,-9.646)),lxy((x,0))],muted,2)
line(d,[lxy((34.52,-7.119)),lxy((25.81,-7.119))],muted,2)
for index,p in enumerate(shell):
    d.ellipse((p[0]-4,p[1]-4,p[0]+4,p[1]+4),fill=accent)
    shift=((5,-15),(-4,8),(2,8),(-6,8),(2,8),(0,-18),(4,2),(3,-18))[index]
    label(d,(p[0]+shift[0],p[1]+shift[1]),chr(65+index),16,accent,bold=True)
label(d,g((679,-13)),'109 栋 学五及宿舍',18,ink)
label(d,g((659,-37)),'园东路侧校道',17,muted)
label(d,lxy((9,-5.7)),'西横条',17,muted)
label(d,lxy((29.3,-19.1)),'南翼',17,muted)
label(d,lxy((36.8,-1.8)),'东尾',17,muted)
arrow(d,g((660,-34)),lxy((-4.62,-2.42)),teal,3)
map_box=(92,242,802,646)
map_patch=map_img.crop(map_box)
img.paste(map_patch,map_box[:2],map_patch)
d=map_parent
arrow(d,(751,297),(751,249),ink,2)
label(d,(751,229),'N',17,ink,bold=True,anchor='mt')
for p,t,c in [(0,'冻结轮廓',frozen),(1,'设计墙脚',accent),(2,'台阶及外梯',teal)]:
    x=101+p*217
    line(d,[(x,662),(x+25,662)],c,4)
    label(d,(x+34,650),t,17,muted)

panel(d,(845,159,1596,690),'东西向代表剖面','沿局部 y = −5.0 m  ·  地面由冻结三角网取样')
def q(x,z): return (898+(x+10)*11.15,624-(z-13.55)*37.8)
for h in (14,15,16,17,18,19,20,21,22,23):
    line(d,[q(-10,h),q(46,h)],rule,1)
    label(d,(886,q(-10,h)[1]),str(h),14,muted,anchor='rm')
terrain_line=[q(x,level_at(world((x,-5)))) for x in range(-9,46)]
d.polygon([q(-9,13.8),*terrain_line,q(45,13.8)],fill='#e7e7d8')
line(d,terrain_line,steel,3)
line(d,[q(0,15.56),q(43.047,15.56)],teal,4)
line(d,[q(0,19.4),q(43.047,19.4)],teal,4)
line(d,[q(0,15.56),q(0,22.38),q(15.9,22.38),q(15.9,22.34),q(22.3,22.34),q(22.3,22.30),q(28.45,22.30),q(28.45,22.14),q(43.047,22.14),q(43.047,15.56)],accent,3)
dash(d,q(0,18.24683),q(43.047,18.24683),frozen,2,16)
for point,txt in [
    ((4,15.62),'L1  15.56'),
    ((4,19.46),'L2  19.40'),
    ((10,18.33),'冻结旧顶 18.247'),
    ((7,22.47),'西屋面约 22.38'),
    ((31,22.36),'东屋面约 22.14'),
    ((25,14.0),'冻结地面自西向东缓降')]:
    label(d,q(*point),txt,16,ink,anchor='ls')
for x in (-8,0,10,20,30,40):
    label(d,q(x,13.3),str(x),14,muted,anchor='mt')
line(d,[q(-5.0,15.26),q(-4.34,15.26),q(-4.34,15.41),q(-3.96,15.41),q(-3.96,15.56),q(0,15.56)],teal,4)
label(d,(880,652),'冻结原高程 14.37–15.16 m。模型楼层、屋脊和改地为待复验尺寸。',16,muted)

def elevation(d,box,name,span,face,subtitle):
    panel(d,box,name,subtitle)
    x0,y0,x1,y1=box
    xlim=(x0+24,x1-23)
    sx=min((xlim[1]-xlim[0])/span,20.0)
    sy=11.35
    def e(x,z): return (xlim[0]+x*sx,y1-26-(z-14.18)*sy)
    def rect(x0,z0,x1,z1,fill,outline=steel):
        p0,p1=e(x0,z1),e(x1,z0)
        d.rectangle((*p0,*p1),fill=fill,outline=outline,width=2)
    def windows(xs,z0,z1,width):
        for x in xs: rect(x,z0,x+width,z1,'#dce5e5')
    if face=='W':
        rect(0,15.56,9.646,22.39,'#eae6dc')
        rect(.16,22.37,9.45,22.99,'#d3dbd9')
        windows([.85,2.45,4.05,5.65,7.25],20.08,21.88,1.38)
        rect(1.66,15.56,3.1,17.74,'#6c877f')
        for x in (.55,4.94,9.34):
            line(d,[e(x,15.56),e(x,18.65)],teal,3)
        for x in (.55,4.94):
            coords=[e(x+4.39*i/24,18.65+.67*sin(3.14159265*i/24)) for i in range(25)]
            line(d,coords,teal,4)
        for i in range(8):
            line(d,[e(5.+i*.58,15.62+i*.25),e(5.58+i*.58,15.62+i*.25)],accent,3)
        label(d,(x0+260,y0+91),'两跨弧雨篷与中柱',17,ink)
        label(d,(x0+260,y0+120),'首层拱门与实体折梯',17,ink)
        label(d,(x0+260,y0+149),'二层横窗与檐边',17,ink)
    if face=='S':
        rect(0,15.56,25.81,22.34,'#eae6dc')
        rect(25.81,15.56,34.52,22.12,'#dfdfd4')
        rect(34.52,15.56,43.047,22.14,'#e4e7dd')
        rect(2.4,19.4,4.0,21.5,'#6c877f')
        windows([6.5,11.5,17.0,21.4],20.35,21.83,2.05)
        windows([16.2,21.4,29.2,38.5],17.27,18.05,1.65)
        line(d,[e(0,15.18),e(0,17.54),e(2.8,19.4)],teal,3)
    if face=='N':
        rect(0,15.45,43.047,22.23,'#e6e9df')
        line(d,[e(0,19.4),e(43.047,19.4)],muted,2)
        windows([5.1,15.5,27.1,36.3],20.86,21.62,2.1)
        windows([18.2,27.1,37.9],17.73,18.24,1.35)
        for x in (3,16.3,32,40):
            line(d,[e(x,15.62),e(x,22.14)],teal,2)
    if face=='E':
        rect(0,15.45,18.45,22.15,'#eae6dc')
        rect(18.45,15.45,25.56,22.13,'#dce1d6')
        rect(12.24,15.56,13.6,17.8,'#6c877f')
        windows([2.8,7.7,15.5,20.2],17.47,18.08,1.55)
        windows([2.8,7.7,12.6,20.2],20.28,21.47,2.1)
    line(d,[e(0,15.1),e(span,14.62)],frozen,1)

elevation(d,(44,709,825,912),'西 · A–B 西面主入口',9.646,'W','只画正面可见窄端，凹入 C–D 为南翼后勤墙')
elevation(d,(845,709,1596,912),'南 · B–C、D–E、F–G',43.047,'S','西端上层梯接门及长墙开间按用途推定')
elevation(d,(44,929,825,1132),'北 · H–A 邻栋夹缝',43.047,'N','长屋缘受卫星限制，高窗数和收口仍推定')
elevation(d,(845,929,1596,1132),'东 · E–F、G–H 的后勤面',25.56,'E','端墙错位投影与高窗、排气柱线示意')
label(d,(49,1148),'来源  FROZEN-280 / MAP-SYSU-2026 / SAT-G21 / SAT-E19 / SOHU-2017-FRONT',16,muted)
img.save(ROOT/'同坐标体量四向与接地.png')

img,d=sheet('107 栋分层与通行草图','入口从西侧校道进入，室外折梯通往上层。楼层功能与陈设按时段记录','预审 D01  /  2026-12-04')
def floor(d,box,level):
    l1=level=='L1'
    panel(d,box,'L1  亲新餐厅拟建' if l1 else 'L2  五月餐厅历史空间推定','照片可辨入口和两层用途。当前具体租用范围待核' if l1 else '校报支持主厅和三间包厢，布局为可编辑复原')
    x0,y0=box[0]+130,box[1]+173
    scale=13.2
    def e(pt): return (x0+pt[0]*scale,y0-pt[1]*scale)
    p=[e(s) for s in outline]
    d.polygon(p,fill='#e9e6da')
    line(d,[*p,p[0]],steel,3)
    def room(xa,xb,ya,yb,c,name,sz=16):
        coords=[e((xa,yb)),e((xb,ya))]
        d.rectangle((*coords[0],*coords[1]),fill=c,outline='#9aa39b',width=1)
        if name:
            label(d,e(((xa+xb)/2,(ya+yb)/2)),name,sz,ink,anchor='mm')
    room(.38,17.04,-9.25,-.37,'#deebe4','')
    room(17.07,25.55,-9.25,-2.8,'#e9ded0','餐线与热厨' if l1 else '茶水、备餐区')
    room(25.85,34.24,-9.25,-2.8,'#e9ded0','热厨' if l1 else '服务')
    room(25.95,27.88,-25.25,-1.3,'#d3e7dd','',14)
    room(34.7,42.65,-6.76,-2.8,'#e4e6d8','东后勤')
    room(17.07,42.65,-2.65,-.35,'#d3e7dd','')
    for i,(ya,yb) in enumerate([(-14.75,-9.67),(-19.92,-14.78),(-25.25,-19.95)]):
        name=['洗消','冷备','卫生／清洁'][i] if l1 else f'包厢 {i+1}'
        room(27.98,34.2,ya,yb,'#e4e6d8',name)
        p0=e((28,(ya+yb)/2))
        line(d,[(p0[0],p0[1]-6),(p0[0],p0[1]+6)],white,4)
    if l1:
        ws=[(-7.4,-2.42),(-4.6,-2.42),(0,-2.42),(3.1,-2.42),(12.8,-2.42),(15.75,-4.1)]
        aux=[(16.0,-2.42),(26.8,-1.8),(26.8,-22.3)]
        branch=[(26.8,-1.8),(40.1,-1.8)]
        for i in range(3):
            for j in range(2):
                x,y=(6.4+i*3.2,-4.15-j*3.05)
                pt=e((x,y))
                d.rounded_rectangle((pt[0]-9,pt[1]-6,pt[0]+9,pt[1]+6),2,fill='#91a99a')
    else:
        room(.38,17.04,-9.25,-.37,'#deebe4','')
        ws=[(-5.1,-6.1),(-2.12,-6.1),(-2.12,-12.24),(3.3,-12.24),(3.3,-9.64),(3.3,-6.8),(12.6,-6.8)]
        aux=[(12.6,-6.8),(12.6,-1.8),(26.8,-1.8),(26.8,-22.3)]
        branch=[(26.8,-1.8),(40.1,-1.8)]
        for i in range(3):
            for j in range(2):
                x,y=(7.4+i*3.2,-3-j*3.8)
                pt=e((x,y))
                d.ellipse((pt[0]-10,pt[1]-10,pt[0]+10,pt[1]+10),fill='#91a99a')
    for pts,c in ((ws,teal),(aux,teal),(branch,teal)):
        line(d,[e(s) for s in pts],c,4)
        arrow(d,e(pts[-2]),e(pts[-1]),c,4)
    label(d,e((8.1,-8.45)),'餐桌、卡座与前厅' if l1 else '主餐厅',16,ink,anchor='mm')
    label(d,e((35.4,1.18)),'后勤横廊',15,muted,anchor='mm')
    y=y0-(min(t[1] for t in outline))*scale+19
    label(d,(box[0]+27,y),'■ 绿色箭头表示公众或工作人员可走的门、平台与通道',17,muted)
    label(d,(box[0]+27,y+33),'□ 功能房各有独立设施，门与楼梯将由最终保存网格回读',17,muted)
    label(d,(box[0]+27,y+71),'局部 x 向东偏北 8.92°。图上朝向依据 V01。',17,muted)

floor(d,(44,160,825,816),'L1')
floor(d,(845,160,1596,816),'L2')
panel(d,(44,836,1596,1125),'从校道连续走到两层','由 2017 年西侧照片确认左门右梯及前侧弧阶，梯末和二层平面按 107 尺度推定')
base_y=1000
locations=[(95,'校道'),(294,'两级弧阶'),(501,'首层平台'),(710,'第一折梯'),(928,'转角平台'),(1141,'第二折梯'),(1394,'L2 南门及主厅')]
for i,(x,s) in enumerate(locations):
    d.ellipse((x-7,base_y-7,x+7,base_y+7),fill=teal)
    label(d,(x,base_y-29),s,18,ink,anchor='mb')
    if i+1<len(locations):
        arrow(d,(x+15,base_y),(locations[i+1][0]-15,base_y),teal,3)
arrow(d,(501,base_y+16),(501,1072),teal,3)
label(d,(525,1057),'L1 西门与就餐区',19,ink)
label(d,(49,1148),'来源  SOHU-2017-FRONT / SOHU-2017-ROOM / SYSU-NEWSPAPER-L2 / SYSU-2026-KFC / FROZEN-280',16,muted)
img.save(ROOT/'分层与通行草图.png')

