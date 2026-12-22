"""Localise just the graph emitters that intersect solid, occupied floor plates in the map.
Keep the original records and points. An explicit named pre-instancing mask is per occurrence.
"""
from pathlib import Path
import sys,bpy,json,hashlib,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
RECORD=ROOT/'全图推进/树脚与实楼交叠.json'
GATE='r172_native_slab_guard'
NAME='实楼校核 · 不在室内长树'
OWN='r172_previous_tree_emitter'
def author():
    node=bpy.data.node_groups.get(NAME)
    if node:return node
    g=bpy.data.node_groups.new(NAME,'GeometryNodeTree')
    for s in ('INPUT','OUTPUT'):g.interface.new_socket(name='Geometry',socket_type='NodeSocketGeometry',in_out=s)
    a=g.nodes.new('NodeGroupInput');b=g.nodes.new('NodeGroupOutput');a.location=(-416,165);b.location=(144,156)
    f=g.nodes.new('GeometryNodeInputNamedAttribute');f.data_type='BOOLEAN';f.inputs['Name'].default_value=GATE;f.location=(-441,-132)
    drop=g.nodes.new('GeometryNodeDeleteGeometry');drop.domain='POINT';drop.location=(-172,98)
    g.links.new(a.outputs[0],drop.inputs[0]);g.links.new(f.outputs['Attribute'],drop.inputs['Selection']);g.links.new(drop.outputs[0],b.inputs[0])
    g[GATE]=digest(RECORD)
    return g
def plan():return {t['tree']:t for t in read(RECORD)['offending']}
def keys(o):return list(o.get('r17_tree_ids',[])or o.get('r17_north_ids',[]))
def apply(s):
    if s.get(GATE):return review(s)
    records=plan();active={};found=[]
    for o in s.objects:
        if o.type!='MESH' or o.hide_render:continue
        ids=keys(o)
        if not ids:continue
        keep=np.array([k in records for k in ids],bool)
        if not np.any(keep):continue
        pts=get_xyz(o)
        for i in np.flatnonzero(keep):
            assert np.linalg.norm(pts[i]-records[ids[i]]['point'][:3])<.02,(o.name,ids[i])
            found.append(ids[i])
        local=o.copy();local.data=o.data.copy()
        local[OWN]=o.name
        local.name=o.name+' · 楼板避让'
        local.data.attributes.new(GATE,'BOOLEAN','POINT').data.foreach_set('value',keep)
        mod=local.modifiers.new(NAME,'NODES');mod.node_group=author();local.modifiers.move(len(local.modifiers)-1,0)
        local.data.update()
        active[o]=local
    assert set(records)==set(found),(len(found),set(records)-set(found))
    branch={}
    def clone(col):
        if col in branch:return branch[col]
        objpairs=[(o,active[o]) for o in col.objects if o in active]
        subpairs=[]
        for child in col.children:
            new=clone(child)
            if new!=child:subpairs.append((child,new))
        if not objpairs and not subpairs:branch[col]=col;return col
        obj=col.copy()
        for old,new in objpairs:obj.objects.unlink(old);obj.objects.link(new)
        for old,new in subpairs:obj.children.unlink(old);obj.children.link(new)
        if obj.name!=col.name and col.library:obj.name=col.name
        obj['r172_original_collection']=col.name
        branch[col]=obj
        return obj
    for old in list(s.collection.children):
        updated=clone(old)
        if updated!=old:
            s.collection.children.unlink(old)
            s.collection.children.link(updated)
    s[GATE]=digest(RECORD);s.view_layers[0].update()
    return review(s)
def review(s):
    targets=plan();off=[];issues=[];hosts=0
    for o in s.objects:
        if o.type!='MESH'or o.hide_render:continue
        ids=keys(o)
        if not ids or not any(k in targets for k in ids):continue
        hosts+=1
        a=o.data.attributes.get(GATE)
        if not a or not o.modifiers or o.modifiers[0].type!='NODES'or o.modifiers[0].node_group.get(GATE)!=digest(RECORD):
            issues.append(o.name);continue
        valid=pull(a.data,'value','?')
        for i,flag in enumerate(valid):
            if flag:off.append(ids[i])
            if bool(flag)!=(ids[i]in targets):issues.append(ids[i])
    passed=bool(set(off)==set(targets)and len(off)==len(targets)and not issues and s.get(GATE)==digest(RECORD))
    return dict(passed=passed,hosts=hosts,individuals=len(off),errors=issues,features=sorted(off),source=digest(RECORD))
if __name__=='__main__':
    from director17 import import_groups
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    layers=read(VER/'连续环境重开.json')['site_collections']
    use=[q for q in layers if '园林'in q or '林荫'in q]
    import_groups(s,SURF,use)
    s.view_layers[0].update();a=apply(s);assert a['passed'],a
    print('trees',a['hosts'],a['individuals'],[(g.name,g.get('r172_original_collection'))for g in s.collection.children])
    assert set(use)==set(t.name for t in s.collection.children)
    bpy.context.preferences.filepaths.save_version=0
    f=TEMP/'室内净树层测试.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(f),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    assert review(bpy.context.scene)['passed']
    print('stable',f.stat().st_size)
