from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from touch193 import *
s=openfile(original)
out=[]
for ob in s.objects:
 if ob.type=='EMPTY':
    pos=ob.matrix_world.translation
    for n in [4,11]:
        u,v=uv(n,pos)
        if -6<u<30 and abs(v)<19:out.append([ob.name,pos[:],u,v,ob.instance_collection.name if ob.instance_collection else '',list(ob.keys())])
 if ob.type!='MESH' or pid(ob) not in (288,91,80,81,89,115,124)or not ob.name.startswith(('R17_Out_', '体量')):continue
 p=pid(ob);data=ob.data;v=xyz(ob)
 f=np.empty(len(data.loops),'i');data.loops.foreach_get('vertex_index',f);ids0=np.empty(len(data.polygons),'i');data.polygons.foreach_get('material_index',ids0)
 start=np.empty(len(ids0),'i');data.polygons.foreach_get('loop_start',start)
 c=np.empty((len(ids0),3),'f');data.polygons.foreach_get('center',c.ravel());mat=np.array(ob.matrix_world);c=c@mat[:3,:3].T+mat[:3,3]
 norm=np.empty_like(c,dtype='f');data.polygons.foreach_get('normal',norm.ravel())
 np.savez(job/(ob.name+'.npz'),v=v,loops=f,start=start,slot=ids0,centers=c,norm=norm@mat[:3,:3].T)
dump(job/'empty.json',out);print(len(out))
print('DONE')
