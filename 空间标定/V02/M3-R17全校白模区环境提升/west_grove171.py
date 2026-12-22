"""Use the verified woody forms as independent instances. Reacquire every contact on the real scene."""
from pathlib import Path
import sys,math,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from north_io17 import get_xyz
from ground17 import pull
import continuous171
from director17 import import_groups
from collections import Counter
from metrics17 import mem
import west_dining171 as small
GROUP='R17.1 · 小西湖 · 桥东与南岸林缘'
LOOK=PLAN/'西湖植被机会.json'
CODE='R171/GREEN/WEST/'
RECEIPT=VER/'西湖补冠与沿岸避让.json'
TMP=TEMP/'西湖沿岸林带.blend'
FALL=PLAN/'西湖沿岸避让表.json'
def bvh(ob,frame=None):
    v=get_xyz(ob);m=ob.data;m.calc_loop_triangles();f=pull(m.loop_triangles,'vertices','i',3)
    if frame is not None:v=v@frame[:3,:3].T+frame[:3,3]
    return BVHTree.FromPolygons(v,f,all_triangles=True)
def lotname(q):return 'R17.1 · 乔木 · %s · near · %02d'%(q['profile'],q['variant'])
def plant(s,raw,excluded=()):
    tickets=[p for p in raw if p['id']not in excluded];plants=[p for p in tickets if p['type']=='tree']
    missing=set(lotname(q)for q in plants)-set(bpy.data.collections.keys())
    if missing:
        registry=ROOT/'园林/乔木实景质感/R17.1乔木独立原型.blend'
        with bpy.data.libraries.load(str(registry),link=False) as (a,d):
            assert set(a.collections)>=missing,missing-set(a.collections)
            d.collections=sorted(missing)
    col=bpy.data.collections.new(GROUP);s.collection.children.link(col)
    col['source']=digest(LOOK)
    for q in plants:
        ob=bpy.data.objects.new(q['id'],None);ob.instance_type='COLLECTION'
        ob.instance_collection=bpy.data.collections[lotname(q)]
        ob.location=q['xyz'];ob.rotation_euler[2]=q['angle'];ob.scale=(*[r/4. for r in q['radius']],q['height_m']/10.)
        ob['component_id']=q['id'];ob['role']='shore_trees'
        ob['source_record_id']='W01/Aerial+Lake-2026-08-03 @ 16, 19, 22, 49, 52s · V01 world · '+q['sector']
        ob['evidence_state']='photo_estimated_canopy_inferred_trunk'
        ob['r171_shade']=q['cover_score'];ob['r171_source_surface']=q['component']
        ob['r171_chm_sample']=q['chm'];ob.empty_display_size=.16;col.objects.link(ob)
    shrubs=bpy.data.collections.get('R17.1 · 609九款实枝灌株')
    assert shrubs
    sizes={o['r171_w01_variant']:list(o['r171_w01_dimensions'])for o in shrubs.objects}
    points=[]
    for q in tickets:
        if q['type']!='shrub':continue
        points.append(dict(id=q['id'],xyz=(np.array(q['xyz'])-[0.,0.,.003]).tolist(),radius=q['radius'][0],height=q['height_m'],
            stock=small.SHRUB_FORMS.index(q['profile'])*3+q['variant'],yaw=q['angle']))
    small.emit(col,'小西湖桥头树下 · 过渡灌层','shore_undergrowth',points,small.instance_graph(shrubs),lambda q:q['stock'],sizes)
    obj=col.objects['小西湖桥头树下 · 过渡灌层']
    obj['component_id']=CODE+'UNDER';obj['source_record_id']='W01 口岸和铺装 · 实景形态与林缘地面控制'
    obj['r171_plan']=digest(LOOK);obj['evidence_state']='inferred'
    s.view_layers[0].update()
    return col
def checked_contacts(s,entries):
    ids={q['id']:q for q in entries}
    col=s.collection.children[GROUP]
    ends={};count=0
    for o in col.objects:
        if o.get('role')=='shore_trees':
            ends[cid(o)]=np.array(o.matrix_world.translation);count+=1
        else:
            for k,v in zip(o['r171_w01_ids'],get_xyz(o)):ends[k]=v+[0.,0.,.003]
    surfaces={k:next(o for o in s.objects if cid(o)==k)for k in set(q['component']for q in entries)}
    errors=[];mismatch=0.;delta=0.
    for name,at in ends.items():
        row=ids[name];o=surfaces[row['component']]
        mat=o.matrix_world.inverted()
        hit,p,normal,face=o.ray_cast(mat@Vector((at[0],at[1],at[2]+.17)),Vector((0.,0.,-1.)),distance=.60)
        if not hit:errors.append([name,'soil missed']);continue
        h=(o.matrix_world@p).z
        q=o.material_slots[o.data.polygons[face].material_index].material
        if not q or '土草'not in q.name:errors.append([name,'not actual soil'])
        mismatch=max(mismatch,float(np.max(abs(at-np.asarray(row['xyz'])))))
        delta=max(delta,abs(h-at[2]))
    return dict(passed=not errors and set(ends)==set(ids) and delta<.003 and mismatch<.0002,
           trees=count,bushes=len(ends)-count,soil_error_m=float(delta),position_error_m=mismatch,invalid=errors[:8])
def overlaps(s,col,entry):
    obs=[o for o in col.objects if o.type=='EMPTY']
    tree_map={cid(o):o for o in obs}
    obstacles=[]
    for obj in s.objects:
        if obj.type!='MESH'or obj.hide_render or not obj.data.polygons:continue
        if not (obj.name.startswith(('R17_Out_000218','R17_Out_000267'))or
               cid(obj).startswith(('CAMPUS/R17/BRIDGE/WESTLAKE/BODY','R171/BRIDGE/609/')) or
               obj in bpy.data.collections['Building_Massing'].all_objects[:]):continue
        bb=np.array([obj.matrix_world@Vector(p)for p in obj.bound_box]);lo=bb.min(0);hi=bb.max(0)
        if lo[0]>-380 or lo[1]>-301 or hi[0]<-530 or hi[1]<-455:continue
        obstacles.append((obj,lo,hi,bvh(obj)))
    collisions={};seen=0
    for q in entry:
        if q['type']!='tree':continue
        ob=tree_map[q['id']]
        for w in ob.instance_collection.all_objects:
            if w.type!='MESH' or not w.data.polygons:continue
            f=np.array(ob.matrix_world);d=get_xyz(w)@f[:3,:3].T+f[:3,3];a=d.min(0);b=d.max(0)
            actual=None
            for o,l,r,t in obstacles:
                if np.any(b<l)or np.any(a>r):continue
                if actual is None:actual=bvh(w,f)
                ok=actual.overlap(t);seen+=1
                if ok:collisions.setdefault(q['id'],[]).append([o.name,len(ok)])
    return dict(sets=seen,hard_obstacles=len(obstacles),collisions=collisions)
def review(s):
    proof=read(RECEIPT)
    col=s.collection.children.get(GROUP)
    if not col or proof['recipe_sha256']!=digest(LOOK):return dict(passed=False,reason='missing plan')
    valid=[q for q in read(LOOK)['entries']if q['id']not in proof['excluded']]
    counts=checked_contacts(s,valid)
    counts['passed']=counts['passed'] and col.get('source')==proof['recipe_sha256']
    return counts
def apply(s):
    proof=read(RECEIPT)
    if not s.collection.children.get(GROUP):
        plant(s,read(LOOK)['entries'],proof['excluded'])
    return review(s)
def build():
    assert digest(continuous171.BASE)==read(VER/'两湖与校道合并复验.json')['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(continuous171.BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    cols=[]
    for b in ('000218','000267'):
        cols+=import_groups(s,LIBS/(b+'.blend'),['R17_Out_'+b])
    inventory=read(LOOK);r=inventory['entries']
    col=plant(s,r)
    print('staging',len(col.objects),mem(),flush=True)
    contacts=checked_contacts(s,r)
    print('contacts',str(contacts)[:224],flush=True)
    assert contacts['passed']
    check=overlaps(s,col,r);excluded=sorted(check['collisions'].keys())
    print('live intersection check',str(check)[:238],flush=True)
    for key in excluded:col.objects.unlink(col.objects[key])
    last=[q for q in r if q['id']not in excluded]
    assert not overlaps(s,col,last)['collisions']
    for c in cols:s.collection.children.unlink(c)
    report=dict(recipe_sha256=digest(LOOK),source_terrain=digest(continuous171.BASE),excluded=excluded,pre_screen=check,
        retained=Counter(q['type']for q in last),observed_claim='方向和冠丛疏密为实物参考。树种、树位与整枝形态均属显示推定。')
    write(RECEIPT,report)
    print('signed',report['retained'],mem(),flush=True)
    storage=[s.collection.children[g]for g in list({a.name for a in s.collection.children if a!=col})]
    for q in storage:s.collection.children.unlink(q)
    bpy.context.preferences.filepaths.save_version=0
    for obj in list(s.collection.objects):s.collection.objects.unlink(obj)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(TMP),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(continuous171.BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene;proof=apply(s)
    assert proof['passed'];report.update(signed_file=digest(TMP),review=proof);write(RECEIPT,report)
if __name__=='__main__':build()
