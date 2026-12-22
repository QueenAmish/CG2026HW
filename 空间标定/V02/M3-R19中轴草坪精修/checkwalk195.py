import bpy,sys,types,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from center195 import *
sys.path.insert(0,str(D.parent/'全校高精度白模/共享'))
import check_model
s=openfile(delivery);dg=bpy.context.evaluated_depsgraph_get();h=Surface(s)
src=(R/'校园与入楼巡览.py').read_text('utf8')
mod=types.ModuleType('Walk195');sys.modules[mod.__name__]=mod
exec(compile(src,'校园与入楼巡览.py','exec'),mod.__dict__);mod.register()
walk=bpy.context.window_manager.sysu190
result=[];total=0
for n in units:
    obs=[o for o in s.objects if o.type=='MESH' and pid(o)==n]
    obstacles=check_model.make_tree([o for o in obs if o.get('walk_role') in ('both','obstacle')],dg)
    vertical=check_model.make_tree([o for o in obs if o.get('walk_role') in ('both','support')],dg)
    for j,route in enumerate(mod.ROADS):
        if route.get('part')!=n:continue
        walk.route=str(j);a=route['pts'];errs=[];peak=0.;edge=0;fly=0
        for p in a:
            diff=check_model.point_z_error(vertical,Vector(p))
            if diff is None or diff>.03:
                q=h.hits(*p[:2],p[2]+.07,p[2]-.06)
                diff=min([abs(k[0]-p[2])for k in q],default=1)
            if diff>.03:errs.append(['foot',p,diff])
            peak=max(peak,diff)
        for pos,(p,q)in enumerate(zip(a,a[1:])):
            p=Vector(p);q=Vector(q);d=q-p;side=Vector((-d.y,d.x,0)).normalized()*route['clearance_m']
            for off in (-1,0,1):
                for ht in (.64,1.48,1.63):
                    hit=obstacles.ray_cast(p+off*side+Vector((0,0,ht)),d.normalized(),d.length)[0]
                    if hit is not None:errs.append(['hit',pos,off,ht,list(hit)])
                    edge+=1
        for t in np.linspace(0,route['cum'][-1],int(route['cum'][-1]/.096)+2):
            eye,look=mod.pose(route,t)
            assert np.isfinite(tuple(eye)).all() and abs(look.length-1.)<.0001
            hit=vertical.ray_cast(eye,Vector((0,0,-1)),1.852)[0]
            if hit is not None and eye.z-hit.z<1.351:errs.append(['head',t,list(eye),eye.z-hit.z])
            fly+=1
        total+=fly
        result.append(dict(title=route['title'],index=j+1,unit=n,level=route['level'],length=route['cum'][-1],feet=len(a),max_gap_m=peak,rays=edge,pose=fly,fail=len(errs),exceptions=errs[:8]))
        note('trip',n,route['level'],len(errs),errs[:1])
mod.unregister()
wr('室内漫游核验',dict(sha=sha(delivery),camera_samples=total,trips=result))
