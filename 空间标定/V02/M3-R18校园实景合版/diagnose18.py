import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base18 import *
s=op(R18LIB/'英东运动场.blend')
for c in bpy.data.collections:print(c.name,len(c.objects),c.hide_render,c.hide_viewport)
for o in s.objects:
 if o.name.startswith('YD.Palm'):
    v=np.empty((len(o.data.vertices),3),'f');o.data.vertices.foreach_get('co',v.ravel())
    print(o.name,o.hide_render,o.visible_camera, [c.name for c in o.users_collection],v.min(0),v.max(0),o.location[:],o.matrix_world.translation[:])
print('track',[(m.name,m.diffuse_color[:3])for m in bpy.data.materials if 'Palm'in m.name][:2])
