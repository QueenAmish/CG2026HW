import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))

from sector27 import *
if sys.argv[-1]=='res':
 q=next((SCHOOLS/'批次30').glob('000133*'))
 s=op(q/'scene.blend')
 s.view_layers[0].update()
 print([(c.name,len(c.all_objects))for c in bpy.data.collections][:15])
 for o in s.objects:
    if o.type!='MESH':continue
    k=str(cid(o))
    if not any(w in k.lower() for w in ['site','ground','terrain','step','stairs','grade','garden','approach','exterior','walk','patch','base.','path']):continue
    v=xyz(o)
    print(k,len(v),v.min(0),v.max(0),[m.name for m in o.data.materials][:5])
    if 'patch' in k or 'site' in k:
        m=o.data;m.calc_loop_triangles()
        f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
        mi=np.empty(len(f),'i');m.loop_triangles.foreach_get('material_index',mi)
        np.savez_compressed(TEMP/('east'+k.replace('/','_')+'.npz'),t=v[f],mi=mi)
else:
 s=op(PREV/'装配'/'原位体量与屋面.blend');s.view_layers[0].update()
 for code in focus:
    o=next(o for o in s.objects if str(cid(o))=='SYSU/R172/'+code+'/body')
    print('vol',code,o.users_collection[0].name,o.data.users,len(o.data.polygons),[m.name for m in o.data.materials])
    if code=='000181':
       print('keys',list(o.keys()),o.matrix_world)
       for m in o.data.materials:print('mat',m.name,tuple(m.diffuse_color),[n.name for n in m.node_tree.nodes][:10]if m.use_nodes else '')
