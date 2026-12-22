from axis24 import *
import csv,html,json,re,collections
from shapely.geometry import shape
from shapely import get_coordinates
from shapely.ops import unary_union
def coordpath(g):
 def q(p):
    return 'M'+' '.join('%.1f,%.1f'%(x,-y)for x,y,*_ in p)
 if g.is_empty:return ''
 if g.geom_type=='Polygon':return q(g.exterior.coords)+'Z'+''.join(q(a.coords)+'Z'for a in g.interiors)
 if g.geom_type=='LineString':return q(g.coords)
 return ''.join(coordpath(a)for a in g.geoms)
def export():
 g=read(HOME.parent/'M2-全校园体量/校内空间数据.json')
 raw=read(WD24/'hulls.json.gz')
 data=read(CHECK24/'体量视线取样.json')
 info=data['rows'];routes=read(WD24/'finaltour.json')
 tiers={'A':'步行优先','B':'外观与屋顶','C':'保留体量','D':'场地接替','H':'已有高模'}
 strong=['000005','000133','000286','000103']
 cases=[];footprints={};high=[]
 for r in raw:
    k=r['code'];outline=coordpath(shape(r['shape']))
    if r['kind']=='H':high.append(outline);continue
    v=info[k]
    tag='D' if r['kind']=='D'else 'A'if v['close']>=15 else 'B'if v['air']>=20 or v['walk']>=10 else 'C'
    at=v['at'];route=routes[at[0]] if at is not None else None
    q=route['pts'][at[1]] if route is not None else None
    onfoot=sorted(v['by'],key=lambda x:(-v['by'][x][0],-v['by'][x][1]))
    item=dict(code=k,name=r['name'],osm=r['osm'],area=r['area'],xy=r['xy'],state=r['status'],tier=tag,walk=v['walk'],air=v['air'],close=v['close'],names=onfoot,where=route['title'] if route else '',percent=at[2]if at else '',camera=q[:2] if at else None,mode=('低空' if at[3] else '步行')if at else '',distance=v['near'],label=tiers[tag])
    cases.append(item);footprints[k]=f'<path fill-rule="evenodd" class="bl {tag}" id="b{k}" data-id="{k}" d="{outline}"><title>{k} · {html.escape(r["name"])}</title></path>'
 cases.sort(key=lambda r:(r['tier'],strong.index(r['code']) if r['code']in strong else 4,-r['close'],-r['walk'],-r['air'],r['code']))
 tallies=collections.Counter(k['tier']for k in cases)
 assert len(cases)==181 and sum(tallies.values())==181
 write(CHECK24/'分级依据.json',dict(count=dict(tallies),scenarios=cases,rays=data['rays'],stations=data['stations'],tags=tiers))
 fields=['项目部件号','台账名称','建议','近距站点','步行站点','低空站点','对应路线','进度 %','观察方式','投影面积 m²','东向 X','北向 Y','来源','原台账状态']
 with (OUT24/'未高模部件优先级.csv').open('w',encoding='utf-8-sig',newline='')as f:
    w=csv.writer(f);w.writerow(fields)
    for r in cases:w.writerow(['P'+r['code'],r['name'],r['tier']+' '+r['label'],r['close'],r['walk'],r['air'],r['where'],r['percent'],r['mode'],r['area'],*r['xy'],r['osm'],r['state']])
 base=coordpath(shape(g['terrain_clip_local_xy']))
 water=''.join(coordpath(shape(p['geometry_local']).simplify(.65))for p in g['water'])
 from shapely.geometry import LineString
 road=''.join(coordpath(LineString(p['pts']).simplify(.56)) for p in routes)
 main='<path d="'+base+'" fill="#eeede1" stroke="#9baf9c"/><path d="'+water+'" fill="#87b0b4" fill-rule="evenodd"/><path d="'+road+'" stroke="#9ba187" stroke-width="3.4" fill="none"/><path fill-rule="evenodd" fill="#467667" d="'+''.join(high)+'"/>'+''.join(footprints.values())
 s=(ROOT24/'priority_layout24.html').read_text('utf8').replace('__MAP__',main).replace('__ROWS__',json.dumps(cases,ensure_ascii=False,separators=(',',':')))
 (OUT24/'体量优先级.html').write_text(s,'utf8')
 print(tallies,data['rays'],data['stations'])
if __name__=='__main__':export()
