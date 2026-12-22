"""Public layers, R17.1. Work on a new copy, preserve building and terrain custody through each operation."""
from pathlib import Path
import sys,bpy,numpy as np,time,gc,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
from seat17 import grid_for,ground,test_grounds
from metrics17 import mem
from mathutils import Vector
sys.path[:0]=[str(p)for p in (ROOT/'建筑/门坪复查',ROOT/'道路/园东湖东岸',ROOT/'道路/西门下沉空间',ROOT/'园林/松园湖出入口',ROOT/'道路/运动场地',ROOT/'道路/松园湖接回',ROOT/'道路/北门接回')]
import old_rim17,entry_core171,west17,heritage_contact17,song_doors17,east_lake17
from north_join17 import recheck,D
import north_gate17,north_gate_groves17,songyuan17,songyuan_vegetation17,alumni_approach_finish
import surface171
PUBLIC=TEMP/'公共界面白模.blend'
TEXTURED=TEMP/'环境基础材质.blend'
LAYERLOG=VER/'公共地表现状.json'
def work(s):
    s.update_tag();s.view_layers[0].update()
def probe(s):
    # Occupancy before/after every new entrance correction. Explicitly include older foliage points.
    store={}
    for o in list(s.objects):
        if not o.type=='MESH' or o.hide_render:continue
        role=o.get('r17_garden_role') or o.get('r17_north_role')
        if role not in ['ground_point_instances','tree_point_instances','palms','archived_broadleaf','root_spurs','seated_wood_roots','shore_planting']:continue
        xyz=get_xyz(o);x=xyz[:,0];y=xyz[:,1]
        m=np.zeros(len(x),bool)
        for a,b,c,d in [(70,347,101,390),(-6,386,45,405),(-100,-350,-22,-251),(-48,-247,-10,-175),(467,245,495,259),
               (127,-447,138,-417),(-148,-80,-122,-63),(112,33,124,42),(-647,-470,-556,-413),
               (342,365,356,373),(373,293,431,313),(370,441,484,460)]:
            m|=(x>a)&(x<c)&(y>b)&(y<d)
        m=np.flatnonzero(m)
        if len(m):store[o.name]=dict(role=role,idx=m,xyz=xyz[m])
    return store
def ground_records(s,store):
    dg=bpy.context.evaluated_depsgraph_get()
    grid=grid_for(s)
    out={}
    for k,r in store.items():
        arr=[]
        for xyz in r['xyz']:
            h=ground(xyz[:2],grid,dg)
            arr.append(h['z_m'] if h else np.nan)
        out[k]=np.array(arr)
    return out
def shift_roots(s,store,old):
    new=ground_records(s,store)
    modifications=[];missing=[];counts={}
    for name in store:
        refs=store[name];role=refs['role'];obj=s.objects[name]
        p0=old[name];p1=new[name]
        good=np.isfinite(p0)&np.isfinite(p1)
        lost=np.flatnonzero(np.isfinite(p0)&~np.isfinite(p1))
        if len(lost):missing.append([name,len(lost),refs['xyz'][lost][:4]])
        adjust=np.flatnonzero(good&(abs(p1-p0)>.0003))
        counts[role]=counts.get(role,0)+len(good)
        if not len(adjust):continue
        if obj.data.users>1:obj.data=obj.data.copy()
        pose=obj.matrix_world.inverted()
        for j in adjust:
            v=int(refs['idx'][j]);d=p1[j]-p0[j];xyz=refs['xyz'][j]
            loc=xyz+[0.,0.,d]
            obj.data.vertices[v].co=pose@Vector(loc)
            modifications.append([name,role,v,xyz,loc,d])
        obj.data.update()
    work(s)
    stats=dict(rechecked=counts,moved=len(modifications),lost=missing,maximum=max([abs(q[-1])for q in modifications]or[0.]),changes=modifications)
    write(VER/'场地改坡后实际草根复位.json.gz',stats)
    return stats
def apply_and_record(s,tag,func,notes):
    before=time.monotonic()
    proof=func(s);work(s)
    if isinstance(proof,dict) and not proof.get('passed',True):raise ValueError((tag,repr(proof)[:330]))
    notes[tag]=proof
    print('appended',tag,round(time.monotonic()-before,1),mem(),flush=True)
def build():
    orig=digest(SITE17)
    assert orig==read(QA/'连续环境重开.json')['sha256']
    bpy.context.preferences.edit.use_global_undo=False
    bpy.ops.wm.open_mainfile(filepath=str(SITE17),load_ui=False,use_scripts=False)
    s=bpy.context.scene;work(s)
    note={'source':orig}
    vegetation=probe(s);before=ground_records(s,vegetation)
    for key,func in [('校道门阶',entry_core171.apply),('红楼接地',heritage_contact17.apply),('松园步带',song_doors17.apply),('西门下沉口',west17.apply),('东岸',east_lake17.apply_geometry)]:
        apply_and_record(s,key,func,note)
    ground_check=shift_roots(s,vegetation,before)
    print('resnap',ground_check['rechecked'],ground_check['moved'],ground_check['maximum'],ground_check['lost'][:2],flush=True)
    s.name='R17.1 · 校园地表及植物复位'
    s['r171_base_signature']=orig;s['r171_inferred_display_only']=True
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(PUBLIC),compress=True)
    assert digest(SITE17)==orig
    write(VER/'四方入口与岸缘装配.json',note)
def reopen(path,stage='接地',checks=None,derived=None):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene;work(s)
    options=[('校道门阶',entry_core171.review),('红楼接地',heritage_contact17.review),('松园步带',song_doors17.review),('西门下沉口',west17.review),
        ('园东湖',east_lake17.review_geometry if stage=='接地'else east_lake17.review),('北湖旧岸',old_rim17.audit_rim),
        ('北湖南路',lambda sc:recheck(sc,read(D/'岸石与水面白模复验.json')['installation'])),
        ('北门与滨江',north_gate17.review),('林团',north_gate_groves17.review),('松园湖步道',songyuan17.review),
        ('松园湖植栽',songyuan_vegetation17.review),('同舟轩门前',alumni_approach_finish.review)]
    if stage!='接地':options.append(('生境材质',surface171.review))
    options+=checks or []
    if derived:
        assert set(derived).issubset({k for k,_ in options})
        options=[(k,derived.get(k,v))for k,v in options]
    audits={};failed=[]
    for key,review in options:
        try:q=review(s)
        except Exception:
            import traceback
            q=dict(passed=False,exception=traceback.format_exc())
        if not q.get('passed',False):failed.append(key)
        audits[key]=q
        print(stage,key,q.get('passed',False),str(q.get('reason',''))[:75],flush=True)
    rests=read(VER/'场地改坡后实际草根复位.json.gz')
    err=[]
    for o,role,k,xyz,loc,step in rests['changes']:
        ob=s.objects[o]
        err.append((Vector(loc)-ob.matrix_world@ob.data.vertices[k].co).length)
    check=test_grounds(read(ROOT/'公共设施/现场落位.json')['objects'],grid_for(s),bpy.context.evaluated_depsgraph_get())
    if max(err,default=0)>.0001 or rests['lost']:failed.append('现有锚点')
    layers=[]
    for c in s.collection.children:
        if c.hide_render:continue
        if any(o.type not in ['CAMERA','LIGHT']and not o.hide_render for o in c.all_objects):layers.append(c.name)
    loose=[m.name for m in bpy.data.images if m.source=='FILE' and m.users and not m.packed_file]
    if len(bpy.data.libraries)>0 or loose:failed.append('外部资源')
    out=dict(passed=not failed,failed=failed,sha256=digest(path),file=path.name,scene=s.name,
        vegetation_change=dict(moved=len(err),peak=max(err,default=0),lost=rests['lost']),route_amenities=check,
        loose=loose,site_collections=layers,images=sum(bool(a.packed_file)for a in bpy.data.images),links=len(bpy.data.libraries),assessments=audits)
    write(VER/(stage+'合并复验.json'),out)
    print('stage reopened',stage,'unresolved',failed,'amenities',len(check['miss']),'memory',mem(),flush=True)
    return out
def shade():
    assert read(VER/'接地合并复验.json')['passed']
    bpy.ops.wm.open_mainfile(filepath=str(PUBLIC),load_ui=False,use_scripts=False)
    s=bpy.context.scene;work(s)
    rev={}
    apply_and_record(s,'通用地面',surface171.apply,rev)
    apply_and_record(s,'东岸材质',east_lake17.apply,rev)
    s.name='南校园 · 地表材质实景复核'
    bpy.context.preferences.filepaths.save_version=0
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(TEXTURED),compress=True)
    write(VER/'地面与岸缘实际材质.json',rev)
if __name__=='__main__':
    modes=sys.argv[sys.argv.index('--')+1:]
    if 'shade' in modes:
        if 'verify'not in modes:shade()
        assert reopen(TEXTURED,'底层材质')['passed']
    else:
        if 'verify'not in modes:build()
        assert reopen(PUBLIC)['passed']
