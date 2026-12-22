"""Validate all delivery files for 346. Do not modify the shared review ledger."""
from position import *
import re
from PIL import Image
from datetime import datetime,timezone
def run():
    published=load('保存版原位专项回读.json')
    white=sha(HERE/'model.blend');color=sha(HERE/'scene.blend')
    graph=load('保存版构件接合.json');base=load('自检回读.json');manifest=load('model.json')
    assert published['passed']and published['same_geometry']
    assert published['white']['sha256']==white==graph['white_sha256'] and published['color']['sha256']==color
    assert all(len(graph[k])==0 for k in ['unconnected_to_structure','inverted_volume_alerts','boundary_edge_alerts'])
    assert base['passed']and base['required_views_verified']==11
    assert load('与347追加复核.json')['passed']and len(load('冻结输入只读核验.json'))==11
    assert published['registration_sha256']==sha(HERE/'contacts_R172.json')
    assert not published['color']['external_files'] and all(q['fixture_ids']for q in manifest['rooms'])
    assert len(manifest['paths'])==len(manifest['rooms'])==18
    files=sorted((HERE/'visual').glob('*.png'))
    cameras=load('相机参数.json')
    assert cameras['white_sha256']==white and cameras['color_sha256']==color
    for p in files:
        s=HERE/('scene.blend'if p.name.startswith('彩色_')else'model.blend')
        assert p.stat().st_mtime_ns>=s.stat().st_mtime_ns,p.name
        with Image.open(p)as img:
            assert img.width>=700 and img.height>=480;img.verify()
    assert len(files)>=42
    for file in ['模型交付与复核.md','资料与建模依据.md']:
        for p in re.findall(r'\]\(([^)]*)\)',(HERE/file).read_text('utf8')):
            if not p.startswith(('https:','http:')):assert(HERE/p).is_file(),p
    num={k:sha(HERE/k)for k in ['model.blend','model.json','scene.blend','evidence.json','资料与建模依据.md','contacts_R172.json',
        '自检回读.json','实楼接边.json','建筑与北阶外廓.geojson','附墙花境.geojson','模型交付与复核.md','北面复拍相机.json','保存版原位专项回读.json','保存版构件接合.json','实楼与入口测线.json','相似配准.json','与347追加复核.json','冻结输入只读核验.json']}
    work=[['2026-12-15 12:25:05','2026-12-15 12:42:22','两版 CAD、同址照片与独立骨架'],['2026-12-15 12:42:22','2026-12-15 12:57:37','地表实测与三层建造'],['2026-12-15 12:57:37','2026-12-15 13:12:19','初图、牌墙、设备复位、窗边与檐口修订'],['2026-12-15 13:12:19',datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S'),'独立重开、复验、出图及交接']]
    write('制作方交接.json',dict(**ID,display_revision=REV,building='东北区346栋通讯楼',state='maker_checked_pending_independent_review',
        assembly='R172_Out_000045 and R172_In_000045, already located, no secondary transform',source_surface=published['source_ground_sha256'],signatures=num,images=[p.name for p in files],mesh_digest=published['color']['mesh_digest'],work_UTC=work,
        boundaries=['1948 为施工底图年代标记。北面 2010 可见字样、布篷的现状留待核实。','3 层及单层侧翼基于校图，层高及精确翼幅为推定。','一层继续教育用途有文献。讲学厅延续、42 席、上层分工以及门窗位置根据用途补全。','步行面及树位随大图接回，未单造地坪。']))
    paths=sorted(p for p in HERE.rglob('*')if p.is_file()and not any(t in p.parts for t in ['取证暂存','__pycache__'])and not p.name.startswith('主审')and p.suffix not in ('.sha256','.blend1'))
    (HERE/'制作方锁件.sha256').write_text(''.join(sha(p)+'  '+p.relative_to(HERE).as_posix()+'\n'for p in paths),encoding='utf8')
    print('PASS',len(paths),'files',sum(p.stat().st_size for p in paths),'bytes',len(files),'views',color)
if __name__=='__main__':run()

