from pathlib import Path
import sys
BASE21=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE21.parent/'M3-R18.2校道广场与园林'))
from land20 import *
DIST=BASE21/'交付'
WORK21=BASE21/'工作'
VIS21=DIST/'检查图/绿地'
QC21=DIST/'复核/绿地'
SCENE=DIST/'南校园_连续绿地R18.3.blend'
ENV21=DIST/'装配/南校园地表与景观.blend'
FOREST21=DIST/'装配/岭南林下.blend'
ROADS21=DIST/'装配/道路收口.blend'
REG=read(QC/'输出场景.json')
PANELS=sorted((REL/'连片分区').glob('*.blend'))
def save21(p):
 import bpy
 assert p.resolve().is_relative_to(BASE21)
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
def dest(i):
 return SCENE if i==0 else DIST/'连片分区'/PANELS[i-1].name
def stage():
 for r in (REL/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
    sha,k=r.split('  ',1)
    p=REL/k
    assert digest(p)==sha,k
    if k.startswith('复现/')or k in ['打开说明.md','技术报告.md']:continue
    t=DIST/(SCENE.name if k==MASTER20.name else k)
    t.parent.mkdir(exist_ok=True,parents=True)
    if not t.exists():shutil.copyfile(p,t)
    assert digest(t)==sha,k
 write(QC21/'原版校验.json',dict(master=digest(MASTER20),manifest=digest(REL/'SHA256SUMS.txt'),libs=REG['libraries']))
 print('verified',len(REG['libraries']))
if __name__=='__main__':stage()
