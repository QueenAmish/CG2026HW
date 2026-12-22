"""Remove a measured-on-mesh, not measured-in-field, clash at the east post of the North arch."""
from pathlib import Path
import sys,bpy,math,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import continuous171,north_gate_groves17 as plaza,arch_check171
GATE=VER/'北门东侧乔木独立修订.json'
REVISION='R17.1 · 避开六号石柱'
SOURCE=PLAN/'北门六柱树位避让候选.json'
def props(s):
    name='R151/LANDSCAPE/TREE/145'
    found=[o for o in s.objects if name in list(o.get('r17_tree_ids',[]))]
    assert len(found)==1
    ob=found[0]
    return ob,list(ob['r17_tree_ids']).index(name)
def point(s,xy):
    grid=plaza.ground_grid(s);dg=bpy.context.evaluated_depsgraph_get()
    anchors=[]
    for a in range(13):
        u=xy[0]+(.0 if a==0 else .383)*math.cos(math.tau*a/12.)
        v=xy[1]+(.0 if a==0 else .383)*math.sin(math.tau*a/12.)
        q=plaza.support(grid,dg,u,v)
        if not plaza.seats(q):return None
        anchors.append(q)
    z=anchors[0]['z_m']
    return [*xy,z] if max(abs(q['z_m']-z) for q in anchors)<.055 else None
def move(s):
    controls=read(SOURCE)
    o,k=props(s)
    initial=Vector(controls['prior']['x_y_z_m']);actual=o.matrix_world@o.data.vertices[k].co
    assert (initial-actual).length<.0002
    if o.data.shape_keys and o.data.shape_keys.key_blocks.get(REVISION):return review(s)
    assert o.data.shape_keys is None and o.data.users==1
    o.shape_key_add(name='树群原记录点',from_mix=False)
    selected=o.shape_key_add(name=REVISION,from_mix=False)
    selected.value=1.
    chosen=None
    for candidate in controls['candidates']:
        end=point(s,candidate['xy'])
        if end is None:continue
        selected.data[k].co=o.matrix_world.inverted()@Vector(end)
        o.data.update();s.view_layers[0].update()
        probe=arch_check171.scan(s)
        if probe['clashes']:continue
        chosen=(*end,)
        old=read(arch_check171.SIG)
        receipt=dict(id=controls['prior']['id'],object=o.name,status='photo_estimated_canopy_inferred_trunk',
            issue='先前点落在校内面第六根石柱处，树木宿主与雕刻、石柱、横梁相交。继承原树形、尺度、偏冠，只在东侧原种植带重新落座。',
            evidence='航片支持林团边界，未证实树干实位。旧点保留在基础形态，R17.1 面向装配调位。',
            from_xyz=list(initial),to_xyz=chosen,shift_xy_m=float(np.linalg.norm(np.array(chosen)[:2]-np.array(initial)[:2])),
            new_controls=candidate,post_groups=len(probe['footprints']),old_hits=len(old['clashes']),new_hits=len(probe['clashes']),
            first_source_sha=digest(arch_check171.SIG),data_sha=digest(SOURCE))
        write(GATE,receipt)
        break
    assert chosen is not None
    return review(s)
def review(s):
    q=read(GATE)
    ob,slot=props(s);key=ob.data.shape_keys.key_blocks[REVISION]
    pt=ob.matrix_world@key.data[slot].co
    survey=point(s,pt[:2])
    hit=arch_check171.scan(s,head=True)
    source=Vector(q['from_xyz']);dst=Vector(q['to_xyz'])
    if survey is None:return dict(passed=False,reason='tree off soil')
    positions=[Vector(row[1])for row in hit['details'].get(ob.name,[])]
    # Once far from the arch, the BVH broad-phase may exclude this tree entirely.
    dg=bpy.context.evaluated_depsgraph_get()
    near=1.e6;old_dist=1.e6
    for item in dg.object_instances:
        if item.is_instance and item.parent and item.parent.original==ob:
            d=item.matrix_world.translation
            near=min(near,(dst-d).length);old_dist=min(old_dist,(source-d).length)
    below=abs(survey[2]-pt.z)
    ok=not hit['clashes']and abs(1-key.value)<.00001 and not key.mute and (pt-dst).length<.0002 and below<.003 and near<.006 and old_dist>.3
    return dict(passed=bool(ok),hard_mesh_intersections=hit['clashes'][:3],checked_arch_objects=hit['gate_items'],instance_error_m=near,
          clearance_from_previous_site=old_dist,seat_error_m=below,original_position_retained=(ob.matrix_world@ob.data.vertices[slot].co-source).length<.001)
if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath=str(continuous171.BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    report=move(s);print('gate',report,flush=True)
    assert report['passed']
