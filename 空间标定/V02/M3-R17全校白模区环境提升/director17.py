"""Build a navigable overview and eight high-detail districts from immutable, relative libraries."""
from pathlib import Path
import sys,bpy,os,json,gc,time,numpy as np
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
sys.path.insert(0,str(ROOT/'建筑/室内照明'))
from metrics17 import mem
from white_views17 import cam
from views17 import KEYS,steps
from seat17 import TD
from public17 import ASSET,CONTAINER,CLOCK,BANK,switches,review_clock
import sky17,indoor17
from sky17 import SKY,GROUP,WNAME
DIR=ROOT/'装配';CACHE=DIR/'实网格';DIST=ROOT/'分区';LAND=DIR/'校园连续地表.blend'
INDEXED=QA/'装配复验';RUNTIME=QA/'装配记录'
ORDER=['north_lakes','east_residences','library_axis','west_courts','heritage_axis','east_lake_hill','west_lake_gate','southern_academic']
DEFAULT=dict(zip(ORDER,['F01','D05','L02','C02','H04','E07','W01','S03']))
def filename(k):
    return OUT if k=='full'else DIST/('%02d_%s.blend'%(1+ORDER.index(k),KEYS[k]))
def base_scene(title):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.edit.use_global_undo=False
    bpy.context.preferences.filepaths.save_version=0
    s=bpy.context.scene
    s.name=title
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.
    s.unit_settings.length_unit='METERS'
    s.frame_start=s.frame_end=1
    s.render.engine='CYCLES';s.cycles.device='CPU'
    s.cycles.samples=12;s.cycles.preview_samples=8;s.cycles.use_denoising=True;s.cycles.max_bounces=6
    s.cycles.transparent_max_bounces=6;s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=3
    s.cycles.transmission_bounces=5;s.cycles.sample_clamp_indirect=6.
    s.render.resolution_x=960;s.render.resolution_y=600;s.render.resolution_percentage=100
    s.render.film_transparent=False;s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.render.filepath='//现场检查.png';s.render.use_file_extension=True
    s['工程阶段']='R17 · 整体环境优化 / 阶段检查';s['active_display_profile']='null'
    s['reference_frame']='EPSG:32649 / V01 X East, Y North / EGM2008 display'
    s['origin_east_m']=734809.8384190148;s['origin_north_m']=2556389.1946327644;s['h0_display_m']=0.
    s['evidence_note']='公共设施落位、树种及根位、地表调整和时段照亮均为试显。批准状态见台账。'
    s['video_stage']='paused';s['ledger_sha']=read(INDEX)['ledger_sha256']
    sky17.install(s)
    return s
def sensors():
    views=steps()
    views.update(read(PRE/'北湖/白模朝向与对照.json')['views'])
    for w in ('N06','N07','N08','N09','N10','N11','N12','N13','N14','N15','N16','F01'):views[w]['group']='north_lakes'
    views['A00']=dict(group='full',name='全校与北门空间总览',eye=[620.,-1715.,1550.],aim=[13.,64.,8.],lens=48.,ortho=2050.,source='全校固定工程视角')
    views['A01']=dict(group='full',name='正北俯视 · 校界及珠江',eye=[0.,76.,2028.],aim=[0.,76.,6.],lens=50.,ortho=2490.,source='V01 计算坐标')
    return views
def make_cam(s,k,q,folder):
    ob=cam(s,k,q)
    ob.data.clip_end=5000.
    ob.data.clip_start=.05 if not q.get('ortho')else .5
    ob.data.display_size=.5
    ob['r17_anchor']=k;ob['survey_state']=q.get('source','inferred_camera')
    folder.objects.link(ob);s.collection.objects.unlink(ob)
    return ob
def import_groups(s,path,groups,parent=None,world=False):
    with bpy.data.libraries.load(str(path),link=True,relative=False)as(a,d):
        assert set(groups)<=set(a.collections),(path,set(groups)-set(a.collections))
        d.collections=list(groups)
        if world:d.worlds=[WNAME]
    for g in d.collections:
        assert g is not None and g.library
        (parent or s.collection).children.link(g)
    if world:s.world=d.worlds[0]
    return d.collections
def group(s,name,parent=None):
    root=bpy.data.collections.new(name);(parent or s.collection).children.link(root);return root
def setup(s,floor_manifest):
    fields=floor_manifest['site_collections']
    assert not any('独立验收 · 建筑原件' in x for x in fields)
    import_groups(s,LAND,fields)
    import_groups(s,SKY,[GROUP],world=True)
    sky17.exposure(s)
    import_groups(s,ASSET,[CONTAINER])
    s.view_layers[0].update()
def show(s,k):
    # Workbench geometry and a metric orbit pivot on load. Actual cycles materials remain intact.
    c=s.camera
    s.display.shading.color_type='MATERIAL';s.display.shading.light='STUDIO'
    s.display.shading.studio_light='outdoor.sl'
    s.display.shading.show_cavity=True;s.display.shading.show_specular_highlight=False
    s.display.shading.cavity_type='BOTH';s.display.shading.cavity_ridge_factor=.4;s.display.shading.cavity_valley_factor=.7
    bpy.context.view_layer.objects.active=None
    for window in bpy.data.screens:
        for a in window.areas:
            if a.type!='VIEW_3D':continue
            w=a.spaces.active;w.camera=c;w.clip_end=5100.;w.clip_start=.08
            w.overlay.show_overlays=False;w.shading.type='SOLID';w.shading.color_type='MATERIAL'
            w.shading.light='STUDIO';w.shading.studio_light='outdoor.sl';w.shading.show_cavity=True;w.shading.show_specular_highlight=False
            w.shading.cavity_type='WORLD';w.shading.cavity_ridge_factor=.56;w.shading.cavity_valley_factor=.87
            w.shading.background_type='WORLD';w.region_3d.view_perspective='CAMERA'
            w.region_3d.view_camera_zoom=7.;w.region_3d.view_location=Vector(sensors()[k]['aim'])
            w.region_3d.view_distance=(Vector(sensors()[k]['eye'])-Vector(sensors()[k]['aim'])).length
def ensure(s,label):
    r=mem()
    print('loaded',label,len(s.objects),len(bpy.data.libraries),r,flush=True)
    if r[0]<1.1 or r[1]<1.16:raise MemoryError(('stage RAM ceiling reached',label,r))
def compose(k='full',limited=False):
    start=time.monotonic();path=filename(k);path.parent.mkdir(exist_ok=True)
    plan=read(PRE/'分区放行.json')['regions']
    names={b:g for g,w in plan.items()for b in w['parts']}
    overview=k=='full'
    r=read(QA/'连续环境重开.json')
    assert r['passed'] and r['sha256']==digest(LAND)
    assert digest(ASSET)==read(TD/'公共物件回读.json')['sha']
    assert digest(SKY)==read(QA/'天光与对岸.json')['sha256']
    title='南校园 R17 · '+('全图与滨江' if overview else KEYS[k])
    log=dict(variant=k,view='A00'if overview else DEFAULT[k],source=r['sha256'],begin=mem(),limits='full campuses are editable through their individual local libraries')
    s=base_scene(title)
    s['r17_variant']=k
    allviews=sensors()
    allcams=group(s,'检查视角 · 只用于核对');stored={}
    for key,it in allviews.items():
        if key in ['D01','D03','E02','N02']:continue
        if it.get('interior') and overview:continue
        if not overview and it['group']!=k:continue
        stored[key]=make_cam(s,key,it,allcams)
    s.camera=stored[log['view']];s.view_layers[0].update()
    setup(s,r)
    ensure(s,'environment');log['environment_mem']=mem()
    if k!='full' and limited:
        neigh=read(SCOPE/'近邻分组.json')[k]['near']
        codes=plan[k]['parts']+neigh
    else:codes=list(names)
    inside=plan[k]['parts'] if not overview else []
    sky=group(s,'01 · 台账外观');outer={v:group(s,KEYS[v]+' · 外观',sky)for v in ORDER}
    interior=group(s,'02 · 活动区室内与设备')if inside else None
    # Link untouched joined faces, never a generic building. Interiors are scoped to the selected district.
    manifests={b:read(QA/'实网格分库'/(b+'.json'))for b in codes}
    ordered=sorted(codes,key=lambda b:-manifests[b]['bytes'])
    for i,b in enumerate(ordered):
        file=CACHE/(b+'.blend')
        assert manifests[b]['passed']and file.stat().st_size==manifests[b]['bytes']
        with bpy.data.libraries.load(str(file),link=True,relative=False)as(a,d):
            d.collections=['R17_Out_'+b]+(['R17_In_'+b]if b in inside else [])
        for j,sub in enumerate(d.collections):
            assert sub is not None and sub.get('part_id','').endswith(b)
            (interior if j else outer[names[b]]).children.link(sub)
        if i%10==0 or i+1==len(ordered):ensure(s,str(i+1)+'/'+str(len(ordered)))
    s.view_layers[0].update()
    if k!='full' and limited and len(codes)<98:
        from distance17 import add_far
        log['context']=add_far(s,sorted(set(names)-set(codes)))
    log.update(exteriors=sorted(codes),interiors=sorted(inside),inputs={b:manifests[b]['sha256']for b in codes},
        views=list(stored),full_resolution=True,memory_before_lights=mem(),asset_load_s=round(time.monotonic()-start,3))
    if inside:
        s[indoor17.CAMERA_SWITCH]=0
        log['interior_light']=indoor17.apply(s,inside)
        print('interior light',str(log['interior_light'])[:216],flush=True)
    if k=='north_lakes':
        from lecture17 import from_placement
        log['room_objects']=from_placement(s)
    s['high_detail_exteriors']=len(codes);s['active_building_interiors']=len(inside)
    s['r17_scope']='全校主图保留全部高精外观。分区档案同时启用该区原有室内。'
    if log['view']=='F01':s.render.resolution_y=640
    sky17.look(s,0)
    show(s,log['view'])
    ensure(s,'before save')
    note=bpy.data.texts.new('打开说明 · R17')
    note.write(title+'\n\n以实体视图检查空间，局部进入渲染视图复核材质。场景自定义属性「照明 · 00 时段」可切换 0 日间、1 傍晚和 2 夜间。\n\n所有库使用相对路径。保留装配、公共设施、分区等子目录。各栋原始可编辑文件在建筑/材质库。\n画面不等同测绘或实况，详见技术报告。视频生产已暂停。')
    sources={}
    for lib in bpy.data.libraries:
        f=Path(bpy.path.abspath(lib.filepath)).resolve()
        assert f.is_relative_to(ROOT) and f.exists(),(lib.name,f)
        rel='//'+os.path.relpath(f,path.parent).replace('\\','/')
        sources[rel]=f.stat().st_size
        lib.filepath=rel
    log['relative_sources']=sources
    bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False,compress=True)
    log.update(saved_mem=mem(),sha256=digest(path),elapsed_s=round(time.monotonic()-start,2))
    write(RUNTIME/(k+'.json'),log)
    print('saved',path.name,mem(),log['elapsed_s'],flush=True)
if __name__=='__main__':
    from seat17 import TD
    args=sys.argv[sys.argv.index('--')+1:]
    compose(args[0]if args else 'full','limited'in args)
