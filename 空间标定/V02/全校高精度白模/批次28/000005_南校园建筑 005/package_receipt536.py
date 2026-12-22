"""Local integrity receipt. Excludes working photos, cached web originals and the reviewer's separate decision."""
from align536 import *
from datetime import datetime,timezone
import re
def collect():
    record=load('自检记录.json');audit=load('保存版独立自检.json');log=load('保存版视图.json')
    assert record['passed']and all(audit['tests'].values())and record['views_complete']==len(log)
    assert sha(HERE/'model.blend')==record['white_sha256']and sha(HERE/'scene.blend')==record['scene_sha256']
    assert load('室内通道与陈设脚点.json')['source']==record['white_sha256']
    assert load('宣传片关键细节回读.json')['source_sha256']==record['scene_sha256']
    assert sha(HERE/'保存版视图.json')==record['image_registry_sha256']
    anchors=set()
    for f in HERE.glob('*.md'):
        for loc in re.findall(r'\]\(([^)]+)\)',f.read_text('utf8')):
            if '://'in loc or loc.startswith('#'):continue
            dest=(HERE/loc).resolve()
            assert dest.is_relative_to(HERE)and dest.is_file()and dest.stat().st_size>0,dest
            anchors.add(loc)
    name='交付指纹与工时.json'
    paths=[p for folder in (HERE,HERE/'visual')for p in folder.iterdir()if p.is_file()and p.suffix in
        ('.md','.py','.json','.geojson','.gz','.npz','.blend','.png')and p.name not in (name,'主审回读.json')]
    manifest={p.relative_to(HERE).as_posix():dict(sha256=sha(p),bytes=p.stat().st_size)for p in sorted(paths)}
    now=datetime.now(timezone.utc)
    info=dict(**ID,display_revision=REV,checked_at=now.isoformat(timespec='seconds'),
        state='制作自检，未代替主审或全图接合检查',views=len(log),links_checked=len(anchors),
        bytes_total=sum(v['bytes']for v in manifest.values()),manifest=manifest,
        time_utc=dict(evidence_from='2026-12-20T02:45:10Z',plan_sent='2026-12-20T02:57:24Z',
            approval='2026-12-20T02:58:25Z',initial_mesh='2026-12-20T03:21:13Z',
            final_recheck='2026-12-20T03:41:28Z',elapsed_wall_s=round((now-datetime(2026,12,20,2,45,10,tzinfo=timezone.utc)).total_seconds(),2),
            render_s=sum(row['duration_s']for row in log.values())),
        scope='仅单栋目录和 visual，不含私有取证。墙钟时间含重拍、资料整理及交叠计算，复跑本脚本时间与初次交付不同。')
    write(name,info);print('536 receipt',len(manifest),len(log),len(anchors),info['bytes_total'])
if __name__=='__main__':collect()
