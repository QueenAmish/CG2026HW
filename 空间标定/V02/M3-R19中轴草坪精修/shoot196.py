from pathlib import Path
import sys,numpy as np,bpy,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views196 import *
from shoot195 import setup
from shoot193 import trim
from mathutils import Vector
from base19 import openfile,note
def render():
 stage,w,samples,*names=sys.argv[sys.argv.index('--')+1:]
 path=prior195 if stage=='before'else target196
 s=openfile(path);frames=spots()
 out=root196/'机位'/stage;out.mkdir(exist_ok=True,parents=True)
 selected=[frames[k]for k in names];rows=[[d[t]for t in ['id','name','eye','aim','mm','kind']] for d in selected]
 which={81:'07',80:'10',124:'10',89:'11',91:'11',115:'11',0:'13'}
 trim(s,set(which[q['unit']]for q in selected),rows)
 cam=setup(s,int(w),int(samples));s.render.resolution_y=int(w)*3//4
 digest=sha(path)
 for q in selected:
    p=Vector(q['eye']);a=Vector(q['aim']);cam.location=p
    # Use a lens shift to bring the eaves into view without excessively converging the wall edges.
    angle=np.arctan2(a.z-p.z,(a-p).xy.length);part=0.64 if q['id']not in ('30b','35b','27d','27b') else .80
    d=Vector((a.x-p.x,a.y-p.y,(a-p).xy.length*np.tan(angle*part)))
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler();cam.data.lens=q['mm']
    cam.data.shift_y=float(np.tan(angle*(1-part))*q['mm']/36);cam.data.shift_x=0.
    s.view_settings.exposure=q['ev'];s.view_layers[0].update()
    f=out/(q['id']+'.png');s.render.filepath=str(f);note('start',q['id'])
    bpy.ops.render.render(write_still=True)
    meta=dict(q,hash=sha(f),source=digest,matrix=np.array(cam.matrix_world),shift_y=cam.data.shift_y,width=w,samples=samples,stage=stage)
    if stage=='after':
        diff={'50a':.82,'30a':.93,'35a':.88,'35d':.84,'30b':.48,'27a':1.11,'27b':.2,'27e':.91,'27g':.16,'79a':.12,'79b':.12,'79c':.2,'36a':1.19}.get(q['id'],.59)
        dest=root196/'机位/light'/f.name;dest.parent.mkdir(exist_ok=True)
        initial=s.view_settings.exposure;s.view_settings.exposure=initial+diff
        bpy.data.images['Render Result'].save_render(str(dest),scene=s)
        s.view_settings.exposure=initial;meta.update(light_ev=diff,light_sha=sha(dest))
    dump(f.with_suffix('.json'),meta)
    note('ok',q['id'])
if __name__=='__main__':render()
