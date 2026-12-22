"""Small still inspections from identical cameras and active, signed .blend libraries.
The full-world scenes are separately reopened by verify17. This helper drops distant
geometry from a temporary memory copy to bound BVH and lighting work; no files are overwritten.
"""
import bpy,sys,time,json,math,numpy as np
from mathutils import Vector
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from director17 import *
from preview_north_landmarks_r17 import confine_preview,CAMPUS_VIEW_WINDOWS
from north_eyes17 import survey_views
from metrics17 import mem
from old_rim17 import audit_rim
OUTDIR=VIS/'片区站位'
def shotlist():
    a=sensors()
    a.update({k:{**w,'group':'north_lakes'}for k,w in survey_views().items()})
    return a
def camera(s,k,q):
    f=filename(q['group'])
    if not f.exists() or k not in read(RUNTIME/(q['group']+'.json'))['views']:
        return cam(s,k,q)
    with bpy.data.libraries.load(str(f),link=False)as(a,d):
        ids=[o for o in a.objects if o.startswith(k+'_')]
        assert len(ids)==1,(k,ids)
        d.objects=ids
    ob=d.objects[0];s.collection.objects.link(ob);s.camera=ob;s.view_layers[0].update()
    assert (ob.matrix_world.translation-Vector(q['eye'])).length<.001
    return ob
def zone_source():
    return {r['part_id'][-6:]:r for r in read(INDEX)['detailed']}
def select(q,k):
    direction=Vector(q['aim'])-Vector(q['eye'])
    direction.z=0.
    if direction.length<.1:direction=Vector((0.,1.,0.))
    direction.normalize();forward=np.array(direction[:2]);right=forward[::-1]*np.array([1.,-1.])
    start=np.array(q['eye'][:2]);m=zone_source();angle=18./q['lens']
    max_dist=172. if not q.get('ortho') else float(q['ortho'])
    limits={
        'L02':(48.,200.,290.,422.),'L01':(43.,194.,240.,356.),'F01':(31.,426.,350.,860.),
        'E07':(411.,-193.,683.,61.),'W03':(-617.,-474.,-350.,-294.),
        'N05':(179.,294.,483.,507.),'N04':(212.,280.,525.,519.),'N14':(87.,404.,264.,532.)}
    c=start+forward*max_dist*.41;da=np.abs(forward)*max_dist*.75+np.abs(right)*max(72.,max_dist*angle)
    box=limits.get(k,(*(c-da),*(c+da)))
    chosen={}
    for b,item in m.items():
        e=np.asarray(read(R09/'装配记录'/(b+'.json'))['bounds_xyz'])
        lo,hi=e[0,:2],e[1,:2];mid=(hi+lo)/2
        near=np.linalg.norm(start-np.clip(start,lo,hi));rad=np.linalg.norm(hi-lo)/2
        depth=(mid-start)@forward;off=abs((mid-start)@right)
        view=near<22 or ((depth+rad)>-3 and depth-rad<max_dist and off<max(depth,0.)*angle+rad+16.)
        if ((lo[0]<box[2]and hi[0]>box[0]and lo[1]<box[3]and hi[1]>box[1])and(view or q.get('ortho')))or b in q.get('interior',[]):
            chosen[b]=b in q.get('interior',[]) or near<11.
    assert box[0]<=start[0]<=box[2] and box[1]<=start[1]<=box[3] and chosen,(k,box,start)
    return box,chosen
def stage(k,day=0,cloud=.139,white=False):
    q=shotlist()[k];borders,chosen=select(q,k)
    use=LAND
    issued=read(RUNTIME/(q['group']+'.json'))
    assert issued['source']==digest(LAND)
    bpy.ops.wm.open_mainfile(filepath=str(use),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    c=camera(s,k,q)
    CAMPUS_VIEW_WINDOWS[k]=borders
    cut=confine_preview(s,[k])
    # The same weather, meter scale and public objects as the checked master.
    sky17.install(s)
    import_groups(s,SKY,[GROUP],world=True);sky17.exposure(s)
    import_groups(s,ASSET,[CONTAINER])
    inner=[]
    for b,include in chosen.items():
        asset=CACHE/(b+'.blend')
        assert digest(asset)==issued['inputs'][b]
        inner_used=include and b in issued['interiors']
        import_groups(s,asset,['R17_Out_'+b]+(['R17_In_'+b]if inner_used else []))
        if inner_used:inner.append(b)
    s.camera=c;s.view_layers[0].update()
    if inner:
        s[indoor17.CAMERA_SWITCH]=1;indoor17.apply(s,inner)
    sky17.look(s,day,cloud)
    s.render.engine='BLENDER_WORKBENCH'if white else'CYCLES'
    s.render.threads_mode='FIXED';s.render.threads=11
    if white:
        s.view_settings.view_transform='Standard';s.view_settings.look='None'
        s.display.render_aa='5';st=s.display.shading
        st.color_type='MATERIAL';st.show_cavity=True;st.cavity_type='BOTH';st.light='STUDIO';st.studio_light='outdoor.sl';st.show_specular_highlight=False
    else:
        s.cycles.device='CPU'
        s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.055
        s.cycles.max_bounces=5;s.cycles.transparent_max_bounces=5;s.cycles.transmission_bounces=4;s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=3
        s.cycles.sample_clamp_indirect=7.
        if hasattr(s.cycles,'use_camera_cull'):
            s.cycles.use_camera_cull=True;s.cycles.camera_cull_margin=.23
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.render.film_transparent=False;s.render.resolution_percentage=100
    s.render.use_persistent_data=False
    record=dict(key=k,stage=day,cloud=cloud,base=issued['sha256'],source=issued['source'],kind='same library still diagnostic',eye=q['eye'],lens=q['lens'],group=q['group'],
        saved_camera=k in issued['views'],region_xy=borders,active_exteriors=list(chosen),active_interiors=inner,garden_crop=cut,
        dependencies_note='只裁掉范围外模型和代理点，不移动任何建筑或树木。曝光和太阳取分区共用参数。')
    return s,record
def take(k,w=800,samples=10,period=0,name='检查',cloud=.139):
    OUTDIR.mkdir(exist_ok=True,parents=True)
    start=time.monotonic()
    print('precheck',k,mem(),flush=True)
    s,r=stage(k,period,cloud,samples==0)
    s.render.resolution_x=w;s.render.resolution_y=round(w*(2/3 if k=='F01' else .625))
    s.cycles.samples=max(1,samples)
    f=OUTDIR/(k+'_'+name+'.png')
    r.update(width=w,samples=samples,available=mem(),file=f.name)
    print('frame test',r,flush=True)
    if min(mem())<2.0:raise MemoryError('Insufficient margin for the still check')
    s.render.filepath=str(f);bpy.ops.render.render(write_still=True)
    r.update(sha256=digest(f),duration_s=time.monotonic()-start,after_mem=mem())
    write(f.with_suffix('.json'),r)
    print('status',f.name,round(r['duration_s'],2),mem(),flush=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    take(args[0],int(args[1]),int(args[2]),int(args[3]),args[4],float(args[5])if len(args)>5 else .139)
