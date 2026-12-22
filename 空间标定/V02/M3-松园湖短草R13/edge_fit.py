"""Clip small edge patches against the exact saved hardscape. Inspect each cell separately."""
from pathlib import Path
import sys
import numpy as np
from mathutils import Euler,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settings import *


def main():
    src=np.load(ROOT/"工作/短草承托.npz")
    field=src["ground"].astype('f')
    codes=src['codes']
    def mesh(v):
        t=np.arange(v.shape[0]*3,dtype=np.int32).reshape(-1,3)
        return BVHTree.FromPolygons(v.reshape(-1,3).tolist(),t.tolist(),all_triangles=True)
    g=mesh(field)
    hard=src["obstacles"].astype("f")
    area=(hard[:,1,0]-hard[:,0,0])*(hard[:,2,1]-hard[:,0,1])-(hard[:,1,1]-hard[:,0,1])*(hard[:,2,0]-hard[:,0,0])
    hard=hard[abs(area)>.0000002]
    plane=mesh(np.concatenate((hard,np.zeros(hard.shape[:2]+(1,),dtype='f')),axis=2))
    footprint=load(ROOT/"复核/覆盖统计.json")
    arrays=dict(np.load(ROOT/"复核/短草布局.npz"))
    if "edge_refinement" in footprint:raise ValueError("通过 plan_turf.py 从原始承托重新准备后再执行")
    oldcodes=arrays["fringe_codes"][arrays["fringe_index"]]
    n=len(oldcodes)
    newcodes=np.zeros(n,dtype=np.int32)
    probes=0
    down=(0.,0.,-1.)
    exclusions={"missing":0,"edge":0,"height":0,"physical_hard":0}
    for j,(row,base,angles) in enumerate(zip(oldcodes,arrays["fringe_xyz"],arrays["fringe_rotation"],strict=True)):
        R=Euler(tuple(angles)).to_matrix()
        anchor=Vector(base)
        for bit in range(9):
            if not (row&(1<<bit)):continue
            center=anchor+R@Vector((((bit%3)-1)*.025,((bit//3)-1)*.025,0.))
            safe=True
            for a,b in ((0,0),(-1,-1),(1,-1),(1,1),(-1,1),(0,-1),(-1,0),(0,1),(1,0)):
                p=center+R@Vector((a*.0135,b*.0135,0.))
                hit,normal,i,_=g.ray_cast((p.x,p.y,40.),down,54.)
                probes+=1
                if hit is None:reason="missing"
                elif codes[i] not in SOIL or normal.z<.63:reason="edge"
                elif p.z>hit.z-.0004 or p.z<hit.z-.024:reason="height"
                elif plane.ray_cast((p.x,p.y,1.),down,2.)[0] is not None:reason="physical_hard"
                else:continue
                exclusions[reason]+=1
                safe=False
                break
            if safe:newcodes[j]|=1<<bit
    # Extremely rare cut masks are suppressed to keep the instancing library tractable.
    unique_freq=np.bincount(newcodes,minlength=512)
    keep=(newcodes>0)&(unique_freq[newcodes]>=3)
    codes,indices=np.unique(newcodes[keep],return_inverse=True)
    for name in ("fringe_xyz","fringe_scale","fringe_rotation"):
        arrays[name]=arrays[name][keep]
    arrays["fringe_index"]=indices.astype(np.int32)
    arrays["fringe_codes"]=codes.astype(np.int32)
    count=sum(int(v).bit_count() for v in newcodes[keep])
    footprint["edge_refinement"]={"old_microcells":footprint["fringe"]["microcells"],"samples":probes,"rejected":exclusions,
                                  "old_instances":n,"input_sha256":digest(ROOT/"工作/短草承托.npz")}
    footprint['fringe']={"count":len(indices),"variants":len(codes),"microcells":count,"blades":count*5,
                         "area_m2":count*.025*.025}
    footprint["total_blades"]=sum(footprint[f'l{i}']["blades"] for i in range(4))+count*5
    footprint["total_footprint_m2"]=footprint["active_area_display_m2"]+footprint['fringe']["area_m2"]
    np.savez_compressed(ROOT/"复核/短草布局.npz",**arrays)
    save(ROOT/"复核/覆盖统计.json",footprint)
    print("EDGE SUPPORT",footprint['fringe'],footprint['edge_refinement'],flush=True)

if __name__=="__main__":main()
