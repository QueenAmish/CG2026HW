"""Inspection photographs of the saved master. A bounding window culls only remote objects
and point instances in RAM. No transforms, supplementary plates or local lighting rigs."""
import bpy,sys,numpy as np,time,math,os
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
from metrics17 import mem
import sky17
from preview_north_landmarks_r17 import confine_preview,CAMPUS_VIEW_WINDOWS
from north_io17 import get_xyz
FIELD=STATIC/'地面实拍位'
EXTRA={
  'HOMES':([324.,289.,52.],[378.,244.,21.],42.,164.),
  'STEPS':([216.,196.,20.31],[204.3,216.,21.8],33.,82.),
  'WALK':([365.95,253.,19.2],[384.,247.,19.28],33.,92.),
  'SOUTHEAST':([438.,207.,16.33],[427.,218.,18.81],31.,80.),
  'NW':([262.,195.,63.],[220.,255.,17.],40.,161.),
  'MAGANG':([435.,180.,72.],[384.,235.,17.],33.,148.),
  'INSIDE':([128.,142.,20.64],[142.,139.5,20.74],23.,46.),
  'APPROACH':([105.31,143.58,19.84],[128.,142.,21.7],34.,105.),
  'ARCH':([104.,133.9,20.05],[132.,141.,21.6],34.,107.),
}
def view(s,k):
    if k=='F273':
        a=read(VER/'南庭麦冬形态与植床.json')['figure_camera']
        EXTRA[k]=(a['eye'],a['target'],a['lens'],108.)
    if k=='F338low':
        EXTRA[k]=([269.51,177.93,23.95],[269.87,180.53,23.38],43.,54.)
    if k=='F338foot':
        EXTRA[k]=([272.81,170.55,25.03],[271.85,172.10,23.38],46.,69.)
    if k not in EXTRA:
        src=next(o for o in s.objects if o.type=='CAMERA' and o.get('r17_anchor')==k)
        return src,316. if k=='M03' else 214. if k=='M00' else 98.
    eye,at,lens,r=EXTRA[k]
    d=bpy.data.cameras.new('原位检查 '+k)
    q=bpy.data.objects.new('原位检查 '+k,d);q.location=eye
    q.rotation_euler=(Vector(at)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    d.clip_start=.037;d.clip_end=4600.;d.lens=lens
    s.collection.objects.link(q)
    return q,r
def limited(s,cam,radius,k):
    here=np.asarray(cam.matrix_world.translation)
    view=(cam.matrix_world.to_3x3()@Vector((0,0,-1.)))
    aim=np.array(view[:2]);aim/=max(np.linalg.norm(aim),.01)
    middle=here[:2]+aim*(radius*.29)
    box=[*list(middle-radius*.70),*list(middle+radius*.70)]
    CAMPUS_VIEW_WINDOWS[k]=box
    a=np.asarray(box[:2]);b=np.asarray(box[2:])
    def outside(z):
        return (z[:,:2].max(0)<a).any()or (z[:,:2].min(0)>b).any()
    keep=[];point={'tree_point_instances','ground_point_instances','palms','shore_planting','archived_broadleaf'}
    props=[]
    for ob in list(s.objects):
        if ob==cam or ob.hide_render:continue
        if ob.type=='LIGHT':
            if ob.data.type=='SUN'or (ob.data.energy>.0001 and np.linalg.norm(np.array(ob.matrix_world.translation)[:2]-here[:2])<radius):keep.append(ob)
            continue
        if ob.type=='EMPTY':
            if ob.instance_type=='COLLECTION' and not outside(np.array([ob.matrix_world.translation])):keep.append(ob)
            continue
        if ob.type!='MESH':continue
        kind=ob.get('r17_north_role')or ob.get('r17_garden_role')
        if kind in point or ob.get('role')=='landscape_clump':
            if outside(get_xyz(ob)):continue
            u=ob.copy();u.data=ob.data.copy();u.name='实位复核 '+ob.name
            if ob.get('role')=='landscape_clump':
                u['r17_garden_role']='ground_point_instances'
                if 'mondo_pilot' in sys.argv and ob.get('controls')!='ophiopogon':
                    localxy=(get_xyz(ob)[:,:2]-[269.65981820359,186.52760125598])@np.array([[.9824486,-.18653351],[-.18653351,-.9824486]])
                    hide=(abs(localxy[:,0])<12.0)&(localxy[:,1]>-.011)&(localxy[:,1]<22.)
                    if np.any(hide):
                        import link_land172 as land
                        land.display_mask(u,hide,'试验 · 本庭麦冬接替早期植株')
            props.append(u)
            continue
        points=np.array([ob.matrix_world@Vector(c)for c in ob.bound_box])
        if outside(points):continue
        keep.append(ob)
    # Unlink collections in memory before evaluation. Camera transforms and object data stay native.
    for col in list(s.collection.children):s.collection.children.unlink(col)
    for o in list(s.collection.objects):s.collection.objects.unlink(o)
    for x in [cam,*props]:s.collection.objects.link(x)
    s.camera=cam;s.view_layers[0].update()
    cut=confine_preview(s,[k])
    for o in keep:
        if o.name not in s.collection.objects:s.collection.objects.link(o)
    s.view_layers[0].update()
    assert s.camera and s.camera==cam
    # Scene clips are in process only. Reclaim the detached high-detail geometry before CPU BVH builds.
    bpy.data.orphans_purge(do_recursive=True)
    s.view_layers[0].update()
    return dict(bounds=box,kept=len(keep),sources=len(props),point_window=cut)
def take(k,w,spp,tag):
    t=time.time();ref=digest(MASTER);bpy.ops.wm.open_mainfile(filepath=str(MASTER),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    if 'nursery'in sys.argv:
        import mondo_native172 as mono
        lib=next(b for b in bpy.data.libraries if Path(bpy.path.abspath(b.filepath)).name=='马岗堂南庭麦冬.blend')
        lib.filepath=str(mono.ASSET);lib.reload();s.view_layers[0].update()
        mono.verify(s)
    if 'mondo_pilot'in sys.argv:
        import mondo_native172 as mondo
        if not s.collection.children.get(mondo.BANK):mondo.install(s)
    cam,r=view(s,k);s.view_layers[0].update()
    m0=np.asarray(cam.matrix_world).copy()
    cut=limited(s,cam,r,k);assert np.max(abs(np.asarray(s.camera.matrix_world)-m0))<.0001
    matched='photo_light' in sys.argv
    if matched:
        s['取景 · 曝光补偿']=1.46
        s['照明 · 日间地方时']=11.65
    solar=sky17.look(s,0,.53 if matched else .22)
    s.render.engine='CYCLES';s.cycles.device='CPU'
    s.render.threads_mode='FIXED';s.render.threads=7
    s.cycles.samples=spp;s.cycles.use_denoising=True;s.cycles.max_bounces=7
    s.cycles.diffuse_bounces=4;s.cycles.glossy_bounces=4;s.cycles.transparent_max_bounces=8;s.cycles.transmission_bounces=7
    s.cycles.sample_clamp_indirect=7.;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.041
    if matched:
        s.cycles.use_denoising='raw_detail' not in sys.argv
        s.cycles.adaptive_threshold=.017
        s.cycles.adaptive_min_samples=min(28,spp)
        s.cycles.pixel_filter_type='BLACKMAN_HARRIS'
        s.cycles.filter_width=1.05
        if 'raw_detail'not in sys.argv:
            s.cycles.denoising_prefilter='NONE'
            s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    s.render.film_transparent=False;s.render.use_persistent_data=False
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.render.resolution_x=w;s.render.resolution_y=round(w*(.75 if k in ['T346','T340','T338','F273','F338low','F338foot'] else 870/1704 if k=='M03' else .626));s.render.resolution_percentage=100
    FIELD.mkdir(parents=True,exist_ok=True)
    output=FIELD/(k+'_'+tag+'.png')
    s.render.filepath=str(output)
    print('ready',k,solar,len(s.objects),cut,mem(),flush=True)
    assert min(mem())>1.95
    bpy.ops.render.render(write_still=True)
    write(output.with_suffix('.json'),dict(input_sha=ref,camera=m0,lens=s.camera.data.lens,world=s.world.name,daylight=solar,
        samples=spp,resolution=[s.render.resolution_x,s.render.resolution_y],image=digest(output),tag=k,cut=cut,
        ev=float(s.view_settings.exposure),ev_compensation=s.get('取景 · 曝光补偿'),solar_hour=s.get('照明 · 日间地方时'),
        matched_photo=matched,denoised=s.cycles.use_denoising,filter=s.cycles.filter_width,
        note='从完整保存总图禁脚本重开。仅在内存限制远景与点实例范围，保持相机、公共地表、草层、室内外、原生日照与世界坐标，不作照片合成。',elapsed=time.time()-t))
    print('saved',output.name,round(time.time()-t),mem(),flush=True)
if __name__=='__main__':
    k,w,n,tag=sys.argv[sys.argv.index('--')+1:][:4];take(k,int(w),int(n),tag)
