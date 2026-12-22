import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
import seatcheck23
def now():
 src=read(WORK/'original-seat.json.gz')
 tri=dict(np.load(WORK/'original-seat.npz'))
 gs=op(DELIVERY/'装配/英东运动场.blend')
 sets=[]
 for j in range(8,20):
    rec=src['seats'][j];o=gs.objects[rec['name']];g=o.data
    v=xyz(o);g.calc_loop_triangles()
    f=np.empty((len(g.loop_triangles),3),'i');g.loop_triangles.foreach_get('vertices',f.ravel())
    span=np.abs(np.array([rec['lo'],rec['hi']])-[v.min(0),v.max(0)])
    print(rec['name'],np.round(span.max(0),2),flush=True)
    rec['lo']=v.min(0);rec['hi']=v.max(0)
    tri[rec['index']]=v[f]
    sets.append(dict(name=rec['name'],min=v.min(0),max=v.max(0),delta=span))
 src['anchors']=read(WORK/'final-seat.json.gz')['anchors']
 np.savez_compressed(WORK/'direct-seat.npz',**tri)
 write(WORK/'direct-seat.json.gz',src)
 for ext in ('json','npz'):shutil.copyfile(WORK/('final-wood.'+ext),WORK/('direct-wood.'+ext))
 write(QA/'看台原地包围盒.json',sets)
 seatcheck23.check('direct')
if __name__=='__main__':now()
