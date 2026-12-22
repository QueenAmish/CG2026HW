from pathlib import Path
import sys,bpy,math,numpy as np,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shots194 import *
from shoot193 import trim,Vector,Surface,note
from base19 import *
args=sys.argv[sys.argv.index('--')+1:];stage,w,samples=args[:3]
p=original if stage=='earlier'else job/'tune.blend'if stage=='final'and (job/'tune.blend').exists() else job/'grounded.blend'if stage=='review'and (job/'grounded.blend').exists()else model
rows=cameras();shots=[rows[k]for k in args[3:]]
s=openfile(p);q=here/'巡检照片'/stage;q.mkdir(exist_ok=True,parents=True)
if stage=='draft':q=job/'draft';q.mkdir(exist_ok=True)
viewgroups=set(x[0][:2]for x in shots)
trim(s,viewgroups,shots)
cam=s.camera;cam.data.type='PERSP';cam.data.clip_end=1300;cam.data.clip_start=.06
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=int(samples);s.cycles.use_denoising=True
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.transparent_max_bounces=6;s.cycles.transmission_bounces=4;s.cycles.sample_clamp_indirect=5.
s.render.threads_mode='FIXED';s.render.threads=11;s.render.use_persistent_data=True
s.render.resolution_x=int(w);s.render.resolution_y=round(int(w)*.625);s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.use_compositing=False;s.view_settings.exposure=.34
sig=sha(p)
for k,name,pos,aim,l,mode in shots:
    cam.location=pos;cam.rotation_euler=(Vector(aim)-Vector(pos)).to_track_quat('-Z','Y').to_euler();cam.data.lens=l
    s.view_layers[0].update();path=q/(k+'.png');s.render.filepath=str(path);note('start',k)
    bpy.ops.render.render(write_still=True)
    extra={'11f':1.55,'11k':1.72,'11g':1.54,'11a':1.27,'11b':1.32,'11c':1.17,'11h':1.03,'11i':1.25,'10b':1.45,'10e':1.11,'10f':.98,'04d':1.25,'04e':1.30}.get(k,.82)
    ext=q/(k+'-shade.png')
    ev=s.view_settings.exposure;s.view_settings.exposure=ev+extra
    bpy.data.images['Render Result'].save_render(str(ext),scene=s);s.view_settings.exposure=ev
    dump(path.with_suffix('.json'),dict(name=name,camera=np.array(cam.matrix_world),lens=l,source=sig,exposure=ev,added=extra,stage=stage,mode=mode,width=w,samples=samples,hash=sha(path),shade=sha(ext)))
    note('ok',k)
