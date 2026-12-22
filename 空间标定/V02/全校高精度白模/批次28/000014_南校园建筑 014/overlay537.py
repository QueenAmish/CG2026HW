"""V01 position comparison against saved public terrain, neighbouring building and tree feet."""
from pathlib import Path
import json,numpy as np
from shapely.geometry import Polygon,shape,LineString,MultiPoint,Point
from shapely import affinity,union_all
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager as fm
from matplotlib.collections import PolyCollection
P=Path(__file__).parent.resolve();R=P.parents[2]/'M3-R17全校白模区环境提升'
def read(f):return json.loads((P/f).read_text('utf8'))
site=read('R17原位设计.json');target=read('contacts_R172.json');east=read('contacts_R172_east.json')
old=shape(read('campus_input.json')['frozen_plan']);cad=Polygon(read('施工图量读.json')['world']);wall=Polygon(target['shell_outline'])
shift=np.array(site['cad_registration_center'])-site['center'];main=Polygon(target['entry_outline']);other=Polygon(east['entry_outline'])
foot=union_all([wall,main,other]);eaves=Polygon(target['eaves'])
public=np.load(P/'R17场地窗口.npz');idx=public['ids'];paved=public['tri'][idx[:,0]==1,:,:2]
paths=union_all([Polygon(t)for t in paved if Polygon(t).area>1e-8])
mass=read(R/'全图推进/体量与公共面接合/198体量保存网格.json');neighbour=next(item for item in mass['objects']if item['part_id'].endswith('000005'))
adj=MultiPoint(np.asarray(neighbour['vertices_world'])[:,:2]).convex_hull
trees=np.load(R/'全图推进/乔冠与场地过渡/现行实例树位.npz');pts=[]
approaches=[LineString([t['road'][:2],*[v[:2]for v in t['turns']],t['axis'][:2]])for t in (target,east)]
for name,row in zip(trees['id'],trees['plants']):
    pt=Point(row[:2])
    if foot.distance(pt)>18 and min(v.distance(pt)for v in approaches)>7:continue
    pts.append(dict(id=str(name),xyz=row[:3].tolist(),foot_distance=foot.distance(pt),eaves_distance=eaves.distance(pt),
      north_path_distance=pt.distance(approaches[0]),east_path_distance=pt.distance(approaches[1])))
def metrics(w,n,e):
    return dict(body_road_overlap_m2=w.intersection(paths).area,north_road_m2=n.intersection(paths).area,
       east_road_m2=e.intersection(paths).area,nearest_005_m=w.distance(adj),body_area=w.area)
data=dict(selected=metrics(wall,main,other),full_cad=metrics(cad,*[affinity.translate(p,*shift)for p in [main,other]]),
     old_body=old.area,neighbour=neighbour['geometry_fingerprint'],north_gap=main.distance(paths),east_gap=other.distance(paths),
     tree_count=len(pts),trees=pts,tree_inside=[p for p in pts if p['foot_distance']<.001])
(P/'道路邻栋与树脚.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
print({k:v for k,v in data.items()if k!='trees'})
plt.rcParams.update({'font.family':fm.FontProperties(fname='C:/Windows/Fonts/msyh.ttc').get_name(),'axes.unicode_minus':False})
fig,ax=plt.subplots(figsize=(13,8),dpi=145);ax.set_aspect('equal')
ax.add_collection(PolyCollection(paved,facecolor='#dbdfdc',linewidth=0,edgecolor='#dbdfdc'))
for geom,shade in [(adj,'#dfdfed'),(wall,'#cde1df'),(main,'#f3e3c5'),(other,'#f3e3c5')]:ax.fill(*geom.exterior.xy,color=shade)
for v in approaches:ax.plot(*v.xy,c='#c05e3d',lw=2)
for i,poly,style,col in [('冻结 R001',old,'--','#646970'),('CAD 五锚配准',cad,'-','#b95532'),('局部配准主框',wall,'-','#09504c'),
    ('原位入口',main,'-','#aa7133'),('',other,'-','#aa7133'),('CAD 位置的北阶',affinity.translate(main,*shift),'--','#b95532'),('屋檐',eaves,':','#406d99')]:
    ax.plot(*poly.exterior.xy,style,color=col,lw=1.65,label=i if i else None)
if pts:ax.scatter(*np.array([t['xyz'][:2]for t in pts]).T,c='#70986b',s=11,label='原有树脚')
ax.set_xlim(-104,-10);ax.set_ylim(36,88);ax.set_xticks(range(-100,-9,10))
ax.text(-72,60,'537  十友堂',c='#114743');ax.text(-19,50,'536\n 005',c='#384260')
ax.annotate('北门',(target['axis'][0],target['axis'][1]),(-62,81),arrowprops={'arrowstyle':'->'})
ax.annotate('东侧小阶',east['axis'][:2],(-49,66),arrowprops={'arrowstyle':'->'})
ax.text(-99,84,'北 ↑')
ax.set_title('537  十友堂     |     施工图与保存路面、东邻和树脚的原位比较',pad=16,loc='left',size=15)
ax.set_ylabel('北 Y    /    m');ax.set_xlabel('东 X    /    m        ·        EPSG:32649   V01    ·    灰色为已保存道路及铺地')
ax.legend(loc='lower center',bbox_to_anchor=(.5,-.23),ncol=7,frameon=False,fontsize=9)
fig.subplots_adjust(bottom=.19,top=.883,left=.056,right=.975)
fig.savefig(P/'同坐标叠图.png',bbox_inches='tight')
