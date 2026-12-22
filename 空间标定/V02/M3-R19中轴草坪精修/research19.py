from base19 import *
from shapely.geometry import shape,box,mapping,LineString
from shapely.ops import unary_union,nearest_points
import ast,base64,zlib
A=D.parent/'M3-R18.6中央草坪与纪念建筑'
q=R/'复核/中轴步行'
s=read(q/'evidence.json')
for a in read(q/'原图来源.json'):
 f=A/'资料核对'/(a['code']+'.jpg')
 assert sha(f)==a['sha']
raw=read(D.parent/'M2-全校园体量/校内空间数据.json')
a=unary_union([box(*r)for r in regions]);assert a.geom_type=='Polygon'and not a.interiors
p=box(*core)
index={int(r[0][1:]):r for r in list(csv.reader((R/'分区与建筑.csv').read_text('utf-8-sig').splitlines()))[1:]}
parts=[]
for part in raw['mass_outlines']:
 i=int(part['part_id'][-6:]);g=shape(part['shape'])
 if not p.intersects(g):continue
 n=index[i];centre=p.contains(__import__('shapely').Point(*map(float,n[-2:])))
 assert centre==(i in inner) and i in targets and a.covers(g)
 parts.append(dict(id=part['part_id'],name=n[1],level=n[2],group='core'if centre else 'context',shape=part['shape']))
assert len(parts)==20
scripts=(R/'校园巡览.py').read_text('utf8')
paths=json.loads(zlib.decompress(base64.b85decode(ast.literal_eval(next(row[5:]for row in scripts.splitlines()if row.startswith('PACK='))))))
lines={k:LineString([t[:2]for t in paths[k-1]['pts']])for k in (3,4,6,7,10,21,22,23,33,34,35,36)}
links=[]
for i,j in [(3,33),(21,22),(22,23)]:
 u,v=nearest_points(lines[i],lines[j])
 links.append(dict(routes=[i,j],distance=round(u.distance(v),4),start=u.coords[0],end=v.coords[0],status='camera_separation_only'))
dump('evidence.json',dict(scope='R19 axis, five public approaches, preserve surrounding buildings',baseline=source.name,sha256=sha(source),box=core,frame=s['frame'],evidence=s['evidence']+[dict(id='WH',source='https://edf-edaao.sysu.edu.cn/article/517',status='documented',date='2022-11-21',direction='北面正门双题刻，怀士堂492号'),dict(id='GR',source='https://fx.sysu.edu.cn/article/10654',status='documented',direction='南向北沿逸仙路，草坪与惺亭相对方位，仅作背景')],sources=read(q/'原图来源.json'),geometry_source='M2 冻结轮廓 + R18.9 分区与建筑.csv；补入各自实网格库的室内',limits=s['limits'],apron=list(a.exterior.coords),landmarks=[[53.63302785,-1.35117353],[66.86174555,80.35397017]],links=links,parts=parts))
dump(TMP/'routes.json',paths)
dump(QA/'原位边界.geojson',dict(type='FeatureCollection',features=[dict(type='Feature',properties={'id':k},geometry=mapping(g)) for k,g in [('core',p),('buffer',a)]]+[dict(type='Feature',properties={k:v for k,v in m.items()if k!='shape'},geometry=m['shape'])for m in parts]))
print('core',p.area,'full',a.area, 'edges',len(a.exterior.coords), 'buildings',len(parts))
