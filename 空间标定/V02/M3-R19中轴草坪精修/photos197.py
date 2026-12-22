from pathlib import Path
import bpy,numpy as np,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from views197 import *
from shoot195 import setup
from shoot193 import trim
from base19 import openfile
def run():
 import time
 while (tmp197/'intermission').exists():time.sleep(3)
 stage,w,n,*ks=sys.argv[sys.argv.index('--')+1:];w=int(w)
 path=target196 if stage in ('prior','clay')else target197 if stage in ('final','neutral')else tmp197/'test.blend'
 s=openfile(path);a=views197();vs=[a[k]for k in ks];dest=shots197/stage if stage in ('prior','final','clay','neutral')else tmp197/stage
 dest.mkdir(exist_ok=True,parents=True)
 if stage in ('final','neutral'):
    obs={o.get('r193_shot'):o for o in s.objects if o.type=='CAMERA'}
    assert all(np.max(np.abs(np.array(obs[q['id']].location)-q['eye']))<.00002 for q in vs)
 trim(s,set(q['zone']for q in vs),[[q[k]for k in ('id','name','eye','aim','mm')]+['eye']for q in vs],stage in ('clay','neutral'))
 cam=setup(s,w,n);s.render.resolution_y=round(w*2/3)
 if stage in ('clay','neutral'):
    m=bpy.data.materials.new('中性核对');m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs[0].default_value=(.54,.54,.54,1);b.inputs['Roughness'].default_value=.81;s.view_layers[0].material_override=m
    s.cycles.max_bounces=3
 sig=sha(path) if stage not in ('pilot','trial') else 'unsaved'
 for q in vs:
    point(cam,q);s.view_settings.exposure=.79 if stage in ('clay','neutral')else q['ev'];s.view_layers[0].update()
    f=dest/(q['id']+'.png');s.render.filepath=str(f);note(stage,q['id'])
    bpy.ops.render.render(write_still=True)
    dump(f.with_suffix('.json'),dict(q,stage=stage,width=w,samples=int(n),sha=sig,hash=sha(f),matrix=np.array(cam.matrix_world)))
if __name__=='__main__':run()
