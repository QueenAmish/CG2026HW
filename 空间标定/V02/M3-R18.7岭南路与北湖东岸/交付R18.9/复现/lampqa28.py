import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
s=op(MASTER);s.view_layers[0].update()
switches={'219':'照明 · 219 工作灯','351':'照明 · 351 商服','net':'照明 · 网球场','gate':'照明 · 松涛南门'}
groups={'219':[o for o in s.objects if o.get('r189_beam')],
        '351':[o for o in s.objects if o.get('r189_watts')is not None],
        'net':[o for o in s.objects if o.type=='LIGHT'and str(cid(o)).startswith('R189/TENNIS/L')],
        'gate':[o for o in s.objects if o.type=='LIGHT'and str(cid(o)).startswith('R189/CH359/')]}
clock='照明 · 00 时段';tests=[]
for t,on in [(0,1),(1,1),(2,1),(0,0),(1,0),(2,0)]:
 s[clock]=t
 for k in switches.values():s[k]=on
 s.update_tag();s.frame_set(s.frame_current);s.view_layers[0].update()
 row={key:dict(all=len(ob),active=sum(float(x.data.energy)>.01 for x in ob),sumW=round(sum(float(x.data.energy)for x in ob),2))for key,ob in groups.items()}
 print('light response',t,on,row,flush=True);tests.append(row)
assert [r['net']['active']for r in tests]==[0,6,0,0,0,0]
assert [r['219']['active']for r in tests]==[38,38,8,0,0,0]
assert [r['gate']['active']for r in tests]==[5,5,0,0,0,0]
assert [r['351']['active']for r in tests]==[60,60,1,0,0,0]
write(TALK/'灯组日夜.json',dict(results=tests,model=digest(MASTER),success=True))
