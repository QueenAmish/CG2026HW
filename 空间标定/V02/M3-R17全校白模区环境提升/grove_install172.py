"""Site-aware adaptive trees, using the registered native three-tier tree generators.
No sprites and no ground changes. Retain all original control coordinates in the base scene."""
from pathlib import Path
import sys,bpy,math,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
from north_io17 import get_xyz
import link_land172 as land, plant_guard172 as guard
from collections import Counter,defaultdict
import garden_instances_r17 as gi
PLANTED=PLAN/'原位树冠草木172.json.gz'
REGISTER=VER/'乔冠补足与根域净空.json'
LEAN=PLAN/'实楼树冠避让172.json'
EXTRA='R172/PLANT/'
SPLICE='r172_adjusted_crowns'
LAYER='R17.2 · 院落林缘 · 实面群植'
LOOKUP=EXPORT/'构件定位/林缘实体树与根脚.json.gz'
OMIT=PLAN/'室内与新路遮让172.json'
def prepare():
    check=read(LEAN);prior=read(DOMAIN/'树脚与实楼交叠.json')
    assert check['old_exclusions']==sorted(v['tree']for v in prior['offending'])
    prior['offending']+=check['blocked']
    prior['count']=len(prior['offending'])
    prior['note']='已检出楼板或树脚外圈挤入新门阶、实际墙面的推定树，原始点保持。'
    write(OMIT,prior);guard.RECORD=OMIT
def bind_existing(s):
    adjustments=read(LEAN)['adjust'];swaps={};updates=[];sign={};checked={}
    extra=read(PLANTED).get('environment_growth',{})
    recoat=extra.get('previous_size',{})
    shifted={q['id']:q for q in extra.get('shift_with_grade',[])}
    data=set(adjustments)|set(recoat)|set(shifted)
    for o in list(s.objects):
        if o.type!='MESH'or o.hide_render or not o.get('r17_tree_ids'):continue
        ids=guard.keys(o);use=[j for j,t in enumerate(ids)if t in data]
        if not use:continue
        obs=get_xyz(o);a=o.data.attributes
        assert len(obs)==len(ids)
        oldsc=pull(a['plant_scale'].data,'vector','f',3)
        oldrot=pull(a['plant_rotation'].data,'vector','f',3)
        sc=oldsc.copy();ro=oldrot.copy();xyz=pull(o.data.vertices,'co','f',3).copy()
        for j in use:
            key=ids[j];params=adjustments.get(key)
            if params:
                assert np.max(np.abs(obs[j]-params['point'][:3]))<.001
                ro[j]=[0.,params['tilt'],params['turn']]
                rx=max(oldsc[j,:2]);ry=min(oldsc[j,:2])
                sc[j]=[rx*params['weight'],ry*params['side'],oldsc[j,2]*params['height']]
            if key in recoat:sc[j]*=np.array(recoat[key]['factor'])
            if key in shifted:
                assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<.00005
                xyz[j,2]=shifted[key]['proposed']
            updates.append(key);checked[key]=dict(source_host=o.name,origin=xyz[j],previous=obs[j],scale=sc[j],turn=ro[j])
        obj=o.copy();obj.data=o.data.copy();obj.name=o.name
        obj.data.vertices.foreach_set('co',xyz.ravel())
        obj.data.attributes['plant_rotation'].data.foreach_set('vector',ro.ravel())
        obj.data.attributes['plant_scale'].data.foreach_set('vector',sc.ravel());obj.data.update()
        obj[SPLICE]=len(use);swaps[o]=obj
        assert np.array_equal(pull(o.data.vertices,'co','f',3)[:,:2],pull(obj.data.vertices,'co','f',3)[:,:2])
    land.swap(s,swaps)
    assert set(updates)==set(data),(len(updates),len(data),list(set(data)-set(updates))[:18])
    return checked
def sample_group(s,form):
    for o in s.objects:
        if o.type!='MESH'or o.hide_render or o.get('r17_tree_form')!=form:continue
        for mod in o.modifiers:
            if mod.type=='NODES'and mod.node_group:
                root=mod.node_group
                count=sum(n.bl_idname=='GeometryNodeInstanceOnPoints'for n in root.nodes)
                banks=[n.inputs['Collection'].default_value.name for n in root.nodes if n.bl_idname=='GeometryNodeCollectionInfo' and n.inputs['Collection'].default_value]
                if count>=3 and all(any(k in x for x in banks)for k in ('near','middle','context')):
                    if count!=3:print('variant bank',form,banks,flush=True)
                    return root
    print('group_scan',str([(str(o.get('r17_tree_form')),[(m.node_group.name,sum(n.bl_idname=='GeometryNodeInstanceOnPoints'for n in m.node_group.nodes))for m in o.modifiers if m.type=='NODES'and m.node_group])for o in s.objects if form in o.name and o.get('r17_tree_ids')])[:1932],flush=True)
    raise ValueError(form)
def store_root_segments(host,rows,bank):
    # Native R17 tapered roots, sampled along soil (six directions and four
    # probes per branch, selected only on supported, dry faces).
    old=gi.bark_material
    def bark(t):
        same=next((m for m in bpy.data.materials if ('乔木 · '+t+' · 干枝') in m.name and m.library),None)
        if same:return same
        return shader('入庭木 · 根颈 '+t,'62513c'if t=='rough'else'6c6048',.84,.29,.24,0,.0032,62)
    gi.bark_material=bark
    try:emitted=gi.root_batches(host,[v for v in rows if v['id']in bank],bank)
    finally:gi.bark_material=old
    audit=[]
    for j,(o,anchors)in enumerate(emitted):
        o.name='入庭 · 分叉根颈 '+str(j+1)
        o['r17_root_support_controls']=json.dumps(anchors,separators=(',',':'),ensure_ascii=False)
        o['component_id']=EXTRA+'ROOTS/'+str(j);o['version']='R17.2';o['evidence']='inferred';o['origin_guard']=BASE_SHA172
        o['source']='原位树冠草木172 · 逐向落坡'
        audit.append(dict(name=cid(o),sha=digest_m(o.data),wood=len(o.data.polygons),touches=len(anchors)))
    return audit
def install(s):
    original=read(REGISTER);assert original['plan']==digest(PLANTED)and original['ground']==BASE_SHA172
    archive=read(PLANTED);register=archive['rows']
    adj=bind_existing(s)
    c=bpy.data.collections.new(LAYER);s.collection.children.link(c)
    bins=defaultdict(list)
    for r in register:bins[r['district'],r['form']].append(r)
    for (area,form),rr in sorted(bins.items()):
        label=f'林缘 · {area} · {form} · {len(rr)} 株'
        obj=bpy.data.objects.new(label,gi.point_mesh(label,rr));c.objects.link(obj)
        obj['r17_tree_ids']=[t['id'] for t in rr]
        angles=pull(obj.data.attributes['plant_rotation'].data,'vector','f',3)
        for i,t in enumerate(rr):
            if t.get('tilt'):angles[i,1]=t['tilt']
        obj.data.attributes['plant_rotation'].data.foreach_set('vector',angles.ravel())
        fill_attributes(obj,dict(component_id=EXTRA+area+'/'+form,r17_garden_role='tree_point_instances',r17_district=area,
            r17_tree_form=form,r17_lod='adaptive',role='crown_context_inferred',origin_guard=BASE_SHA172,evidence='inferred',
            version='R17.2',source=original['plan'],preview=True,root_position_surveyed=False))
        obj.modifiers.new('连续树冠 · 按观察距离换枝叶密度','NODES').node_group=sample_group(s,form)
    roots=store_root_segments(c,register,archive['roots'])
    archive['edits']=dict(existing=adj,provenance=read(LEAN),sha=digest(LEAN))
    write(LOOKUP,archive)
    s.view_layers[0].update()
    report=dict(added=len(register),adjusted=len(adj),hosts=len(bins),roots=roots,root_tips=sum(a['touches'] for a in roots),
              member_sha=digest(LOOKUP),original_sha=digest(PLANTED),mask_sha=digest(OMIT))
    assert verify(s,report)['passed']
    return report
def verify(s,record):
    assert digest(LOOKUP)==record['member_sha']
    inputs=read(LOOKUP);plants={p['id']:p for p in inputs['rows']}
    prev=inputs['edits']['existing']
    layer=s.collection.children[LAYER];found={};hosts=0;retouched=[];roots={a['name']:a for a in record['roots']}
    total=0;tips=0;errors=[]
    for o in s.objects:
        if o.type!='MESH'or o.hide_render:continue
        if o.get(SPLICE):
            sc=pull(o.data.attributes['plant_scale'].data,'vector','f',3);ro=pull(o.data.attributes['plant_rotation'].data,'vector','f',3)
            coords=get_xyz(o)
            for j,key in enumerate(guard.keys(o)):
                if key not in prev:continue
                if max(np.linalg.norm(sc[j]-prev[key]['scale']),np.linalg.norm(ro[j]-prev[key]['turn']),np.linalg.norm(coords[j]-prev[key]['origin']))>.00005:errors.append(key)
                retouched.append(key)
    for o in layer.objects:
        if cid(o)in roots:
            assert digest_m(o.data)==roots[cid(o)]['sha']
            anchors=json.loads(o['r17_root_support_controls']);v=get_xyz(o)
            for a in anchors:
                first=a['tip_ring_start'];n=a['tip_ring_vertices'];id=a['tree'];tips+=1
                err=float(np.linalg.norm(np.mean(v[first:first+n],axis=0)-a['centreline_end']))
                assert id in plants and err<.0003,(id,err)
            continue
        mods=[m for m in o.modifiers if m.type=='NODES']
        assert len(mods)==1
        ng=mods[0].node_group
        banks=[n.inputs['Collection'].default_value.name for n in ng.nodes if n.bl_idname=='GeometryNodeCollectionInfo'and n.inputs['Collection'].default_value]
        assert all(any(k in n for n in banks)for k in ['near','middle','context'])
        xyz=get_xyz(o);hosts+=1
        for j,key in enumerate(guard.keys(o)):
            assert key not in found and key in plants
            found[key]=np.linalg.norm(xyz[j]-plants[key]['xy_z_m'])
    assert set(found)==set(plants)and len(found)==record['added'] and max(found.values())<.0001 and tips==record['root_tips']
    assert hosts==record['hosts']and not errors and len(retouched)==len(set(retouched))==record['adjusted']
    return dict(passed=True,verified_native_points=len(found),origin_max_m=float(max(found.values())),root_contacts=tips,
          retouched=len(retouched),adaptive_banks=hosts,record=record['member_sha'])
if __name__=='__main__':
    from director17 import import_groups
    path=TEMP/'原位林缘核对.blend';step=path.with_suffix('.json')
    if 'make'in sys.argv:
        bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;properties(s)
        use=[n for n in read(VER/'连续环境重开.json')['site_collections']if '园林'in n or '林荫'in n or '短草'in n]
        import_groups(s,SURF,use);s.view_layers[0].update()
        prepare();c=guard.apply(s);assert c['passed']
        rep=install(s);write(step,rep)
        print('settled',len(use),rep['added'],rep['root_tips'],rep['adjusted'],flush=True)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        s=bpy.context.scene;s.view_layers[0].update()
        print('checked',verify(s,read(step)),flush=True)
