import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
s=op(SOURCES[0])
ob=next(o for o in s.objects if str(cid(o))=='R171/TURF/DISPERSION')
print('host',ob.name,ob.library,ob.data.name,ob.data.library,len(ob.data.vertices),ob.data.users,flush=True)
write(SR/'host.json',dict(name=ob.data.name,lib=Path(bpy.path.abspath(ob.data.library.filepath)).name if ob.data.library else None))
from mathutils import Vector
records=[]
for obj in s.objects:
 if obj.type!='MESH' or obj.hide_render:continue
 k=str(cid(obj))
 if not k.startswith(('R17/SPORT','CAMPUS/OPEN','R16/SPORT','CAMPUS/SPORT','R17/AMEN','R17/COURT','R18/SPORT','R184/COURT','CAMPUS/TERRAIN','R172/PLANT','R17/DISPLAY','R171/SPORT')) and not ('658734217' in k):continue
 b=np.asarray([obj.matrix_world@Vector(p)for p in obj.bound_box])
 lo,hi=b.min(0),b.max(0)
 if hi[0]<445 or lo[0]>548 or hi[1]<-290 or lo[1]>-223:continue
 code=len(records)
 data=dict(k=k,name=obj.name,lo=lo,hi=hi,lib=Path(bpy.path.abspath(obj.library.filepath)).name if obj.library else 'local',n=len(obj.data.vertices),f=len(obj.data.polygons))
 if '658734217'in k or 'SPORT'in k or k.startswith('CAMPUS/TERRAIN'):
    if obj.data.polygons:
        m=obj.data;m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i')
        m.loop_triangles.foreach_get('vertices',f.ravel());v=xyz(obj);p=v[f];x,y,z=p.mean(1).T
        sel=(x>433)&(x<563)&(y>-300)&(y<-208)
        mi=np.empty(len(f),'i');m.loop_triangles.foreach_get('material_index',mi)
        data.update(slots=[t.name for t in m.materials],fname='court%03d.npz'%code)
        np.savez_compressed(SR/data['fname'],t=p[sel],mi=mi[sel])
 records.append(data)
write(SR/'ballpark.json',records)
print('courts',len(records),flush=True)
