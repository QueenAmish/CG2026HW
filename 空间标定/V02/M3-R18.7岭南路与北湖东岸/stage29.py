"""Freeze existing world transforms. Unchanged library data are linked in place. Write ONLY the separate revised 353 asset and scene."""
from seat29 import *
def stage():
 entries={}
 for s in RELEASE.rglob('*.blend'):
    if s in NEXT:continue
    rel=s.relative_to(RELEASE);p=LOCAL/rel
    p.parent.mkdir(exist_ok=True,parents=True)
    if s.name=='000290.blend':
        assert not p.exists() or (not p.samefile(s) and p.stat().st_nlink==1)
        continue
    if not p.exists():os.link(s,p)
    assert p.samefile(s)
    entries[rel.as_posix()]=digest(p)
 assert len(entries)==135
 for f in ['去校园漫游.cmd','校园巡览.py','林下视点.py','漫游路径.csv']:
    d=LOCAL/f;assert not d.exists()or d.stat().st_nlink==1
    d.write_text((RELEASE/f).read_text('utf8').replace(MASTER.name,FINAL.name),'utf8')
 write(OUT/'来源锁定.json',dict(source=digest(MASTER),unchanged=entries,donor=digest(RELEASE/'装配/实网格/000290.blend')))
 print('linked',len(entries),flush=True)
if __name__=='__main__':stage()
