"""Transport on grade with unmodified XY, topology and fixed threshold controls."""
from mathutils import Vector
import numpy as np
import bpy
from site_io import ROOT,read


def apply(scene):
    ground=next(o for o in scene.objects if o.get('component_id')=="R11/SITE/GROUND/359-BASEMENT-CLIP")
    mesh=ground.data
    xyz=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get("co",xyz)
    xyz=xyz.reshape(-1,3)
    with np.load(ROOT/"复核/北前场约束.npz") as control:
        ids,src,delta=control['ids'],control['source'],control['offsets']
        if np.max(abs(xyz[ids]-src))>.00001:raise ValueError("前场地表版本有误")
        xyz[ids,2]+=delta
    mesh.vertices.foreach_set("co",xyz.ravel())
    mesh.update()
    bpy.context.view_layer.update()
    props=next(o for o in scene.objects if o.get('component_id')=="site-north-plaza-bollards")
    verts=props.data.vertices
    if len(verts)%16:raise RuntimeError("矮柱结构有变化")
    moves=[]
    for first in range(0,len(verts),16):
        coords=[props.matrix_world@verts[j].co for j in range(first,first+16)]
        x,y,_=sum(coords,Vector())/16
        base=min(p.z for p in coords)
        heights=[ground.ray_cast(Vector((p.x,p.y,16.)),Vector((0,0,-1)),distance=10.)[1].z for p in coords[:8]]
        finish=max(heights)+.018
        for j,p in enumerate(coords):
            before=p.z
            if j<8 and before<base+.01:
                p.z=min(heights)-.038
            else:
                p.z+=finish-base-.065
            verts[first+j].co=props.matrix_world.inverted()@p
        moves.append({"center_xy":[x,y],"old_base":base,"seat":[min(heights)-.038,finish]})
    props.data.update()
    props["R12_seat_only"]="Preserve north stair side positions, re-seat on revised display grade"
    ground["R12_plaza_profile"]="Display-only cut/fill, fixed northern 359 steps and southern 369 stairs"
    bpy.context.view_layer.update()
    return {"control":read(ROOT/"复核/北前场约束.json"),"bollards":moves}
