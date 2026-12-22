"""Check the exact saved pair, context, contacts, view lineage and sealed original."""
from pathlib import Path
import json,struct,hashlib
R=Path(__file__).resolve().parent
def read(p):return json.loads((R/p).read_text(encoding='utf8'))
def sha(p):
    with (R/p).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def verify():
    model=read('model.json');shots=read('机位.json');views=read('visual/回读视图.json')
    main=read('独立自检.json');specific=read('保存实网专项复核.json')
    site=read('总图原位与节点复核.json');gate=read('门挡与双扇复核.json')
    overlay=read('同坐标核对.json');app=read('单栋追加自检.json')
    joints=read('细杆接合验收.json')
    assert all(d['passed'] for d in [main,specific,site,gate,app,joints])
    assert main['required_views_verified']==10 and len(model['rooms'])==main['rooms']
    assert main['control_point_count']==len(model['control_points'])
    assert app['parts'][0]['mesh_count']==main['components']
    m=sha('model.blend');s=sha('scene.blend')
    assert specific['sha256']==m and specific['scene_sha256']==s
    assert all(d['model_sha256']==m and d['scene_sha256']==s for d in (site,gate,overlay,joints))
    assert set(shots)==set(views)=={p.stem for p in (R/'visual').glob('*.png')}
    def picture(path,v,source_sha):
        with (R/path).open('rb') as f:hdr=f.read(24)
        assert hdr[:8]==b'\x89PNG\r\n\x1a\n'
        w,h=struct.unpack('>II',hdr[16:])
        assert w>=700 and h>=480
        assert v['model_sha256']==source_sha and sha(path)==v['png_sha256'],path
        assert v['surface_sha256']==site['ground_sha256'] and v['map_scene_sha256']==site['map_scene_sha256']
    for k,v in views.items():
        assert v['settings']==shots[k]
        picture('visual/'+k+'.png',v,s if shots[k].get('pbr') else m)
    pair={}
    original='封存/01首版/'
    for f,h in [('model.blend','1fbee58a0c9689a679cb3e2a6756903e9e9f1542655a748da0852609fb424d35'),
                ('scene.blend','002b18d50568db300370e10d9dc5e7e63d870bd1c48620108f9a44854854ebf1')]:
        assert sha(original+f)==h;pair[f]=h
    old=read(original+'visual/回读视图.json')
    for k,v in old.items():
        assert v['settings']==views[k]['settings']
        picture(original+'visual/'+k+'.png',v,pair['model.blend'])
    joints_old='封存/02门挡版/'
    oldshots=read(joints_old+'visual/回读视图.json')
    prior_pair={'model.blend':sha(joints_old+'model.blend'),'scene.blend':sha(joints_old+'scene.blend')}
    assert prior_pair['model.blend']=='56ca1945bd0ea5f027214731d214c62c5131399f8e4d7b91eac74ed8af51d47a'
    assert prior_pair['scene.blend']=='7eab53d384ab789c3bf961f46e18ee7f8552bc8d3278e71c8dea7822ffa4b8a9'
    for k,v in oldshots.items():
        assert v['settings']==views[k]['settings'],k
        picture(joints_old+'visual/'+k+'.png',v,prior_pair[v['source']])
    frozen=dict(site['inputs'])
    for filename in ['campus_input.json','terrain_input.json.gz','施工底图解析.json','R17原位设计.json']:
        frozen[filename]=sha(filename)
    for filename,h in frozen.items():
        assert sha(filename)==h==sha(original+filename)==sha(joints_old+filename),filename
    assert sha('总图实面_R172.npz')==site['ground_sha256']
    local=R/'私有取证'
    if local.exists():
        for k,photo in [('DETAIL','058.jpg'),('COURT','273.jpg'),('USE','059.jpg'),('HALL21','会议2021.jpg'),
                ('HALL22','会议2022.jpg'),('CONF','483651.jpg'),('BASEPLATE','499661.jpg')]:
            rec=next(r for r in read('evidence.json')['records'] if r['id']==k)
            assert sha(local/photo)==rec['sha256']
    release=dict(passed=True,state='submitted_for_review',part_id=model['part_id'],revision=model['design_revision'],
         model_sha256=m,scene_sha256=s,geometry_sha256=specific['geometry_sha256'],
         meshes=specific['import']['counts'],vertices=specific['import']['vertices'],white_views=sum(not v.get('pbr') for v in shots.values()),
         color_views=sum(bool(v.get('pbr'))for v in shots.values()),view_count=len(views),original=pair,
         matched_prior_views=list(old),door_revision=prior_pair,matched_before_tubes_views=list(oldshots),
         unchanged_field_inputs=frozen,readbacks={k:sha(k) for k in [
         '独立自检.json','单栋追加自检.json','保存实网专项复核.json','总图原位与节点复核.json','门挡与双扇复核.json',
         '机位.json','visual/回读视图.json','资料与建模依据.md','evidence.json','model.json','骨架.json',
         '同坐标叠图.png','同坐标核对.json','照片机位复算.json','总图实面_R172.json','建模与复核.md','同机位核对.html',
         '细杆接合验收.json','craft/tubework.py','craft/tube_audit.py','细杆与话筒返修.md']})
    (R/'单栋交接核验.json').write_text(json.dumps(release,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(model['part_id'],len(views),'matched',len(old),'same inputs',len(frozen),m,s)
if __name__=='__main__':verify()
