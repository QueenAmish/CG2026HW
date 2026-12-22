from axis24 import *
import re,json,html,sys,shutil
from archive21 import pack
from revised24 import verify
from pathlib import Path
def cleanup_links():
 for page in OUT24.glob('*.html'):
    text=page.read_text('utf8')
    if MAIN.name in text:page.write_text(text.replace(MAIN.name,CAMPUS.name),'utf8')
def gallery(final=False):
 target=OUT24/'检查图/中轴与校道';target.mkdir(exist_ok=True,parents=True)
 for f in PIC.glob('*.*'):
    if f.suffix in ['.png','.json']:shutil.copyfile(f,target/f.name)
 tour=read(WD24/'finaltour.json')
 lines=[]
 for n,title in [('草坪低空','怀士堂向北 · 中央草坪低空'),('英东低空','跑道、球场和看台上空'),('东侧沿街','园东路 · 宿舍旁'),('逸仙路南段','逸仙路 · 南段'),('松园路西望','松园路 · 从东向西'),('铜像近看','孙中山铜像 · 侧前方'),('惺亭南阶','从南侧看惺亭'),('双塔嵌花','怀士堂上层 · 花砖剖读')]:
    path='检查图/中轴与校道/'+n+'_更新.png'
    if not (OUT24/path).exists():continue
    lines.append(f'<figure><a href="{path}"><img src="{path}" alt="{title}" loading="lazy"></a><figcaption>{title}</figcaption></figure>')
 atlas=[]
 for f in sorted(target.glob('0? *_更新.png')):
    key=f.name.split('_')[0];path=f.relative_to(OUT24).as_posix()
    atlas.append(f'<figure><a href="{path}"><img src="{path}" alt="{key}" loading="lazy"></a><figcaption>{key}</figcaption></figure>')
 src=(ROOT24/'guide_layout24.html').read_text('utf8')
 for a,b in [('__SVG__',(WD24/'plan.svg').read_text('utf8')),('__DATA__',json.dumps(tour,ensure_ascii=False,separators=(',',':'))),('__GALLERY__',''.join(lines)),('__ATLAS__',''.join(atlas)),('__MODEL__',CAMPUS.name),('__NUM__',str(len(tour))),('__KM__','%.2f'%(sum(len(t['pts'])-1 for t in tour)*.0005))]:
    src=src.replace(a,b)
 if final:assert len(atlas)==8 and len(lines)>=6
 (OUT24/'沿路看校园.html').write_text(src,'utf8')
 print('gallery',len(atlas),len(lines),len(tour),flush=True)
def copydata():
 q=OUT24/'复核/中轴步行';q.mkdir(exist_ok=True,parents=True)
 for p in CHECK24.glob('*'):
    if p.stat().st_size>5:shutil.copyfile(p,q/p.name)
 for p in [ROOT24/'资料与建模依据.md',ROOT24/'evidence.json']:
    shutil.copyfile(p,q/p.name)
 s=OUT24/'复现/中轴步行';s.mkdir(exist_ok=True,parents=True)
 for f in ROOT24.glob('*.py'):shutil.copyfile(f,s/f.name)
 for name in ['guide_layout24.html','priority_layout24.html']:shutil.copyfile(ROOT24/name,s/name)
 for f in ['去校园漫游.cmd','打开说明.md','技术报告.md']:
    if (ROOT24/f).is_file():(OUT24/f).write_bytes((ROOT24/f).read_text('utf8').replace('\r\n','\n').replace('\n','\r\n').encode('utf8'))
def release():
 cleanup_links();gallery(True);copydata()
 for doc in OUT24.glob('*.html'):
    for h in re.findall(r'(?:href|src)="([^"]+)"',doc.read_text('utf8')):
        if any(s in h for s in ['#',':','{','+','http']):continue
        assert (OUT24/h).is_file(),(doc,h)
 for key in ['双塔嵌花','惺亭南阶','铜像北望台']:
    a,b=[read(PIC/f'{key}_{t}.json')for t in ['更新','原版']]
    assert np.max(np.abs(np.array(a['camera'])-b['camera']))<.00001 and a['lens']==b['lens']
 libs=verify(OUT24,'R18.6')
 rec=read(DELIVERY/'复核/东区与怀士堂/最终装配.json')
 changed=[k for k,d in libs.items()if rec['libraries'].get(k)!=d]
 print('links',len(libs),changed,flush=True)
 write(OUT24/'复核/中轴步行/保存清单.json',dict(revision='R18.6',campus=digest(CAMPUS),changed=changed,libraries=libs,passed=True))
 pack(OUT24,'R18.6')
if __name__=='__main__':
 if 'final'in sys.argv:release()
 else:cleanup_links();gallery();copydata()
