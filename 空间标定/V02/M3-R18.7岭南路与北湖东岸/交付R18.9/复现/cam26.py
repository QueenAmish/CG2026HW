import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views25 import *
from frame26 import *
PRE=PICS;WORK=DATA
from regions23 import ANGLES
from mathutils import Vector
import eyelevel172 as e
import time
e.EXTRA.update(CAM);e.EXTRA.update(CAM26)
def shooting(key,tag,w,samples):
 t=time.time();p=ENTRY[0] if tag=='原版' else MAIN8
 s=op(p);s.view_layers[0].update()
 assert len(bpy.data.libraries)==(131 if tag=="原版"else (136 if s.get("r189_tennis") else 135 if s.get("r189_market") else 134 if "照明 · 351 商服"in s else 133) if tag=='总图'else 132) and not any(o.is_missing for o in bpy.data.libraries)
 cam,rad=e.view(s,key)
 # Only the in-memory diagnostic field is reduced. Keep the camera intrinsics and reference matrix unchanged.
 if key in ['湖东岸首轮对照','北楼石阶','榕荫与临湖入口','课程楼内望','院内水池','东侧庭路','北门落客区']:rad=min(rad,93.)
 elif key in ['北湖低空','组团屋顶']:rad=min(rad,156.)
 s.view_layers[0].update();matrix=np.array(cam.matrix_world)
 hosts=[o for o in s.objects if cid(o)in ('R171/TURF/DISPERSION','R183/TURF')]
 for o in hosts:o.use_fake_user=True
 cut=e.limited(s,cam,rad,key)
 for q in hosts:
    if q.name not in s.objects:s.collection.objects.link(q)
 s.view_layers[0].update()
 s['取景 · 曝光补偿']=.32
 energy=e.sky17.look(s,0,.22)
 s.render.engine='CYCLES';s.cycles.device='CPU'
 s.render.threads_mode='FIXED';s.render.threads=6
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
