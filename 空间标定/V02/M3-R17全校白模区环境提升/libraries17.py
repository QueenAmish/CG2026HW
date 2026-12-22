"""Prepare per-building derived white libraries from the *active* R09 revision, then reopen.
Always preserve the correspondence between each outer shell, the full authored interior and the site."""
from pathlib import Path
import sys,hashlib,bpy,numpy as np,time,os,traceback
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
import pieces17
SOURCES=read(R09/'建筑库指纹.json')
REF=read(PRE/'R09部件实网格.json')
WITH=ROOT/'预审白模库'
AUD=PRE/'白模保存复查'
def sig(o):
    key=o.get('component_id',o.name);m=o.data;h=hashlib.sha256()
    h.update(str((key,len(m.vertices),len(m.loops),len(m.polygons))).encode())
    h.update(np.asarray(o.matrix_world,dtype='<f4').tobytes())
    x=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get("co",x);h.update(x.tobytes())
    y=np.empty(len(m.loops),'i');m.loops.foreach_get("vertex_index",y);h.update(y.tobytes())
    return h.hexdigest()
def index(group):return {o.get('component_id',o.name):o for o in group.all_objects if o.type=='MESH'}
def itemhash(objects,allowed=None):
    h=hashlib.sha256();out={}
    for k,o in sorted(objects.items()):
        if allowed is not None and k not in allowed:continue
        out[k]=sig(o);h.update(bytes.fromhex(out[k]))
    return h.hexdigest(),out
def report(b):
    return read(R09/'装配记录'/(b+'.json'))
def loadraw(b):
    rec=report(b)
    src=R09/rec['asset']
    assert digest(src)==SOURCES[rec['asset']]==rec['asset_sha256']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    with bpy.data.libraries.load(str(src),link=False) as (s0,t):
        assert rec['exterior'] in s0.collections and rec['interior'] in s0.collections
        t.collections=[rec['exterior'],rec['interior']]
    ext,inside=t.collections
    wrapper=bpy.data.collections.new('Campus_Model');s.collection.children.link(wrapper)
    for col in [ext,inside]:
        wrapper.children.link(col);col.hide_render=col.hide_viewport=False
        assert col.get('part_id','')==rec['part_id'] or not col.get('part_id')
    row=next(t for t in read(INDEX)['detailed']if t['part_id'].endswith(b))
    for prop in ('part_id','entity_id','geometry_revision','state','name'):
        wrapper[prop]=row[prop];s[prop]=row[prop]
    wrapper['R17_origin_sha']=SOURCES[rec['asset']];s['stage']='R17 display only'
    s.name='R17 · '+b+' · '+row["name"]
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.
    s.view_layers[0].update()
    return s,ext,inside
def conform(b,s,ext,inside,expected):
    by=index(ext);active={r['id']:r for r in expected};dropped=[];imported=[]
    for k,o in by.items():
        if k in active and active[k]['source']=='linked':continue
        if k not in active:dropped.append(k)
        if o.name not in ext.objects:raise ValueError('Nested scope '+b+' '+k)
        ext.objects.unlink(o)
    requested={r["name"]:r for r in expected if r['source']=='local'}
    if requested:
        with bpy.data.libraries.load(str(BASE),link=False)as(src,dst):
            assert set(requested).issubset(src.objects)
            dst.objects=list(requested)
        for o in dst.objects:
            assert o and o.get('part_id','').endswith(b) and o.get('component_id') in active
            for slot in o.material_slots:
                mat=slot.material
                if mat and mat.library:
                    existing=next((x for x in bpy.data.materials if x.name==mat.name and not x.library),None)
                    if existing is not None:
                        assert tuple(existing.diffuse_color)==tuple(mat.diffuse_color)
                    slot.material=existing or mat.copy()
            ext.objects.link(o);imported.append(o.get('component_id'))
    s.view_layers[0].update()
    by=index(ext)
    assert set(by)==set(active),(b,'active mismatch',list(set(by)^set(active))[:4])
    wrong=[]
    for k,o in by.items():
        if sig(o)!=active[k]['coords_and_faces']:wrong.append(k)
    if wrong:raise ValueError((b,'active world or coordinate fingerprint changed',len(wrong),wrong[:6]))
    return dict(loaded_locals=imported,archived_superseded_slots=dropped)
def build(b,expected):
    s,ext,inside=loadraw(b);rec=report(b)
    control=conform(b,s,ext,inside,expected)
    if b=='000218':
        # The standalone terrain stamp sits inside the common terrain's coverage.
        # Keep the decoupled object and its original mesh for standalone re-use.
        owner='site-local-display-patch-native-fit'
        row=next(x for x in read(PRE/'场地叠面R09再查.json')['parts'][b] if x['id']==owner)
        assert row['uncovered_m2']<.001 and row['coincident_m2']>2000
        sheet=index(ext)[owner]
        sheet['r17_standalone_surface']=True
        sheet['r17_owner']='R09 common terrain; reinstatement only outside integrated scene'
        sheet.hide_render=True;sheet.hide_viewport=True
        control['standalone_hidden']=[owner]
    raw_int=itemhash(index(inside))[0]
    pieces=pieces17.apply_white(s,b)
    s.view_layers[0].update()
    assert pieces['passed']
    s['r17_base_outer_hash']=REF[b]['geometry'];s['r17_base_inside_hash']=raw_int
    assert len([o for o in inside.all_objects if o.type=='MESH'])==rec['interior_objects'] or len(inside.all_objects)==rec["interior_objects"]
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    dst=WITH/(b+'.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=False)
    return control,raw_int,dst
def audit(b,s,expected,raw_int,phase='white'):
    rec=report(b);ext=bpy.data.collections[rec['exterior']];ins=bpy.data.collections[rec['interior']]
    actual=index(ext);inside=index(ins);active={r['id']:r for r in expected}
    h1,observed=itemhash(actual,active);h2,internal=itemhash(inside)
    if b=='000218':
        old=actual['site-local-display-patch-native-fit']
        assert old.hide_render and old.hide_viewport and old.get('r17_standalone_surface')
        for key in ['shore-side-continuous-display-bank-under-column-feet','front-apron-real-paving-joints','south-primary-paved-landing']:
            assert not actual[key].hide_render and not actual[key].hide_viewport
    changed=[k for k,d in active.items() if observed.get(k)!=d['coords_and_faces']]
    if h1!=REF[b]['geometry'] or h2!=raw_int:raise ValueError((b,'geometry changed',changed[:5],h1==REF[b]['geometry'],h2==raw_int))
    ids=sorted(set(actual)-set(active));ctrl=pieces17.review_white(s,b)
    assert ctrl['passed'] and len(ids)==ctrl.get('added',len(ctrl['components'])),(ids,ctrl.get('added'))
    checks=[];reindexed=[]
    for a in rec["anchors"]:
        key=a["component_id"];o=actual.get(key) or inside.get(key)
        if not o or a['vertex_index']>=len(o.data.vertices):
            reindexed.append([key,'superseded']);continue
        observed_xyz=o.matrix_world @ o.data.vertices[a['vertex_index']].co;err=(observed_xyz-Vector(a["world_xyz"])).length
        if err>.01:
            assert key in active and active[key]['source']=='local',(b,key,err)
            reindexed.append([key,'R09 new topology',err])
        else:checks.append([key,err])
    assert len(checks)>=3 or len(checks)+len(reindexed)>=3
    for row in REF[b]['anchors']:
        key,ix,witness,_=row
        if key not in actual:raise ValueError(key)
        hit=actual[key].matrix_world@actual[key].data.vertices[ix].co
        if (hit-Vector(witness)).length>.00012:raise ValueError((b,key,'R09 display witness'))
    return dict(passed=True,id=b,phase=phase,exterior=ext.name,interior=ins.name,
          active_exterior=len(active),active_interior=len(inside),rooms_from_register=rec['source_room_count'],
          declared_checks=len(rec['anchors']),retained_controls=len(checks),max_error=max([e for _,e in checks]or[0.]),superseded=reindexed,
          exact_exterior_hash=h1,interior_hash=h2,new_geometry=ids,new_components_passed=ctrl['passed'],extra_contacts=len(ctrl.get('contacts',[])),
          external_links=len(bpy.data.libraries))
def process(codes,force=False):
    WITH.mkdir(exist_ok=True);AUD.mkdir(exist_ok=True)
    allref=read(WORK/'外观构件索引.json.gz')
    bpy.context.preferences.edit.use_global_undo=False
    failed={}
    for b in codes:
        path=AUD/(b+'.json')
        if not force and path.exists() and (WITH/(b+'.blend')).is_file() and read(path).get('white_sha256')==digest(WITH/(b+'.blend')):continue
        begin=time.monotonic()
        try:
            control,original,target=build(b,allref[b])
            bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
            s=bpy.context.scene;s.view_layers[0].update()
            proof=audit(b,s,allref[b],original)
            proof.update(white_sha256=digest(target),changes=control,elapsed_s=time.monotonic()-begin)
            assert proof['external_links']==0
            write(path,proof)
            print('R17 re-read',b,len(proof['new_geometry']),proof['retained_controls'],round(proof['elapsed_s'],2),flush=True)
        except Exception as ex:
            print('FAILED',b,traceback.format_exc()[-700:],flush=True);failed[b]=str(ex)
    if failed:
        write(WORK/("白模异常_"+codes[0]+".json"),failed);print('Errors',list(failed),flush=True);raise SystemExit(1)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    seq=sorted(REF) if 'all' in args else [a for a in args if a.isnumeric() and len(a)==6]
    process(seq,'force' in args)
