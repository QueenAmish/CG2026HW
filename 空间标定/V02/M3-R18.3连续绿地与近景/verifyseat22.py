import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
from mathutils.bvhtree import BVHTree
import runpy
def verify(s):
 data=read(NOTES/'415柱脚回读.json')
 dg=bpy.context.evaluated_depsgraph_get()
 by={str(cid(x)):x for x in s.objects}
 def get(o):
    ev=o.evaluated_get(dg);mesh=ev.data
    v=xyz(ev);mesh.calc_loop_triangles()
    f=np.empty((len(mesh.loop_triangles),3),'i');mesh.loop_triangles.foreach_get('vertices',f.ravel())
    return mesh,v,f
 ob=s.objects['R17_Out_000140_000']
 m,v,f=get(ob)
 ids=np.empty(len(m.polygons),'i');m.attributes['r184_pier_ground'].data.foreach_get('value',ids)
 tri_ids=np.empty(len(f),'i');m.loop_triangles.foreach_get('polygon_index',tri_ids)
 selected=ids[tri_ids]
 unaltered=f[(selected==0)&(v[f][:,:,2].max(1)<15.813)]
 shell=BVHTree.FromPolygons(v.tolist(),unaltered.tolist(),all_triangles=True)
 m2,v2,f2=get(by['CAMPUS/TERRAIN/-1/-2/0'])
 ground=BVHTree.FromPolygons(v2.tolist(),f2.tolist(),all_triangles=True)
 every=[]
 for i,item in enumerate(data['seats']):
    actual=v[np.unique(f[selected==i+1])]
    assert len(actual)==78,item['id']
    front=actual[13:26][::-1]
    assert abs(actual[:,2].max()-15.824)<.00002
    for j,(x,y) in enumerate(item['support']):
        if item['platform']:
            hit=shell.ray_cast((x,y,15.811),(0.,0.,-1.),2.)[0]
        else:
            hit=ground.ray_cast((front[j,0],front[j,1],15.811),(0.,0.,-1.),2.)[0]
        assert hit,item['id']
        delta=hit.z-front[j,2]
        assert .009<delta<.067,(item['id'],delta)
        every.append([item['id'],j,delta,hit.z])
 assert len(every)==416
 write(NOTES/'柱脚与总图支承.json',dict(n=len(every),low=min(q[2]for q in every),high=max(q[2]for q in every),tests=every))
 print('415 checked',len(every),flush=True)
if __name__=='__main__':
 ns=runpy.run_path(str(OUT/'独立复核.py'))
 r=ns['run'](0)
 verify(bpy.context.scene)
 write(OUT/'复核/重开/0.json',r)
