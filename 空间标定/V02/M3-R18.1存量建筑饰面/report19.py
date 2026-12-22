from scope19 import *
from profiles19 import *
from mapread19 import stats
orig=read(DATA/'prior.json')
new=stats(VIEW/'饰面_校园总览.png',DATA/'饰面_校园总览_id.npz',DATA/'饰面_校园总览_owners.json.gz')
write(DATA/'post.json',new)
assert orig.keys()==new.keys() and len(new)==296
assert all(orig[k]['pixels']==new[k]['pixels'] for k in new)
ev={r['part_id'][-6:]:r for r in read(QA19/'逐栋外观依据.json')}
actual={};all_rows=[];records=[];issue=[]
areas=np.zeros(4);seen=np.zeros((3,5))
for k,name,lv,path,core in MARK:
 if lv not in (1,2):continue
 x=read(DATA/'validation'/(k+'.json.gz'))
 t=read(DATA/'result'/(k+'.json.gz'));assert digest(OUT19/t['path'])==t['result']==x['sha']
 p=read(DATA/'survey'/(k+'.json.gz'));px=p['materials']
 mats=x['materials']
 optical=[n for n,u in mats.items() if u['glass'] and px[n]['src']=='pane' and px[n]['tag']=='wall']
 if optical:issue.append(k)
 q=np.array(x['visible']);seen+=q;assert q[0].sum()>0
 a=np.sum([[f[v]for v in ('area','before','after','r181')]for f in x['areas'].values()],0)
 areas+=a
 matnames=[m for m,r in mats.items()if r['r181']]
 assert matnames and not any(r['default']for r in mats.values())
 assert not any(r['old'] and not r['image']for r in mats.values()),k
 roles=collections.Counter(mats[n]['category']for n in matnames)
 row=dict(code=k,title=name,number=SOURCE.get(k,{}).get('校方楼号',name.split(' ')[0]),core=core,source=x['source'],path=path if path.startswith('连片分区')else CAMPUS.name,before=round(100*a[1]/a[0],2),after=round(100*a[2]/a[0],2),slots=len(mats),textured=sum(v['image']for v in mats.values()),revised=len(matnames),mesh=x['unchanged_meshes'],white_before=orig[k]['neutral_pct'],white_after=new[k]['neutral_pct'],glass=bool(optical),visible_count=round(100*q[2].sum()/q[0].sum(),2),roles=roles,colors=PROFILES[k],evidence=ev[k]['source_note'],basis=ev[k]['state'])
 actual[k]=row
 records.append([row[w]for w in 'code title number source path core before after slots textured revised mesh white_before white_after glass visible_count evidence basis'.split()])
 all_rows.append(dict(code=k,source=t['source'],sha256=t['result'],coverage=x['areas'],first_surface=x['visible'],slots=mats,modified=t['slots'],accents=t['accents']))
write(QA19/'饰面逐槽复查.json.gz',all_rows)
with (OUT19/'建筑材质清单.csv').open('w',encoding='utf-8-sig',newline='')as f:
 w=csv.writer(f);w.writerow('编号 名称 校内编号 模型库 室内入口 核心区 接图面积原% 接图面积新% 在用材质 接图材质 本轮调整材质 未改网格 原鸟瞰亮浅占比% 新鸟瞰亮浅占比% 修正窗玻璃 观察面接图率% 原始依据 颜色精度'.split());w.writerows(records)
write(QA19/'按部件.json',actual)
body=read(DATA/'validation/原位体量与屋面.json.gz')
write(QA19/'体量库复验.json',body)
res=dict(high=len(actual),qualified_meshes=sum(v['mesh']for v in actual.values()),whole_library_area=areas,area_ratios=[v/areas[0] for v in areas],first_surface=seen,weighted_obs=seen.sum(1)/seen[0].sum(),slots=sum(v['slots']for v in actual.values()),textures=sum(v['textured']for v in actual.values()),edited=sum(v['revised']for v in actual.values()),earlier=sum(sum(w['old']for w in x['slots'].values())for x in all_rows),pane_before_wall=issue,base_meshes=body['unchanged_meshes'],base_pbr=sum(t['image']for t in body['materials'].values()),base_slots=len(body['materials']),bright=[sum(i[k]['pale']for k in actual)for i in (orig,new)],extent=sum(orig[k]['pixels']for k in actual))
assert res['high']==115
write(QA19/'实际覆盖.json',res)
print('current',res['bright'],res['extent'],res['slots'],res['edited'],res['base_meshes'],len(issue))
print('highest',sorted([(new[k]['pale'],k,new[k]['neutral_pct'])for k in actual],reverse=True)[:12])
print('increased',[(k,orig[k]['pale'],new[k]['pale'])for k in actual if orig[k]['pale']+120<new[k]['pale']])
