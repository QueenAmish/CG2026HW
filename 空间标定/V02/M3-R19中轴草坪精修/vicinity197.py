import sys,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from context197 import *
s=openfile(target196);h=Surface(s);g=groups(s)
M=[];L=[];B=[]
for ob in s.objects:
 if ob.type!='MESH' or ob.hide_render or not ob.data.polygons:continue
 n=pid(ob);b=bounds(ob);nm=ob.name
 if nm.startswith('木石长凳')or n==139 or (n==4 and 'Out' in nm)or (n==81 and '北校道'in nm)or(n==124 and '广场' in nm):
    f=tmp197/('piece'+str(len(B))+'.npz');m=ob.data;m.calc_loop_triangles();t=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',t.ravel());np.savez(f,v=xyz(ob),t=t)
    B.append([nm,key(ob),f.name,n])
 if not n and b[2]<25. and b[5]>13:
    L.append([nm,key(ob),g.get(ob,''),b])
 if (nm.startswith('木石长凳')or (b[5]-b[2]>3 and b[2]<21.5 and (not n or '主干'in nm))) and (b[3]-b[0]<44 or '主干'in nm):
    v=xyz(ob);tt=v[v[:,2]<v[:,2].min()+.91]
    if len(tt)>0:M.append([nm,key(ob),tt.min(0),tt.max(0),b])
dump(tmp197/'anchors.json',M);dump(tmp197/'vicinity.json',L);dump(tmp197/'geom.json',B)
note(len(L),len(M),len(B))
