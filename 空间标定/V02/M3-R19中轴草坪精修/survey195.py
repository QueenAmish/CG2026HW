from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center195 import *
from probe19 import *
from base19 import openfile
s=openfile(baseline);assert sha(baseline)==sig0
idx={};mat={};trees=[];surface=Surface(s);cs=groups(s)
for ob in s.objects:
 n=pid(ob)
 if ob.type=='MESH'and n in units:
    v=frames[n].inv(xyz(ob));m=ob.data
    idx.setdefault(n,{})[key(ob)]=[ob.name,ob.get('role'),np.round(v.min(0),4),np.round(v.max(0),4),[t.name if t else ''for t in m.materials]]
    if n in [80,91,124] and (ob.get('role')in ['site','paving','stair']or 'ign'in key(ob)or 'orch'in key(ob)or ob.get('room_id')in ['L3-S01','L3-S03','L2/E1']):
        m.calc_loop_triangles()
        f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
        a=np.empty(len(f),'i');m.loop_triangles.foreach_get('material_index',a)
        np.savez(W/(str(n)+'-'+key(ob).replace('/','_')+'.npz'),v=v,f=f,m=a)
 if ob.type=='MESH' and ob.data.vertices and not ob.data.polygons and 'plant_scale'in ob.data.attributes:
    v=xyz(ob)
    for i in (80,81,89,91,115,124):
        p=frames[i].inv(v)
        box={80:(3,25,10,24),81:(-24,24,5,15),89:(-15,-6,-8,8),91:(-14,14,-11,13),115:(-17,17,-14,13),124:(7,36,10,28)}[i]
        for j in np.flatnonzero((p[:,0]>box[0])&(p[:,0]<box[1])&(p[:,1]>box[2])&(p[:,1]<box[3])):
            trees.append([i,ob.name,int(j),np.round(p[j],4),v[j]])
for i in [124,80]:
 f=frames[i];rows=[]
 for x in np.arange(12 if i==124 else 4,32 if i==124 else 19,.25):
    row=[]
    for y in np.arange(10,25,.25):
        z,kind,k,*_=surface.hit(*f.xy(x,y),26,15)
        row.append([float(z),kind,k])
    rows.append(row)
 dump(W/f'grid{i}.json',rows)
dump(W/'trees.json',trees);dump(W/'bounds.json',idx)
note('units',[(i,len(v))for i,v in idx.items()],'trees',len(trees))
