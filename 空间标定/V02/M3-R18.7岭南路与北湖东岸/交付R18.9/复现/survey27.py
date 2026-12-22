import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sector27 import *
from mathutils import Vector
from verify23 import bvh
s=op(SOURCES[0]);s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
ground=[];points=[];objects=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render:continue
 k=str(cid(o));lib='local'if not o.library else Path(bpy.path.abspath(o.library.filepath)).name
 if not len(o.data.polygons) and len(o.data.vertices):
    v=xyz(o);near=(v[:,0]<-231)|((v[:,0]>288)&(v[:,0]<588))
    if near.any():points.append(dict(k=k,name=o.name,lib=lib,role=o.get('r17_garden_role'),cols=[t.name for t in o.data.attributes],i=np.flatnonzero(near).tolist(),v=v[near]))
    continue
 native=k.startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE','R182/FLAGS','R18/NETWORK/','CAMPUS/R05','R187/ENTRY','CAMPUS/R17/EXTRA'))
 if not native and not k.startswith(('R17/AMENITY','SYSU/R172/','R182/STREET','R184/EDGE','R17/SPORT','YD.','R17/DISPLAY/')):continue
 b=np.array([o.matrix_world@Vector(p)for p in o.bound_box]);lo=b.min(0);hi=b.max(0)
 if (lo[0]>-213 or lo[1]>81) and (hi[0]<280 or lo[0]>610):continue
 rec=dict(k=k,lo=lo,hi=hi,lib=lib,name=o.name,polys=len(o.data.polygons))
 if k.startswith('SYSU/R172/')and k.endswith('/body') and k.split('/')[2]in [*focus,'000103']:
    rec['slots']=[m.name for m in o.data.materials];rec['col']=[c.name for c in o.users_collection]
    me=o.data;ix=np.empty(len(me.polygons),'i');me.polygons.foreach_get('material_index',ix)
    np.savez_compressed(TEMP/('body'+k.split('/')[2]+'.npz'),v=xyz(o),mi=ix)
 if native:
    ob=o.evaluated_get(dg);m=ob.data
    if not m or not m.polygons:continue
    m.calc_loop_triangles();v=xyz(ob);f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel())
    t=v[f];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]
    x,y,z=t.mean(1).T
    sel=((x<-213)&(y<88)|(x>294)&(x<583)&(y>-350)&(y<475))&(abs(n)>1e-7)
    if not sel.any():continue
    mi=np.empty(len(t),'i');m.loop_triangles.foreach_get('material_index',mi)
    rec['slots']=[u.name for u in m.materials];rec['file']='surf%d.npz'%len(ground)
    np.savez_compressed(TEMP/rec['file'],t=t[sel].astype('f'),mi=mi[sel])
    ground.append(rec)
 else:objects.append(rec)
write(TEMP/'base.json.gz',dict(ground=ground,objects=objects,points=points))
print(len(ground),len(objects),len(points),flush=True)
