import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
s=op(ROAD20)
for o in s.objects:
 if cid(o) in ('R182/FLAGS/square/0001','R182/FLAGS/paths/0294','R182/CONTACT/000284/s0','R182/STREET/012'):
    m=o.data
    n=np.empty(len(m.polygons),'?');m.polygons.foreach_get('use_smooth',n)
    print(o.name,'smooth',np.mean(n),m.polygons[0].normal[:],m.vertex_normals[0].vector[:],len(m.polygons),o.get('top_count'),flush=True)
    if 'square'in cid(o):
        for k in ('polygons','vertex_normals'):
            group=getattr(m,k);z=np.empty((len(group),3),'f');group.foreach_get('normal' if k=='polygons' else 'vector',z.ravel())
            print(k,np.quantile(z[:o['top_count'],2],[.01,.1,.5,.9,.99]))
