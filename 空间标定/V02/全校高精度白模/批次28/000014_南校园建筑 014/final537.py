"""Verify all visual frames, room links and support data against the saved 537 pair."""
from pathlib import Path
import json,hashlib,struct
R=Path(__file__).resolve().parent
def read(p):return json.loads((R/p).read_text('utf8'))
def digest(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
m=digest('model.blend');s=digest('scene.blend')
v=read('机位.json');tag=read('visual/回读视图.json')
assert set(v)==set(tag)=={p.stem for p in (R/'visual').glob('*.png')}
for k,t in tag.items():
    p=R/'visual'/(k+'.png')
    assert v[k]==t['settings'] and (s if v[k].get('pbr') else m)==t['model_sha256'],k
    assert t['png_sha256']==digest(p),p
    assert t['surface_sha256']==digest('R17场地窗口.npz')
    assert t['map_scene_sha256']==read('R17原位设计.json')['source']
    dims=struct.unpack('>II',p.read_bytes()[16:24])
    assert list(dims)==v[k]['dims'] and min(dims)>=480
    if k.startswith('film'):assert dims[0]==2*dims[1]
files=['独立自检.json','单栋追加自检.json','保存实网专项复核.json','宣传片机位与净空.json','屋面与接地复核.json','细杆接合验收.json']
for f in files:assert read(f)['passed'],f
q=read(files[2]);assert q['sha256']==m and q['scene_sha256']==s and q['import']['geometry_exact']
for f in files[4:]:assert read(f)['model_sha256']==m and read(f)['scene_sha256']==s
assert read(files[3])['sha256']==s and read(files[0])['required_views_verified']==13
assert read('model.json')['part_id']==read('campus_input.json')['part_id']
assert not read('道路邻栋与树脚.json')['tree_inside']
for t in read('evidence.json')['records']:
    for shot in t.get('images',[]):
        path=R/'私有取证'/shot['name']
        if path.exists():assert digest(path)==shot['sha256']
items=files+['contacts_R172.json','contacts_R172_east.json','建筑与入口外廓.geojson','地下层墙芯裁地.geojson',
           '北侧辅助门槛.geojson','施工图量读.json','道路邻栋与树脚.json','同坐标叠图.png','机位.json','visual/回读视图.json',
           '骨架.json','model.json','evidence.json','资料与建模依据.md','建模与复核.md','宣传片机位.md']
report=dict(passed=True,state='submitted_for_review',part_id=read('model.json')['part_id'],model_sha256=m,scene_sha256=s,
    geometry_sha256=q['geometry_sha256'],geometry=q['import'],views=len(v),pbr=sum(bool(i.get('pbr'))for i in v.values()),
    control_files={f:digest(f)for f in items})
(R/'单栋交接核验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
print('ready',len(v),m,s,q['import'])
