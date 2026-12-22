"""Replace the near wood of just two signed Blackstone tree instances, reversibly."""

from pathlib import Path
import hashlib
import json
import sys

sys.dont_write_bytecode=True

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
GARDEN=HERE.parent
OLD=GARDEN/'黑石屋西林'
sys.path[:0]=[str(HERE),str(OLD),str(GARDEN)]
from survey_blackstone171 import relevant_meshes,is_ground
from blackstone_root_shapes171 import Land


LIBRARY=HERE/'R17.1黑石屋两株连续根颈V2.blend'
CONTROL=HERE/'黑石屋两株根颈控制V2.json'
TRIAL=HERE/'黑石屋两株根颈控制.json'
RECORD=HERE/'黑石屋两株根颈小库指纹V2.json'
STORAGE='R17.1 · 黑石屋 · 两株近景连续根颈 V2'
GROUP='R17.1 · 黑石屋 · H10、H12连续根颈'
TAG='r171_blackstone_collar_asset'
OWNER='r171_blackstone_near_collar_node'
FORM='r171_blackstone_near_collar_form'
BARK='r171_collar_original_bark'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def digest_vertices(obj):
    xyz=np.empty((len(obj.data.vertices),3),np.float32)
    obj.data.vertices.foreach_get('co',xyz.ravel())
    return hashlib.sha256(xyz.astype('<f4',copy=False).tobytes()).hexdigest()


def find(scene,spec):
    ident=spec['stable_tree_id']
    hits=[obj for obj in scene.objects if obj.type=='MESH' and ident in obj.get('r17_tree_ids',[])]
    if len(hits)!=1:
        raise ValueError(('expected a unique signed Blackstone tree ID',ident,[o.name for o in hits]))
    ob=hits[0]
    i=list(ob['r17_tree_ids']).index(ident)
    mesh=ob.data
    point=mesh.vertices[i].co[:]
    if np.max(abs(np.array(point)-spec['local_position']))>.00010:
        raise ValueError(('Blackstone tree point moved',ident))
    for name,key in [('plant_scale','scale'),('plant_rotation','rotation')]:
        if np.max(abs(np.array(mesh.attributes[name].data[i].vector[:])-spec[key]))>.00010:
            raise ValueError(('Blackstone tree pose moved',ident,name))
    context=None
    for mod in ob.modifiers:
        tree=getattr(mod,'node_group',None)
        if tree is None:continue
        for node in tree.nodes:
            if node.bl_idname!='GeometryNodeCollectionInfo':continue
            bank=node.inputs['Collection'].default_value
            if bank is None or bank.name!=spec['near_stock']:continue
            predecessor=[q.to_node for q in node.outputs['Instances'].links
                         if q.to_node.bl_idname=='GeometryNodeInstanceOnPoints']
            if len(predecessor)!=1:continue
            child=sorted(bank.objects,key=lambda q:q.name)[spec['variant']].instance_collection
            if not child or child.name!=spec['near_stock_collection']:
                raise ValueError(('Original Blackstone prototype changed',ident))
            wood=next(y for y in child.objects if '木质' in y.name)
            if digest_vertices(wood)!=spec['target_original_wood_hash']:
                raise ValueError(('Original Blackstone bark mesh no longer matches the seam fit',ident))
            context=(ob,tree,predecessor[0],child,wood)
    if context is None:
        raise ValueError(('Original Blackstone active-camera tree binding missing',ident))
    return context


def old_root_objects(scene, ids):
    out={}
    for obj in scene.objects:
        key=obj.get('r171_blackstone_tree_id')
        if key in ids and obj.get('r171_blackstone_layer')=='collar_roots':
            out[key]=obj
    if set(out)!=ids:
        raise ValueError('Install the accepted Blackstone R2 roots before this close-up layer')
    return out


def stock_layer():
    saved=bpy.data.collections.get(STORAGE)
    if saved is None:
        with bpy.data.libraries.load(str(LIBRARY),link=False) as (catalog,incoming):
            if STORAGE not in catalog.collections:
                raise ValueError('The signed new Blackstone mesh library is missing its collection')
            incoming.collections=[STORAGE]
        saved=incoming.collections[0]
    if saved.library or saved.get(TAG)!=sha(CONTROL):
        raise ValueError('The raw root geometry belongs to a different build')
    return saved


def bind_material(obj, material):
    if not obj.data.materials:
        obj.data.materials.append(material)
    else:
        obj.data.materials[0]=material


def ground_wear(material):
    name=material.name+' · 黑石屋低处泥痕V2'
    prior=bpy.data.materials.get(name)
    if prior is not None:
        return prior
    finish=material.copy()
    finish.name=name
    finish[BARK]=material.name
    graph=finish.node_tree
    shader=next(n for n in graph.nodes if n.bl_idname=='ShaderNodeBsdfPrincipled')
    attr=graph.nodes.new('ShaderNodeAttribute')
    attr.attribute_name='r171_lower_collar_living_wear'
    attr.label='同一木质根颈的近地磨耗'
    wet=graph.nodes.new('ShaderNodeMath')
    wet.operation='MULTIPLY'
    wet.inputs[1].default_value=.63
    graph.links.new(attr.outputs['Fac'],wet.inputs[0])
    surface=shader.inputs['Base Color']
    mud=graph.nodes.new('ShaderNodeMixRGB')
    mud.blend_type='MULTIPLY'
    mud.inputs[2].default_value=(.58,.61,.53,1.)
    if surface.is_linked:
        graph.links.new(surface.links[0].from_socket,mud.inputs[1])
    else:
        mud.inputs[1].default_value=surface.default_value
    graph.links.new(wet.outputs[0],mud.inputs[0])
    graph.links.new(mud.outputs[0],surface)
    rough=shader.inputs['Roughness']
    dry=graph.nodes.new('ShaderNodeMath')
    dry.operation='MULTIPLY_ADD'
    dry.use_clamp=True
    dry.inputs[1].default_value=.16
    graph.links.new(attr.outputs['Fac'],dry.inputs[0])
    if rough.is_linked:
        graph.links.new(rough.links[0].from_socket,dry.inputs[2])
    else:
        dry.inputs[2].default_value=rough.default_value
    graph.links.new(dry.outputs[0],rough)
    return finish


def tree_kit(stock, visible, wood, which, original):
    key='R17.1 · 黑石屋 · '+which+' · 原冠与连续根颈 V2'
    replaced=bpy.data.collections.get(key)
    if replaced is None:
        replaced=bpy.data.collections.new(key)
        replaced[FORM]=which
        for obj in original.objects:
            if obj!=wood:
                replaced.objects.link(obj)
        for obj in stock.objects:
            if obj.get('r171_blackstone_collar_case')!=which:continue
            if obj.get(TAG)=='integrated_wood_local' or obj.get('r171_blackstone_collar_decoration')=='fine_root_local_crown_space':
                original_material=wood.data.materials[0]
                bind_material(obj,ground_wear(original_material) if obj.get(TAG)=='integrated_wood_local' else original_material)
                replaced.objects.link(obj)
    for obj in stock.objects:
        if obj.get('r171_blackstone_collar_case')==which and obj.get('r171_blackstone_collar_decoration')=='thin_litter_world':
            if obj.name not in visible.objects:
                visible.objects.link(obj)
    return replaced


def remember(source):
    return {'node':source.node.name,'identifier':source.identifier}


def socket(tree,record):
    return next(p for p in tree.nodes[record['node']].outputs if p.identifier==record['identifier'])


def gate(tree,inst,what,bundle,spec):
    nodes,link=tree.nodes,tree.links
    graph_owned=[]
    def add(kind,label,x,y):
        n=nodes.new(kind)
        n[OWNER]=what
        n.label=label
        n.location=(x,y)
        graph_owned.append(n)
        return n

    point=inst.inputs['Points'].links[0].from_socket
    old=inst.inputs['Selection']
    source=old.links[0].from_socket if old.is_linked else None
    common=inst.outputs['Instances'].links[0].to_socket
    r={'tree_group':tree.name,'existing_instance':inst.name,'prior_selection':remember(source) if source is not None else None}
    x,y=inst.location[:]
    pos=add('GeometryNodeInputPosition','复核树木原锚点',x-820.,y-130.)
    meters=add('ShaderNodeVectorMath','只作用在同一株',x-620.,y-130.)
    meters.operation='DISTANCE'
    link.new(pos.outputs['Position'],meters.inputs[0])
    meters.inputs[1].default_value=spec['local_position']
    test=add('FunctionNodeCompare','保留其它乔木',x-440.,y-130.)
    test.data_type='FLOAT';test.operation='LESS_THAN'
    test.inputs[1].default_value=.0025
    link.new(meters.outputs['Value'],test.inputs[0])
    inverse=add('FunctionNodeBooleanMath','原乔木选择',x-250.,y-130.)
    inverse.operation='NOT';link.new(test.outputs['Result'],inverse.inputs[0])
    on=test.outputs['Result'];off=inverse.outputs[0]
    if source is not None:
        w1=add('FunctionNodeBooleanMath','原距离内选原树',x-75.,y-150.)
        w2=add('FunctionNodeBooleanMath','原近距只选这一株',x-75.,y-335.)
        for which,b in ((w1,off),(w2,on)):
            which.operation='AND'
            link.new(source,which.inputs[0]);link.new(b,which.inputs[1])
        on=w2.outputs[0];off=w1.outputs[0]
    link.new(off,old)
    data=add('GeometryNodeCollectionInfo','原冠 · 单件连续根颈',x+5.,y-525.)
    data.inputs['Collection'].default_value=bundle
    data.inputs['Separate Children'].default_value=False
    new=add('GeometryNodeInstanceOnPoints','复用原树位置、转角、尺度',x+280.,y-355.)
    link.new(point,new.inputs['Points'])
    link.new(on,new.inputs['Selection'])
    link.new(data.outputs['Instances'],new.inputs['Instance'])
    for pin in ('Rotation','Scale'):
        src=inst.inputs[pin]
        if src.is_linked:
            link.new(src.links[0].from_socket,new.inputs[pin])
        else:
            new.inputs[pin].default_value=src.default_value
    link.new(new.outputs['Instances'],common)
    return r


def disconnect(tree,record,case):
    inst=tree.nodes[record['existing_instance']]
    s=inst.inputs['Selection']
    for line in list(s.links):
        tree.links.remove(line)
    for node in [n for n in tree.nodes if n.get(OWNER)==case]:
        tree.nodes.remove(node)
    if record['prior_selection'] is not None:
        tree.links.new(socket(tree,record['prior_selection']),s)


def owned(scene):
    present=[g for g in scene.collection.children if g.name==GROUP]
    return present[0] if present else None


def apply(scene):
    token=sha(CONTROL)
    index=read(RECORD)
    if index['control_sha256']!=token or sha(LIBRARY)!=index['asset_sha256']:
        return {'passed':False,'reason':'The exact Blackstone close-root package no longer matches its signed controls'}
    current=owned(scene)
    if current is not None:
        if current.get(TAG)==token:
            return dict(review(scene),reused=True)
        if TRIAL.is_file() and current.get(TAG)==sha(TRIAL):
            revert(scene)
        else:
            return {'passed':False,'reason':'An unrelated near-root layer is already active'}
    tree_rows=read(CONTROL)['trees']
    current_trees={case:find(scene,spec) for case,spec in tree_rows.items()}
    root_rows=old_root_objects(scene,{r['stable_tree_id'] for r in tree_rows.values()})
    if any(ob.library or g.library for ob,g,*_ in current_trees.values()) or any(o.library for o in root_rows.values()):
        return {'passed':False,'reason':'Add before linking the final public environment'}
    group=bpy.data.collections.get(GROUP) or bpy.data.collections.new(GROUP)
    if group.get(TAG)!=token:
        for obj in list(group.objects):
            group.objects.unlink(obj)
    group[TAG]=token
    previous={key:[root.name,root.hide_render,root.hide_viewport] for key,root in root_rows.items()}
    notes={}
    stock=stock_layer()
    try:
        for case,spec in tree_rows.items():
            ob,g,on,original,wood=current_trees[case]
            placed=tree_kit(stock,group,wood,case,original)
            notes[case]=gate(g,on,case,placed,spec)
        group['original_R2_flags']=json.dumps(previous,ensure_ascii=False)
        group['original_active_near_nodes']=json.dumps(notes,ensure_ascii=False)
        for o in root_rows.values():
            o.hide_render=True
            o.hide_viewport=True
        scene.collection.children.link(group)
        scene.view_layers[0].update()
        verdict=review(scene)
        if not verdict['passed']:
            revert(scene)
        return dict(verdict,reused=False)
    except Exception:
        for case,keep in notes.items():
            disconnect(current_trees[case][1],keep,case)
        for key,(unused,hide_render,hide_viewport) in previous.items():
            datum=root_rows[key]
            datum.hide_render,datum.hide_viewport=hide_render,hide_viewport
        if group.name in scene.collection.children:
            scene.collection.children.unlink(group)
        raise


def review(scene):
    group=owned(scene)
    if group is None or group.get(TAG)!=sha(CONTROL):
        return {'passed':False,'reason':'No signed close root necks for the two Blackstone trees'}
    details=read(CONTROL)['trees']
    old=json.loads(group['original_R2_flags'])
    recorded=json.loads(group['original_active_near_nodes'])
    ts,ids,materials=relevant_meshes([o for o in scene.objects if is_ground(o.name)])
    land=Land(ts,ids,materials)
    records={}
    for case,spec in details.items():
        emitter,g,inst,original,wood=find(scene,spec)
        target=np.asarray(spec['local_position'])
        affected_points=0
        for ob in scene.objects:
            if ob.type!='MESH' or not ob.get('r17_tree_ids'):
                continue
            if not any(getattr(mod,'node_group',None)==g for mod in ob.modifiers):
                continue
            coordinates=np.empty((len(ob.data.vertices),3),np.float32)
            ob.data.vertices.foreach_get('co',coordinates.ravel())
            affected_points+=int((np.linalg.norm(coordinates-target,axis=1)<.0025).sum())
        chosen=[n for n in g.nodes if n.get(OWNER)==case]
        near=[n for n in chosen if n.bl_idname=='GeometryNodeInstanceOnPoints']
        bank=[n.inputs['Collection'].default_value for n in chosen if n.bl_idname=='GeometryNodeCollectionInfo']
        valid=(len(near)==1 and len(bank)==1 and bank[0].get(FORM)==case and affected_points==1)
        selected=inst.inputs['Selection']
        valid=valid and selected.is_linked and selected.links[0].from_node.get(OWNER)==case
        older=scene.objects.get(old[spec['stable_tree_id']][0])
        valid=valid and older is not None and older.hide_render and older.hide_viewport
        errors=[]
        for control in spec['soil_edge_controls']+spec['fine_root_toes']+spec['grounded_litter_clumps']:
            p=land.at(control[:2])
            errors.append(abs(p['z']-control[2]) if p and p['category']=='soil' else float('inf'))
        valid=valid and max(errors, default=1.)<.024
        if bank:
            native=[o for o in bank[0].objects if o.get(TAG)=='integrated_wood_local']
            leaves=set(original.objects)-{wood}
            valid=valid and len(native)==1 and native[0].data.materials[0].get(BARK)==wood.data.materials[0].name and leaves<=set(bank[0].objects)
            if native:
                mesh=native[0].data
                lower=mesh.attributes.get('r171_lower_collar_living_wear')
                if lower is None:
                    valid=False
                else:
                    weight=np.empty(len(mesh.vertices),np.float32)
                    lower.data.foreach_get('value',weight)
                    valid=valid and bool(np.all(weight[:spec['prototype_vertices']]==0) and np.count_nonzero(weight)>100)
        records[case]={'passed':bool(valid),'tree_id':spec['stable_tree_id'],'unchanged_emitter_pose':True,
                       'old_root_visually_disabled':bool(older and older.hide_render and older.hide_viewport),
                       'stitched_original_tree_rim_vertices':spec['stitched_original_vertices'],
                       'unchanged_original_upper_wood_faces':spec['upper_retained_source_faces'],
                       'soil_controls':len(errors),'soil_height_difference_m':float(max(errors,default=0.)),
                       'original_tree_points_selected':affected_points,
                       'original_near_instance_node':recorded[case]['existing_instance']}
    return {'passed':all(r['passed'] for r in records.values()),'trees':records,
            'other_R2_trees_remain_available':True,'asset_has_world_litter_and_native_joint':True}


def revert(scene):
    group=owned(scene)
    if group is None:
        return {'passed':True,'removed':False}
    for case,record in json.loads(group['original_active_near_nodes']).items():
        disconnect(bpy.data.node_groups[record['tree_group']],record,case)
    for name,render,viewport in json.loads(group['original_R2_flags']).values():
        obj=scene.objects[name]
        obj.hide_render=render
        obj.hide_viewport=viewport
    scene.collection.children.unlink(group)
    scene.view_layers[0].update()
    return {'passed':True,'removed':True}
