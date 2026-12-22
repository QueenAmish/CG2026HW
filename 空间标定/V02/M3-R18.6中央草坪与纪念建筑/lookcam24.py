import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from angles24 import *
PRE=PIC;WORK=WD24
from regions23 import ANGLES
from mathutils import Vector
import eyelevel172 as e
import time
e.EXTRA.update({k:tuple(v['angle'])for k,v in read(WD24/'look.json').items()})
def shooting(key,tag,w,samples):
 t=time.time();p=MAIN if tag=='原版' else CAMPUS
 s=op(p);s.view_layers[0].update()
 assert len(bpy.data.libraries)==129 and not any(o.is_missing for o in bpy.data.libraries)
 if key in ('草坪低空','松园路西望') and tag=='更新':
    import runpy
    sys.argv.append('--mounted')
    runpy.run_path(str(ROOT24/'proximity24.py'))
    sys.argv.pop()
 cam,rad=e.view(s,key);s.view_layers[0].update();matrix=np.array(cam.matrix_world)
 code=key[1:]
 target=[o for o in s.objects if str(cid(o)).startswith("SYSU/R172/"+code+"/body") and not o.hide_render]
 print('active model',code,[(o.name,len(o.data.polygons))for o in target],flush=True)
 hosts=[o for o in s.objects if cid(o)in ('R171/TURF/DISPERSION','R183/TURF')]
 for o in hosts:o.use_fake_user=True
 cut=e.limited(s,cam,rad,key)
 for q in hosts:
    if q.name not in s.objects:s.collection.objects.link(q)
 s.view_layers[0].update()
 s['取景 · 曝光补偿']=.32
 energy=e.sky17.look(s,0,.22)
 s.render.engine='CYCLES';s.cycles.device='CPU'
 s.render.threads_mode='FIXED';s.render.threads=10
 s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.max_bounces=6;s.cycles.diffuse_bounces=3
 s.cycles.glossy_bounces=3;s.cycles.transparent_max_bounces=8;s.cycles.transmission_bounces=6
 s.cycles.sample_clamp_indirect=7.;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.043
 s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.render.film_transparent=False;s.render.use_persistent_data=False
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
 s.render.resolution_x=w;s.render.resolution_y=round(w*.625);s.render.resolution_percentage=100
 path=(WORK if tag.startswith('试')else PRE)/(key+'_'+tag+'.png')
 s.render.filepath=str(path)
 print('ready',key,len(s.objects),e.mem(),flush=True);assert min(e.mem())>1.36
 bpy.ops.render.render(write_still=True)
 write(path.with_suffix('.json'),dict(model=p.name,hash=digest(p),camera=matrix,lens=cam.data.lens,samples=samples,resolution=[s.render.resolution_x,s.render.resolution_y],hash_image=digest(path),sun=energy,exposure=s.view_settings.exposure,cut=cut,mode='保存总图同机位日光，内存中有限裁去远景，未作照片合成。'))
 print('saved',key,round(time.time()-t),flush=True)
if __name__=='__main__':
 tag,w,n,*shots=sys.argv[sys.argv.index('--')+1:]
 for k in shots:shooting(k,tag,int(w),int(n))
