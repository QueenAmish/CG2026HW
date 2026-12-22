"""Trace both used branches of active display surfaces, including shader groups."""
from pathlib import Path
import bpy,sys,numpy as np
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from north_io17 import get_xyz
from ground17 import pull
def leaves(inputs,stack=(),names=(),depth=0):
    if not inputs or not inputs.links or depth>46:return
    for a in inputs.links:
        n=a.from_node
        path=names+(n.name,)
        sub=lambda x:leaves(n.inputs[x],stack,path,depth+1)
        if n.type=='GROUP'and n.node_tree:
            internal=next((b for b in n.node_tree.nodes if b.type=='GROUP_OUTPUT'and b.is_active_output),None)
            if internal is None:continue
            number=list(n.outputs).index(a.from_socket)
            if number<len(internal.inputs):yield from leaves(internal.inputs[number],stack+(n,),path+(n.node_tree.name,),depth+1)
        elif n.type=='GROUP_INPUT'and stack:
            pos=list(n.outputs).index(a.from_socket)
            if pos<len(stack[-1].inputs):yield from leaves(stack[-1].inputs[pos],stack[:-1],path,depth+1)
        elif n.type=='MIX_SHADER':
            c=n.inputs[0]
            if c.is_linked or c.default_value<.99998:yield from sub(1)
            if c.is_linked or c.default_value>.00002:yield from sub(2)
        elif n.type=='ADD_SHADER':
            yield from sub(0);yield from sub(1)
        elif n.type=='REROUTE':yield from sub(0)
        else:yield n,path
def colors(m):
    if not m or not m.node_tree:return [dict(status='plain',color=list(m.diffuse_color)if m else None)]
    output=next((n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL'and n.is_active_output),None)
    state=[]
    if output:
        for n,path in leaves(output.inputs['Surface']):
            if n.type!='BSDF_PRINCIPLED':state.append(dict(status=n.type,route=path));continue
            bc=n.inputs['Base Color'];w=n.inputs['Transmission Weight']
            raw=not bc.is_linked and max(abs(x-.8)for x in bc.default_value[:3])<.0001
            blank=raw and not w.is_linked and w.default_value<.01 and not n.inputs['Roughness'].is_linked
            state.append(dict(status='neutral_default' if blank else 'network' if bc.is_linked else 'other_color',
                       route=path,color=list(bc.default_value)if not bc.is_linked else None,roughness=n.inputs['Roughness'].default_value))
    return state or [dict(status='unlinked')]
def survey(s):
    items={};seen=set();hosts=[];refs=set();dg=bpy.context.evaluated_depsgraph_get()
    for host in s.objects:
        if cid(host)!='R171/TURF/DISPERSION':continue
        native=host.evaluated_get(dg).data
        assert len(native.polygons)==0,'The grass emitter became visible'
        graph=host.modifiers[0].node_group
        for n in graph.nodes:
            if n.bl_idname=='GeometryNodeCollectionInfo':
                src=n.inputs['Collection'].default_value
                refs.update(o for o in src.all_objects if o.type=='MESH' and o.data.polygons)
        assert len(refs)==72
        hosts.append(dict(id=cid(host),data_support_only=len(host.data.polygons),evaluated_faces=len(native.polygons),instanced_prototypes=len(refs)))
    for col in s.collection.children:
        if col.hide_render:continue
        members=list(col.all_objects)
        if any(cid(o)=='R171/TURF/DISPERSION' for o in members):members+=list(refs)
        for o in members:
            if o in seen or o.hide_render or o.type!='MESH'or not o.data.polygons:continue
            if cid(o)=='R171/TURF/DISPERSION' and hosts:continue
            seen.add(o);m=o.data
            masks=pull(m.polygons,'material_index','i')
            for j in np.unique(masks):
                ma=o.material_slots[j].material if j<len(o.material_slots)else None
                tag=ma.name if ma else '!missing'
                if tag not in items:items[tag]=dict(branches=colors(ma),bindings=0,faces=0,examples=[])
                rec=items[tag];rec['bindings']+=1
                rec['faces']+=int((masks==j).sum())
                if len(rec['examples'])<3:rec['examples'].append([col.name,cid(o),int(j)])
    faults={k:v for k,v in items.items() if any(r['status']in ('neutral_default','unlinked','plain')for r in v['branches'])}
    return dict(material_count=len(items),active_objects=len(seen),network_count=sum(len(row['branches'])for row in items.values()),potential_count=len(faults),
        potential_neutral_branches=faults,host_analysis=hosts)
if __name__=='__main__':
    file=Path(sys.argv[-1]);target=TEMP/(file.name+'.blend')
    if file.name=='issued':target=SURF
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
    s=bpy.context.scene;proof=survey(s)
    proof['hash']=digest(target)
    write(VER/('支路底色检查_'+file.name+'.json'),proof)
    print('nested',proof['material_count'],proof['network_count'],proof['potential_count'],list(proof['potential_neutral_branches'])[:8],flush=True)
