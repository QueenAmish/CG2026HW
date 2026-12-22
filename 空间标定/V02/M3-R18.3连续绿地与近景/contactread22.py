import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def run(s):
 obs=[]
 dg=bpy.context.evaluated_depsgraph_get()
 paths=read(NOTES/'接触带.json')['approaches']
 for o in s.objects:
    k=str(cid(o))
    if o.hide_render or o.type!='MESH' or not k.startswith(('CAMPUS/TERRAIN/','R18/NETWORK/','R182/FLAGS/','R184/EDGE/','R184/ROAD/')):continue
    bo=np.array([o.matrix_world@Vector(t)for t in o.bound_box]);lo=bo.min(0);hi=bo.max(0)
    if all(np.any(np.array(t['c'])<lo[:2]-16)or np.any(np.array(t['c'])>hi[:2]+16)for t in paths):continue
    ev=o.evaluated_get(dg);me=ev.data
    if not me or not me.polygons:continue
    me.calc_loop_triangles();v=xyz(ev)
    f=np.empty((len(me.loop_triangles),3),'i');me.loop_triangles.foreach_get('vertices',f.ravel())
    obs.append((k,lo,hi,BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)))
 results=[]
 for a in paths:
    p0=np.array(a['c']);p1=np.array(a['terminal']);axis=(p1-p0)/a['m'];cross=axis[::-1]*[-1.,1.]
    local=[(k,b)for k,l,h,b in obs if (p0>l[:2]-15).all() and (p0<h[:2]+15).all()]
    for lateral in (-.78,0.,.78):
        hits=[]
        # Sample across finished slabs and joints, 13 cm beyond both cut lines.
        for distance in np.arange(-.125,a['m']+.205,.012):
            q=p0+axis*distance+cross*lateral
            roots=[]
            for k,b in local:
                pos=b.ray_cast((*q,80.),(0.,0.,-1.),160.)[0]
                if pos:roots.append((float(pos.z),k))
            assert roots,(a,distance)
            hits.append(max(roots))
        dz=abs(np.diff([h[0]for h in hits]));idx=int(dz.argmax())
        bare=round(.012*sum(k.endswith('/0')and k.startswith('CAMPUS/TERRAIN')for _,k in hits),4)
        results.append(dict(key=a['key'],start=a['c'],distance=a['m'],lateral=lateral,step_m=.012,n=len(hits),maxstep_m=float(max(dz)),where_m=round(.012*idx-.125,4),between=[hits[idx][1],hits[idx+1][1]],bare_m=bare,terminal=hits[-1][1]))
        print(a['key'],lateral,round(float(max(dz)),4),bare,hits[-1][1],flush=True)
 write(NOTES/'穿过场门.json',results)
if __name__=='__main__':run(op(HOST))
