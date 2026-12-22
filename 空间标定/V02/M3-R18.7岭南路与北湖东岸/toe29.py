import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from seat29 import *
s=op(LIB/'实网格/000290.blend')
s.view_layers[0].update()
for o in s.objects:
 if str(cid(o))!='R17/DISPLAY/R17_Out_000290_000':continue
 v=xyz(o);m=o.data;m.calc_loop_triangles()
 f=np.empty((len(m.loop_triangles),3),'i');mi=np.empty(len(f),'i')
 m.loop_triangles.foreach_get('vertices',f.ravel());m.loop_triangles.foreach_get('material_index',mi);t=v[f]
 keep=(np.max(abs(t[:,:,2]-12.30),axis=1)<.0002)&(mi==0)
 floor=(np.max(abs(t[:,:,2]-12.36),axis=1)<.0002)&(mi==9)
 print('foundation',sum(keep),sum(floor),len(v))
 np.savez_compressed(IN/'plinth.npz',top=t[keep],base=t[floor],full=t[t[:,:,2].min(1)<13],mi=mi[t[:,:,2].min(1)<13])
