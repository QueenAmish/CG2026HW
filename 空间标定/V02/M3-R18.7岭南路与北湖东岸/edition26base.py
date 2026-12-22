from sector25 import *
import shutil,os
B29=next((SCHOOLS/'批次29').glob('000286*'));BASE=OUT
EXT=W/'交付R18.8';DATA=W/'工作/北湖东';CHECK=W/'复核/北湖东';PICS=W/'对照/北湖东'
for p in [EXT,DATA,CHECK,PICS]:p.mkdir(parents=True,exist_ok=True)
EXTG=EXT/'装配';MAIN8=EXT/'南校园_北湖东岸及岭南路R18.8.blend';FILES=[MAIN8,*[EXT/f.relative_to(BASE)for f in ENTRY[1:]]]
def prepare():
 fixed={}
 assert read(REPORT/'R187存档.json')['master']==digest(ENTRY[0])
 for row in (BASE/'SHA256SUMS.txt').read_text('utf8').splitlines():
    h,rel=row.split('  ',1);p=BASE/rel;t=EXT/rel
    # Only read-only input libraries are referenced. Never overwrite linked paths.
    if p.suffix=='.blend' and p.parent.name in ('连片分区',BASE.name):continue
    if p.name in ['独立复核.py','去校园漫游.cmd','两堂现场核对.html','打开说明.md','SCX000014.blend','SCX000005.blend','原位体量与屋面.blend','岭南林下.blend','校园地被生境R183.blend'] or rel.startswith(('复核/重开/','复现/','实景校核/')):continue
    if p.suffix=='.blend':
        t.parent.mkdir(exist_ok=True,parents=True)
        if not t.exists():os.link(p,t)
        assert t.samefile(p)and digest(t)==h
        fixed[rel]=h
    else:
        t.parent.mkdir(exist_ok=True,parents=True)
        if not t.exists():shutil.copyfile(p,t)
 write(CHECK/'共享基线.json',fixed)
 print('R18.8',len(fixed),flush=True)
if __name__=='__main__':prepare()
