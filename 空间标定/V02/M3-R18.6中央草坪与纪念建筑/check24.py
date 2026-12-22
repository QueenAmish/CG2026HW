import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from angles24 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def tree(o):
 m=o.data;m.calc_loop_triangles()
 t=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',t.ravel())
 return BVHTree.FromPolygons(xyz(o).tolist(),t.tolist(),all_triangles=True)
def white(fin):
 s=op(active24(RD) if fin else WD24/'中性预审.blend');s.view_layers[0].update()
 by={str(cid(o)).split('/')[-1]:o for o in bpy.data.objects if str(cid(o)).startswith('R186/AXIS/')}
 tag='装配'if fin else '白模'
 t={k:tree(by[k])for k in ['pedestal','terrace','platform','paving','columns']}
 def down(k,x,y,z=27):
    p=t[k].ray_cast((x,y,z),(0,0,-1),15)[0]
    return float(p[2])if p else -200.
 def foot(k,sup):
    v=xyz(by[k]);v=v[v[:,2]<v[:,2].min()+.00014];d=np.array([p[2]-down(sup,p[0],p[1],p[2]+.06) for p in v])
    return dict(n=len(d),min=float(min(d)),max=float(max(d)),worst=v[abs(d).argmax()])
 seats={k:foot(k,i) for k,i in [('statue','pedestal'),('pedestal','terrace'),('columns','platform')]}
 print(seats,flush=True)
 route={}
 for j,sign in enumerate([-1,1]):
    for a,p,r,w,vmax in [('platform',P,N,R,10.93),('terrace',S,R,N,11.0)]:
        for h in ([-.71,0,.71]if p is P else [-.51,0,.51]):
            # From edge of new stone up to inner unobstructed floor line
            xy=[p+sign*u*r+w*h for u in np.arange(3.6 if p is P else 1.39,vmax,.027)]
            z=np.array([max(down(k,*q,19.45)for k in [a,'paving'])for q in xy])
            name=a+str(j)+'_'+str(h);q=abs(np.diff(z))
            route[name]=dict(points=len(xy),miss=int((z<0).sum()),jump=round(float(q.max()),4),worst=xy[q.argmax()])
 print('routes',[(k,d['miss'],d['jump'])for k,d in route.items()],flush=True)
 write(CHECK24/(tag+'接地.json'),dict(seats=seats,routes=route))
 if not fin:
    s.world=bpy.data.worlds.new('neutral');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[1].default_value=.61;s.world.node_tree.nodes["Background"].inputs[0].default_value=(.72,.75,.78,1.)
    light=bpy.data.lights.new('day','SUN');light.energy=2.6;light.angle=.093
    ob=bpy.data.objects.new('day',light);s.collection.objects.link(ob);ob.rotation_euler=(-.51,.57,.24)
    data=bpy.data.cameras.new('复核');cam=bpy.data.objects.new('复核',data);s.collection.objects.link(cam);s.camera=cam
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=4;s.cycles.use_denoising=True;s.cycles.max_bounces=2
    s.render.resolution_x=704;s.render.resolution_y=510;s.render.resolution_percentage=100
    for name,(a,b,l,_)in {**{k:VIEWS[k]for k in ['惺亭南阶','铜像北望台','铜像近看']},'铜像侧背':(eye(S,-5.6,-4,22.),eye(S,0,0,22.3),57,0),'中轴顶视':(eye(S,0,41,147),eye(S,0,41,17.9),23,0)}.items():
        cam.location=a;cam.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler();data.lens=l
        s.render.filepath=str(PIC/(name+'_白模.png'));bpy.ops.render.render(write_still=True)
def hall():
 s=op(active24(HUA));s.view_layers[0].update()
 data={str(cid(o)):o for o in bpy.data.objects}
 rec=[]
 for side,k in [(-1,'west'),(1,'east')]:
    t=tree(data['R185/129/tower-'+k]);base=tree(bpy.data.objects['R17_Out_000129_001'])
    for z,dx in [(23.03,.78),(26.245,1.35)]:
        rays=[]
        for u in np.linspace(-1.1,1.1,241):
            p=wall(7.15*side+u,1.,z+.0331);d=Vector(wall(0,-1,0))-Vector(wall(0,0,0))
            row=[v.ray_cast(p,d,1.18)[3]for v in [t,base]]
            rays.append([None if x is None else 1.-x for x in row])
        q=[d for a,b in rays for d in [a,b]if d is not None]
        rec.append(dict(side=k,z=z,max_mm=round(max(q)*1000.,3),min_mm=round(min(q)*1000.,3),samples=len(rays),overlap=sum(a!=None and b!=None and b>.001 for a,b in rays)))
 print('paint',rec,flush=True)
 write(CHECK24/'嵌花截线.json',rec)
if __name__=='__main__':white('final'in sys.argv);hall()
