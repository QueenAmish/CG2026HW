"""Rebind inherited lamp faces by component and disambiguated face geometry, not file name alone."""
from pathlib import Path
import sys,bpy,math,numpy as np,hashlib,gc,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
sys.path.insert(0,str(ROOT/'建筑/室内照明'))
import indoor17
from director17 import import_groups
from mathutils import Vector
OLD=ROOT/'建筑/室内照明'
LEGACY=ROOT/'装配/实网格'
PRIOR=ROOT/'装配/构件定位'
TARGET=EXPORT/'室内照明'
TRIAL=TEMP/'光源复核候选'
REVERSAL=VER/'逐栋灯面复核'
RESULT=VER/'灯位逐面绑定.json'
def snap(code,folder,library,keys,draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    indoor17.HERE=folder;indoor17.LOOKUPS=keys
    indoor17.packed_lookup.cache_clear();indoor17.read_plan.cache_clear()
    assert indoor17.read_plan(code)['source_sha256']==indoor17.packed_lookup(code)['source_sha']
    import_groups(s,library/(code+'.blend'),['R17_Out_'+code,'R17_In_'+code])
    s.view_layers[0].update()
    coll=indoor17.component_index(s,[code])[code]
    assert coll,(code,'empty library after registration')
    with_id={};errors=[]
    for row in draft['lights']:
        b=indoor17.match_anchor(coll,row)
        if not b:errors.append((row['id'],row['component'],row['source_face']));continue
        o=b.obj;face=o.data.polygons[b.first_face+row['source_face']]
        loc=[list(o.matrix_world@o.data.vertices[j].co)for j in face.vertices]
        V=np.asarray(loc,dtype=float);ord0=np.lexsort((V[:,2],V[:,1],V[:,0]));V=V[ord0]
        p=o.matrix_world@face.center
        uv=(o.matrix_world.inverted_safe().to_3x3().transposed()@face.normal).normalized()
        with_id[row['id']]=dict(component=row['component'],face=row['source_face'],normal=np.asarray(uv),xyz=V,center=np.asarray(p),
          room_id=row['room_id'],ref=row['face_center_m'] if row.get('face_center_m') else None)
    return with_id,errors
WEST=ROOT/'建筑/一教西门近看复核/西檐四条灯面重绑.json'
def west_rows(initial):
    saved=TEMP/'一教西廊原核'
    folded=read(WEST)
    assert folded['code']=='000291' and folded['resolved_fixture_count']==4
    assert folded['source_before_near_variant_sha256']==read(saved/'建筑/材质库/回读/000291.json')['library_sha256']
    assert digest(saved/'装配/室内照明/灯位/000291.json')==folded['old_plan_sha256']
    orig={v['id']:v for v in initial['lights']}
    last={v['id']:v for v in read(saved/'装配/室内照明/灯位/000291.json')['lights']}
    swaps={v['id']:v for v in folded['matches']}
    assert len(swaps)==4 and sorted(v['new_registered_row']['source_face']for v in swaps.values())==[0,50,100,150]
    for k,r in swaps.items():
        a=r['new_registered_row']
        assert orig[k]==last[k]
        assert a['component']=='west_portico_recess_lights' and len(r['five_saved_fixing_points'])==5
        assert all(a[z]==orig[k][z]for z in ['id','room_id','source_face','component','level','purpose','object','watts'])
        assert a['watts'][0]==0
    return swaps
def compare_west(p,s):
    v=p['xyz'];a=np.asarray(s['vertices_world_m'])
    assert len(v)==len(a)and p['face']==s['native_face']
    gap=np.linalg.norm(v[:,None,:]-a[None,:,:],axis=2)
    assert len(np.unique(gap.argmin(0)))==len(v)
    peak=float(np.max(gap.min(0)))
    delta=float(np.linalg.norm(p['center']-s['center_world_m']))
    nor=float(np.linalg.norm(p['normal']-s['normal_world']))
    assert peak<.00010 and delta<.00014 and nor<.00025,(peak,delta,nor)
    return peak,delta,nor
def match(code):
    file=code+'.json';view=code+'.blend';lookup=code+'.json.gz'
    initial=read(OLD/'灯位'/file);parent=read(QA/'实网格分库'/file);new=read(VER/'实网格分库'/file)
    parent_info=read(ROOT/'建筑/材质库/回读'/file)
    assert parent_info['library_sha256']==parent['source']==initial['source_sha256']
    assert new['passed'] and read(OBJECTS/'回读'/file)['library_sha256']==new['source']
    assert (new['sha256']==digest(LIBS/view)and parent['sha256']==digest(LEGACY/view) and new['lookup_sha']==digest(SHAPES/lookup)and parent['lookup_sha']==digest(PRIOR/lookup))
    target=REVERSAL/file
    same=parent['sha256']==new['sha256']
    label=dict(code=code,old_plan=digest(OLD/'灯位'/file),legacy_sha=parent['sha256'],source=new['source'],display=new['sha256'],lookup=new['lookup_sha'])
    if code=='000291':label['near_signature']=digest(WEST)
    if target.is_file():
        prev=read(target)
        source=TARGET/'灯位'/file
        if prev.get('passed')and all(prev.get(k)==v for k,v in label.items())and source.is_file()and digest(source)==prev.get('active_plan'):return prev
    trial={**initial,'source_sha256':new['source'],'r171_anchor_state':'test_only','source_previous_edition_sha256':initial['source_sha256'],
           'r171_original_plan':label['old_plan'],'packed_xyz_source':new['sha256']}
    explicit=west_rows(initial) if code=='000291' else {}
    if explicit:
        trial['lights']=[explicit[v['id']]['new_registered_row']if v['id']in explicit else v for v in initial['lights']]
        trial['r171_case_rebound_ids']=list(explicit)
    write(TRIAL/'灯位'/file,trial)
    old,oo=snap(code,OLD,LEGACY,PRIOR,initial) if not same else ({},[])
    new_index,nn=snap(code,TRIAL,LIBS,SHAPES,trial)
    if same:old=new_index;oo=list(nn)
    collect=[];fail=[];seen=set();seen_changed={}
    for row in initial['lights']:
        i=row['id']
        if i not in old or i not in new_index:fail.append([i,'not matched']);continue
        p,q=old[i],new_index[i]
        if i in seen or any(p[k]!=q[k]for k in ['component','face','room_id']):fail.append([i,'identity']);continue
        seen.add(i)
        if i in explicit:
            desc=explicit[i]
            before=compare_west(p,desc['previous_native_face'])
            xyz,center,normal=compare_west(q,desc['new_native_face'])
            seen_changed[i]=dict(face=q['face'],plane_m=desc['new_native_face']['center_world_m'],old_readback=before,new_readback=[xyz,center,normal],change_center_m=float(np.linalg.norm(q['center']-p['center'])),fixings=len(desc['five_saved_fixing_points']))
            collect.append([i,q['component'],q['room_id'],q['face'],xyz,center,normal]);continue
        if p['xyz'].shape!=q['xyz'].shape:
            fail.append([i,'polygon cardinality']);continue
        xyz=float(abs(p['xyz']-q['xyz']).max());center=float(abs(p['center']-q['center']).max());normal=float(abs(p['normal']-q['normal']).max())
        if max(xyz,center)>.00016 or normal>.00025:fail.append([i,xyz,center,normal])
        collect.append([i,q['component'],q['room_id'],q['face'],xyz,center,normal])
    passed=not(fail or oo or nn)and len(collect)==len(initial['lights'])
    peak=np.max([r[4:]for r in collect]or [[0.,0.,0.]],axis=0).tolist()
    report=dict(**label,passed=passed,identical_display=same,source_fixtures=len(initial['lights']),matched=len(collect),max_xyz_m=peak[0],max_face_center_m=peak[1],
              max_normal_difference=peak[2],unmatched_before=oo,unmatched_current=nn,errors=fail)
    if explicit:
        assert set(seen_changed)==set(explicit)
        report['changed_fixtures']=seen_changed
    if passed:
        trial['r171_anchor_state']='verified_world_faces' if collect else 'empty_original_illumination_plan'
        write(TARGET/'灯位'/file,trial);report['active_plan']=digest(TARGET/'灯位'/file)
        write(REVERSAL/(code+'.json.gz'),dict(columns=['id','component','room','face','peak_vertex_delta','center_delta','normal_difference'],rows=collect))
    write(target,report)
    print('binding',code,len(collect),passed,str(fail[:2]),flush=True)
    return report
def main():
    failures=[];out=[]
    request=[x for x in sys.argv if len(x)==6 and x.isdecimal()]
    order=['000098','000266','000272','000067','000075','000076','000291','000288','000284','000289']
    subjects=request or sorted([p.stem for p in LIBS.glob('*.blend')],key=lambda k:order.index(k)if k in order else 100+int(k))
    for c in subjects:
        try:
            r=match(c);out.append(r)
            if not r['passed']:failures.append((c,'geometric mismatch'))
        except Exception:
            tr=traceback.format_exc();failures.append((c,tr[-520:]));print(c,tr[-280:],flush=True)
        if len(out)%8==0:gc.collect()
    if not request:
        proof=dict(passed=not failures and len(out)==98 and sum(p['matched']for p in out)==9337,
             errors=failures,parts=len(out),changed_libraries=sum(not q['identical_display'] for q in out),registered=sum(p['source_fixtures']for p in out),
             verified=sum(p['matched'] for p in out),max_xyz=max(q['max_xyz_m']for q in out),max_normal=max(q['max_normal_difference']for q in out),
             rebound=sum(len(q.get('changed_fixtures',{}))for q in out),notes='一教西廊四个灯壳按照片收窄，按保存前后面坐标独立复核。误差指与各自签名实面的差，改位幅度另记。其他灯位对原库逐点核对。单栋另加的候选灯另验。')
        write(RESULT,proof);print('DONE',str(proof)[:481],flush=True)
        assert proof['passed']
    assert not failures
if __name__=='__main__':main()
