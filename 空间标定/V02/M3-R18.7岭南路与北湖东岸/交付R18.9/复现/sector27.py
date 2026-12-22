from edition26base import *
PREV=EXT;SOURCES=FILES
RELEASE=W/'交付R18.9';TEMP=W/'工作/沿街';TRACE=W/'复核/沿街';VIZ=W/'对照/沿街'
for p in [TEMP,TRACE,VIZ,RELEASE]:p.mkdir(parents=True,exist_ok=True)
LIB=RELEASE/'装配';MASTER=RELEASE/'南校园_生活区与英东R18.9.blend'
NEXT=[MASTER,*[RELEASE/f.relative_to(PREV)for f in SOURCES[1:]]]
r17=V/'M3-R17全校白模区环境提升';forms=read(r17/'工作/精修/显示计算/原位远景量体.json')['records']
bodies={t['part_id'][-6:]:t for t in read(V/'M2-全校园体量/校内空间数据.json')['mass_outlines']}
prior=read(CHECK24/'分级依据.json')['scenarios']
focus=[r['code']for r in prior if r['tier']=='A'and r['code']not in ['000005','000014','000286','000103']]
def saved(p):
 assert p.resolve().is_relative_to(RELEASE.resolve())
 if p.exists():assert p.stat().st_nlink==1,p
 p.parent.mkdir(exist_ok=True,parents=True);save(p,False)
def stage():
 omit=['岭南林下.blend','原位体量与屋面.blend']
 protected={}
 for line in (PREV/'SHA256SUMS.txt').read_text('utf8').splitlines():
    h,k=line.split('  ',1);src=PREV/k;dest=RELEASE/k
    if src in SOURCES or src.name in omit or k.startswith(('复现/','复核/重开/','现场复看/'))or src.suffix in ('.html','.cmd')or src.name in ['打开说明.md','独立复核.py']:continue
    dest.parent.mkdir(exist_ok=True,parents=True)
    if src.suffix=='.blend':
        if not dest.exists():os.link(src,dest)
        assert src.samefile(dest)and digest(src)==h
        protected[k]=h
    elif not dest.exists():shutil.copyfile(src,dest)
 write(TRACE/'只读库.json',protected)
 print(len(protected),flush=True)
if __name__=='__main__':stage()
