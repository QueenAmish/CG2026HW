import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from angles24 import *
from verify23 import bvh
from mathutils import Vector
s=op(OUT24/'装配/实网格/000290.blend');s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
t=[]
for o in s.objects:
 if o.type!='MESH'or o.hide_render or not o.name.startswith('R17_Out'):continue
 tree=bvh(o,dg)
 if tree:t.append((o,tree))
print('objects',len(t),flush=True)
v=np.load(WD24/'supports.npz');q=v['q'][v['row']==7]
tab=[]
for i in np.where(np.linalg.norm(q[:,:2]-[436,279],axis=1)<21)[0]:
 x,y,z=q[i];a,b=np.subtract(q[i+1],q[i-1])[:2];n=np.array([-b,a])/np.hypot(a,b)
 samples=[]
 for u in np.arange(-4,4.1,.1):
    p=np.array([x,y])+n*u
    h=[(round(r[0].z-z,3),o.name) for o,m in t if (r:=m.ray_cast((*p,z+2.16),(0,0,-1),3.))[0]]
    samples.append(max(h)[0] if h else -10)
 tab.append([int(i),samples])
 if i%4==0:print(i,' '.join(map(str,np.round([x,y],1))),''.join('X'if c>.088 else '_' if c>-5 else '.'for c in samples),flush=True)
write(WD24/'spring.json',tab)
