"""Snapshot only active source surfaces, root anchors and instancing fields in world metres."""
from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from site_support import world_vertices,triangles,material_indices
from collections import defaultdict,Counter
TURF=("R152/TURF/","R13/TURF/","R16/PLANTING/TURF/")
SOIL=("R11.SHORE.north.regraded-legacy-earth","R11.SHORE.soft.closed-banks","R15/NORTH/PLAZA-BEARING-DECK",
"local-frozen-land-display-contact-and-entry-transition","SITE-graded-surface","site/world_display_surface/site","site-ground",
"site-locally-graded","site.blended_approaches/terrain","R16/JOIN/EAST-GRADE","R16/WEST/SHOULDER")
DOCKS=("R12/ROAD/","R11/PAVING/","R15/ROAD/R09-PAVING","R16/ROAD/PAVING/","R15/NORTH/R07-PAVING","R16/WALK/","R16/ENTRY038/","R16/BUILDING/000011/ENTRY/","R16/JOIN/EAST-")
WATERS=("R10/LAKE/VOLUME","R15/CONTEXT/NORTH-LAKE","R16/FOUNTAIN/WATER","R15/CITY/GROUND/pearl_water")
def role(o):
    if o.hide_render or o.type!="MESH" or not o.data.polygons:return None
    k=key(o)
    if k in WATERS:return "water"
    if o.data.attributes.get("source_surface_code") or k in SOIL:return "soil"
    if k.startswith(DOCKS):return "paving"
    if k.startswith("R15/CITY/GROUND/"):return "city"
    if k in ("R152/SHORE/CAP","R152/SHORE/MORTAR","R16/FOUNTAIN/COPING","R11.SHORE.north.stone-coping"):return "edge"
    return None
def attr(o,k):
    a=o.data.attributes[k]
    n=3 if a.data_type=="FLOAT_VECTOR" else 1
    v=np.empty(len(a.data)*n,dtype=np.int32 if a.data_type=="INT" else np.float32)
    a.data.foreach_get("vector" if n==3 else "value",v)
    return v.reshape(-1,3) if n==3 else v
def props(o):
    out={}
    for k in o.keys():
        value=o[k]
        if isinstance(value,(str,int,float,bool)):out[k]=value
        elif hasattr(value,"to_list"):out[k]=list(value)
    return out
def fields(scene):
    return sorted([o for o in scene.objects if not o.hide_render and o.type=="MESH" and key(o).startswith(TURF)],key=key)
def snap(scene):
    records=[];surfaces={};arrays={};bank=[];info=[];trees=[]
    index=defaultdict(list)
    for o in scene.objects:
        if not o.hide_render and o.type=="MESH" and o.parent:index[o.parent.name].append(o)
    for o in scene.objects:
        k=key(o)
        if o.hide_render:continue
        if o.type=="EMPTY":
            kids=index[o.name]
            if not kids:continue
            trunk=[v for v in kids if key(v).lower().endswith(("wood","trunk"))]
            if not trunk:continue
            p=props(o)
            box=np.array([b for v in kids for b in [v.matrix_world@__import__('mathutils').Vector(a) for a in v.bound_box]])
            trees.append({"id":k,"root":list(o.matrix_world.translation),"bounds":[box.min(0),box.max(0)],"profile":p,
                     "children":[key(v) for v in kids],"trunk":key(trunk[0]),"wood":props(trunk[0]),"scale":list(o.scale)})
        r=role(o)
        if not r:continue
        xyz=world_vertices(o);f=triangles(o);view=xyz[f]
        n=np.cross(view[:,1]-view[:,0],view[:,2]-view[:,0])
        if r=="soil":active=abs(n[:,2])>1.e-7
        elif r=="water":active=(view[:,:,2].min(1)>view[:,:,2].max()-.003)&(abs(n[:,2])>1.e-7)
        else:active=n[:,2]>1.e-7
        ids=material_indices(o,o.data.polygons) if False else None
        parent=np.empty(len(f),np.int32);o.data.loop_triangles.foreach_get("polygon_index",parent)
        ids=attr(o,"material_index") if "material_index" in o.data.attributes else np.zeros(len(o.data.polygons),np.int32)
        mid=ids[parent[active]]
        if not active.any():continue
        token="m%03d"%len(records)
        rec={"key":k,"token":token,"kind":r,"count":int(active.sum()),"box":[xyz.min(0),xyz.max(0)],"mats":[s.material.name if s.material else "" for s in o.material_slots]}
        if r in ("soil","water","city","edge") and len(f)>0:
            surfaces[token]=np.asarray(view[active],np.float32);surfaces[token+"_slot"]=mid
            if "source_surface_code" in o.data.attributes:surfaces[token+"_code"]=attr(o,"source_surface_code")[parent[active]]
        records.append(rec)
    for j,o in enumerate(fields(scene)):
        k=key(o);t="p%02d"%j
        arrays[t]=np.asarray(world_vertices(o),np.float32)
        for a in ("patch_index","patch_scale","patch_rpy","lod_seed"):
            if a in o.data.attributes:arrays[t+a]=attr(o,a)
        groups=[]
        for node in o.modifiers[0].node_group.nodes:
            if node.type!="COLLECTION_INFO":continue
            c=node.inputs["Collection"].default_value
            if not c:continue
            prototypes=[]
            for child in sorted(c.objects,key=lambda b:b.name):
                m=child.data
                prototypes.append({"name":child.name,"bounds":[list(x) for x in child.bound_box][::6],"blades":m.get("blades",0),"faces":len(m.polygons),"mats":[s.material.name for s in child.material_slots if s.material],"attrs":[k for k in m.attributes.keys() if not k.startswith(".")]})
            groups.append(prototypes)
        info.append({"key":k,"token":t,"count":len(o.data.vertices),"groups":groups,"name":o.modifiers[0].node_group.name})
    write(WORK/"地表索引.json",records);write(WORK/"草簇索引.json",info);write(WORK/"乔木索引.json",trees)
    np.savez_compressed(WORK/"场地.npz",**surfaces);np.savez_compressed(WORK/"草簇.npz",**arrays)
    print(len(records),len(trees),len(info),sum(q["count"] for q in info),flush=True)
if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    snap(bpy.context.scene)
