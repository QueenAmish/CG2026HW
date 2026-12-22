"""Build R17.1 without changing R17 input files. Verification uses a second Blender process."""
import sys,bpy,numpy as np,os,gc,math,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
sys.path[:0]=[str(p)for p in (ROOT/'园林/实体花池',ROOT/'道路/运动场地')]
import director17 as core,verify17 as check,public17 as public,indoor17,lecture17,sky17
sys.path.insert(0,str(ROOT/'园林/实体花池/人眼可见种植'))
import world171,planter17,sports17,planter_quality171 as planters,daylight171,sward171
from metrics17 import mem
from ground17 import pull
import eyes171
import east_return171 as upper_bank
# West portico support is registered with the paired tree control below.
sys.path.insert(0,str(ROOT/'道路/二教入口实景'))
import entry289
sys.path.insert(0,str(ROOT/'道路/一教西门收口'))
import l02_finish
sys.path.insert(0,str(ROOT/'园林/一教西廊老树'))
import west_lecture_trees171 as lecture_trees
sys.path.insert(0,str(ROOT/'建筑/一教西廊板下接合'))
import west_plinth348 as sill348
sys.path.insert(0,str(ROOT/'建筑/161南侧接近'))
import reception_light161 as lobby
sys.path[:0]=[str(ROOT/'建筑/马丁堂室内灯位复核'),str(ROOT/'道路/活动中心东门核查')]
import martin_light17 as martin
import entry301
sys.path.insert(0,str(ROOT/'建筑/原灯名复核'))
import recovered_lights17 as oldlights
REFITS={'000074':31,'000098':24,'000284':5}
sys.path.insert(0,str(ROOT/'建筑/学一饭堂照明接地'))
import light496
import local_rays171
sys.path.insert(0,str(ROOT/'建筑/科技园照明'))
import park628, martin_mounts
sys.path[:0]=[str(ROOT/'建筑/488室内灯光'),str(ROOT/'建筑/408会议厅吊装复核')]
import dorm488,hall408_mounts as hall408
sys.path.insert(0,str(ROOT/'道路/162地库与庭面'))
import cover162171 as cover162,return162171 as side162
def supported_fittings(s,check=False):
    addons={}
    if bpy.data.collections.get('R17_In_000137')is not None:
        note=dorm488.review(s,'000137')if check else dorm488.apply(s,'000137',section='heritage_axis',rooms=[dorm488.LOBBY,dorm488.GROUND_PATH,'L02-HALL-E','L02-HALL-W',dorm488.ROOM])
        assert note['passed']and note['applicable']and note['areas'],str(note)[:289]
        addons['000137']=note
    if bpy.data.collections.get('R17_In_000284')is not None:
        note=hall408.review(s,'000284')if check else hall408.apply(s,'000284',finishes=False)
        assert note['passed']and note['applicable']and len(note['hangers'])==35,str(note)[:298]
        addons['000284']=note
    return addons
def checked_group(s,method,code,module,fn,section=None):
    with local_rays171.Bind(s,code,module,fn)as fast:
        if section:result=method(s,code,section=section)
        else:result=method(s,code)
        result['site_rays']=fast.report(code)
        assert not fast.errors
    return result
def park(s,check=False):
    if bpy.data.collections.get('R17_In_000102')is None:return {'passed':True,'applicable':False}
    result=checked_group(s,park628.review if check else park628.apply,'000102',park628,'ray',section='west_lake_gate')
    assert result['passed'] and result['applicable'],str(result)[:348]
    return result
def attach496(s,verify=False):
    if not bpy.data.collections.get('R17_Out_000272'):return dict(passed=True,applicable=False)
    if bpy.data.collections.get('R17_In_000272'):
        result=checked_group(s,light496.review if verify else light496.apply,'000272',light496.mounts,'ray')
        assert result['passed'] and result['lighting']['areas']==56,repr(result)[-470:]
        return dict(passed=True,interior=True,lit_groups=result['lighting']['areas'],
                    installed=result['geometry']['passed'],day_gate=s[light496.INDOOR_USE],porch_gate=s[light496.CANOPY_USE],site_rays=result['site_rays'])
    info=read(VER/'496室外盘面.json')
    colname='R17.1 · 496 原北檐圆罩'
    if not verify:
        addon=TEMP/'学一北雨棚原圆罩.blend'
        assert digest(addon)==info['sha']
        with bpy.data.libraries.load(str(addon),link=False)as(a,d):
            d.objects=list(info['names'])
        col=bpy.data.collections.new(colname)
        s.collection.children.link(col)
        for ob in d.objects:col.objects.link(ob)
        s.view_layers[0].update()
    col=s.collection.children.get(colname)
    assert col and sorted(cid(o)for o in col.objects)==sorted(info['identities'])
    return dict(passed=True,interior=False,canopy_meshes=len(col.objects))
def restored_lights(s,recheck=False):
    assets={}
    for code,expected in REFITS.items():
        if bpy.data.collections.get('R17_In_'+code) is None:continue
        q=checked_group(s,oldlights.review if recheck else oldlights.apply,code,oldlights,'cast')
        assert q['passed'] and q.get('areas')==expected,(code,str(q)[:263])
        assets[code]=q
    return assets
ORIG_SENSORS=core.sensors
ORIG_CAM=core.cam
def adjusted_camera(s,k,q):
    c=ORIG_CAM(s,k,q)
    if q.get('roll'):
        from mathutils import Matrix
        c.rotation_euler=(c.rotation_euler.to_matrix()@Matrix.Rotation(math.radians(q['roll']),3,'Z')).to_euler()
        c['reference_ratio']=q['aspect']
        s.view_layers[0].update()
    return c
def sensors():return eyes171.field(ORIG_SENSORS())
ENV_R1=TEMP/'场地体育接入.blend'
ENV_LOG=VER/'场地体育合并复验.json'
DIRECT=VER/'装配记录'
VERIFIED=VER/'装配复验'
FIXTURE=REV/'公共设施'
SUB=TEMP/'当前环境签名.json'
for p in [DIRECT,VERIFIED,FIXTURE]:p.mkdir(exist_ok=True,parents=True)
def switch():
    for m in [core,check]:
        m.OUT=OVERVIEW;m.DIR=EXPORT;m.CACHE=LIBS;m.QA=VER;m.DIST=PANEL
        m.LAND=SURF;m.RUNTIME=DIRECT;m.INDEXED=VERIFIED
        m.SKY=EXPORT/'日照与远岸.blend';m.TD=FIXTURE;m.ASSET=FIXTURE/'公共物件与灯组.blend'
    indoor17.LOOKUPS=SHAPES;indoor17.packed_lookup.cache_clear()
    indoor17.HERE=EXPORT/'室内照明'
    indoor17.read_plan.cache_clear()
    lecture17.ROOT=REV
    planter17.ROOT=REV
    # Library lookups in relative_links are interpreted against the new top-level file.
    core.ROOT=REV;check.ROOT=REV;core.sensors=sensors;check.sensors=sensors;core.cam=adjusted_camera
def controls(s,local=daylight171.HOUR):
    from landscape_join171 import ready
    ready(s);daylight171.controls(s,local);daylight171.exposure(s)
    s['场地 · 铺面湿润']=.13
    s.id_properties_ui('场地 · 铺面湿润').update(min=0.,max=1.,default=.13,description='控制校道和硬铺雨后反光，不调整植被或台基高程')
def local_kits(s,verify=False):
    entries={}
    if bpy.data.collections.get('R17_Out_000282')is not None:
        entries['D162_roof']=cover162.review(s) if verify else cover162.apply(s)
        entries['D162_return']=side162.review(s) if verify else side162.apply(s)
    if any(o.name=='R17_Out_000289_000' for o in s.objects):
        if not verify:entry289.apply(s)
        s.view_layers[0].update()
        entries['N14']=entry289.review(s)
    if any(o.name=='R17_Out_000295_000' for o in s.objects):
        if any(cid(o)==entry301.TILE and not o.hide_render for o in s.objects if o.type=='MESH'):
            entries['E301']=entry301.review(s) if verify else entry301.apply(s)
    if any(o.name=='R17_Out_000291_000' for o in s.objects):
        if not verify:l02_finish.apply_site(s)
        s.view_layers[0].update()
        q=l02_finish.review_site(s)
        entries['L02']={k:v for k,v in q.items() if k not in ['profiles','south_north_ends']}
        import repark171 as commuting
        entries['L25']=commuting.review(s) if verify else commuting.apply(s)
        entries['L25_sill']=sill348.review(s) if verify else sill348.apply(s)
        if not verify:
            tree_result=lecture_trees.apply(s)
            assert tree_result['passed'],tree_result
        entries['L25_trees']=lecture_trees.review(s)
    if s.get('r17_variant') or any(cid(o)=='CAMPUS/TERRAIN/2/-1/0'and not o.hide_render for o in s.objects):
        entries['E07_shore']=upper_bank.joined(s,verify)
    for name,res in entries.items():assert res['passed'],(name,str(res)[:424])
    return entries
def link_life(s,code):
    # Flower beds are installed locally after their real anchor objects are active.
    local_kits(s)
    c=planters.apply(s);s.view_layers[0].update()
    q=planters.review(s)
    assert c['passed'] and q['passed'],(c,str(q)[:420])
    if not all(s.get(k) is not None for k in (public.BANK,public.CLOCK)):raise ValueError('No lighting controls')
    controls(s)
    if s.get('r17_variant')=='east_residences':
        state=lobby.apply(s)
        assert state['passed'] and state['lighting_instances']==3,state
    restored_lights(s)
    supported_fittings(s)
    park(s)
    attach496(s)
    if any(o.name.startswith('R17_In_000004_') for o in s.objects):
        state=checked_group(s,martin.apply,'000004',martin_mounts,'hit')
        assert state['passed'],str(state)[:520]
    s['花池 · 可见植株数']=q['plants']
    s['工程阶段']='R17.1 · 实景精修 / 分区复验'
    s.cycles.diffuse_bounces=4;s.cycles.max_bounces=8;s.cycles.transmission_bounces=7;s.cycles.transparent_max_bounces=8
    s.cycles.glossy_bounces=4;s.cycles.samples=32;s.cycles.adaptive_threshold=.035
    s['revision']='R17.1';s['scenes_intent']='分区优化中 · 仅用于交互检查，关闭视频'
    s['已接回实体花池']=c['beds']
    s.name=s.name.replace('R17 ·','R17.1 ·')
    for file in list(bpy.data.libraries):
        if not file.users_id:bpy.data.libraries.remove(file)
    sky17.look(s,0,.19)
    return c
SHOW=core.show
def prepare(s,k):
    out=link_life(s,k)
    print('flowerbeds',out['beds'],s.name,mem(),flush=True)
    SHOW(s,k)
def public_stage():
    before=read(VER/'底层材质合并复验.json');assert before['passed'] and digest(world171.TEXTURED)==before['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(world171.TEXTURED),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    first=sports17.apply(s);twice=sports17.apply(s)
    write(VER/'场地体育前后.json',dict(initial=first,repeat=twice))
    s['r171_sports_stage']='individual pitches with inferred fittings / no claim of event occupancy'
    s.name='R17.1 · 环境与体育场地'
    bpy.context.preferences.filepaths.save_version=0;bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ENV_R1),compress=True)
    report=world171.reopen(ENV_R1,'场地体育',[('分运动场',sports17.review)])
    assert report['passed'] and report['route_amenities']['passed']
def publish_base(src,receipt):
    r=read(receipt)
    assert r['passed'] and r['sha256']==digest(src)
    copy_verified(src,SURF)
    r['file']=SURF.name
    write(VER/'连续环境重开.json',r)
    for name in ['日照与远岸.blend']:copy_verified(ROOT/'装配'/name,EXPORT/name)
    copy_verified(QA/'天光与对岸.json',VER/'天光与对岸.json')
    for name in ['公共物件与灯组.blend','公共物件回读.json','现场落位.json','evidence.json']:
        copy_verified(ROOT/'公共设施'/name,FIXTURE/name)
def build(k):
    switch();core.show=prepare
    if k=='full':eyes171.record(ORIG_SENSORS())
    else:
        for b in read(PRE/'分区放行.json')['regions'][k]['parts']:
            proof=read(VER/'逐栋灯面复核'/(b+'.json'))
            assert proof['passed'] and proof['active_plan']==digest(indoor17.HERE/'灯位'/(b+'.json'))
            assert proof['lookup']==digest(SHAPES/(b+'.json.gz'))
    core.compose(k)
def verify(k):
    switch()
    check.reopen(k,deep=True)
    s=bpy.context.scene
    beds=planters.review(s)
    assert beds['passed'],str(beds)[:356]
    path=VERIFIED/(k+'.json')
    report=read(path)
    assert len(report['owner_conflicts'])==0 and report['exterior']['count']['parts']==98
    src=read(DIRECT/(k+'.json'))
    if k!='full':
        ir=src['interior_light']
        assert ir['passed'] and not ir['omitted'],str(ir)[:380]
        report['all_anchors_resolved']=True
    report['restored_lights']=restored_lights(s,True)
    report['restored_496']=attach496(s,True)
    report['park_lighting']=park(s,True)
    report['special_fittings']=supported_fittings(s,True)
    report['local_contact']=local_kits(s,True)
    assert set(('N14','L02','L25_sill','E301','D162_roof','D162_return','E07_shore'))<=set(report['local_contact'])
    if any(o.name.startswith('R17_In_000004_') for o in s.objects):
        state=checked_group(s,martin.review,'000004',martin_mounts,'hit')
        assert state['passed'],str(state)[:543]
        report['martin']=state
    report['site_beds']=beds
    if k=='east_residences':
        orig=s.get(lobby.USE_DAY)
        records=[]
        for phase,active in [(0,0),(0,1),(1,0),(2,0)]:
            s[lobby.USE_DAY]=active
            sky17.look(s,phase,.19)
            state=lobby.review(s);records.append(state)
            assert state['passed'] and len(state['mounts'])==3
        assert [round(v['mounts'][0]['watts_in_active_phase'],2)for v in records]==[0.,10.85,13.4,5.2]
        report['dorm_activity']=records
        s[lobby.USE_DAY]=orig;sky17.look(s,0,.19)
    report['local_sun']=daylight171.audit(s)
    beds_count=(beds['beds']==16 and beds['plants']==282 and int(s['花池 · 可见植株数'])==282)
    cover=next((o for o in s.objects if o.get('component_id')==sward171.PREFIX+'DISPERSION'),None)
    report['sward']=dict(passed=bool(cover and not cover.hide_render and cover.library and len(cover.modifiers)>0),
                         domains=len(cover.data.polygons) if cover else 0)
    report['passed']=bool(report['passed'] and report['local_sun']['passed'] and report['sward']['passed'] and beds_count)
    assert report['passed'],(beds_count,report['sward'],report['local_sun']['peak_error_deg'])
    report['exterior_source_signature']=read(VER/'连续环境重开.json')['sha256']
    write(path,report)
    print('all plants',k,s.get('已接回实体花池'),mem())
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if args[0]=='site':public_stage()
    if args[0]=='use-first':publish_base(ENV_R1,ENV_LOG)
    if args[0]=='build':build(args[1])
    if args[0]=='verify':verify(args[1])
