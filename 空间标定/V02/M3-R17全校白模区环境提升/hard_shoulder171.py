"""Check inherited planting anchors against high-detail solid geometry and compact display-water patches.
Never renumber the underlying points. Native, named masks are reversible on the editable duplicate.
"""
import sys,bpy,numpy as np,math,hashlib
from pathlib import Path
from collections import Counter
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import continuous171
from seat17 import grid_for,ground
from north_io17 import get_xyz
from ground17 import pull
from north_landmarks_r17 import mask_before_instances
REF=VER/'硬地与植被逐点修订.json.gz'
LABEL='r171_actual_hard_point'
NAME='R17.1 · 石面和实测网格水边保留空隙'
ACTUAL=VER/'植被原位与硬面结果.json'
def signature(o):
    return hashlib.sha256(get_xyz(o).tobytes()).hexdigest()
def preexisting(o):
    v=np.zeros(len(o.data.vertices),bool)
    for m in o.modifiers:
        if m.type!='NODES' or not m.node_group or not m.show_render:continue
        attrs=[n.inputs['Name'].default_value for n in m.node_group.nodes if n.bl_idname=='GeometryNodeInputNamedAttribute']
        if not any(n.bl_idname=='GeometryNodeDeleteGeometry'and n.domain=='POINT'for n in m.node_group.nodes):continue
        for attr in attrs:
            f=o.data.attributes.get(attr)
            if f and f.data_type=='BOOLEAN'and f.domain=='POINT'and attr!=LABEL:v|=pull(f.data,'value',bool)
    return v
def scan():
    f=continuous171.BASE;source=digest(f)
    assert source==read(VER/'两湖与校道合并复验.json')['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    deps=bpy.context.evaluated_depsgraph_get();grid=grid_for(s)
    mat_table={}
    for item in read(PLAN/'原地被控制.json')['items']:
        for q in item['entries']:
            mat_table.setdefault(q['name'],set()).add(q['layer'])
    hard={k for k,h in mat_table.items()if not any(x.startswith('sward')for x in h)}
    lo_count=0;wood=0;failed=[];move=[];off={};cats=Counter();typical=[]
    for o in s.objects:
        role=o.get("r17_garden_role") or o.get("r17_north_role")
        if o.type!='MESH' or o.hide_render or role not in ['tree_point_instances','ground_point_instances','archived_broadleaf','palms','shore_planting']:continue
        inactive=preexisting(o);active=np.flatnonzero(~inactive);veg=get_xyz(o)
        low=role in ('ground_point_instances','shore_planting')
        if not low:wood+=len(active)
        else:lo_count+=len(active)
        findings=[]
        for j in active:
            pt=veg[j];hit=ground(pt[:2],grid,deps)
            if not hit:
                failed.append([o.name,int(j),pt,role]);continue
            material=hit['material']or''
            issue=None;surface=str(hit.get('saved_surface_kind',''))
            offz=float(pt[2]-hit['z_m'])
            if material in hard or '临水石面' in material:issue='water_or_bed'if any(k in material for k in ('园西湖','北湖','园东湖','松园湖','池壁','水面'))else'finished_stone'
            elif surface in ('water','stone','hard','bridge','wet_water','lake','paving','bank_stone'):issue='fixed_contact'
            elif offz>.032 or offz<-.082:issue='height'
            if issue is None:continue
            cats[('low/'if low else 'wood/')+issue]+=1
            rec=[int(j),veg[j],issue,offz,hit['feature_id'],material]
            if not low or issue=='height':move.append([o.name,role,rec])
            else:findings.append(rec)
            if len(typical)<12:typical.append(rec)
        if findings:off[o.name]=dict(source_signature=signature(o),visible=int(len(active)),count=len(o.data.vertices),rows=findings)
    data=dict(visible_source=source,anchors_woody=wood,anchors_low=lo_count,issues=cats,unresolved=failed,needs_review=move,off=off)
    write(REF,data);print('ground',wood,lo_count,cats,len(failed),len(move),flush=True)
def gate():
    g=bpy.data.node_groups.get(NAME)
    if g:return g
    g=bpy.data.node_groups.new(NAME,'GeometryNodeTree')
    for k in ['INPUT','OUTPUT']:g.interface.new_socket(name='Geometry',socket_type='NodeSocketGeometry',in_out=k)
    inp=g.nodes.new('NodeGroupInput');out=g.nodes.new('NodeGroupOutput')
    delete=g.nodes.new('GeometryNodeDeleteGeometry');delete.domain='POINT'
    mask=g.nodes.new('GeometryNodeInputNamedAttribute');mask.data_type='BOOLEAN';mask.inputs['Name'].default_value=LABEL
    g.links.new(inp.outputs[0],delete.inputs[0]);g.links.new(mask.outputs[0],delete.inputs[1]);g.links.new(delete.outputs[0],out.inputs[0])
    inp.location=(-420,130);mask.location=(-420,-60);delete.location=(-120,92);out.location=(120,110)
    return g
def apply(s):
    q=read(REF)
    for name,d in q['off'].items():
        o=s.objects[name];assert signature(o)==d['source_signature']
        if o.data.attributes.get(LABEL):continue
        if o.data.users>1:o.data=o.data.copy()
        state=np.zeros(len(o.data.vertices),bool)
        state[[r[0]for r in d['rows']]]=True
        mod=o.modifiers.new('按保存表面排除误入水边和硬铺的旧地被','NODES');mod.node_group=gate()
        o.data.attributes.new(LABEL,'BOOLEAN','POINT').data.foreach_set('value',state)
        o.modifiers.move(len(o.modifiers)-1,0)
        o.data.update()
    s.view_layers[0].update()
    return review(s)
def review(s):
    q=read(REF);total=0;errors=[]
    for name,d in q['off'].items():
        o=s.objects.get(name)
        if o is None or not o.data.attributes.get(LABEL) or not mask_before_instances(o,NAME):errors.append(name);continue
        sel=np.flatnonzero(pull(o.data.attributes[LABEL].data,'value',bool))
        total+=len(sel)
        if signature(o)!=d['source_signature']or not np.array_equal(sel,sorted(r[0]for r in d['rows'])):errors.append(name)
    return dict(passed=not errors,suppressed=total,affected=len(q['off']),issues=errors,checked_woody=q['anchors_woody'],checked_low=q['anchors_low'])
if __name__=='__main__':scan()
