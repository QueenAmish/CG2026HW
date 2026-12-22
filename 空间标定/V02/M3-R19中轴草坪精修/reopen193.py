from base193 import *
from checkrun19 import task
import time
for i in range(240):
 if 'Blender quit'in (D/'afterE193.log').read_text('utf8'):break
 time.sleep(4.)
assert 'Blender quit'in (D/'afterE193.log').read_text('utf8')
task('check193','','check193')
for tag,keys in [('W','06 07 08'),('L','04 05'),('N','01 02 03'),('C','09 13 14')]:
 ret=task('shoot193','after 800 5 '+keys,'after'+tag+'193')
 if ret:
    for zone in keys.split():
        remaining=[r[0]for r in rec('锁定相机.json')if r[0][:2]==zone and not (qdir/'after'/(r[0]+'.json')).exists()]
        if remaining:task('shoot193','after 768 5 '+' '.join(remaining),'retry'+zone+'193')
 print(tag,len(list((qdir/'after').glob('*.png'))),flush=True)
for z,_,_ in zones:
 missing=[r[0]for r in rec('锁定相机.json')if r[0][:2]==z and not (qdir/'after'/(r[0]+'.json')).exists()]
 if missing:task('shoot193','after 768 5 '+' '.join(missing),'catch'+z+'193')
