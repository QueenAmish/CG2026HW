from profiles19 import *
prior=read(DATA/'prior.json')
ledger=read(LEDGER)
refs=read(DATA/'取证.json')
profiles=[]
for k in CODES:
 v=next(t for t in ledger['parts']if t['part_id'].endswith(k))
 a=(HIGH/v['directory']).resolve()
 if not (a/'evidence.json').is_file() and not any(a.glob('*.md')):a=next(p for p in HIGH.glob('批次*/'+k+'*') if (p/'evidence.json').is_file())
 q=read(DATA/'survey'/(k+'.json.gz'));sm=q['seen']['samples']
 seg=DATA/'segments'/(k+'.json.gz')
 record=dict(part_id=v['part_id'],geometry_revision=v['geometry_revision'],entity_id=v['entity_id'],name=NAMES[k],display=PROFILES[k],
    state='inferred',massing_changed=False,source_reference=a.relative_to(V02).as_posix(),evidence={p.name:digest(p)for p in list(a.glob('evidence.json'))+list(a.glob('*.md'))},model=digest(OLD/file_for(k)),views=['top','south','east','north','west'],screen=prior[k],
    visible_slots={n:list(map(float,val)) for n,val in sm.items()},source_note=SOURCE.get(k,{}).get('室外设计依据','沿用本栋已登记构件与现有照片比对'),uncertainty=SOURCE.get(k,{}).get('待核','室内饰面与局部用料待核'),material_age='display parameter only',segments=digest(seg)if seg.exists()else None)
 links=[dict(url=x['url'],sha256=x['sha256'],state='reference') for x in refs if x['code']==k and x.get('sha256') and k!='000291']
 if links:record['additional_reference']=links
 profiles.append(record)
assert len(profiles)==115 and all(v['evidence']for v in profiles),[r['name']for r in profiles if not r['evidence']]
write(QA19/'逐栋外观依据.json',profiles)
write(QA19/'源场与预审.json',dict(original=digest(TARGET),entrypoints=[read(p)['sha256'] for p in sorted((CHECK/'重开').glob('*.json'))],source='R18，原版总图与八分区校验后仅材质修订。',road='保留原记录，20 个节点待看',sites='本版不移动几何与通行面，使用原始场地接合记录与本次几何指纹复核。',prior_roads=read(CHECK/'成品实面交接.json'),before=digest(VIEWS/'合版_校园总览.png')))
print(len(profiles),sum(bool(r['visible_slots'])for r in profiles))
