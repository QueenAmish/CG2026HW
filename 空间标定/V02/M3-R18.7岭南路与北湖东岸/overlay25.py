from prereview25 import *
from grades25 import polygons
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib import font_manager
from shapely.affinity import translate
from scipy.optimize import minimize
from math import cos,sin,pi
folder=next((SCHOOLS/'批次29').glob('000286*'))
origin=np.array([209.98,539.11])
angle=np.arctan2(-.193,.981)
axes=np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])
def tod(x):return (np.asarray(x)[...,:2]-origin)@axes.T
def tow(x):return np.asarray(x)[...,:2]@axes+origin
def local(x):return sh.transform(x,tod)
def world(x):return sh.transform(x,tow)
def site():
 r=read(SCR/'cad286.json.gz')
 lines={v['id']:np.asarray(v['world'])for v in r}
 a,b=[Polygon(lines[k][:,0]).buffer(0)for k in (56563,56564)]
 return [local(g) for g in (a,b,shape(read(folder/'campus_input.json')['frozen_plan']))],lines
def ground():
 return np.concatenate([surface(i)for i in (6,7,38,39,40,41)])
def drawing():
 geometry,index=site();a,b,osm=geometry
 print('area',a.area,b.area,osm.area,a.union(b).symmetric_difference(osm).area,'center',a.centroid,b.centroid)
 hard=local(outline(np.concatenate([surface(i)for i in (7,39,41)]))).intersection(box(-16,-15,102,90))
 pool=local(outline(surface(42))).intersection(box(-16,-15,102,90))
 old=union([a,b]);print('overlap',old.intersection(hard).area,old.intersection(pool).area,'pool',pool.bounds)
 font_manager.fontManager.addfont('C:/Windows/Fonts/msyh.ttc');plt.rcParams['font.family']='Microsoft YaHei'
 fig,ax=plt.subplots(1,1,figsize=(10,8))
 def filled(g,c,edge):
    for f in polygons(g):
        ax.fill(*f.exterior.xy,color=c,ec=edge,lw=.5)
        for r in f.interiors:ax.fill(*r.xy,color='#ecebe2')
 ax.set_facecolor('#ecebe2')
 filled(hard,'#bbb5aa','#6b645e');filled(pool,'#7eb0bc','#4d737e')
 filled(a,'#efc293','#bb8253');filled(b,'#b1cbae','#227056')
 for j,r in enumerate([osm.exterior,*osm.interiors]):ax.plot(*r.xy,color='#982a34',linestyle='--',lw=1.3,label='原显示体量' if not j else None)
 for k,z in index.items():
    for seg in z:ax.plot(*tod(seg).T,lw=1.1 if k in (56563,56564)else .48,color='#254340')
 for label,x,y in [('394 叶葆定堂',38,56),('392 林护堂',7,31),('黄铭衍堂',23,5),('黄传经堂',53,21),('水池',26.5,32)]:
    ax.text(x,y,label,size=10,color='#283a39',ha='center')
 for d in data['points']:
    if not d['v'] or not any(k in d['n']for k in ['乔木','阔叶树','树群','broadleaf','fig_forked']):continue
    xy=tod(d['v']);ax.scatter(*xy.T,s=18,c='#609655',alpha=.61)
 ax.axis([-17,102,-13,86]);ax.legend(loc='upper left');ax.set_aspect('equal');ax.set_title('北湖东侧  /  施工图两栋外廓、冻结体量与总图地面（米）');plt.tight_layout();plt.savefig(VIEW/'轮廓核对.png',dpi=105)
 write(REPORT/'北湖院楼取位.json',dict(cad394=a.area,cad392=b.area,prior=osm.area,exclusive_diff=old.symmetric_difference(osm).area,cad_hard=old.intersection(hard).area,cad_pool=old.intersection(pool).area,registration='cad21, five anchors, project display only'))
 h=triindex(ground());x,y=np.meshgrid(np.arange(0,81,10),np.arange(0,80,10))
 print(trun(h,tow(np.c_[x.ravel(),y.ravel()])).reshape(x.shape).round(2))
if __name__=='__main__':drawing()
