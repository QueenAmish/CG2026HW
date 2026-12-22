from pathlib import Path
import sys,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from touch193 import *
from mathutils import Matrix
s=openfile(prev);mk=bpy.data.materials.new('n');add_paving(s,collections.defaultdict(lambda:mk))
cam=Matrix(rec('pilot/05d.json')['camera']);lens=rec('pilot/05d.json')['lens']
pos=cam.translation;dg=bpy.context.evaluated_depsgraph_get()
trees=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render or not o.data.polygons:continue
 if o.get('r191_role')or o.get('r192_role')or o.get('r19_borrow'):continue
 if not intersects(bounds(o),(109,8,120,20)):continue
 if pid(o) not in (4,None):continue
 m=o.matrix_world.inverted_safe();trees.append([o,BVHTree.FromObject(o,dg),m])
def hits(d,pt=None):
 res=[]
 if pt is None:pt=pos
 for o,tree,m in trees:
    c,normal,i,dist=tree.ray_cast(m@pt,m.to_3x3()@d,10.)
    if c is not None:res.append([float(dist),o.name,int(i),o.data.polygons[i].material_index,[round(v,4)for v in o.matrix_world@c]])
 return sorted(res)
allhits=[]
for x in (217,234,256,278,307,349,392,440):
 for y in range(328,376):
    d=(cam.to_3x3()@Vector(((x+.5-330)*36./660,(206.-y-.5)*36./660,-lens))).normalized()
    allhits.append([x,y,hits(d)[:3]])
dump(cache/'toe-rays.json',allhits)
for i in [4,136,91,96,288,139]:
 note('site',i,[o.name for o,t,m in trees if pid(o)==i][:2])
note('ok')
