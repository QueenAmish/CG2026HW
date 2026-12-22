"""Saved-mesh diagnostics for approach support, portals and staged route fixes."""
from pathlib import Path
import sys
import json
from collections import Counter
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from geometry113 import uv


def tree(objects):
    verts,faces,names=[],[],[]
    for o in objects:
        mesh=o.data
        base=len(verts)
        verts.extend(o.matrix_world@v.co for v in mesh.vertices)
        faces.extend(tuple(base+i for i in poly.vertices) for poly in mesh.polygons)
        names.extend([o["component_id"]]*len(mesh.polygons))
    return BVHTree.FromPolygons(verts,faces),names


def position(loc):
    return [round(k,3) for k in (*uv(loc.x,loc.y),loc.z)]


def diagnostic():
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    index=[o for o in bpy.data.collections["Campus_Model"].all_objects if o.type=="MESH"]
    src=json.loads((ROOT/"model.json").read_text(encoding="utf8"))
    support,sm=tree(o for o in index if o.get("walk_role") in {"support","both"})
    obstacles,on=tree(o for o in index if o.get("walk_role") in {"obstacle","both"})
    support_fail, obstacle_fail = [], []
    smax = 0.
    for row in src["site_contacts"]+src["paths"]:
        raw=row.get("points") or [row["xyz"]]
        samples=[Vector(p) for p in raw]
        for i,p in enumerate(samples):
            q,_,face,_=support.ray_cast(p+Vector((0,0,.08)),Vector((0,0,-1)),.25)
            e=abs(p.z-q.z) if q is not None else 99.
            if e>.030:
                support_fail.append((row["id"],i+1,position(p),None if e==99 else round(e,3),None if q is None else sm[face]))
            else:
                smax=max(e,smax)
        for i,(p,q) in enumerate(zip(samples,samples[1:])):
            d=q-p
            side=Vector((-d.y,d.x,0.))
            if side.length<1e-6:
                continue
            side.normalize()
            hits=[]
            for w in (0,row["clearance_m"],-row["clearance_m"]):
                for h in (.64,1.48):
                    a=p+side*w+Vector((0,0,h))
                    end,_,face,_=obstacles.ray_cast(a,d.normalized(),d.length)
                    if end is not None:
                        hit=[on[face],position(end),w,h]
                        if not hits or hits[-1][0]!=hit[0]:
                            hits.append(hit)
            if hits:
                obstacle_fail.append([row["id"],i+1,position(p),position(q),hits])
    print("SUPPORT",len(support_fail),"OBSTACLES",len(obstacle_fail),"MAX_SUPPORT",smax)
    print("OBSTACLE TYPES",Counter(r[-1][0][0].split("-",1)[-1] for r in obstacle_fail).most_common(40))
    data={"support":support_fail,"obstacles":obstacle_fail,"max_support_difference_m":smax}
    (ROOT/"private"/"route_debug.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    for row in support_fail[:40]:
        print("S:",row)
    for row in obstacle_fail[:85]:
        print("O:",row)


if __name__=="__main__":
    diagnostic()
