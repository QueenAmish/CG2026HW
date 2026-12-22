"""Read the actual tiny joints that the general floor screen omits. Read the stored face data in world metres."""
import bpy,sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
f=TEMP/'分栋查地/下沉梯回读'
d=read(f/'场地索引.json')
record=next(x for x in d['objects']if x['key']=='CAMPUS/TERRAIN/0/1/0')
assert read(VER/'公共实面与灯位接点保持.json')['before']==d['parent']
assert read(VER/'公共实面与灯位接点保持.json')['now']==digest(SURF)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
with bpy.data.libraries.load(str(SURF),link=True)as(a,w):w.objects=[record['name']]
o=w.objects[0];s.collection.objects.link(o);s.view_layers[0].update()
assert cid(o)==record['key']
v=get_xyz(o);m=o.data;m.calc_loop_triangles();p=v[pull(m.loop_triangles,'vertices','i',3)]
n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
i=(n[:,2]>1.e-10)&(n[:,2]<=2.e-6)&(p[:,:,0].max(1)>58)&(p[:,:,0].min(1)<63)&(p[:,:,1].min(1)<312)&(p[:,:,1].max(1)>307)
points=p[i];idx=pull(m.loop_triangles,'polygon_index','i')[i]
np.savez_compressed(f/'哲生堂南侧极小原面.npz',tri=points,idx=idx)
write(VER/'哲生堂南口小三角回读.json',dict(scene=digest(SURF),mesh=cid(o),tested=len(p),tiny=len(idx),sha=digest(f/'哲生堂南侧极小原面.npz'),
 reason='0.44m筛查忽略投影面积小于百万分之一平方米的面。14处平台中线核点恰落在细分缝上。另从保存文件读取原三角面，不偏移核点。'))
print(len(idx),'extra faces read',flush=True)
