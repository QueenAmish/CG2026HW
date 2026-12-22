import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
p=LIB/'实网格/000278.blend';s=op(p);s.view_layers[0].update()
for c in bpy.data.collections:
 if c.name.startswith(('R17','Campus')):print('COL',c.name,len(c.all_objects))
for o in bpy.data.objects:
 if o.type!='MESH' or not len(o.data.polygons):continue
 k=str(cid(o));v=xyz(o);mask=(v[:,2]<14.1)
 print(o.name,len(v),v.min(0).round(1),v.max(0).round(1),flush=True)
 if not np.any(mask):continue
 m=o.data;m.calc_loop_triangles()
 f=np.empty((len(m.loop_triangles),3),'i');mi=np.empty(len(f),'i')
 m.loop_triangles.foreach_get('vertices',f.ravel());m.loop_triangles.foreach_get('material_index',mi)
 sel=mask[f].any(1)
 np.savez_compressed(SR/(o.name+'.npz'),t=v[f[sel]],mi=mi[sel],slots=[u.name for u in m.materials])
