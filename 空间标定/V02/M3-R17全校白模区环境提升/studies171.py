"""Review stills from the exact registered R17.1 assets only. Horizontal culling is for memory.
An excerpt never overwrites the world scene, the evidence or a signed library.
"""
import bpy,sys,time,math,numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import edition171 as ed,inspect_area17 as crop,sky17,sward171
from director17 import cam,import_groups
from metrics17 import mem
from views17 import steps
from north_eyes17 import survey_views
from collections import defaultdict
def available():
    q=steps()
    for k,t in survey_views().items():q[k]={**t,'group':'north_lakes'}
    def site(key,area,label,eye,aim,lens,inside=(),source='核对视角 · 推定'):
        q[key]=dict(group=area,name=label,eye=eye,aim=aim,lens=lens,interior=inside,source=source)
    site('H10','heritage_axis','黑石屋西边老树伏根',[137.32,-106.63,21.35],[139.5,-104.9,20.85],43,['000091'])
    site('H12','heritage_axis','西口林荫微距',[131.31,-102.43,21.53],[134.12,-100.83,20.89],46,['000091'])
    site('H11','heritage_axis','树下朝主阶',[133.80,-101.46,21.01],[147.19,-101.82,22.18],34,['000091'])
    site('W07','west_lake_gate','康乐园餐厅侧入口',[-411.08,-421.9,14.77],[-407.,-407.,15.32],32,['000218'])
    site('N20','north_lakes','学人馆东口与岸边',[144.,572.,5.47],[131.4,568.2,3.42],32,['000049'])
    site('N21','north_lakes','松园湖东侧步石',[318.8,350.1,11.05],[308.8,366.1,9.66],33)
    site('N22','north_lakes','松园湖内望善思堂',[308.,359.,10.55],[260.,380.,13.41],31)
    site('L20','north_lakes','伍舜德图书馆阶前',[94.,367.14,12.96],[82.07,369.38,13.51],28,['000010'])
    site('L21','north_lakes','从逸仙路看伍舜德图书馆两侧',[98.1,360.18,14.11],[82.07,368.24,13.40],31,['000010'])
    site('S08','southern_academic','中山楼东门地坪',[-38.02,-314.26,18.22],[-54.,-310.,18.12],27,['000220'])
    site('S09','southern_academic','紫荆园临近供应门',[137.97,-441.41,17.19],[130.10,-443.42,16.55],38,['000273'])
    site('D08','east_residences','春晖园南侧宿舍口',[474.6,248.39,15.3],[479.6,253.8,12.6],32,['000290'])
    site('T01','east_lake_hill','园东湖岸 · 长草与湿土',[574.8,-115.8,17.40],[572.6,-110.85,16.24],36)
    site('T02','west_lake_gate','西侧草坪和树下',[ -401.40,-438.04,13.84],[-401.,-431.,13.18],43)
    site('T03','library_axis','一教阶旁修剪带',[129.4,259.9,18.12],[130.98,264.54,16.78],36)
    return ed.eyes171.field(q)
def window(key,opt,bounds=None):
    win,chosen=crop.select(opt,key)
    # Include the nearest active interior for a doorway even if the original eye point was outside.
    for b in list(chosen):
        box=np.array(ed.read(R09/'装配记录'/(b+'.json'))['bounds_xyz'])
        eye=np.array(opt['eye'])[:2]
        dist=float(np.linalg.norm(eye-np.clip(eye,box[0,:2],box[1,:2])))
        chosen[b]=dist<21. or b in opt.get('interior',[])
    if key in ['W01','W07','W08','W09','W10','W11','W12']:chosen['000218']=True
    if key in ['H06','H10','H11']:chosen['000091']=True
    if key in ['N14','N15']:chosen['000289']=True
    if key in ['L01','L02','L09','L25']:chosen['000291']=True
    if key=='D06':chosen['000283']=True
    if key in ['S03']:chosen['000094']=True
    if bounds is not None:win=bounds
    return win,chosen
def stage(k,phase=0,cloud=.19,width=800,samples=10,dry=False,base=SURF,eye=None,direct=True):
    ed.switch()
    q=available()[k] if eye is None else eye
    win,chosen=window(k,q)
    bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    s.view_layers[0].update()
    c=ed.adjusted_camera(s,k,q)
    s.camera=c
    crop.CAMPUS_VIEW_WINDOWS[k]=win
    if k in ['E07','T01','E10','E11','E03','E04'] and base==TEMP/'根土和花境.blend':
        import reed_edge171
        r=reed_edge171.apply(s)
        assert r['passed']
    if k in ['D09','D06','D11'] and base==TEMP/'根土和花境.blend':
        import ramp161_171
        prospect=ramp161_171.apply(s);assert prospect['passed'],str(prospect)[:328]
    if 'grove'in sys.argv:
        import west_grove171
        hits=west_grove171.apply(s)
        assert hits['passed']
    cut=crop.confine_preview(s,[k])
    ed.sky17.install(s);ed.controls(s, q.get('time',ed.daylight171.HOUR))
    import_groups(s,ed.core.SKY,[sky17.GROUP],world=True)
    import_groups(s,ed.core.ASSET,[ed.public.CONTAINER])
    inner=[];fps={}
    for b,body in chosen.items():
        fp=LIBS/(b+'.blend')
        h=read(VER/'实网格分库'/(b+'.json'))
        assert digest(fp)==h['sha256'] and h['passed']
        fps[b]=h['sha256']
        import_groups(s,fp,['R17_Out_'+b]+(['R17_In_'+b] if body else[]))
        if body:inner.append(b)
    s.view_layers[0].update()
    local_status=ed.local_kits(s)
    beds=ed.planters.apply(s)
    s.view_layers[0].update()
    if inner:
        s[ed.indoor17.CAMERA_SWITCH]=1
        lit=ed.indoor17.apply(s,inner)
    else:lit={}
    if '000272'in inner:ed.light496.apply(s,rooms=set(x.room for x in ed.light496.mounts.interior_layout()))
    for b in ed.REFITS:
        if b in inner:ed.oldlights.apply(s,b)
    ed.supported_fittings(s)
    if '000102'in inner:
        kit=ed.park628.apply(s,'000102',section='west_lake_gate')
        assert kit['passed']
    if '000004' in inner:
        trial=ed.martin.apply(s,'000004')
        assert trial['passed']
    if '000283' in inner:
        kit=ed.lobby.apply(s)
        if 'open' in sys.argv:s[ed.lobby.USE_DAY]=1
    if direct and not s.collection.children.get(sward171.GROUP) and not dry:
        sward171.apply(s)
    if s.collection.children.get(sward171.GROUP):
        layer=s.collection.children.get(sward171.GROUP)
        layer.hide_render=layer.hide_viewport=dry
        for o in layer.all_objects:o.hide_render=o.hide_viewport=dry
    s['场地 · 铺面湿润']=q.get('wet',.13);s.camera=c
    solar=sky17.look(s,phase,cloud)
    s.render.threads_mode='FIXED';s.render.threads=5 if 'steady'in sys.argv else 7
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=max(1,samples)
    s.cycles.use_denoising=True;s.cycles.max_bounces=7;s.cycles.diffuse_bounces=4
    s.cycles.glossy_bounces=4;s.cycles.transparent_max_bounces=8;s.cycles.transmission_bounces=7
    s.cycles.sample_clamp_indirect=7.;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.035
    s.render.film_transparent=False;s.render.use_persistent_data=False
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    ratio=q['aspect'][1]/q['aspect'][0]if q.get('aspect')else (2/3 if k=='F01'else .625)
    s.render.resolution_x=width;s.render.resolution_y=round(width*ratio);s.render.resolution_percentage=100
    if not samples:
        s.render.engine='BLENDER_WORKBENCH'
        s.view_settings.view_transform='Standard';s.view_settings.look='None'
        st=s.display.shading;s.display.render_aa='5';st.color_type='MATERIAL';st.show_cavity=True;st.cavity_type='BOTH';st.light='STUDIO';st.studio_light='outdoor.sl';st.show_specular_highlight=False
    report=dict(case=k,asset=base.name,eye=list(c.matrix_world.translation),aim=q['aim'],view=win,model_signatures=fps,interiors=inner,sky=solar,cloud=cloud,
        whole_source=digest(base),provenance=q.get('source'),projection=[list(r)for r in c.matrix_world],lens=c.data.lens,entry_probes=lit.get('lights'),planters=beds['beds'],
        mature_plants=beds['grown_plants'],local_hour=s.get(ed.daylight171.LOCAL),ev=s.view_settings.exposure,
        minute_detail=not dry,samples=samples,phase=phase,cam_crop=cut,system_free_gib=mem(),
        note='采用同一保存环境与实际分栋集合。为控制显存只在临时副本限制远区几何和植物，室内发光按近处房间选择。视线检查，非摄影测量。')
    return s,report
def take(k,w=800,samples=8,phase=0,tag='实景接回',cloud=.19,base=SURF,output=STATIC,dry=False,custom=None):
    start=time.monotonic()
    s,receipt=stage(k,phase,cloud,w,samples,dry,base,custom)
    output.mkdir(exist_ok=True,parents=True)
    f=output/(k+'_'+tag+'.png')
    print('ready',k,receipt['interiors'],mem(),flush=True)
    assert min(mem())>1.85
    s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)
    receipt.update(h=digest(f),elapsed=round(time.monotonic()-start,2),name=f.name)
    write(f.with_suffix('.json'),receipt);print('complete',k,f.name,receipt['elapsed'],mem(),flush=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    kw={'dry':'no-grass'in args}
    if 'pilot'in args:kw['output']=TEMP/'站位初样'
    if 'delivery'in args:kw['output']=STATIC/'场景实景复核'
    if 'new'in args:kw['base']=TEMP/'联合景观.blend'
    if 'wet'in args:kw['base']=TEMP/'园东湿岸.blend'
    if 'micro'in args:kw['base']=TEMP/'根土和花境.blend'
    if 'joined'in args:kw['base']=TEMP/'两湖与校道.blend'
    take(args[0],int(args[1]),int(args[2]),int(args[3]),args[4],float(args[5])if len(args)>5 else .19,**kw)
