import bpy,sys,types,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from context196 import *
R=root196;delivery=target196;wr=journal
sys.path.insert(0,str(D.parent/'全校高精度白模/共享'))
import check_model
s=openfile(delivery);dg=bpy.context.evaluated_depsgraph_get();h=Surface(s)
src=(R/'校园与入楼巡览.py').read_text('utf8')
mod=types.ModuleType('Walk196');sys.modules[mod.__name__]=mod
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

# Additional sampling of the ramp, explicitly excluding the non-surveyed landing from the indoor routes.
fr=frames[80]
ob=next(o for o in s.objects if o.get('role')=='ramp' and '折返坡面'in o.name)
surf=BVHTree.FromObject(ob,dg);groups0=[]
for x0,y0,x1,y1 in [(-5.56,3.49,-5.56,-2.55),(-5.56,-2.55,6.06,-2.55)]:
    bad=[];heights=[]
    for side in (0,-.55,.55):
        trace=[]
        for t in np.arange(0,1.0001,.004):
            x=x0+(x1-x0)*t+(side if x0==x1 else 0)
            y=y0+(y1-y0)*t+(side if y1==y0 else 0)
            X,Y=fr.xy(x,y)
            z=h.hit(X,Y,23,16,only=['soil'])[0]
            hit=surf.ray_cast(Vector((X,Y,24)),Vector((0,0,-1)),8)[0]
            if not hit or z>hit.z+.002:bad.append([x,y,z,None if not hit else hit.z])
            if hit:trace.append(hit.z)
        heights.append([side,len(trace),min(trace),max(trace),float(max(abs(np.diff(trace))))])
    groups0.append(dict(traces=heights,bad=len(bad),examples=bad[:6]))
wr('坡道实面抽查',groups0)
from reveal196 import profile
lightwell=profile(h)
deck=next(o for o in s.objects if key(o)=='R195/080/西径接校道石铺')
connected=next(o for o in s.objects if key(o)=='R195/080/西窗槽边及透水铺地')
grids=[BVHTree.FromObject(o,dg)for o in (deck,connected)]
trace=[]
for y in [3.81,4.57,5.295]:
    v=[]
    for u in np.linspace(-17.28,-.164,481):
        x1,y1=fr.xy(u,y)
        hits=[h.hit(x1,y1,22,16)]
        for i,tree in enumerate(grids):
            pt=tree.ray_cast(Vector((x1,y1,23)),Vector((0,0,-1)),6)[0]
            if pt is not None:hits.append((pt.z,'new',i))
        highest=max(hits,key=lambda a:a[0]);v.append([u,highest[0],highest[1]])
    trace.append(dict(s=y,samples=len(v),soil=[t for t in v if t[2] not in ('road','new')],jump=max(abs(np.diff([t[1]for t in v])))))
wr('窗洞内外及接校道复测',dict(sha=sha(delivery),windows=lightwell,west=trace))
print('slope',groups0,flush=True)
