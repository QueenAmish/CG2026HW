from base18 import *
import csv,io,re
from shapely.geometry import shape
codes=read(TAGS/'建筑索引R172.json')
facts={r['part_id'][-6:]:r for r in read(LEDGER)['parts']}
detail=read(CHECK/'逐栋保存验证.json.gz')
pack=read(CHECK/'预审.json')
evidence=read(ROOT/'园林/evidence.json')['source_records']
a=read(ROOT/'道路/evidence.json')['sources']
def safe(rows):
 return [{k:v for k,v in r.items() if k in ('url','date','purpose','id','orientation','producer','state','direction','kind','period','visible','locator','observation') and 'C:' not in str(v)and 'D:'not in str(v)}for r in rows if isinstance(r,dict)]
write(CHECK/'环境依据.json',dict(roads=safe(a),trees=safe(evidence)))
core=read(R09/'冻结空间索引.json')
co={f['properties']['part_id'][-6:]:f['geometry']for f in read(TAGS/'全校部件XY.json')['features']}
tsv={r['部件尾号']:r for r in csv.DictReader((ROOT/'建筑/逐栋材质与维护.tsv').open(encoding='utf-8-sig'),delimiter='\t')}
entries=[];areas=[];mapped=[];endpoints=[];html=[]
for k,name,level,location,within in codes:
 if level==3:continue
 path=location if location and location.startswith('连片分区')else TARGET.name
 d=detail.get(k);src=facts[k]
 state='高模'if level else '看台关联'if k in ['000083','000092','000120']else '体量'
 n=tsv.get(k,{})
 row=[k,name,state,src['state'],src['entity_id'],src['geometry_revision'],path if level else '',within]
 map_pct='';ns=0
 if d:
    z=d['active'];total=sum(g['all_area'] for g in z);on=sum(g['image_area'] for g in z);areas.append(total);mapped.append(on)
    map_pct=round(100*on/total,2);ns=len(set(m for g in z for m in g['mapped']))
    row+=[ns,map_pct,round(total,1),round(on,1),d['mesh_objects'],d['control'],n.get('室外设计依据','见本栋入图库登记'),n.get('待核','单栋照片范围外饰面按现有构件推定')]
 else:row+=['']*8
 g=shape(co[k]);pt=g.representative_point()
 poly=list(g.geoms) if hasattr(g,'geoms')else[g]
 ring=[np.round(np.array(q.exterior.coords),2).tolist()for q in poly]
 html.append([k,name,state,path if level else '',map_pct,ns,ring,[pt.x,pt.y],row[14]])
 entries.append(row)
with (DST/'建模与材质覆盖.csv').open('w',encoding='utf-8-sig',newline='')as fp:
 w=csv.writer(fp);w.writerow('部件尾号,名称,显示,原台账状态,实体,几何版本,室内入口,核心范围,有扫描的材质数,原网格表面积覆盖百分比,展开面平方米,接图展开面平方米,网格对象数,几何指纹,外观依据,待核'.split(','));w.writerows(entries)
print(len(entries),len(areas),round(sum(mapped)/sum(areas),5),flush=True)
assert len(entries)==296 and len(areas)==115
paths=[]
for item in core['roads']:
 g=shape(item['geometry_local'])
 for q in (g.geoms if hasattr(g,'geoms') else [g]):
    paths.append(np.round(np.array(q.coords),1).tolist())
cues=np.load(CHECK/'林地与九点复核.npz')['sites'];trees=np.round(cues[cues[:,3]<6,:2],1).tolist()
poses=read(LAB/'植物实位.json.gz')['roots'];moved=read(CHECK/'南区让行.json.gz')
old=[np.round(moved[k]['after'][:2]if k in moved else a['point'][:2],1).tolist()for k,a in poses.items()]
lines=read(CHECK/'成品实面交接.json');threshold=read(CHECK/'道路横断核查.json')['rows']
from scipy.spatial import cKDTree
by=collections.Counter();tests=[]
for entry in lines['pending']:
 k=entry['osm_id'];xy=entry['xy'];g=shape(next(v['geometry_local']for v in core['roads'] if v['osm_id']==k))
 from shapely.geometry import Point
 if k=='way/301016488':status='图书馆石阶与平台已逐点回读'
 elif g.boundary.distance(Point(xy))<.002:status='原路段端点，待核现场收口'
 else:status='面层交界，待核'
 tests.append([k,*xy,status]);by[status]+=1
print(by,flush=True)
with (CHECK/'节点复查.csv').open('w',encoding='utf-8-sig',newline='')as fp:
 w=csv.writer(fp);w.writerow(['道路','X','Y','说明']);w.writerows(tests)
data=dict(land=core['terrain_clip_local_xy']['coordinates'][0],water=[k['geometry_local']['coordinates'][0]for k in core['water']],sport=[k['geometry_local']['coordinates'][0]for k in core['open_areas'] if k['kind']in ('pitch','track')and k['geometry_local']['type']=='Polygon'],rows=html,roads=paths,trees=trees,old=old,checks=[k for k in tests if '已逐点'not in k[-1]])
web=(E/'guide.html').read_text(encoding='utf8')
(DST/'校园导览.html').write_text(web.replace('/*JSON*/null',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')),encoding='utf8')
