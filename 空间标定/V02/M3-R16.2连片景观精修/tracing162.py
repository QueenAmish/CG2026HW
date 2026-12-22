from pathlib import Path
import sys,bpy,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from compose162 import reload
from site_support import world_vertices,triangles
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from capture162 import role
def trace(s,name,targets):
    c=next(x for x in s.objects if x.type=="CAMERA" and x.name.startswith(name+"_"))
    eye=c.location.copy();dirs=[(c.matrix_world.to_3x3()@Vector(((x-520)/1040*36/c.data.lens,(325-y)/1040*36/c.data.lens,-1.))).normalized() for x,y in targets]
    found={i:[] for i in range(len(dirs))};others=[];maps={}
    for o in s.objects:
        if o.type!='MESH' or o.hide_render:continue
        box=np.array([o.matrix_world@Vector(q) for q in o.bound_box])
        if (box.min(0)>np.array(eye)+3.).any() or (box.max(0)<np.array(eye)-3.).any():continue
        if not o.data.polygons:
            if not o.modifiers:continue
            xyz=world_vertices(o)
            if not len(xyz):continue
            ds=np.linalg.norm(xyz-np.array(eye),axis=1)
            near=ds<1.8
            if np.any(near):others.append([key(o),int(sum(near)),xyz[near][np.argmin(ds[near])],o.modifiers[0].node_group.name])
            continue
        xyz=world_vertices(o);tri=triangles(o);i3=xyz[tri]
        ix=np.where(np.all((i3.max(1)>np.array(eye)-3)&(i3.min(1)<np.array(eye)+3),axis=1))[0]
        if len(ix)==0:continue
        bvh=BVHTree.FromPolygons(xyz.tolist(),tri[ix].tolist(),all_triangles=True)
        for i,d in enumerate(dirs):
            p,n,j,t=bvh.ray_cast(eye,d,3.8)
            if p is None:continue
            mat=o.data.loop_triangles[int(ix[j])].material_index
            found[i].append(dict(owner=key(o),point=list(p),normal=list(n),face_index=int(ix[j]),distance=t,material=mat,triangle=i3[ix[j]],source=role(o)))
            if role(o) in ('paving','edge','soil'):maps[key(o)]=i3[ix]
    report=[]
    for i,v in found.items():
        hits=sorted(v,key=lambda h:h['distance']);report.append([targets[i],hits])
    write(WORK/(name+'主射线.json'),dict(view=report,gn=others))
    print(name,len(maps),[len(q[1]) for q in report],flush=True)
    np.savez_compressed(WORK/(name+'承托.npz'),**maps)
if __name__=="__main__":
    s=reload(WORK/"样板四修.blend","样板四修")
    trace(s,'J03',[(85,285),(84,318),(94,322),(102,322),(115,321),(123,321),(129,313),(83,344),(110,348),(281,440),(588,451),(644,500),(723,536),(807,417)])
    trace(s,'J04',[(438,212),(732,472),(462,439),(339,336),(552,345),(224,405)])
    trace(s,'J02',[(333,410),(419,325),(570,224)])
