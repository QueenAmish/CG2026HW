from base23 import *
import csv,re,hashlib,zipfile,py_compile
from gallery23 import rows,html,evidence,copybase
from report23 import docs
from archive21 import pack
def location():
 p=DELIVERY/'复核/东区与怀士堂'
 p.mkdir(exist_ok=True,parents=True)
 for f in QA.iterdir():
    if f.is_file()and f.suffix in ('.json','.gz','.csv') and not f.stem.startswith('场景'):
        shutil.copyfile(f,p/f.name)
 for h in [*ORIG.glob("*.html"),*ORIG.glob("*.csv")]:
    s=h.read_text('utf8').replace(SOURCE.name,MAIN.name)
    if h.name=='校园导览.html':
        s=s.replace('R18.4','R18.5').replace('检查图/近景/R184_校园总览.png','检查图/东区与怀士堂/校园全图_更新.png')
        s=s.replace('href="球场与校道对照.html">最新对照','href="现场对照.html">最新对照').replace('>绿地近景</a>','>绿地近景</a><a class="pill" href="球场与校道对照.html">旧版留档</a>')
    elif h.suffix=='.html':s=s.replace('<nav>','<nav><a href="现场对照.html">R18.5</a>',1)
    (DELIVERY/h.name).write_text(s,'utf8')
 s=(ORIG/'415柱脚复核.py').read_text('utf8').replace('*R18.4.blend','*R18.5.blend')
 (DELIVERY/'415柱脚复核.py').write_text(s,'utf8')
 folder=DELIVERY/'复现'/'东区与怀士堂'
 folder.mkdir(exist_ok=True,parents=True)
 for f in sorted(HOME.glob('*.py')):
    if f.name not in ('desk23.py','refs23.py','more23.py','ortho23.py','localcontact23.py'):
        py_compile.compile(str(f),cfile=str(WORK/(f.stem+'.pyc')),doraise=True)
        shutil.copyfile(f,folder/f.name)
 for q in ('绿地','近景'):
    src=ORIG/'复现'/q
    if src.exists():shutil.copytree(src,DELIVERY/'复现'/q,dirs_exist_ok=True)
def picturemeta(p):
    m=read(p.with_suffix('.json'))
    assert (m.get('image')or m.get('image_sha')or m.get('hash_image'))==digest(p),p
    return m
def compare(check=False):
    copybase();html(False);html(True);evidence();docs()
    paires=[]
    for title,*rest in rows:
        before=PRE/(title+'_原版.png');after=PRE/(title+'_更新.png')
        if not before.exists() or not after.exists():
            if check:raise ValueError(title)
            continue
        a=picturemeta(before);b=picturemeta(after)
        if check:
            assert (a.get('hash')or a.get('scene_sha'))==digest(SOURCE),title
            assert b.get('hash')==digest(MAIN),title
        if 'matrix' in b:
            cam=a.get('camera',a.get('projection'));assert cam==b['camera'],(title,cam)
        else:
            assert max(abs(np.array(a['camera'])-b['camera']).ravel())<.00001 and abs(a['lens']-b['lens'])<1.e-5,title
        paires.append(title)
    print('pairs',len(paires),flush=True)
    if check:
        assert len(paires)==len(rows)==12
        for p in (PRE/'怀士堂构造').glob('*.png'):
            data=picturemeta(p);assert data['input_sha']==digest(HUA if '_新'in p.name else was(HUA))
        write(QA/'同机位核对.json',dict(pairs=paires,source=digest(SOURCE),latest=digest(MAIN)))
        shutil.copytree(PRE,DELIVERY/'检查图/东区与怀士堂',dirs_exist_ok=True)
        location()
def verify():
    assert digest(ORIG/'SHA256SUMS.txt')==read(QA/'基线.json')['archive']
    for line in (ORIG/'SHA256SUMS.txt').read_text('utf8').splitlines():
        sha,k=line.split('  ',1);assert digest(ORIG/k)==sha,k
    original=read(ORIG/'复核/近景/保存版.json')
    libs={k:digest(DELIVERY/k)for k in original['libraries']}
    changed=[k for k,v in libs.items()if original['libraries'][k]!=v]
    expected=set(p.relative_to(DELIVERY).as_posix()for p in (HUA, GREEN, GEO, RD, GROUNDCOVER,DELIVERY/'装配/英东运动场.blend'))
    assert set(changed)==expected,changed
    assert len(libs)==129 and len(list(DELIVERY.rglob('*.blend')))==138
    region=set()
    for i in range(9):
        result=read(QA/f'场景{i}.json')
        assert result['passed'] and result['revision']=='R18.5'and result['libraries']==129
        assert result['sha256']==digest(path23(i))and not(result['missing']or result['unpacked'])
        assert len(result['mapped_by_code'])==115 and result['hall129detail']==5
        assert result['plant185']==read(QA/'群落装配.json')['total']
        assert sum(s['count']for s in read(QA/f'弧边清理{i}.json'))==2
        region.update(result['regional'])
        write(DELIVERY/f'复核/重开/{i}.json',result)
    assert len(region)==98
    assert all(t['none']==t['uncovered']==0 and t['max_delta']<.02 for t in read(QA/'实铺断面.json'))
    assert read(QA/'地被复验.json')['over3mm']==0
    assert all(t[2]>10 for t in read(QA/'花格正投射线.json'))
    assert not read(QA/'final-看台读数.json')['crossings']and not read(QA/'final-看台读数.json')['controls']
    assert all(t['sections']==1 for t in read(QA/'分段看台重建.json')['segments'])
    for a,b in zip(read(WORK/'direct-seat.json.gz')['seats'][8:20],read(WORK/'final-seat.json.gz')['seats'][8:20]):
        assert abs(np.asarray([a['lo'],a['hi']])-np.asarray([b['lo'],b['hi']])).max()<.001
    for h in DELIVERY.glob('*.html'):
        txt=h.read_text('utf8')
        assert SOURCE.name not in txt and 'file:///' not in txt,h
        for k in re.findall(r'href="([^"]*)"',txt):
            if any(tag in k for tag in ['#','http',':','{','+']):continue
            assert (DELIVERY/k).is_file(),(h.name,k)
    doc=dict(master=digest(MAIN),libraries=libs,changed=changed,revision='R18.5',scope='model consistency; not ground truth',verified=True)
    write(QA/'最终装配.json',doc);write(DELIVERY/'复核/东区与怀士堂/最终装配.json',doc)
    print('129 libraries * 9, 98 interiors, changed',changed,flush=True)
def lite():
    staging=[DELIVERY/'现场对照.html',DELIVERY/'技术报告.md',*(DELIVERY/'检查图/东区与怀士堂').rglob('*.png')]
    z=HOME/'R18.5-现场对照与原图.zip'
    with zipfile.ZipFile(z,'w')as dest:
        for p in staging:
            if p.suffix=='.html':
                txt=p.read_text('utf8')
                txt=txt.replace('<a href="校园导览.html">校园导览</a>','')
                txt=txt.replace('<a href="'+MAIN.name+'">Blender 总图 ↗</a>','<a href="检查图/东区与怀士堂/校园全图_更新.png">全校鸟瞰 ↗</a>')
                dest.writestr(p.name,txt.encode('utf8'))
            else:dest.write(p,p.relative_to(DELIVERY).as_posix())
    with zipfile.ZipFile(z)as archive:assert archive.testzip()is None
    print(z.name,z.stat().st_size,flush=True)
if __name__=='__main__':
 for a in sys.argv[1:]:
    if a=='stage':compare();location()
    if a=='final':compare(True);verify();lite()
    if a=='pack':pack(DELIVERY,'R18.5')
