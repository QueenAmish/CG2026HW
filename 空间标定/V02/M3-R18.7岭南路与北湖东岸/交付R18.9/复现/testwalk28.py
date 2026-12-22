import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
import runpy
s=bpy.context.scene
s['r186_edition']='R18.6';s['照明 · 351 商服']=1;s['照明 · 219 工作灯']=1
d=runpy.run_path(str(RELEASE/'校园巡览.py'));d['register']()
prop=bpy.context.window_manager.sysu186
results=[]
assert len(d['ROADS'])==36
before=s.camera
for i,row in enumerate(d['ROADS']):
 prop.route=str(i)
 if row.get('inside'):assert prop.mode=='FOOT'
 length=d['distance_of'](row)
 checks=[]
 for mode in ['FOOT','AIR']:
    prop.mode=mode;prop.reverse=False
    for progress in [0.,.4,22.,44.2,65.,90.,99.4,100.]:
        prop.along=progress
        ob=d['station'](s,prop)
        assert s.camera==ob and ob.type=='CAMERA'
        pt=d['along'](row,length*progress/100)
        assert abs((ob.location-pt).z-(1.63 if mode=='FOOT'else 43.))<.0001
        for sign in [False,True]:
            p,v=d['pose'](row,length*progress/100,reverse=sign,fly=mode=='AIR')
            assert abs(v.length-1)<.001 and np.isfinite(v).all() and np.isfinite(p).all()
        checks.append([mode,progress])
    prop.along=50.
    bpy.ops.view3d.sysu186_move(metres=.25)
    assert abs(prop.along-50.-25./length)<.00003
 results.append(dict(id=i,name=row['title'],length=length,tested=len(checks)*2))
d['leave'](s);d['unregister']()
assert s.camera==before and not d['tmp'](s)
write(TALK/'巡览脚本复验.json',dict(script=digest(RELEASE/'校园巡览.py'),routes=results,restored=True))
print('all 36 routes and restore passed')
