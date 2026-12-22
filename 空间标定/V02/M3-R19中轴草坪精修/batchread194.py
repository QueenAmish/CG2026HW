from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from probe19 import *
B=D.parent/'全校高精度白模'
sys.path.insert(0,str(B/'共享'))
import check_model
def cohort(ns):
 for n in ns:
    f=next((B/'批次31').glob(f'{n:06}*'))
    if not (f/'model.blend').exists():continue
    m=read(f/'model.json')
    try:
        sig=sha(f/'model.blend');stats=check_model.validate(f,skip_images=True)
    except Exception as e:
        print(n,'FAIL',str(e),flush=True);s=openfile(f/'model.blend');stats=dict(passed=False,error=str(e))
    s=bpy.context.scene;sites=[];mt=[];r={}
    for ob in bpy.data.collections['Campus_Model'].all_objects:
        if ob.type!='MESH':continue
        name=key(ob);r[name]=[bounds(ob),ob.get('role'),ob.get('walk_role'),ob.name]
        if ob.get('role')in ['site','paving','terrain','foundation']:sites.append([name,ob.name,ob.get('role'),bounds(ob)])
        mt.extend([a.name for a in ob.data.materials if a])
    dump(job/f'meta{n}.json',dict(stats=stats,sha=sig,sites=sites,materials=sorted(set(mt)),count=len(r),mesh=r))
if __name__=='__main__':cohort([int(i)for i in sys.argv[sys.argv.index('--')+1:]])
