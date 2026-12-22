from pathlib import Path
import sys,bpy,numpy as np,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shader198 import *
from collar198 import adjust,compare,label
import pointing198
from probe19 import xyz
from base19 import openfile,save
def amend(s):
 o=s.objects[label];m=o.data;assert m.users==1 and np.allclose(np.array(o.matrix_world),np.eye(4))
 a=np.load(T8/'geo0.npz')
 v=xyz(o).astype('f');assert np.allclose(v,a['v'])
 f=a['loop'];st=a['st'];q=adjust(v,f,st)
 out=compare(v,q,f,st)
 assert not out['reversed'] and out['jump']<out['prior_jump']*.3 and out['peak']<.09
 m.vertices.foreach_set('co',q.ravel());m.update()
 o['r198_revision']='R19.8 · 根颈轮廓与表面'
 s.view_layers[0].update();return out
def run():
 args=sys.argv[sys.argv.index('--')+1:];assert sha(target197)==s197
 s=openfile(target197);note('open',s.name)
 altered=[o for o in s.objects if o.type=='MESH' and (o.name==label or (pid(o)==81 and pointing198.changed(key(o))))]
 def snap(o):
    a=np.empty((len(o.data.vertices),3),'f');o.data.vertices.foreach_get('co',a.ravel());return a
 old={o.name:snap(o) for o in altered}
 np.savez_compressed(T8/'deltas.npz',**old)
 report=amend(s);note('trunk',report['jump'])
 repoint=pointing198.work(s);record('501灰缝实面',repoint);note('pointing',len(repoint))
 calls=prep(s);a=apply(s);s.view_layers[0].update();note('shaders',len(a['entries']),a['families'])
 record('材质分组',a);record('局部坐标',calls);record('根颈剖面',report)
 if args and args[0]=='test':
    from photos198 import shoot
    shoot(s,args[1],int(args[2]),int(args[3]),args[4:],'preview')
    return
 assert not bpy.data.libraries
 s['source197']=s197;s['R19_stage']='R19.8 · 材质与使用痕迹';s.name='康乐园中轴 · R19.8';s['r193_review']='R19.8 · 108 个固定机位'
 for k in ['去中轴漫游.cmd','校园与入楼巡览.py','全区取景.py','漫游路线.csv','物件位置.csv']:
    if k.endswith('.csv'):(R8/k).write_bytes((root197/k).read_bytes());continue
    text=(root197/k).read_text('utf8').replace(target197.name,M8.name).replace('R19.7','R19.8')
    if k.endswith('.py'):
        compile(text,k,'exec');t=bpy.data.texts[k];t.clear();t.write(text)
    (R8/k).write_text(text,'utf8')
 save(M8);note('new digest',sha(M8))
if __name__=='__main__':run()
