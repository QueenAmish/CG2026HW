from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from probe19 import *
s=openfile(job/'tune.blend')
out=[]
for o in s.objects:
 if o.type!='MESH' or not o.modifiers or not len(o.data.polygons):continue
 if not any(x in o.name for x in ['矮茬实际承托','近地层随相机']):continue
 m=o.data;v=xyz(o);m.calc_loop_triangles()
 f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
 p=np.empty(len(f),'i');m.loop_triangles.foreach_get('polygon_index',p)
 row=dict(index=len(out),name=o.name,verts=len(v),faces=len(m.polygons),attrs=[(a.name,a.domain,a.data_type)for a in m.attributes],nodes=[(n.type,n.name)for n in o.modifiers[0].node_group.nodes if 'GEOMETRY' in n.type or 'DISTRIBUTE' in n.type])
 note(o.name,row['verts'],row['faces'],row['attrs'][:10],row['nodes'][:4])
 out.append(row)
 np.savez(job/f"field{row['index']}.npz",v=v,f=f,p=p)
dump(job/'field.json',out)
