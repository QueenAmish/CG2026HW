import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
s=op(DST/'装配/实网格/000288.blend')
bvh=[]
for o in s.objects:
 if 'Out' not in o.name:continue
 b=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
 bvh.append((o,b,o.matrix_world.inverted()))
x=np.load(CHECK/'道路采样.npz');mask=x['id']=='way/301016488';path=x['xy'][mask]
samples=[]
for z in np.arange(142,165.88,.044):
 xy=np.array([[np.interp(z,path[:,1,0],path[:,j,k]) for k in (0,1)]for j in range(3)])
 for j,(xx,yy) in enumerate(xy):
    hits=[]
    for o,t,m in bvh:
        hit,n,i,dist=t.ray_cast(m@Vector((xx,yy,27.1)),(0,0,-1),10)
        if hit and n.z>.15:
            v=(o.matrix_world@hit).z
            hits.append([v,o.name,i,o.data.materials[o.data.polygons[i].material_index].name])
    samples.append([z,j,xx,yy,*max(hits,default=[None,'',-1,''])])
write(CHECK/'图书馆转阶.json.gz',samples)
for r in samples[0::60]:print(round(r[0],1),r[4],r[7])
