from base18 import *
import csv
base=read(VER/'全图原位重开.json')
b=read(D/'before.json.gz');oset=b['objects']
orig=read(PRE/'白模接驳复查后放行.json')
extra=read(VER/'总图接地实测/接地实测摘要.json')
assert extra['passed'] and base['passed'] and base['scene']==extra['stage']==digest(MAST)
panels=[read(x) for x in sorted((VER/'连片实核').glob('*.json'))]
assert len(panels)==8 and all(q['passed'] and digest(REV/q['relative_file'])==q['scene'] for q in panels)
earlier=sorted(sum([q['regional_interiors'] for q in panels],[]))
assert earlier==sorted(orig['eligible_parts']) and len(set(earlier))==98
codes=sorted(earlier+[k for k in base['control']['new'] if k.isdigit()])
assert len(codes)==115
assert {vpath(f).as_posix() for f in b['libs']}==set(FILES)
assert digest(TRACK)=='b12da0e21ffe73cb8d5c69694850b7ba71ee2387110a361a6b229601c47dd456'
for line in read(TRACK.parent/'旧对象互斥.json')['sports']:
 assert [(o[4],o[5])for o in oset if o[2]==line['id']]==[(line['vertices'],line['faces'])]
src=read(M4/'母版/359_arcade.json')
assert digest(LIBS/'000278.blend')==src['signature'] and digest(M4/'母版/359_arcade.npz')==src['geometry']
sign={}
for k,v in FILES.items():
 p=REV/k
 assert p.stat().st_size==v
 sign[k]=digest(p)
 q=DST/k
 q.parent.mkdir(exist_ok=True,parents=True)
 if not q.exists():shutil.copyfile(p,q)
for f in sorted((E/'扫描').glob('*.jpg')):
 (R18LIB/'扫描').mkdir(exist_ok=True,parents=True)
 shutil.copyfile(f,R18LIB/'扫描'/f.name)
write(CHECK/'输入.json',dict(master=base['scene'],panels={q['relative_file']:q['scene'] for q in panels},libraries=sign,track=digest(TRACK),arcade=src['geometry']))
a=read(D/'track.json.gz')
write(CHECK/'预审.json',dict(scope='九个入口共用 R17.2 实网格，不调整楼形、房间、入口或地形。原放行的建模层沿用原回读。本轮另核英东与松涛园替换。',active_parts=codes,independent_339=True,panels={q['relative_file']:q['regional_interiors']for q in panels},supplement=extra,retained=orig['regions'],track_exclusive=read(TRACK.parent/'旧对象互斥.json'),track_mesh_count=len(a['objects']),roof_targets=src['pieces'],active_default=sum(m[6][0]['status']=='neutral_default'for m in b['mats'])))
write(CHECK/'分区细杆基准.json',{Path(x['relative_file']).name:x['extra']['rods']['totals']['pieces']for x in panels})
print('preflight',len(codes),len(panels),len(sign))
