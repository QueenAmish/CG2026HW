import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
from mathutils import Vector
from collections import Counter
s=op(HOST);s.view_layers[0].update()
d=bpy.context.evaluated_depsgraph_get()
cache={};counter=Counter();log=[]
for inst in d.object_instances:
 if not inst.is_instance:continue
 q=inst.object
 if q.type!='MESH':continue
 me=q.data;k=me.as_pointer()
 if k not in cache:
    cache[k]=None
    if not any(m and m.get('r184_bark') for m in me.materials):continue
    if not 100<len(me.vertices)<135000:continue
    v=np.empty((len(me.vertices),3),'f');me.vertices.foreach_get('co',v.ravel())
    if np.ptp(v[:,2])<3. or v[:,2].min()>1.:continue
    low=v[(v[:,2]<.49)&(v[:,2]>-.13)&(np.linalg.norm(v[:,:2],axis=1)<.58)]
    if len(low)<4:continue
    rad=float(np.median(np.linalg.norm(low[:,:2],axis=1)))
    if .075<rad<.53:cache[k]=(rad,len(low))
 if not cache[k]:continue
 rad,n=cache[k];mat=inst.matrix_world
 x,y,z=mat.translation
 key=inst.parent.name if inst.parent else '-'
 counter[me.name]+=1
 log.append((x,y,z,rad*float(mat.to_scale().x),me.name,key))
print(len(cache),len(log),counter.most_common(5),flush=True)
write(WD/'trunk.json.gz',log)
for x,y in ((609.52,-94.08),(58.88,429.36),(-125.5,-491.0)):
 if log:print(min(log,key=lambda p:(p[0]-x)**2+(p[1]-y)**2),flush=True)
