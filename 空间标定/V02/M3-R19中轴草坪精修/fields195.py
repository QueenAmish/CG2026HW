import bpy,numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center195 import *
from probe19 import xyz
def export(s,tag):
 for r in read(job/'field.json'):
    j=r['index'];o=s.objects[r['name']];m=o.data;m.calc_loop_triangles()
    f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
    p=np.empty(len(f),'i');m.loop_triangles.foreach_get('polygon_index',p)
    np.savez(W/f'{tag}{j}.npz',v=xyz(o),f=f,p=p)
if __name__=='__main__':
 with bpy.data.libraries.load(str(baseline),link=False)as (src,to):
    to.objects=[r['name']for r in read(job/'field.json')]
 s=bpy.context.scene
 for o in to.objects:s.collection.objects.link(o)
 s.view_layers[0].update();export(s,'base')
