import bpy,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context199 import *
from probe19 import xyz
obj_names=['斜坡与红楼边 · 带状细叶和阔叶','近檐带 · 501常绿木本和旧居叶层','树下枯落 11']
with bpy.data.libraries.load(str(M8),link=False)as (src,out):
 out.objects=[n for n in src.objects if n in obj_names or n.startswith('R17 · heritage_axis · 草叶')]
for o in out.objects:bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in out.objects:
 v=xyz(o);p=frames[91].inv(v);x,y,z=p.T
 near=(abs(x)>2.)&(abs(x)<11.64)&(y>5.181)&(y<5.725)&(z>20.625)&(z<20.831)
 note(o.name,len(v),int(near.sum()),p[near][:3],int(((np.abs(x+6.024)<.2)&near).sum()))
 if len(o.data.polygons):
    e=np.empty((len(o.data.edges),2),'i');o.data.edges.foreach_get('vertices',e.ravel())
    np.savez(T9/('ext'+str(len(v))+'.npz'),v=p,e=e)
 if len(o.data.polygons)==0:
    note('transform',np.array(o.matrix_world))
    np.save(T9/'oldpoints.npy',np.array([a.co[:]for a in o.data.vertices],dtype='f'))
