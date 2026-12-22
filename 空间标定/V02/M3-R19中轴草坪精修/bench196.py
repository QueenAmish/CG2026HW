from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context196 import *
from probe19 import xyz
def capture(path):
 name='E+00 N-01 · 接地与绿地'
 with bpy.data.libraries.load(str(path),link=False)as (src,to):
    to.objects=[name]
 o=to.objects[0]
 s=bpy.context.scene;s.collection.objects.link(o);s.view_layers[0].update()
 m=o.data;m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');p=np.empty(len(f),'i')
 m.loop_triangles.foreach_get('vertices',f.ravel());m.loop_triangles.foreach_get('polygon_index',p)
 np.savez(temp196/'westdeck.npz',v=xyz(o),f=f,p=p)
if __name__=='__main__':capture(target196)
