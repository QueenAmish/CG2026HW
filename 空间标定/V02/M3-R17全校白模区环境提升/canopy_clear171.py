"""Read actual exposed bases under previous tree hosts at the exact controls that changed."""
import bpy,sys,numpy as np
from pathlib import Path
from mathutils import Vector
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from hard_shoulder171 import REF
from north_io17 import get_xyz
import continuous171
def run():
    f=continuous171.BASE;record=read(REF)
    assert record['visible_source']==digest(f)
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
    tiles=[]
    for c in s.collection.children:
        if c.hide_render:continue
        for obj in c.all_objects:
            if obj.hide_render or obj.type!='MESH' or not obj.data.polygons:continue
            if obj.get('r17_garden_role')in ['seated_wood_roots']:continue
            box=np.array([obj.matrix_world@Vector(x) for x in obj.bound_box])
            tiles.append([obj,obj.matrix_world.inverted(),box.min(0),box.max(0)])
    receipts=[];realobs={}
    for name,role,(i,(x,y,z),issue,d,fc,ma)in record['needs_review']:
        if role=='ground_point_instances':continue
        ob=s.objects[name]
        treekey=None
        for key in ['r17_tree_ids','r17_ids','r17_garden_tree_ids','r17_planting_ids']:
            if key in ob:
                data=ob[key]
                if type(data)==str and data.startswith('['):data=json.loads(data)
                if len(data)>i:treekey=data[i];break
        extra=[]
        for o,inv,(a,b,c),(h,j,k) in tiles:
            if x<a or x>h or y<b or y>j or z+1.41<c or z-3.2>k:continue
            origin=inv@Vector((x,y,z+1.41));dv=(inv.to_3x3()@Vector((0,0,-1))).normalized()
            ok,p,n,t=o.ray_cast(origin,dv,distance=4.61,depsgraph=dg)
            if not ok or t>=len(o.data.polygons):continue
            m=o.data.polygons[t].material_index
            level=float((o.matrix_world@p).z)
            mat=o.material_slots[m].material.name if m<len(o.material_slots)and o.material_slots[m].material else '-'
            extra.append([cid(o),o.name,mat,round(level,5),round(z-level,5)])
        traces=[(m.name,m.node_group.name)for m in ob.modifiers if m.type=='NODES']
        realobs[name]=dict(key=list(ob.keys()),attr=[u.name for u in ob.data.attributes],mods=traces)
        receipts.append(dict(host=name,i=i,k=treekey,pt=[x,y,z],prior_delta=d,visible=sorted(extra,key=lambda r:abs(r[-1]))[:7],role=role))
    linked=[]
    for obj in s.objects:
        if obj.get('r17_garden_role')!='seated_wood_roots':continue
        p=get_xyz(obj)
        ids=np.flatnonzero((p[:,0]>128.)&(p[:,0]<159.)&(p[:,1]>438)&(p[:,1]<450))
        if len(ids):linked.append((obj.name,list(obj.keys()),len(ids),p[ids].min(0),p[ids].max(0),
               [m.name for m in obj.modifiers]))
    note=dict(links=receipts,properties=realobs,roots=linked)
    write(VER/'旧树与承托近场分辨.json',note)
    print('survey',len(receipts),len(linked),flush=True)
if __name__=='__main__':run()
