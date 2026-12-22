from pathlib import Path
import sys,bpy,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views195 import *
from shoot193 import trim,Vector,Surface,note
from base19 import openfile
def setup(s,w,n):
 cam=s.camera;cam.data.type='PERSP';cam.data.clip_end=1150;cam.data.clip_start=.044
 s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=int(n);s.cycles.use_denoising=True
 s.cycles.max_bounces=6;s.cycles.diffuse_bounces=3;s.cycles.glossy_bounces=2;s.cycles.transparent_max_bounces=9;s.cycles.transmission_bounces=5;s.cycles.sample_clamp_indirect=5.
 s.render.threads_mode='FIXED';s.render.threads=10;s.render.use_persistent_data=True
 s.render.resolution_x=int(w);s.render.resolution_y=round(int(w)*.625);s.render.resolution_percentage=100
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
 s.render.use_compositing=False
 return cam
def crop(s,shots):
 if all(r[0][:2]=='31' for r in shots):
    ii={i for k,i,*r in newshots if k in [q[0]for q in shots]}
    from probe19 import bounds,groups
    g=groups(s);drop=[]
    for o in s.objects:
        if o==s.camera:continue
        if o.type=='CAMERA' or o.type=='EMPTY':drop.append(o);continue
        if o.type=='LIGHT':continue
        if o.type!='MESH':continue
        if pid(o) in ii or o.get('r195_unit') in ii:continue
        if '地表与附属'in g.get(o,'')and '道路'in o.name:continue
        drop.append(o)
    bpy.data.batch_remove(ids=drop)
    import base19;base19.gc()
 else:
    groups0={x[0][:2]for x in shots}
    for k,n,*r in newshots:
        if k in [q[0]for q in shots]:groups0.add({80:'10',81:'07',124:'10',115:'11',91:'11',89:'11'}[n])
    trim(s,groups0,shots)
def shoot(s,stage,shots,w,n,sig):
 out=R/'照片'/stage
 if 'pilot' in stage:out=W/stage
 out.mkdir(exist_ok=True,parents=True)
 crop(s,shots);cam=setup(s,w,n)
 for k,title,p,q,f,kind in shots:
    if k.startswith('31'):ev=1.355
    else:ev=.34+{'10e':1.11,'10f':.98,'11f':1.55,'11h':1.03,'11c':1.17,'07f':.82,'32c':1.04,'32d':1.441}.get(k,.88)
    cam.location=p;cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler();cam.data.lens=f
    s.view_layers[0].update();path=out/(k+'.png');s.render.filepath=str(path);s.view_settings.exposure=ev
    note('start',k)
    bpy.ops.render.render(write_still=True)
    dump(path.with_suffix('.json'),dict(title=title,camera=np.array(cam.matrix_world),lens=f,source=sig,ev=ev,stage=stage,kind=kind,width=w,samples=n,hash=sha(path)))
    note('ok',k)
if __name__=='__main__':
 stage,w,n,*codes=sys.argv[sys.argv.index('--')+1:]
 p=baseline if stage=='before' else delivery
 s=openfile(p)
 shoot(s,stage,[views()[k]for k in codes],w,n,sha(p))
