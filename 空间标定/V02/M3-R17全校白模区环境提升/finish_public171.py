"""Release the shared campus layer only after geometry, beneficiary surfaces and side-to-side travel are re-opened."""
from pathlib import Path
import bpy,sys,os,numpy as np,hashlib,json,shutil
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import west_stage171 as west
import plant_stage171 as primary
import grade_bake171 as floor
import east_tide171 as tide
sys.path[:0]=[str(ROOT/'道路/科技园地下坡口侧壁'),str(ROOT/'道路/162地库与庭面/连续余片复核')]
import ramp_mouth113 as ramp
import zero_width162171 as thin
ORIGINAL='b48c24c11b9fb198e8c0f7d125fbee03af33265b8bcbb9fd754ea81b8eb87398'
CAND=TEMP/'临岸与坡端通路复验.blend'
RAW=TEMP/'临岸与坡端场地签名.json'
STATIC_BASE=VER/'连续环境重开.json'
PRI=VER/'园西湖与原路实面签名.json'
DST=VER/'上岸与坡端总装前地表复验.json'
HISTORY=TEMP/'园西湖接入地表b48c24c1.blend'
FOLDER=TEMP/'分栋查地/总装前通路复核'
EFFECTS=VER/'坡口与原补片实网变化.json'
def build():
    assert digest(SURF)==ORIGINAL and read(STATIC_BASE)['sha256']==ORIGINAL
    copy_verified(STATIC_BASE,PRI)
    bpy.ops.wm.open_mainfile(filepath=str(SURF),load_ui=False,use_scripts=False)
    s=bpy.context.scene;bpy.context.preferences.filepaths.save_version=0;bpy.context.preferences.edit.use_global_undo=False
    s.view_layers[0].update()
    keep=west.fingerprint(s)
    assert set(keep)==set(read(west.TEST)['unchanged'])
    item={}
    for name,fn in [('705',ramp.apply),('162',thin.apply),('园东湖',tide.put)]:
        item[name]=fn(s)
        print(name,str(item[name])[:259],flush=True)
        assert item[name]['passed'],item[name]
    assert west.fingerprint(s)==keep
    s['r171_surface_access_base']=ORIGINAL
    s['r171_partial_ledger']='综合地表的楼内遮挡复核、车槽口及共线片，局部应用非破坏节点。基础顶点/道路中心线和水面均保留。'
    assert not bpy.data.libraries
    bpy.ops.wm.save_as_mainfile(filepath=str(CAND),compress=True)
    write(RAW,dict(candidate=digest(CAND),prior=ORIGINAL,tests=item,sources={k:digest(Path(f.__file__))for k,f in [('705车口',ramp),('162共线',thin),('岸石',tide)]}))
    print('received',digest(CAND),CAND.stat().st_size,flush=True)
def capture():
    f=read(RAW);assert digest(CAND)==f['candidate']
    floor.survey.land(CAND,FOLDER,f['candidate'])
    a=read(TEMP/'分栋查地/下沉梯回读/场地索引.json');b=read(FOLDER/'场地索引.json')
    before={q['key']:q for q in a['objects']};after={q['key']:q for q in b['objects']}
    assert len(after)==len(b['objects'])and len(before)==176 and set(before)<=set(after)
    altered=sorted(k for k in before if before[k]['sha']!=after[k]['sha'])
    assert set(altered)=={ramp.KEY,thin.COMPONENT},altered
    additions=sorted(set(after)-set(before))
    assert all(t.startswith((ramp.PREFIX,'R171/609/WESTLAKE/SOUTH-RETURN/','R171/WESTLAKE/NORTHEAST/'))for t in additions),additions
    assert ramp.PREFIX+'TERRAIN-EDGES'in additions
    # Same immutable raw mesh, different evaluated masking. Record every inclusion/exclusion explicitly.
    report=dict(passed=True,old=a['parent'],new=b['parent'],hash=digest(FOLDER/'场地索引.json'),
        old_count=len(before),new_count=len(after),held_count=len(before)-len(altered),
        unchanged_triangles=sum(item['triangles']for k,item in before.items()if k not in altered),
        modified={k:[before[k]['sha'],after[k]['sha'],before[k]['triangles'],after[k]['triangles']] for k in altered},
        added={k:after[k]['sha']for k in additions},
        test='只比对修改器求值后的实面。705 坡终端与 162 零面积余片之外，原有地表逐面指纹保持，新收口另记。')
    write(EFFECTS,report)
    # Identity of 012 is proven above. Preserve the separate original sub-millimetre centreline probes.
    src=TEMP/'分栋查地/下沉梯回读/哲生堂南侧极小原面.npz'
    assert digest(src)==read(VER/'哲生堂南口小三角回读.json')['sha']
    shutil.copy2(src,FOLDER/src.name)
    print('physical',report['held_count'],report['unchanged_triangles'],altered,additions,flush=True)
def verify():
    primary.LOG=RAW;primary.STAGE=CAND;primary.PROOF=DST
    extra=[('园西湖双岸步行和低桩',west.test),('科技园车坡及首级收口',ramp.review),('162精度余片',thin.review),('园东湿石与旧砌岸界面',tide.review)]
    primary.checked(extra,ramp)
    record=read(DST)
    assert all(g in record['site_collections'] for g in [ramp.GROUP,west.walk.GROUP,west.join.TITLE])
    record['inputs'].update(read(west.TEST)['codes'])
    record['inputs'].update(read(RAW)['sources'])
    record['prior_public_surface']=ORIGINAL
    record['below_ground_revision']=read(EFFECTS)
    write(DST,record)
    print('verified',len(record['site_collections']),len(record['assessments']),flush=True)
def release():
    prepared=read(DST)
    assert prepared['passed']and prepared['route_amenities']['passed']and all(q['passed']for q in prepared['assessments'].values())
    assert prepared['sha256']==digest(CAND)==read(EFFECTS)['new']
    route=read(VER/'现行路线连续公共面交叉筛查.json')
    assert route['source']==prepared['sha256']and not route['cases'],route['counts']
    assert read(VER/'下部空间逐项复核.json')['verified_approaches']
    assert read(VER/'现行入口路线复读.json')['passed']
    assert digest(SURF)==ORIGINAL
    if not HISTORY.is_file():
        shutil.copy2(SURF,HISTORY)
    assert digest(HISTORY)==ORIGINAL and SURF.parent==EXPORT and CAND.parent==TEMP
    CAND.replace(SURF)
    assert digest(SURF)==prepared['sha256']
    write(STATIC_BASE,prepared)
    print('surface ready',digest(SURF),len(prepared['assessments']),route['counts'])
if __name__=='__main__':
    for op in sys.argv[sys.argv.index('--')+1:]:
        {'build':build,'capture':capture,'check':verify,'release':release}[op]()
