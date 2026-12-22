"""Same-coordinate plot made entirely from signed engineering data, no imagery required."""
import os,tempfile,hashlib
from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager as fm, pyplot as plt
from shapely.geometry import Polygon,shape
from matplotlib.lines import Line2D
P=Path(__file__).parent
def get(f):return json.loads((P/f).read_text('utf8'))
meta=get('campus_input.json');cad=get('施工底图解析.json');q=get('contacts_R172.json')
basis=get('R17原位设计.json');run=get('总图原位与节点复核.json');m=get('model.json')
assert hashlib.sha256((P/'model.blend').read_bytes()).hexdigest()==run['model_sha256']
a=shape(meta['frozen_plan']);b=Polygon(cad['raw_red_56890']);c=Polygon(q['shell_outline'])
r=Polygon(q['eaves']);flat=Polygon(q['courtyard']);door=Polygon(q['entry_outline']);core=shape(basis['cut_xy'])
print('R001 CAD wall eaves patio',a.area,b.area,c.area,r.area,flat.area)
dist=dict(frozen_area=a.area,cad_area=b.area,candidate_area=c.area,roof_plan=r.area,
    paved_courtyard=flat.area,entry=door.area,frozen_candidate_iou=a.intersection(c).area/a.union(c).area,
    cad_candidate_iou=b.intersection(c).area/b.union(c).area,cad_to_candidate_hausdorff=b.hausdorff_distance(c),
    prior_display_roof=meta['display_roof_z_m'],main_ridge=30.414,
    lifted_ridge=run['roof']['ridge_z'],finial=run['roof']['scroll_high_z'],
    usage='V01 轮廓比对。以主楼投影对位，同栋铭牌面积为比例锚。西北地下层范围为推定。',
    model_sha256=run['model_sha256'],scene_sha256=run['scene_sha256'])
(P/'同坐标核对.json').write_text(json.dumps(dist,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
family=fm.FontProperties(fname='C:/Windows/Fonts/msyh.ttc').get_name()
plt.rcParams.update({'font.family':family,'axes.unicode_minus':False,'font.size':10,'axes.spines.top':False,
   'axes.spines.right':False,'axes.edgecolor':'#abb5b7','xtick.color':'#506266','ytick.color':'#506266',
   'grid.color':'#e3e7e6','axes.axisbelow':True,'text.color':'#192f35','axes.labelcolor':'#506266'})
fig=plt.figure(figsize=(13.8,9.8),dpi=152,facecolor='#fcfcfa')
main=fig.add_axes([.072,.323,.652,.574],facecolor='#fcfcfa')
fig.text(.061,.952,'338   马岗堂     |     轮廓分歧与院台接坡',size=20,weight='bold')
fig.text(.062,.916,'东北区 338      ·      000046      ·      R17.2 原位修订      ·      EPSG:32649  /  V01 平移原点      ·      单位  m',size=10,color='#627078')
main.grid(lw=.5);main.set_aspect('equal')
main.set_xlim(254.4,297.4);main.set_ylim(180.8,207.8)
main.set_xticks(range(255,298,5));main.set_yticks(range(182,208,4))
main.set_xlabel('东向 X',loc='right',labelpad=2);main.set_ylabel('北向 Y',loc='top',labelpad=5)
for v in meta['nearby_roads']:
    x,y=shape(v['geometry_local']).xy
    main.plot(x,y,c='#e6e9e6',lw=11,zorder=1)
    main.plot(x,y,c='#788b8b',lw=.8,ls=(0,(7,5)),zorder=2)
for poly,fill in [(c,'#d9e8e4'),(flat,'#f4e9df'),(door,'#f4e9df'),(core,'#c1dad8')]:
    main.fill(*poly.exterior.xy,color=fill,zorder=2)
params=[(a,'#707f88',(0,(4,3)),1.3,'冻结 R001 矩形'),
        (b,'#b65835','-',1.25,'2021 施工底图 56890'),
        (c,'#065653',(0,(6,2.5)),2,'复原主楼外界'),
        (r,'#5477ac',(0,(2,3)),1.35,'八段屋面外檐'),
        (core,'#5e868d',(0,(2,2)),1.15,'西北地下室墙芯'),
        (door,'#bc9154','-',1.15,'入口及引道')]
for poly,color,ls,lw,label in params:
    main.plot(*poly.exterior.xy,c=color,lw=lw,ls=ls,zorder=4)
route=next(i for i in m['paths'] if i['id']=='east_to_hall')
xy=np.array(route['points'])[:,:2]
main.plot(*xy.T,c='#a2452d',lw=1.75,zorder=5);main.scatter(*np.asarray(q['threshold'][:2]).T,c='#a2452d',s=25,zorder=6)
main.text(271.82,198.07,'统战会议室',fontsize=11,ha='center',va='center',rotation=-10,color='#16504d')
main.text(262.37,198.88,'地下层',ha='center',color='#395761',rotation=-10)
main.text(270.15,190.05,'南院',fontsize=11,ha='center',color='#794924',rotation=-10)
main.annotate('东门  24.700',xy=q['threshold'][:2],xytext=(286.35,198.18),arrowprops=dict(arrowstyle='->',
    lw=.8,color='#a2452d',connectionstyle='arc3,rad=-0.1'),fontsize=10,color='#a2452d')
main.text(293.62,193.26,'校道',rotation=88,fontsize=9)
main.annotate('N',xy=(256.29,206.26),xytext=(256.29,203.61),ha='center',fontsize=11,
              arrowprops=dict(arrowstyle='-|>',lw=1.3,color='#253b3e'))
main.plot([256.68,261.68],[182.83,182.83],c='#203b3a',lw=2);main.text(259.18,183.16,'5 m',ha='center')
fig.text(.746,.857,'复原依据',fontsize=15,weight='bold')
for i,(poly,color,ls,lw,label) in enumerate(params):
    y=.818-.038*i
    fig.add_artist(Line2D([.747,.777],[y+.004,y+.004],lw=lw,ls=ls,color=color))
    fig.text(.785,y,label,size=9.4)
    fig.text(.965,y,f'{poly.area:.2f} m²',size=9.4,ha='right')
fig.text(.746,.55,'投影与标高',fontsize=14,weight='bold')
fig.text(.746,.525,'门前露台与院台单列。\n底图五点配准 RMS 为 1.839 m。\n铭牌 237.36 m² 用于比例校核。',size=10,va='top',linespacing=1.55)
fig.text(.746,.434,'旧体量展示屋顶     28.650 m\n北横脊中部设计     30.414 m\n翼脊最高处回读     30.523 m\n脊端卷饰最高处     30.767 m',size=10,va='top',linespacing=1.44)
fig.text(.073,.245,'南院外沿横断面     /     由西向东  61 站',size=13,weight='bold')
p=fig.add_axes([.075,.088,.879,.125],facecolor='#fcfcfa')
data=run['ground']['south_edge'];xs=np.array([t['x'] for t in data]);zz=np.array([t['map_z'] for t in data])
p.fill_between(xs,23.281,zz,color='#d4e2db');p.fill_between(xs,zz,24.573,color='#f6ede0')
p.plot(xs,zz,c='#477e63',lw=1.6);p.axhline(24.573,lw=1.2,c='#a65d37');p.axhline(24.636,lw=.8,ls='--',c='#735032')
p.set_xlim(xs.min(),xs.max());p.set_ylim(23.28,24.974);p.grid(lw=.42)
p.set_xticks([-8.734,-6,-4,-2,0,2,4,6,8.734]);p.set_yticks([23.5,24,24.5]);p.set_ylabel('Z / m')
p.text(-8.41,24.71,'院坪 24.573   ·   压顶 24.636',size=9.5,color='#8c4a2e')
p.text(4.12,24.71,'草坡采用总图 R17.2 保存三角面',size=9.5,color='#477e63')
for i in [0,30,60]:
    p.plot(xs[i],zz[i],'.',c='#175640',markersize=7)
    p.text(xs[i]+(.47 if i==0 else -.26 if i==60 else 0),zz[i]+(.28 if i==0 else -.36),
       f'高差 {24.573-zz[i]:.3f} m',size=9.5,ha='left' if i==0 else 'right' if i==60 else 'center')
fig.text(.074,.024,'横轴为建筑局部 X。草面测点在院台南界以外 35 mm，端部侧收 22 mm。高差按院坪面计，另有 63 mm 压顶。',size=9.2,color='#526665')
fig.savefig(P/'同坐标叠图.png',dpi=152);plt.close(fig)
