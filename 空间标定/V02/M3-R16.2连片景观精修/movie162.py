"""Full-geometry route render. Only the in-memory render copy is streamed by path sector."""
import sys,bpy,numpy as np,math,time,argparse
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
import cinema162 as track
from budget16 import memory
def release(s,camera,cs):
    P=np.array([x[:3] for x in cs],float)
    yaw=np.radians([x[3] for x in cs])
    keys=[];pos=[];sizes=[];roles=[];prim=[]
    for o in s.objects:
        if o.type not in ('CURVE','MESH','SURFACE','FONT','LIGHT','VOLUME'):continue
        if o.type=='LIGHT':
            if o.data.type=='SUN':continue
            p=o.matrix_world.translation;r=1.
        else:
            a=o.matrix_world@Vector(o.bound_box[0]);b=o.matrix_world@Vector(o.bound_box[6])
            p=(a+b)*.5;r=(a-b).length*.5
        keys.append(o);pos.append(p);sizes.append(r);roles.append(o.get('role',''))
        prim.append(o.type=='MESH' and not o.data.polygons)
    X=np.array(pos);r=np.array(sizes)
    mindist=np.full(len(keys),10000.)
    kept=np.zeros(len(keys),bool)
    guard=np.where(prim,14.,10.)
    for p,a,v in zip(P,yaw,cs):
        delta=X-p
        distance=np.linalg.norm(delta,axis=1)-r
        mindist=np.minimum(mindist,distance)
        depth=math.sin(a)*delta[:,0]+math.cos(a)*delta[:,1]
        horizontal=np.abs(math.cos(a)*delta[:,0]-math.sin(a)*delta[:,1])
        tanx=18/v[5]
        keep=((depth>-(r+guard))&(horizontal<depth*tanx+1.34*(r+guard))) | (mindist<26.)
        kept|=keep
    drop=[];tri=0
    for i,o in enumerate(keys):
        k=key(o);d=mindist[i];role=roles[i]
        keep=bool(kept[i]);pid=str(o.get("part_id",""))
        if o.type=="LIGHT" and (d>26. or o.data.energy<1.e-5):keep=False
        if role in ('furniture','equipment','sculpture','ceiling','room_label') and d>(27. if pid.endswith('000011') else 23.):keep=False
        if d>92. and r[i]<3.5 and not prim[i] and role not in ('woody_geometry','crown'):keep=False
        if d>235. and r[i]<13.:keep=False
        if d>44. and prim[i] and (k.startswith(("R162/SOIL/","R152/TURF/","R16/PLANTING/TURF/","R13/TURF/"))):keep=False
        if k.startswith(('CAMPUS/R07/NORTH/','R162/DISTANCE/')):keep=bool(kept[i])
        if o.hide_render:keep=False
        if not keep:drop.append(o)
        elif o.type=="MESH":tri+=len(o.data.polygons)
    parents=set(o.parent for o in s.objects if o.parent)
    for p in parents.intersection(drop):p.hide_render=True
    bpy.data.batch_remove(ids=list(set(drop)-parents));bpy.data.orphans_purge(do_recursive=True)
    s.view_layers[0].update();memory()
    print("route resident",len(s.objects),"polys",tri,'materials',len(bpy.data.materials),flush=True)
    return {"culled":len(drop),"polys":tri,"sector_views":len(cs)}
def raster(s,ray=False,spp=4):
    s.render.engine='BLENDER_EEVEE'
    ee=s.eevee;ee.taa_render_samples=spp;ee.use_raytracing=ray
    ee.gi_diffuse_bounces=3;ee.shadow_pool_size='1024';ee.indirect_light_intensity=.141
    ee.shadow_resolution_scale=.74;ee.shadow_step_count=4;ee.shadow_ray_count=1
    for o in s.objects:
        if o.type!='LIGHT':continue
        a=o.data
        if a.type=='SUN':
            a.angle=.0106;a.shadow_filter_radius=1.35;a.shadow_maximum_resolution=.013
        else:
            a.shadow_maximum_resolution=.061
            if a.energy<.01 or a.type=='AREA' and a.energy<22.:a.use_shadow=False
        a.use_shadow_jitter=False
    ee.fast_gi_method='AMBIENT_OCCLUSION_ONLY';ee.fast_gi_resolution='2'
    ee.fast_gi_distance=3.3;ee.fast_gi_step_count=7;ee.fast_gi_ray_count=3
    ee.fast_gi_quality=.42;ee.fast_gi_thickness_near=.38
    ee.clamp_surface_indirect=1.5;ee.clamp_surface_direct=36.
    s.render.use_persistent_data=True
    s.render.use_motion_blur=False
    s.view_settings.exposure=.20
    s.render.image_settings.file_format="JPEG";s.render.image_settings.quality=98
    s.render.resolution_percentage=100
    if ray:
        rt=ee.ray_tracing_options;rt.resolution_scale='2';rt.trace_max_roughness=.49;rt.screen_trace_quality=.32
        rt.screen_trace_thickness=.24
        rt.use_denoise=True
    memory()
def planar(s):
    water=next(o for o in s.objects if key(o)=='R15/CONTEXT/NORTH-LAKE')
    mat=water.material_slots[0].material
    print("film optical",mat.name,flush=True)
    rt=s.eevee.ray_tracing_options;rt.resolution_scale='4';rt.screen_trace_quality=.174
    rt.trace_max_roughness=.34
    data=bpy.data.lightprobes.new("R16.2 北湖镜面采样",'PLANE');data.influence_distance=.42;data.clip_start=.02
    probe=bpy.data.objects.new("R16.2 北湖平面反射",data);s.collection.objects.link(probe)
    probe.location=(156.,557.,2.53489);probe.scale=(24.,82.,1.);probe.rotation_euler[2]=-.198
    # EEVEE does not have Cycles' path length through the closed absorbing water volume.
    # Use a low-energy shallow substrate term below the Fresnel reflection in the movie copy.
    t=mat.node_tree
    b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs["Transmission Weight"].default_value=.0
    b.inputs["Base Color"].default_value=(.019,.057,.031,1.)
    b.inputs["Specular IOR Level"].default_value=.48
    out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
    for link in list(out.inputs["Volume"].links):t.links.remove(link)
    t.links.new(b.outputs[0],out.inputs['Surface'])
    s.view_layers[0].update()
def draw(s,cam,f,p,width,out):
    start=time.monotonic()
    s.frame_set(int(f))
    track.update(cam,p)
    s.render.resolution_x=width;s.render.resolution_y=int(width*9/16)
    s.render.filepath=str(out)
    s.view_layers[0].update()
    print("start",f,width,flush=True)
    bpy.ops.render.render(write_still=True)
    seconds=time.monotonic()-start
    print("written",f,width,"s",round(seconds,3),out.stat().st_size,flush=True)
    return dict(file=out.name,frame=f,width=width,s=seconds,hash=digest(out))
def run():
    parser=argparse.ArgumentParser();parser.add_argument('--master',default='样板初稿')
    parser.add_argument('--spp',type=int,default=3);parser.add_argument('--tag',default="初片")
    parser.add_argument('--rate',default='440:1152,445:1920,450:3840,460:3840,464:2560')
    parser.add_argument('--rt',action='store_true')
    opt=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    which=OUT if opt.master=='final' else WORK/(opt.master+'.blend')
    bpy.context.preferences.edit.use_global_undo=False
    bpy.ops.wm.open_mainfile(filepath=str(which),load_ui=False,use_scripts=False)
    s=bpy.context.scene;path=read(track.TRACK)['points']
    tests=[tuple(map(int,q.split(':'))) for q in opt.rate.split(',')]
    d=WORK/('影片校准_'+opt.tag);d.mkdir(exist_ok=True)
    camera=track.camera(s);track.update(camera,path[tests[0][0]-1]);s.view_layers[0].update()
    keep=release(s,camera,[path[i-1] for i,j in tests])
    raster(s,opt.rt,opt.spp)
    if opt.rt and tests[-1][0]>1210:planar(s)
    result={"name":which.name,"engine":s.render.engine,"spp":opt.spp,"rt":opt.rt,"keep":keep,"views":[]}
    for i,width in tests:
        out=d/('%04d.jpg'%i)
        result['views'].append(draw(s,camera,i,path[i-1],width,out))
        write(d/'耗时.json',result)
if __name__=='__main__':run()
