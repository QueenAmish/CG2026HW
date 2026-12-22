import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
from mathutils.bvhtree import BVHTree
from court28 import field
s=op(LIB/field);s.view_layers[0].update()
a=read(TALK/'球场器械.json');A=np.array(a['orientation']);O=np.array(a['origin'])
def readmesh(k):
 obj=next(o for o in s.objects if str(cid(o)).endswith('/'+k))
 m=obj.data;m.calc_loop_triangles()
 return BVHTree.FromPolygons(xyz(obj),[tuple(t.vertices)for t in m.loop_triangles],all_triangles=True)
def cast(b,p):
 hit=b.ray_cast((*p,19.5),(0,0,-1),9.)[0]
 return -100. if hit is None else hit.z
g=readmesh('playing');f=readmesh('fore')
for a,b in a['gate']:
 for x in np.linspace(a+.24,b-.24,6):
    reach=2.244+.08358*x
    points=np.c_[np.full(91,x),np.linspace(-reach+.057,.49,91)]
    p=points@A+O
    z=np.array([max(cast(f,w),cast(g,w))for w in p])
    print('probe',round(x,2),z.min(),np.round(points[z<10,1],4),max(abs(np.diff(z[z>0]))).round(4))
