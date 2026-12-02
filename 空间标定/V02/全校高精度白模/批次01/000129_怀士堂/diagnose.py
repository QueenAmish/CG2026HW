"""Find the actual intersected component (using Blender's saved mesh and BVH)."""

import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
M=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
frame=M["design_representation"]["campus_basis_transform"]
orig=Vector((*frame["origin"],0))
tx=Vector((*frame["x_hat"],0))
ty=Vector((*frame["y_hat"],0))


def local(v):
    q=v-orig
    return (round(q.dot(tx),3),round(q.dot(ty),3),round(v.z,3))


obstacles=[]
for o in bpy.data.collections["Campus_Model"].all_objects:
    if o.type!="MESH" or o.get("walk_role") not in {"obstacle","both"}:
        continue
    verts=[o.matrix_world@v.co for v in o.data.vertices]
    faces=[list(f.vertices) for f in o.data.polygons]
    expr=BVHTree.FromPolygons(verts,faces)
    corners=[o.matrix_world@Vector(k) for k in o.bound_box]
    lo,hi=[tuple(op(v[axis] for v in corners) for axis in range(3)) for op in (min,max)]
    obstacles.append((o.get("component_id"),expr,lo,hi))

for route in M["paths"]:
    ps=[Vector(x) for x in route["points"]]
    cs=route["clearance_m"]
    for i,(a,b) in enumerate(zip(ps,ps[1:]),1):
        step=b-a
        if step.length<1e-5:
            continue
        side=Vector((-step.y,step.x,0))
        if side.length:
            side.normalize()
        hits={}
        for ds in (0,cs,-cs):
            for h in (.64,1.48):
                v=a+side*ds+Vector((0,0,h))
                q=v+step
                for id,tree,lo,hi in obstacles:
                    if any(max(v[j],q[j])<lo[j] or min(v[j],q[j])>hi[j] for j in range(3)):
                        continue
                    hit=tree.ray_cast(v,step.normalized(),step.length)[0]
                    if hit is not None:
                        hits[id]=local(hit)
        if hits:
            print(route["id"],str(i),local(a),local(b),str(hits))
