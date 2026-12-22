from sector25 import *
import os,shutil
editable=[active24(g)for g in [GEO,GREEN,GROUNDCOVER]]+[OUT24/'装配/原位体量与屋面.blend']
def prepare():
 prior=read(REPORT/'冻结核验.json')
 assert all(prior[k]==v for k,v in read(SCHOOLS/'全校建筑推进台账.json')['frozen_inputs_sha256'].items())
 assert len(prior)==11
 fixed={};copied=[]
 for line in (OUT24/'SHA256SUMS.txt').read_text('utf8').splitlines():
    sha,rel=line.split('  ',1);p=OUT24/rel
    if rel.startswith(('装配/','公共设施/')) and p.suffix=='.blend':
        assert digest(p)==sha,rel
        if p in editable:continue
        dest=OUT/rel;dest.parent.mkdir(exist_ok=True,parents=True)
        # Inputs never targeted by generation code. Preserve all internal paths.
        if not dest.exists():os.link(p,dest)
        assert p.samefile(dest)
        fixed[rel]=sha
    elif rel.startswith('复核/') and not rel.startswith('复核/重开/')or rel in ['林下视点.py','校园巡览.py','漫游路径.csv','建筑材质清单.csv','道路节点.csv','道路逐线清单.csv','归档核验.py']:
        dest=OUT/rel;dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.exists():shutil.copyfile(p,dest)
        copied.append(rel)
 assert len(fixed)==125,len(fixed)
 for k in CODES:
    assert read(REPORT/(k+'独立白模.json'))['passed']
    src=H[k]/'scene.blend';dest=SINGLE/'新增入图库'/('SCX'+k+'.blend')
    dest.parent.mkdir(exist_ok=True,parents=True)
    if not dest.exists():shutil.copyfile(src,dest)
    assert digest(src)==digest(dest)
 write(REPORT/'复用基线.json',dict(reused_libraries=fixed,prior_files=copied,manifest=digest(OUT24/'SHA256SUMS.txt'),equivalent_parent='SYSU-R18.6',standalone_inputs={k:digest(H[k]/'scene.blend')for k in CODES}))
 print('staged',len(fixed),len(copied),shutil.disk_usage(OUT).free)
if __name__=='__main__':prepare()
