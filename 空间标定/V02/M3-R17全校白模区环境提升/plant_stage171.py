"""Replace the diffuse lawn spill with real clearance and replace the two visible collar joints.
The certified campus and previous plant pass are not overwritten until all derivative checks succeed.
"""
import bpy,sys,numpy as np,hashlib,gc,json,os,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import grade_bake171 as floor
import field_final171 as ff
import world171 as world
import join_check171 as join
import sward_edges171 as lanes
sys.path.insert(0,str(ROOT/'园林/黑石屋根颈近景'))
import blackstone_collar171 as collar
import western_edge171 as western
K='df346c903e913a778dd8f3d05d8f4e6a5c7843766e941e40869f94fe580e288d'
PAT=VER/'公共地表退出室内合并复验.json'
PROOF=VER/'根颈与入口停草最终复验.json'
LOG=TEMP/'根颈增量首复核.json'
STAGE=TEMP/'地表与草木接合候选.blend'
ACTIVE=VER/'连续环境重开.json'
BASE=VER/'地形复验版与植物派生依据.json'
CHECKSUMS=VER/'公共实面与灯位接点保持.json'
EMPTY=TEMP/'分栋查地/末版地表坐标'
# Optional archived intermediate. It can always be regenerated via grade_bake171.py.
ARCHIVE=Path(os.environ.get('SYSU_R171_WORK',str(TEMP)))/'df346c90原地表复核.blend'
def source():
    return SURF if SURF.is_file()and digest(SURF)==K else ARCHIVE
def build():
    inp=source()
    assert digest(inp)==K and read(PAT)['sha256']==K
    if not BASE.is_file():copy_verified(ACTIVE,BASE)
    assert read(BASE)['sha256']==K and read(BASE)['passed']
    assert read(lanes.LOG)['passed'] and read(lanes.META)['hash']==digest(lanes.DOMAIN)
    bpy.ops.wm.open_mainfile(filepath=str(inp),load_ui=False,use_scripts=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.edit.use_global_undo=False
    s=bpy.context.scene
    assert digest(collar.LIBRARY)=='75419d5b315f0c440424beaa93787cd055c9882280fa5517ad43baac9d8e3cb3'
    first=lanes.implant(s);print('area',first,flush=True);assert first['passed']
    western.fix(s)
    assert western.review(s)['passed']
    woods=collar.apply(s)
    bpy.data.collections[collar.STORAGE].use_fake_user=True
    for lib in list(bpy.data.libraries):
        if not lib.users_id:bpy.data.libraries.remove(lib)
    assert not bpy.data.libraries
    assert woods['passed'],woods
    print('wood',str(woods)[:295],flush=True)
    s['r171_advanced_plant_contacts']=K
    s['r171_standards']='按实际建筑台阶净空约束草叶，并以独立推定的近景主干连续接根。保留较远处原树体。'
    s.view_layers[0].update()
    assert collar.review(s)['passed']and lanes.proof(s)['passed']
    bpy.ops.wm.save_as_mainfile(filepath=str(STAGE),compress=True)
    write(LOG,dict(parent=K,candidate=digest(STAGE),controls=first,near=woods))
    print('signed candidate',digest(STAGE),STAGE.stat().st_size,flush=True)
def readcut(scene):
    a=collar.review(scene);assert a['passed']
    assert not bpy.data.libraries,[(v.name,v.filepath,len(v.users_id))for v in bpy.data.libraries]
    note=collar.revert(scene)
    # Only the audit copy is reverted. All pre-existing tree signatures remain testable.
    assert note.get('removed')
    parent=ff.verify_derived_trees(scene)
    assert parent['passed']
    renew=collar.apply(scene);assert renew['passed'],renew
    b=collar.review(scene)
    # Auditing a reversible patch may append a stock collection to the in-memory check only.
    for lib in list(bpy.data.libraries):
        if not lib.users_id:bpy.data.libraries.remove(lib)
    assert not bpy.data.libraries
    return dict(passed=bool(a['passed']and parent['passed']and b['passed']and a['trees']==b['trees']),
         frozen_signature_test=parent,reinstated=b,initial=a)
def reading(scene):
    return dict(passed=collar.review(scene)['passed'],observation=collar.review(scene))
def checked(additional=None,extra_control=None):
    candidate=read(LOG)['candidate']
    assert digest(STAGE)==candidate
    extra=ff.c.EXTRA+[('树木地脚',ff.plant_repair171.review),('北门石坊',ff.gate_move171.review),('西湖短接',ff.landing.review),
        ('西湖林带',western.sweep),('东湖林带',ff.east.review),('历史核心林下',reading),
        ('土色与长势',ff.habitat171.check),('矮茬接入',ff.anatomy)]
    extra=[(name,readcut if name=='乔木复核'else step)for name,step in extra]
    extra+=ff.EXTRA_FINAL+[('楼板投影内让位',lambda s:floor.verify(s,read(floor.LOG),extra_control)),('临阶与石板停草',lanes.proof)]
    if additional:extra+=additional
    q=world.reopen(STAGE,'入口停草升级',extra,derived={'北湖南路':join.north_check,'松园步带':join.song_check})
    print('status',q['passed'],q['failed'],q['route_amenities']['passed'],flush=True)
    for k in q['failed']:print('repair',k,str(q['assessments'].get(k))[-360:],flush=True)
    assert q['passed']and q['route_amenities']['passed']
    q['inputs']=read(BASE)['inputs']|{'步道和根际':digest(lanes.DOMAIN),'校史林下':digest(collar.LIBRARY),'公共地表':K}
    q['inputs']['园西湖步道']=digest(western.BANK)
    q['inputs']['灌丛避让']=digest(western.SRC)
    q['file']=SURF.name
    # The carrier may be metadata-only. It is still required to support undo in editable source.
    if collar.GROUP not in q['site_collections']:q['site_collections'].append(collar.GROUP)
    write(PROOF,q)
    print('result',len(q['assessments']),len(q['site_collections']),flush=True)
def geometric():
    new=read(LOG)['candidate']
    floor.survey.land(STAGE,EMPTY,new)
    a=read(TEMP/'分栋查地/下沉梯回读/场地索引.json')
    d=read(EMPTY/'场地索引.json')
    assert a['parent']==K and d['parent']==new
    src={p['key']:p for p in a['objects']};derived={p['key']:p for p in d['objects']}
    assert len(src)==len(a['objects'])==len(derived)==len(d['objects'])==176
    assert src.keys()==derived.keys()
    same={};problems=[]
    for k,orig in src.items():
        after=derived[k]
        if orig['sha']!=after['sha']:problems.append([k,orig['sha'],after['sha']])
        else:same[k]=[orig['sha'],orig['triangles']]
    doc=dict(passed=not problems,records=len(same),unchanged=sum(x[1]for x in same.values()),before=K,now=new,
            tests='两次独立禁脚本重开，活动修改器求值后，逐对象比对向上三角的全部世界坐标、原面号、材质序号及地类标识。',unchanged_objects=same,problems=problems)
    write(CHECKSUMS,doc);print('exact surface',doc['passed'],len(same),doc['unchanged'],problems[:1],flush=True)
    assert doc['passed']
def promote():
    check=read(PROOF);prior=read(BASE);saved=read(CHECKSUMS)
    assert prior['sha256']==K and saved['passed']and saved['before']==K
    assert check['passed'] and check['route_amenities']['passed'] and saved['now']==check['sha256']
    assert read(lanes.LOG)['proof']['hash']==check['inputs']['步道和根际']
    assert all(v['passed']for v in check['assessments'].values())
    if digest(SURF)!=saved['now']:
        assert digest(SURF)==K and digest(STAGE)==saved['now']
        if not ARCHIVE.exists():
            ARCHIVE.parent.mkdir(exist_ok=True,parents=True)
            shutil.copy2(SURF,ARCHIVE)
        assert digest(ARCHIVE)==K
        STAGE.replace(SURF)
    assert digest(SURF)==check['sha256']
    write(ACTIVE,check)
    print('promoted',saved['now'],len(check['assessments']),flush=True)
if __name__=='__main__':
    for arg in sys.argv[sys.argv.index('--')+1:]:
        {'build':build,'check':checked,'snapshot':geometric,'promote':promote}[arg]()
