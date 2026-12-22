"""Read the exact visible surfaces from the sealed blind view and the other stretches of Songyuan Rd."""
from pathlib import Path
import sys,numpy as np,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from compose162 import reload
from site_support import world_vertices,triangles
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=reload(OUT,'完整母版')
o=next(t for t in s.objects if t.name.startswith("Q01_"));p=o.location.copy()
x=[(724,253),(787,265),(902,295),(984,299),(1015,310),(1033,312),(1045,315),(1068,311),(1067,317),(1044,320),(1033,318),(1083,330),(167,402),(391,343),(505,434),(838,542)]
probes=[]
for u,v in x:probes.append((o.matrix_world.to_3x3()@Vector(((u-556)/1112*36/o.data.lens,(347.5-v)/1112*36/o.data.lens,-1.))).normalized())
out={i:[] for i in range(len(x))};q={};banks={}
for obj in s.objects:
    k=key(obj)
    if obj.hide_render or obj.type!='MESH':continue
    if k.startswith(('R162/MICRO/','R162/SOIL/')):
        v=world_vertices(obj)
        near=np.linalg.norm(v[:,:2]-[314.5,356.8],axis=1)
        print(k,'tree under 0.64 and 1m',sum(near<.64),sum(near<1.),'closest',near.min(),flush=True)
        q[k]=v[near<1.]
        continue
    if not (k.startswith(('R10.GARDEN.road.songyuan.','松园路 · 石板','R11/SITE/GROUND','R13/TURF/','R162/DISTANCE/邻接'))):continue
    v=world_vertices(obj);arr=obj.data
    if k.startswith('R13/TURF/'):
        near=(v[:,0]>=243)&(v[:,0]<286)&(v[:,1]>300)&(v[:,1]<330)
        q[k]=v[near]
        continue
    f=triangles(obj);mesh=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    ix=np.array([t.material_index for t in arr.loop_triangles],'i')
    tri=v[f];j=(tri[:,:,0].max(1)>195)&(tri[:,:,0].min(1)<337)&(tri[:,:,1].min(1)<335)&(tri[:,:,1].max(1)>288)
    q[k]=tri[j];q[k+'slot']=ix[j]
    banks[k]=[u.material.name if u.material else None for u in obj.material_slots]
    for i,direct in enumerate(probes):
        a,n,ix1,d=mesh.ray_cast(p,direct,49.)
        if a is not None:out[i].append(dict(obj=k,pt=list(a),normal=list(n),tri=tri[ix1],slot=int(ix[ix1]),face=ix1,dist=d))
    print(k,len(q[k]),flush=True)
np.savez_compressed(WORK/'松园路诊断.npz',**q)
result={str(r):sorted(out[i],key=lambda t:t['dist']) for i,r in enumerate(x)}
write(CHECK/'松园路盲验诊断.json',dict(eye=list(p),materials=banks,readings=result,sha=digest(OUT)))
