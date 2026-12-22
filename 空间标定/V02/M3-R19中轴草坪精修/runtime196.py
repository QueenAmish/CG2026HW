"""Test the same Python text that ships with this edition, including camera transitions."""
import bpy,sys,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context196 import *
R=root196;V=qa196;delivery=target196;wr=journal
s=openfile(delivery);saved=s.camera
def run(script,name):
 source=(R/script).read_text('utf8');m=types.ModuleType(name);sys.modules[name]=m
 exec(compile(source,script,'exec'),m.__dict__);m.register();return m
walk=run('校园与入楼巡览.py','walk195')
station=run('全区取景.py','views195')
assert walk.SYSU190_PT_panel.poll(bpy.context)
wm=bpy.context.window_manager;prop=wm.sysu190
tests=[]
for j,r in enumerate(walk.ROADS):
    prop.route=str(j);prop.along=0
    if j in (0,9):assert 'FINISHED'in bpy.ops.view3d.sysu190_camera()
    assert s.camera!=saved
    errors=[]
    for t in (0,54.33,100):
        prop.along=t
        expected=walk.pose(r,t*walk.distance_of(r)/100.,eye=prop.eye)[0]
        errors.append(float((expected-s.camera.location).length))
    tests.append([j+1,max(errors)])
    if j in (8,len(walk.ROADS)-1):
        assert 'FINISHED'in bpy.ops.view3d.sysu190_reset()
        assert s.camera==saved
assert max(q[1]for q in tests)<.001
ids=read(V/'全部相机.json')
for k in ids:
    wm.r193_view.index=k
    assert 'FINISHED'in bpy.ops.view3d.r193_choose()
    assert s.camera.get('r193_shot')==k
assert 'FINISHED'in bpy.ops.view3d.r193_leave()and s.camera==saved
station.unregister();walk.unregister();wr('启动面板联测',dict(sha=sha(delivery),routes=tests,views=len(ids),original_camera_restored=True))
note('panels',len(tests),max(v[1]for v in tests),len(ids))
