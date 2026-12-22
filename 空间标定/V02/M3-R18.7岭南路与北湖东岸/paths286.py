import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from white286 import folder,model
from sector25 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import check_model
s=op(folder/'model.blend');s.view_layers[0].update()
cat=bpy.data.collections['Campus_Model'];dg=bpy.context.evaluated_depsgraph_get()
sup=check_model.make_tree([o for o in cat.all_objects if o.get('walk_role')in ['support','both']],dg)
v=[];f=[];m=[]
for o in cat.all_objects:
 if o.get('walk_role')not in ['obstacle','both']:continue
 i=len(v);ob=o.evaluated_get(dg)
 v.extend([ob.matrix_world@u.co for u in ob.data.vertices]);f.extend([[j+i for j in t.vertices]for t in ob.data.polygons]);m.extend([cid(o)]*len(ob.data.polygons))
b=BVHTree.FromPolygons(v,f)
errs=[];hit=set()
for r in model['paths']:
 pts=[Vector(q)for q in r['points']]
 for j,p in enumerate(pts):
    z=check_model.point_z_error(sup,p)
    if z is None or z>.03:errs.append((r['id'],j,z))
 for x,y in zip(pts,pts[1:]):
    d=y-x;n=Vector((-d[1],d[0],.0)).normalized()
    for u in (-1,0,1):
        for h in [.64,1.48]:
            a=b.ray_cast(x+n*u*r['clearance_m']+Vector((0,0,h)),d.normalized(),d.length)
            if a[0]:hit.add((r['id'],m[a[2]]))
print('NO SUPPORT',errs[:16],flush=True)
for r in sorted(hit):print('OBSTACLE',r,flush=True)
write(REPORT/'286通行初查.json',dict(no=errs,hits=list(hit)))
