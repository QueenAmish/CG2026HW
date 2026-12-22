"""Read individual contacts in the actual E14/E15/E16 lake-side diagnostics."""
import bpy,sys,numpy as np,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from north_io17 import get_xyz
from ground17 import pull
from collections import Counter
import east_return171 as bank
bpy.ops.wm.open_mainfile(filepath=str(bank.TEST),load_ui=False,use_scripts=False)
s=bpy.context.scene
surfaces=[]
for obj in s.objects:
    if obj.type!='MESH'or obj.hide_render or not len(obj.data.polygons):continue
    if obj.get('role')=='vegetation_emitter' or '草' in obj.name and '根' in obj.name:continue
    m=obj.data;m.calc_loop_triangles()
    verts=get_xyz(obj);idx=pull(m.loop_triangles,'vertices','i',3);xyz=verts[idx]
    keep=(xyz[:,:,0].max(1)>451)&(xyz[:,:,0].min(1)<581)&(xyz[:,:,1].min(1)<-36)&(xyz[:,:,1].max(1)>-126)
    if not keep.any():continue
    mats=pull(m.loop_triangles,'material_index','i')[keep]
    ids=np.flatnonzero(keep)
    tri=xyz[keep]
    tree=BVHTree.FromPolygons(tri.reshape(-1,3).tolist(),np.arange(len(tri)*3).reshape(-1,3).tolist(),all_triangles=True)
    surfaces.append((obj,mats,tree))
summaries={}
for key in ['E14','E15','E16','E07','T01']:
    side=TEMP/'站位初样'/(key+'_分层岸脚试读.json')
    if not side.is_file():continue
    q=read(side);P=np.array(q['projection']);w,h=882,551;K=q['lens']*w/36.
    expr=[]
    for y in range(190,549,6):
        for x in range(4,w,9):
            eye=Vector(P[:3,3]);dir=Vector(P[:3,:3]@np.array([(x+.5-w*.5)/K,(h*.5-y-.5)/K,-1.])).normalized()
            candidates=[]
            for o,m,tree in surfaces:
                v,n,i,l=tree.ray_cast(eye,dir,137.)
                if v is None:continue
                material=o.material_slots[m[i]].material if len(o.material_slots)>m[i]else None
                candidates.append((float(l),cid(o),material.name if material else '',list(v)))
            if not candidates:continue
            info=min(candidates);expr.append([x,y,*info])
    print(key,'count',len(expr),'top',Counter(r[3]for r in expr).most_common(8),flush=True)
    summaries[key]=expr
write(TEMP/'东湖北岸分层首击.json',summaries)
