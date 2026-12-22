import sys
from pathlib import Path
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME.parent/'M3-R18.3连续绿地与近景'))
from detail22 import *
from detail22 import OUT as ORIG, HOST as SOURCE
HOME=Path(__file__).resolve().parent
WORK=HOME/'工作';QA=HOME/'复验';PRE=HOME/'对照'
OLD=BASE22/'分区截图'
HALL=HOME.parent/'全校高精度白模/批次01/000129_怀士堂'
# Independent scene copy. Keep the working and comparative records with the campus workspace.
DELIVERY=Path.home()/'Documents'/'SYSU-R18.5'/'交付'
MAIN=DELIVERY/'南校园_东区院落与怀士堂R18.5.blend'
GEO=DELIVERY/'装配/南校园地表与景观.blend'
RD=DELIVERY/'装配/道路收口.blend'
GREEN=DELIVERY/'装配/岭南林下.blend'
HUA=DELIVERY/'装配/实网格/000129.blend'
GROUNDCOVER=DELIVERY/'装配/校园地被生境R183.blend'
def path23(i):return MAIN if not i else DELIVERY/'连片分区'/PANELS[i-1].name
def was(dst):return SOURCE if dst==MAIN else ORIG/dst.relative_to(DELIVERY)
def save23(p):
 import bpy
 assert p.resolve().is_relative_to(DELIVERY.resolve())
 bpy.context.preferences.filepaths.save_version=0
 assert 'FINISHED'in bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
def stage():
 copied=0
 for line in (ORIG/'SHA256SUMS.txt').read_text('utf8').splitlines():
    sha,rel=line.split('  ',1);p=ORIG/rel
    assert digest(p)==sha,p
    if rel in ('技术报告.md','打开说明.md','独立复核.py')or rel.startswith('复现/'):continue
    dst=MAIN if p==SOURCE else DELIVERY/rel
    dst.parent.mkdir(exist_ok=True,parents=True)
    if not dst.exists():shutil.copyfile(p,dst)
    assert digest(dst)==sha,dst
    copied+=1
 write(QA/'基线.json',dict(archive=digest(ORIG/'SHA256SUMS.txt'),main=digest(SOURCE),parent='R18.4',staged=copied,scope='campus coordinates unchanged; derivative display only'))
 print('verified',copied)
if __name__=='__main__':stage()
