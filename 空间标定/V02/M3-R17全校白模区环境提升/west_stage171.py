"""Tie the two sides of the West Lake route to the signed campus terrain. No level re-estimation."""
import bpy,sys,json,gc
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import plant_stage171 as parent
from ground17 import pull
from north_io17 import get_xyz
import numpy as np,hashlib
sys.path[:0]=[str(ROOT/'道路/西湖东北临水步道实景'),str(ROOT/'道路/西湖桥餐厅侧落差')]
import northeast_walk171 as walk,west_lake_return171 as join
PREV='edbee6b59d920ae7d874296de46f5b6a9df8261cee0239bd099d63fc87cb4a15'
PROOF=VER/'高岸小径及南岸复验.json'
TEST=TEMP/'西北步道与南侧补接候选.json'
PRECHECK=VER/'加岸石前地表与草木复验.json'
WEST=TEMP/'园西湖整合检查.blend'
def fingerprint(s):
    table={}
    for o in s.objects:
        if o.type!='MESH'or o.hide_render or not cid(o).startswith(('CAMPUS/TERRAIN/','R171/609/WESTLAKE/FRONTAGE-WATER/','R171/BRIDGE/609/')):continue
        m=o.data;h=hashlib.sha256()
        h.update(get_xyz(o).astype('f').tobytes())
        for values in [pull(m.polygons,'loop_start','i'),pull(m.loops,'vertex_index','i'),pull(m.polygons,'material_index','i')]:
            h.update(values.tobytes())
        table[cid(o)]=h.hexdigest()
    return table
def test(s):
    a=walk.review(s);b=join.review(s)
    report=read(TEST)
    return dict(passed=bool(a['passed']and b['passed']and fingerprint(s)==report['unchanged']),northeast=a,south=b,old_meshes=len(report['unchanged']))
def build():
    assert digest(SURF)==PREV
    assert digest(Path(walk.__file__))=='dd893de4799debf81237e00f83f48f8bdd228d6189d755025c24d3ed233faee8'
    assert digest(Path(join.__file__))=='a1a1bd32bc5554ee4c4420b7c977f11df2f54d67cbfecb95e6e0b176107546f1'
    copy_verified(VER/'连续环境重开.json',PRECHECK)
    bpy.ops.wm.open_mainfile(filepath=str(SURF),load_ui=False,use_scripts=False)
    s=bpy.context.scene;bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.edit.use_global_undo=False
    s.view_layers[0].update()
    old=fingerprint(s);a=walk.apply(s);assert a['passed'],str(a)[:350]
    b=join.apply(s);assert b['passed'],str(b)[:330]
    s.view_layers[0].update()
    assert fingerprint(s)==old
    s['r171_west_bank_signed_input']=PREV
    s['r171_west_bank_readback']='小西湖北侧上岸步行带及餐厅肩部收口。现有桥孔和显示水面保留，湿润带、石脚为资料支持的推定。'
    for lib in list(bpy.data.libraries):
        if not lib.users_id:bpy.data.libraries.remove(lib)
    bpy.ops.wm.save_as_mainfile(filepath=str(WEST),compress=True)
    write(TEST,dict(candidate=digest(WEST),parent=PREV,unchanged=old,north=walk.review(s),south=join.review(s),
        codes={k:digest(Path(v.__file__)) for k,v in [('西湖桥南',join),('西湖东北',walk)]}))
    print('two closures',len(old),digest(WEST),flush=True)
def setup():
    parent.LOG=TEST;parent.STAGE=WEST
    parent.PROOF=PROOF;parent.CHECKSUMS=VER/'岸石合入后公共面回读.json'
def check():
    parent.checked([('园西湖双岸步行和低桩',test)])
    p=read(PROOF);p['inputs'].update(read(TEST)['codes']);p['inputs']['树木接合版']=PREV
    p['supplemental_edges']=[walk.GROUP,join.TITLE]
    assert all(k in p['site_collections']for k in p['supplemental_edges'])
    write(PROOF,p)
def capture():
    # Three small submerged and above-water pieces are new objects. Compare the 176 legacy records unchanged.
    parent.floor.survey.land(WEST,parent.EMPTY,read(TEST)['candidate'])
    a=read(TEMP/'分栋查地/下沉梯回读/场地索引.json')
    b=read(parent.EMPTY/'场地索引.json')
    old={q['key']:q for q in a['objects']};new={q['key']:q for q in b['objects']}
    assert len(new)==len(b['objects']) and old.keys()<=new.keys()and len(old)==176
    extra=[k for k in new if k not in old]
    assert all(k.startswith(('R171/609/WESTLAKE/SOUTH-RETURN','R171/WESTLAKE/NORTHEAST'))for k in extra),extra
    same={k:q['sha']==new[k]['sha'] for k,q in old.items()}
    failed=[k for k,v in same.items()if not v]
    report=dict(passed=not failed,before=a['parent'],now=b['parent'],records=len(old),unchanged=sum(q['triangles']for q in old.values()),
                new_pieces=extra,original_sha={k:r['sha']for k,r in old.items()},modified_originals=failed,
                method='按可见实面逐对象核对，世界坐标、三角母面、槽号和地类保持原签名，新增构件单列。')
    write(parent.CHECKSUMS,report)
    print('legacy terrain',report['records'],report['unchanged'],'additions',extra,'difference',failed)
    assert report['passed']
def promote():
    new=read(PROOF);g=read(parent.CHECKSUMS)
    assert new['passed']and g['passed']and new['sha256']==g['now']==digest(WEST)
    assert all(z['passed']for z in new['assessments'].values())and g['before']==parent.K
    assert digest(SURF)==PREV and read(PRECHECK)['sha256']==PREV
    assert WEST.parent==TEMP and SURF.parent==EXPORT
    WEST.replace(SURF)
    assert digest(SURF)==new['sha256']
    write(VER/'连续环境重开.json',new)
    print('registered',new['sha256'],len(new['assessments']))
if __name__=='__main__':
    setup()
    for cmd in sys.argv[sys.argv.index('--')+1:]:{'build':build,'check':check,'capture':capture,'promote':promote}[cmd]()
