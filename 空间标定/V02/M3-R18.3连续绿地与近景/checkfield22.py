import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
from mathutils.geometry import intersect_point_tri_2d
from mathutils import Vector
s=op(target(ENV21));verts=[]
for ob in bpy.data.objects:
 if ob.type=='MESH'and ob.get('r17_garden_role')=='ground_point_instances':
    m=ob.data
    if len(m.vertices)==0:continue
    t=xyz(ob)
    print(ob.name,len(t),[q.name for q in m.attributes][:6],flush=True)
    ix=(t[:,0]>390)&(t[:,0]<491)&(t[:,1]>-139)&(t[:,1]<-20)
    if ix.any():verts.extend(t[ix])
np.save(WD/'lowold.npy',np.array(verts))
print('samples',len(verts),flush=True)
