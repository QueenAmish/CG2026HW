import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
from mathutils import Vector
s=op(MAIN);s.view_layers[0].update();obs=[];tg=[];web=[]
for o in s.objects:
 if o.hide_render or o.type!='MESH':continue
 k=str(cid(o));vv=np.array([o.matrix_world@Vector(c)for c in o.bound_box]);lo=vv.min(0);hi=vv.max(0)
 if hi[1]<-112 or lo[1]>321 or hi[0]<0 or lo[0]>148:continue
 origin=(hi+lo)/2
 if np.max(hi-lo)>175:continue
 if abs(origin[0]-(54.+.164*origin[1]))>43:continue
 row=dict(id=k,n=o.name,lib=o.library.filepath if o.library else 'local',lo=lo,hi=hi,verts=len(o.data.vertices),active=not o.hide_viewport)
 obs.append(row)
 if abs(origin[0]-(54.+.164*origin[1]))<12 and hi[2]-lo[2]>.42:
    print(o.name,k[:28],lo.round(2),hi.round(2),flush=True)
write(WD24/'objects.json',obs)
print('found',len(obs),flush=True)
