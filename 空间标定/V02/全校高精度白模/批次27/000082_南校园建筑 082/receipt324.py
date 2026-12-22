"""Generate the local work receipt, checking the view registry and local Markdown targets."""
from pathlib import Path
from datetime import datetime,timezone
from hashlib import sha256
import json,sys,re
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
name='交付指纹与工时.json'
def read(p):return json.loads((root/p).read_text('utf8'))
def stamp(file):return sha256(file.read_bytes()).hexdigest()
def run():
    model=read('保存版独立自检.json');views=read('保存版视图.json');end=read('自检记录.json')
    assert end['passed']and end['images_verified']==len(views)
    assert end['white_sha256']==model['model']['sha256']==stamp(root/'model.blend')
    assert end['scene_sha256']==model['scene']['sha256']==stamp(root/'scene.blend')
    assert end['image_register_sha256']==stamp(root/'保存版视图.json')
    for slug,row in views.items():
        assert row['render_sha256']==stamp(root/'visual'/(slug+'.png')),slug
        if not slug.startswith('before_'):assert row['mesh_file_sha256']==stamp(root/row['source'])
    targets=set()
    for file in root.glob('*.md'):
        refs=re.findall(r'\]\(([^)]+)\)',file.read_text('utf8'))
        for t in refs:
            if '://'in t or t.startswith('#'):continue
            path=(root/t).resolve()
            assert path.is_relative_to(root)and path.is_file()and path.stat().st_size>0,t
            targets.add(t)
    files=sorted(p for d in (root,root/'visual') for p in d.iterdir() if p.is_file()and
        p.name not in (name,'主审回读.json')and p.suffix in ('.py','.md','.json','.gz','.geojson','.blend','.png'))
    index={p.relative_to(root).as_posix():dict(sha256=stamp(p),bytes=p.stat().st_size)for p in files}
    after={k:v for k,v in views.items()if not k.startswith('before_')}
    prior={k:v for k,v in views.items()if k.startswith('before_')}
    now=datetime.now(timezone.utc)
    receipt=dict(part_id=end['part_id'],display_revision=end['display_revision'],state='制作自检完成，待独立主审',
        time_utc=now.isoformat(timespec='seconds'),images_R21=len(after),images_R2_before=len(prior),local_links=len(targets),
        runtime=dict(
          previous_R1='2026-12-15，留存首版。未获连续计时记录。',
          resumed='2026-12-20T01:22:12Z',review_and_R2_mesh_lock='2026-12-20T01:37:28Z',
          R21_scope='2026-12-20T01:55:54Z',R21_joint_review='2026-12-20T02:01:48Z',R21_mesh_lock='2026-12-20T02:10:53Z',
          current_session_wall_s=round((now-datetime(2026,12,20,1,22,12,tzinfo=timezone.utc)).total_seconds(),1),
          R21_render_s=sum(v['time_s']for v in after.values()),
          note='当前轮按 UTC 记录。首版取证和前轮计算另计，几何复核、脚本和文档与后台渲染有重叠。后续复跑本脚本的时间不代表原工时。'),
        bytes=sum(p['bytes']for p in index.values()),index=index,
        scope='仅本栋交付目录及 visual 的本地指纹，不含临时资料、旧模型或主审文件。来源、转载权及总装状态须分别确认。')
    (root/name).write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Checked',len(index),'files and',len(targets),'local references.',receipt['bytes'],'bytes.')
if __name__=='__main__':run()
