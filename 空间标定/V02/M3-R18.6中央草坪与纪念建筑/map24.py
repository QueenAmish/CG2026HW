from axis24 import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as Shape,Rectangle,Circle
from matplotlib import font_manager
from shapely.geometry import shape
fontpath=next(f for f in [Path('C:/Windows/Fonts/msyh.ttc'),Path('C:/Windows/Fonts/simhei.ttf')]if f.exists())
font_manager.fontManager.addfont(str(fontpath))
plt.rcParams['font.family']=font_manager.FontProperties(fname=str(fontpath)).get_name()
plt.rcParams['axes.unicode_minus']=False
g=read(HOME.parent/'M2-全校园体量/校内空间数据.json')
cases=read(CHECK24/'分级依据.json')['scenarios'];t={r['code']:r for r in cases}
colors=dict(A='#B84A2C',B='#C79245',C='#A1AC9F',D='#785D93',H='#387163')
base='#f7f5ed';text='#133d32';muted='#44655a'
fig=plt.figure(figsize=(15.8,9.85),facecolor=base,dpi=115)
ax=fig.add_axes([.015,.026,.705,.877]);ax.axis('off');ax.set_xlim(-890,890);ax.set_ylim(-677,701);ax.set_aspect('equal')
def patch(g,c,holes='#e7ebdd',stroke='none',lw=.35):
 if g.geom_type!='Polygon':
    for p in g.geoms:patch(p,c)
    return
 ax.add_patch(Shape(np.array(g.exterior.coords),fc=c,ec=stroke,lw=lw))
 for r in g.interiors:ax.add_patch(Shape(np.array(r.coords),fc=holes,ec='none'))
patch(shape(g['terrain_clip_local_xy']),'#e7ebdd',stroke='#94af9e',lw=.78)
for k in ax.patches:k.set_zorder(.2)
for a in g['water']:patch(shape(a['geometry_local']),'#7eafbb')
for x in read(WD24/'finaltour.json'):
 xy=np.asarray(x['pts']);ax.plot(xy[:,0],xy[:,1],lw=1.15,c='#bec4ad',zorder=.97)
for r in g['mass_outlines']:
 k=r['part_id'][-6:];c=colors[t[k]['tier']]if k in t else colors['H']
 patch(shape(r['shape']),c,stroke=base,lw=.41)
for j,(k,p)in enumerate([('000005',(-153,185)),('000133',(413,288)),('000286',(395,614)),('000103',(549,-440))]):
 x,y=t[k]['xy'];x1,y1=p
 ax.add_patch(Circle((x,y),max(24,t[k]['area']**.5*.72),ec=text,fc='none',lw=1.1,zorder=3))
 ax.annotate(str(j+1).zfill(2),(x,y),xytext=p,ha='center',va='center',color='white',size=11,bbox=dict(boxstyle='circle,pad=.4',fc=text,ec=base,lw=1.1),arrowprops=dict(arrowstyle='-',color=text,lw=1.2),zorder=4)
ax.arrow(-753,487,0,66,head_width=17,head_length=22,color=text,length_includes_head=True)
ax.text(-753,567,'N',color=text,ha='center',fontsize=12)
ax.plot([-788,-688],[434,434],lw=2,color=text);ax.text(-738,399,'100 m',ha='center',color=text,fontsize=10)
def label(x,y,s,sz=12,c=text,b=False):
 fig.text(x,y,s,fontsize=sz,color=c,fontweight='bold' if b else 'normal',va='top')
label(.046,.959,'南校园  /  从步行和低空视线安排下一批建模',24,b=True)
label(.046,.905,'按 23 段校道估算可见性。图中标注为项目编号，实际楼名须逐栋核实。',12,muted)
label(.745,.93,'296 个登记部件',20,b=True)
for i,(code,n,k) in enumerate([('H','已有高模',115),('A','步行优先',22),('B','外观与屋顶',85),('C','保留体量',71),('D','英东场地接替',3)]):
 y=.861-i*.048
 fig.add_artist(Rectangle((.746,y-.018),.013,.018,facecolor=colors[code],transform=fig.transFigure))
 label(.771,y,n,12);label(.926,y,str(k),13,b=True)
label(.745,.579,'建议先到现场核对的四处',15,b=True)
for i,(k,l)in enumerate([('000005','逸仙路与岭南路'),('000133','松园路与园东路'),('000286','北门东侧围合院楼'),('000103','英东南侧学区横路')]):
 row=t[k];y=.523-i*.093
 label(.745,y,f'{i+1:02d}   /   {k}　{l}',11.3,text,True)
 label(.745,y-.034,'近距 %d 站　　低空 %d 站'%(row['close'],row['air']),10.6,muted)
label(.745,.113,'沿途每 5 米取样，树冠遮挡尚未扣除。',10.5,muted)
label(.745,.078,'底图 © OpenStreetMap contributors',9.7,muted)
fig.savefig(OUT24/'体量优先级.png',dpi=115,facecolor=base)
