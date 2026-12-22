"""Run existing read-only coverage checks on one independent reopen. All reports go to R19.10."""
from pathlib import Path
import sys,bpy,types,runpy,shutil
import gc as collector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context1910 import *
import context196 as prior
import context197 as last
import probe19,base19,audit197
from audit1910 import verify
from mathutils import Vector
def audit_all():
 assembled=T10/'public-readback'
 if not (assembled/M10.name).is_file():assembled=R10
 assert sha(assembled/M10.name)==sha(M10)
 for k in ('全区取景.py','校园与入楼巡览.py','去中轴漫游.cmd'):assert sha(assembled/k)==sha(R10/k)
 s=openfile(assembled/M10.name)
 keep10('异址开包',dict(extracted=assembled!=R10,sha=sha(M10),images=len(bpy.data.images),packed=sum(bool(im.packed_file)for im in bpy.data.images),libraries=len(bpy.data.libraries),version=bpy.app.version_string))
 panel='panel' in sys.argv
 resume='verified' in sys.argv or panel
 if resume:assert sha(M10)==get10('林下独立复验')['sha']==get10('细部实面复核')['sha']
 else:verify(s)
 def access(p):
    assert Path(p)==M10
    return s
 oldread=qa196;oldtmp=temp196
 # Prevent old verification modules from touching the immutable R19.6 and R19.7 files.
 prior.target196=M10;prior.root196=R10;prior.qa196=Q10;prior.journal=keep10;prior.temp196=T10
 prior.readback=lambda code:load197('全部相机')if code=='全部相机'else read(oldread/(code+'.json'))
 shutil.copyfile(oldtmp/'plantcuts.json',T10/'plantcuts.json')
 prior.openfile=probe19.openfile=base19.openfile=access
 audit197.target197=M10;audit197.openfile=access;audit197.log197=keep10
 audit197.readback=lambda code:read(oldread/(code+'.json'))
 last.root197=R10
 if not resume:audit197.run()
 collector.collect()
 if panel:assert get10('总图独立回读')['sha']==get10('室内漫游核验')['sha']==sha(M10)
 for program in ([] if panel else ['validate196','checkwalk196']):
    runpy.run_path(str(D/(program+'.py')),run_name='__main__');collector.collect()
 # Exercise the camera controls from the external launcher, including reversion of the original exposure.
 src=(assembled/'全区取景.py').read_text('utf8')
 m=types.ModuleType('Station1910');sys.modules[m.__name__]=m
 exec(compile(src,'全区取景.py','exec'),m.__dict__);m.register()
 cam=s.camera;ev=s.view_settings.exposure
 sky=m.sky_driver(s);was=sky.mute if sky else None
 note('driver',[(x.data_path,x.mute,x.driver.expression)for x in s.animation_data.drivers] if s.animation_data else [])
 test=[]
 for k in ('01a','L01','L12','50a','L07'):
    bpy.context.window_manager.r193_view.index=k
    assert 'FINISHED'in bpy.ops.view3d.r193_choose() and s.camera.get('r193_shot')==k
    note('exposure',k,s.camera.name,s.view_settings.exposure,s.camera.get('r197_ev'),s.get('r197_ev0'),views197()[k]['ev'] if k.startswith('L')else ev)
    bpy.context.view_layer.update()
    if k.startswith('L'):assert abs(s.view_settings.exposure-views197()[k]['ev'])<.00001
    else:assert abs(s.view_settings.exposure-ev)<.00001
    test.append([k,s.view_settings.exposure,sky.mute if sky else None])
 assert 'FINISHED'in bpy.ops.view3d.r193_leave()and s.camera==cam and abs(s.view_settings.exposure-ev)<.00001
 assert not sky or sky.mute==was
 m.unregister()
 w=types.ModuleType('Walk1910');sys.modules[w.__name__]=w
 exec(compile((assembled/'校园与入楼巡览.py').read_text('utf8'),'校园与入楼巡览.py','exec'),w.__dict__);w.register()
 testwalk=[]
 for j,r in enumerate(w.ROADS):
    bpy.context.window_manager.sysu190.route=str(j)
    length=w.distance_of(r);count=0
    for d in np.linspace(0,length,max(2,math.ceil(length/.185))):
        p,v=w.pose(r,float(d))
        assert np.isfinite(p).all() and abs(v.length-1)<.0001
        count+=1
    testwalk.append([r['title'],count])
 w.unregister()
 keep10('启动脚本切换',dict(sha=sha(M10),positions=test,restore=True,exposure=ev,sky_driver=bool(sky),routes=testwalk,panel_script=sha(R10/'全区取景.py'),walk_unchanged=(root197/'校园与入楼巡览.py').read_text('utf8').replace('R19.7','R19.10')==(R10/'校园与入楼巡览.py').read_text('utf8')))
 note('controls',len(testwalk),sum(v for k,v in testwalk))
if __name__=='__main__':audit_all()
