import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sites28 import *
import runpy
s=op(MASTER);s.view_layers[0].update()
d=runpy.run_path(str(RELEASE/'校园巡览.py'));d['register']()
p=bpy.context.window_manager.sysu186
before=s.camera
rows=[]
for index,point,mode in [(0,0,'FOOT'),(7,54,'FOOT'),(13,1,'AIR'),(23,8,'FOOT'),(24,12,'FOOT'),(26,23,'FOOT'),(28,45,'FOOT'),(34,22,'FOOT')]:
 p.route=str(index);p.along=point;p.mode=mode;p.reverse=False
 assert bpy.ops.view3d.sysu186_camera()=={'FINISHED'}
 a=s.camera;v=a.location.copy();title=d['ROADS'][index]['title']
 assert bpy.ops.view3d.sysu186_move(metres=.25)=={'FINISHED'}
 s.view_layers[0].update();dist=(s.camera.location-v).length
 assert s.camera is not None and s.camera.get(d['ID'])and dist>.04,(title,dist)
 rows.append(dict(route=title,start=list(v),mode=mode,step=dist))
 print('view',title,mode,round(dist,3),flush=True)
assert bpy.ops.view3d.sysu186_reset()=={'FINISHED'}
assert s.camera==before and d['tmp'](s)is None
d['unregister']()
write(TALK/'实图巡览面板.json',dict(passed=True,hash=digest(MASTER),samples=rows))
print('main camera restored',flush=True)
