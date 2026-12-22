from base18 import *
import html
v=read(CHECK/'图书馆转阶.json.gz')
route=np.load(CHECK/'道路采样.npz')
take=(route['id']=='way/301016488')&(route['xy'][:,1,0]>=155)
raw=route['hit'][take,1,0];x=route['xy'][take,1,0]
body=[]
def lab(x,y,t,size=16,col='#395b4e',weight=400,align='start'):
 body.append(f'<text text-anchor="{align}" x="{x}" y="{y}" font-size="{size}" fill="{col}" font-weight="{weight}">{html.escape(str(t))}</text>')
def line(p,col,w=1,extra=''):
 pts=' '.join(f'{x:.2f},{y:.2f}' for x,y in p)
 body.append(f'<polyline points="{pts}" stroke="{col}" stroke-width="{w}" fill="none" {extra}/>')
def xy(x,y):return (106+(x-155)*94,560-(y-21)*94)
lab(54,57,'图书馆南侧　从地表走到台阶',30,'#183d35',700)
lab(54,91,'部件 000288　/　way/301016488　/　按东西坐标投影，横纵比例一致',16)
line([(58,122),(95,122)],'#285e52',4);lab(105,127,'建筑实际踏面与平台')
line([(342,122),(379,122)],'#b8673e',2,'stroke-dasharray="5 4"');lab(390,127,'公共地面单独取样')
for z in range(21,26):
 a,b=xy(155,z);lab(82,b+5,f'{z} m',14,align='end')
 line([(a,b),(1140,b)],'#cdd6cb')
for k in range(155,167):
 a,b=xy(k,21)
 line([(a,b),(a,160)],'#e4e8dd')
 lab(a,b+26,k,14,align='middle')
line(list(map(xy,x,raw)),'#b8673e',2.6,'stroke-dasharray="5 4"')
for i,z in zip(x,raw):
 a,b=xy(i,z);body.append(f'<circle cx="{a}" cy="{b}" r="4" fill="#b8673e"/>')
for i in range(3):
 p=np.array([(r[0],r[4])for r in v if r[0]>155 and r[1]==i])
 assert np.isfinite(p).all() and (np.diff(p[:,1])>.08).sum()==27
 line([xy(*a)for a in p],['#b5d3c6','#5d9880','#1c5c50'][i],5-i)
lab(177,261,'三条线各取 247 点',22,'#1c5c50',600)
lab(177,300,'每线读出 27 次升阶，段内升高约 3.78 m',17)
lab(177,329,'公共地面单独取样会漏掉踏步与休息平台。',16)
lab(624,627,'工程局部 X 坐标（m）',16,align='middle')
lab(57,668,'记录来自保存版网格。三线重合处以深色表示。剖面限于所示范围，实际标高及施工尺寸待核。',15)
(CHECK/'入口纵断.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 700" font-family="Microsoft YaHei, sans-serif"><rect width="1200" height="700" fill="#f8f7f2"/>'+''.join(body)+'</svg>',encoding='utf8')
