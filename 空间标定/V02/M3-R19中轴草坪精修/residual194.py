from pathlib import Path
import sys,bpy,numpy as np,collections,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from probe19 import *
s=openfile(job/'tune.blend');h=Surface(s);g=groups(s);dg=bpy.context.evaluated_depsgraph_get()
origin=np.array([83.2093,-86.3833]);rot=np.array([[.988947,.14827],[-.14827,.988947]])
def local(q):return (q[:,:2]-origin)@rot
def inside(q):
 x,y=local(q).T
 return (x< -3.45)&(x>-14)&(abs(y)<1.18)&(q[:,2]>18.56)&(q[:,2]<19.995)
ob=next(o for o in s.objects if key(o)=='R17/AMENITY/PATH-301016547-002')
v=xyz(ob);lo=v[v[:,2]<v[:,2].min()+.029];note('lamp',lo.min(0),lo.max(0),h.hits(*lo.mean(0)[:2],25.,19.)[:4])
for o in s.objects:
 if o.type!='MESH' or o.hide_render:continue
 b=bounds(o)
 if not intersects(b,[69,-88,81,-81])or b[2]>20. or b[5]<18.:continue
 v=xyz(o);i=inside(v)
 if not i.any() and not o.modifiers:continue
 note('object',o.name,int(i.sum()),len(v),g.get(o,''),[m.name for m in o.modifiers])
 if any(m.type=='NODES'for m in o.modifiers):
    ob=o.evaluated_get(dg)
    if ob.data and len(ob.data.vertices)<1500000:note('eval',o.name,len(ob.data.vertices),int(inside(xyz(ob)).sum()))
o=next(o for o in s.objects if key(o)=='BS-W-path')
p=xyz(o);note('path',p[:,2].min(),p[:,2].max())
r=BVHTree.FromObject(o,dg)
for x in np.arange(-10,-3.3,.4):
 t=origin+np.array([x,0])@rot.T;pt=r.ray_cast(Vector((*t,22.)),Vector((0,0,-1)),6)[0];height=h.hit(*t,22.,16.)
 note(round(x,2),pt.z if pt else None,height[:3])
count=collections.Counter()
for i in dg.object_instances:
 if not i.is_instance:continue
 p=i.matrix_world.translation
 if 69<p.x<81 and -88<p.y<-81 and 18.3<p.z<20.2 and abs((p.x-83.2093)*.14827+(p.y+86.3833)*.988947)<1.21:
    count[(i.parent.name if i.parent else '-',i.object.name)]+=1
note('parents',count.most_common(12))
