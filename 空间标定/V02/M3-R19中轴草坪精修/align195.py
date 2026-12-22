"""Keep the frozen outside openings. Only move the colliding interior partitions and their fittings."""
import bpy,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center195 import *
from probe19 import xyz,key,Vector,note
from views195 import views
def translate(o,n,which,offset):
    p=frames[n].inv(xyz(o))
    pick=which(p)
    assert np.any(pick),o.name
    m=o.data
    ix=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',ix)
    start=np.empty(len(m.polygons),'i');m.polygons.foreach_get('loop_start',start)
    signs=pick[ix]
    assert not np.any(np.minimum.reduceat(signs,start)!=np.maximum.reduceat(signs,start)),key(o)
    p[pick]+=offset
    p[:,:2]=p[:,:2]@frames[n].T+frames[n].o
    inv=np.linalg.inv(np.array(o.matrix_world))
    p=p@inv[:3,:3].T+inv[:3,3];m.vertices.foreach_set('co',p.astype('f').ravel());m.update()
    return int(pick.sum())
def run(s):
    all_objects={key(o):o for o in s.objects};out=[]
    def move(code,n,test,vec):
        o=all_objects[code];qty=translate(o,n,test,vec)
        o['r195_partition']=True
        out.append(dict(mesh=code,vertices=qty,local_translation_m=vec))
    for k in ['L1','L2']:
        for tail in ['翼间墙1','室门1']:
            move('R194/091/'+k+tail,91,lambda v:v[:,0]>5.73,[-.489,0,0])
        # Thin corridor partitions are built into a single collection of disconnected solids.
        move('R194/089/'+k+' · 廊墙-1',89,lambda v:(abs(v[:,0]+2.07)<.07)&(v[:,1]<-1.686),[.16,0,0])
    move('R195/091/会场展板与插座',91,lambda v:v[:,0]>6.3,[-.489,0,0])
    for key0 in ['R195/124/入口广场']:
        move(key0,124,lambda v:v[:,0]>0,[0,0,.0026])
    rows=views();cam=next(o for o in s.objects if o.get('r193_shot')=='31b')
    p,q=rows['31b'][2:4];cam.location=p;cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    wr('全部相机',rows);wr('窗内墙定位修正',out)
    s.view_layers[0].update()
if __name__=='__main__':
    original=sha(delivery)
    s=openfile(delivery);run(s);save(W/'refined.blend')
    note('saved',original,sha(W/'refined.blend'))
