"""Seal only after the independent checklist, repeat open and equal-camera checks pass."""
from center195 import *
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
from PIL import Image
import os
a=read(V/'总图独立回读.json');b=read(V/'室内漫游核验.json');c=read(V/'启动面板联测.json')
assert a['sha']==b['sha']==c['sha']==sha(delivery)
assert sha(baseline)==sig0
assert a['cameras']==75 and c['views']==75 and len(c['routes'])==28
assert len(b['trips'])==19 and all(not r['fail']for r in b['trips'])
assert not any(a[k]for k in ['crossings','library','missing','unpacked','retained_old','tree_routes','no_nodes','legacy_footprints_in_access'])
assert all(not r[2]for r in a['walk'])
assert all(r[1]==48 and abs(r[-1])<=.03 for r in a['tree_contacts'])
assert all(not r[2]for r in read(V/'地被裁切.json'))
for w in a['bodies'].values():
 assert w['error_m']<.01 and not any(w[k]for k in ['missing_fixtures','missing_paths','terrain_through_walk','absent_feet','blockers','indoor_ground_high'])
 if 'basement'in w:assert w['basement'][1]==0
assert all(x['outside']==0 for x in a['details']['court'])
assert all(not x[2]for x in a['details']['footway_checks'])
assert len(list((R/'照片').glob('*/*.png')))==40
assert all(x['peak_watt_error']<.00001 for x in a['details']['lamp_controls'])
assert all(abs(x[3])<.03 for q in a['details']['bicycles']for x in q)
sys.path.insert(0,str(batch.parent/'共享'))
from update_review import current_fingerprints
wr('冻结文件核对',current_fingerprints(batch.parent))
for src in ('runtime195.py','sign195.py'):copyfile(D/src,R/'复现脚本'/src)
tag=R/'SHA256SUMS.txt'
z=D/'SYSU-R19.5-影像对照.zip'
front="""# 影像版 · 康乐园 R19.5

解压全部内容后用浏览器打开「从门前到室内.html」。本包用于查看 20 组同机位对比及实景出处、路线列表和测试记录。完整 Blender 工程与启动脚本保留在工作站的中轴草坪R19.5 目录，没有复制到本影像包。

[六栋速览](总览.png)　[照片对照](从门前到室内.html)　[取证说明](资料与建模依据.md)　[路线清单](漫游路线.csv)
"""
with ZipFile(z,'w',allowZip64=True)as pack:
 for name in ['从门前到室内.html','总览.png','资料与建模依据.md','evidence.json','漫游路线.csv','照片','复验']:
    p=R/name
    for q in (sorted(p.rglob('*'))if p.is_dir()else [p]):
        if q.is_file():
            pack.write(q,q.relative_to(R).as_posix(),compress_type=ZIP_STORED if q.suffix=='.png'else ZIP_DEFLATED)
 pack.writestr('打开说明.md',front.encode('utf8'))
with ZipFile(z)as archive:
 assert archive.testzip()is None
 for k in archive.namelist():
    if k=='打开说明.md':continue
    assert not k.startswith('/')and '..'not in Path(k).parts
    with archive.open(k)as p:assert hashlib.file_digest(p,'sha256').hexdigest()==sha(R/k)
    if k.endswith('.png'):
        with archive.open(k)as p,Image.open(p)as im:im.verify()
wr('交付核对',dict(project=delivery.name,project_hash=a['sha'],prior_hash=sig0,photo_package=z.name,package_hash=sha(z),package_bytes=z.stat().st_size,inside_pairs=8,exterior_and_corridor_pairs=12))
files=sorted(p for p in R.rglob('*') if p.is_file()and p!=tag)
tag.write_text(''.join(sha(p)+'  '+p.relative_to(R).as_posix()+'\n'for p in files),'utf8')
print('OK',len(files),z.stat().st_size,a['sha'],flush=True)
