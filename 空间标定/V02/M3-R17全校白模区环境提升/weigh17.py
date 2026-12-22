"""Link the real merged geometry incrementally. Take an OS memory checkpoint after each tranche."""
import sys,bpy,time,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from metrics17 import mem
ROOTLIB=ROOT/'装配/实网格'
EL=ROOT/'园林/北湖标志群落/北湖标志群落_园林环境R2.blend'
def budget():
    start=time.monotonic()
    now=mem()
    outer=read(PRE/'R09部件实网格.json')
    parts=sorted(outer,key=lambda b:-outer[b]['vertices'])
    log=[{'start':now}]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.use_global_undo=False
    test='withland' in sys.argv
    if test:
        with bpy.data.libraries.load(str(EL),link=True)as(a,t):
            t.collections=list(a.collections) if False else [k for k in a.collections if k in [u['name']for u in read(PRE/'R09全图结构.json')['root_groups']if u['visible']] or k.startswith(('R17 · 南校园园林','R17 · 北湖实景岸线'))]
        for c in t.collections:bpy.context.scene.collection.children.link(c)
        bpy.context.view_layer.update()
    count=0;begin=mem();v=0
    print('start',test,now,begin,flush=True)
    for b in parts:
        free=mem()
        if min(free)<1.85:
            print('stop',b,free,flush=True)
            break
        with bpy.data.libraries.load(str(ROOTLIB/(b+'.blend')),link=True)as(a,t):
            t.collections=['R17_Out_'+b]
        bpy.context.scene.collection.children.link(t.collections[0]);count+=1
        v+=outer[b]['vertices']
        if count<=3 or count%8==0 or count==98:
            bpy.context.view_layer.update()
            free=mem();log.append(dict(n=count,vertices=v,objects=len(bpy.context.scene.objects),materials=len(bpy.data.materials),mem=free))
            print('test',log[-1],round(time.monotonic()-start,2),flush=True)
            write(WORK/('内存试装'+str(test)+'.json'),log)
    print('done',count,mem(),flush=True)
if __name__=='__main__':budget()
