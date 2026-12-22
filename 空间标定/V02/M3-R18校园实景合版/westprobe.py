import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
from mathutils.bvhtree import BVHTree
s=op(DST/'装配/实网格/000272.blend')
o=next(x for x in s.objects if 'Out' in x.name)
v=np.empty((len(o.data.vertices),3),'f');o.data.vertices.foreach_get('co',v.ravel())
v=v@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3];print(v.min(0),v.max(0))
m=o.data;m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
a=np.empty(len(f),'i');m.loop_triangles.foreach_get('material_index',a)
np.savez_compressed(D/'272.npz',vertices=v,faces=f,mat=a,slots=[m.name for m in o.data.materials])
print(len(f))
