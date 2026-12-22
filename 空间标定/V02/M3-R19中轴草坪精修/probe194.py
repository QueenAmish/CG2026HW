from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from touch193 import *
s=openfile(original)
assert sha(original)==rec('主审回读.json')['sha']
h=Surface(s);g=groups(s)
trees=[];objects=[];keys={}
for ob in s.objects:
 if ob.type!='MESH' or ob.hide_render:continue
 p=pid(ob);m=ob.data
 if not len(m.vertices):continue
 b=bounds(ob)
 if not (intersects(b,[122,45,182,87])or intersects(b,[125,-115,154,-92])or p in (80,81,115,124,89)):continue
 if not m.polygons and 'plant_scale'in m.attributes:
    v=xyz(ob);scale=np.empty((len(v),3),'f');m.attributes['plant_scale'].data.foreach_get('vector',scale.ravel())
    for j,t in enumerate(v):
        n=4 if t[1]>0 else 11;u,y=uv(n,t)
        if -3<u<25 and abs(y)<13:trees.append([n,round(u,3),round(y,3),round(t[2],3),ob.name,j,scale[j],t])
    continue
 slots=[f.name if f else '' for f in m.materials]
 objects.append([p,key(ob),ob.name,g.get(ob,''),b,len(m.vertices),len(m.polygons),slots])
 if p in (288,91)and len(m.polygons):
    v=xyz(ob);c=np.empty((len(m.polygons),3),'f');m.polygons.foreach_get('center',c.ravel());mt=np.empty(len(c),'i');m.polygons.foreach_get('material_index',mt)
    a=np.array(ob.matrix_world);w=c@a[:3,:3].T+a[:3,3];o,A,B=axes(4 if p==288 else 11)
    z=w[:,2];u=(w[:,:2]-o)@A;y=(w[:,:2]-o)@B
    t=(u>0)&(u<(35 if p==288 else 23))&(abs(y)<12)&(z<36)
    if t.any():
        q=np.c_[u,y,z]
        keys[ob.name]=[[j,slots[j]if j<len(slots)else '?',np.round(q[t&(mt==j)].min(0),3),np.round(q[t&(mt==j)].max(0),3),int(sum(t&(mt==j)))]for j in np.unique(mt[t]).tolist()]
dump(job/'objects.json',objects);dump(job/'parts.json',keys);dump(job/'trees.json',trees)
print('objects',len(objects),len(keys),len(trees),flush=True)
for n in [4,11]:
    scan=[]
    for x in np.arange(-2,23.1,.25):
        row=[]
        for y in np.arange(-12.,12.1,.25):
            a,b=frame(n,x,y)
            z,k,id0,*_=h.hit(a,b,28.,12.)
            row.append([round(z,3),k,id0])
        scan.append(row)
    dump(job/f'scan{n}.json',scan)
print('surveyed',flush=True)
