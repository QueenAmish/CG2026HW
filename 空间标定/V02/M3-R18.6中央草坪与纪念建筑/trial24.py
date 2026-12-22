import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
import runpy,math
api=runpy.run_path(str(OUT24/'校园巡览.py'))
api['register']()
s=bpy.context.scene;cam=s.camera;s['r186_edition']='R18.6'
prop=bpy.context.window_manager.sysu186
count=0
for i,r in enumerate(api['ROADS']):
 prop.route=str(i)
 for mode in ['FOOT','AIR']:
    prop.mode=mode
    prop.turn=0;prop.tilt=0
    for t in [0,23.,50,87.,100]:
        prop.along=t
        x=api['station'](s,prop)
        assert s.camera==x and abs(x.data.lens-29.)<.1
        assert min(a[2] for a in r['pts'])>0
        assert all(math.isfinite(a)for a in [*x.rotation_euler,*x.location]);count+=1
    prop.reverse=True
    assert 'FINISHED' in bpy.ops.view3d.sysu186_move(metres=1)
    prop.reverse=False
api['leave'](s)
assert cam==s.camera and not api['tmp'](s)
api['unregister']()
print('verified',count,len(api['ROADS']),flush=True)
write(CHECK24/'巡览控制测试.json',dict(cases=count,routes=len(api['ROADS']),restored=True,scope='Blender background · registration, view transformations and cleanup'))
