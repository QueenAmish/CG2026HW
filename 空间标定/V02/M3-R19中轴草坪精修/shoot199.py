import sys,numpy as np,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views199 import *
from shoot193 import trim
from shoot195 import setup
def capture(s,tag,w,samples,keys,digest):
 rows=[stations()[k]for k in keys]
 folder=I9/tag if tag in ('原版','新版')else T9/tag
 folder.mkdir(parents=True,exist_ok=True)
 trim(s,set(q['zone']for q in rows),[[q[t]for t in ('id','name','eye','aim','mm')]+['eye']for q in rows])
 cam=setup(s,w,samples);s.render.resolution_y=round(w*2/3)
 for r in rows:
    point(cam,r);s.view_settings.exposure=r['ev'];s.view_layers[0].update()
    f=folder/(r['id']+'.png');s.render.filepath=str(f);note(tag,r['id'])
    bpy.ops.render.render(write_still=True)
    dump(f.with_suffix('.json'),dict(r,stage=tag,width=w,samples=samples,sha=digest,hash=sha(f),matrix=np.array(cam.matrix_world)))
if __name__=='__main__':
 stage,w,n,*keys=sys.argv[sys.argv.index('--')+1:]
 src=M8 if stage=='pre'else M9
 sig=sha(src)
 if src==M8:assert sig==s198
 capture(openfile(src),'原版' if src==M8 else '新版',int(w),int(n),keys,sig)
