from pathlib import Path
import sys,bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit197 import *
from origin196 import camlog
from base19 import note
def worldtree(o,dg):
    o=o.evaluated_get(dg)
    m=o.to_mesh();v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel());t=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',t.ravel())
    W=np.array(o.matrix_world);v=v@W[:3,:3].T+W[:3,3];o.to_mesh_clear()
    return BVHTree.FromPolygons(v,t,all_triangles=True),v,t
def run():
 assert sha(target196)==basehash
 s=openfile(target197);sig=sha(target197);dg=bpy.context.evaluated_depsgraph_get();g=Ground(s)
 assert s['source196']==basehash
 cams=camlog(s);assert cams['unique']==108 and not cams['old_labels'] and cams['collections']=={'核对 · 14区 108机位':108}
 vmap={o.get('r193_shot'):o for o in s.objects if o.type=='CAMERA'}
 for k,_,p,m,lens,*_ in readback('最终相机核验')['catalog']:
    assert np.max(np.abs(np.array(vmap[k].matrix_world)-np.array(m)))<.00001
 items=load197('物件台账');pads=load197('铺面落点');objs={key(o):o for o in s.objects if key(o).startswith('R197/')};trees={}
 assert sorted(objs)==sorted(q for r in items for q in r['components'])
 assert not bpy.data.libraries and not [x for x in bpy.data.images if x.source=='FILE'and not x.packed_file]
 assert not [x for x in bpy.data.fonts if x.users and x.filepath not in ('','<builtin>')and not x.packed_file]
 physical=[];tris=[];offset=0;foot=[];objects=[];cross=[];ranges={}
 for r in items:
    id=r['item'];trees[id]=[]
    for k in r['components']:
        o=objs[k];b,v,t=worldtree(o,dg);lo=v.min(0);hi=v.max(0);assert np.isfinite(v).all()and len(t)>0
        objects.append(dict(key=k,title=o.name,verts=len(v),faces=len(t),bounds=[lo,hi]))
        trees[id].append((k,b,lo,hi))
        if not id.startswith(('G','F'))and id not in ('A10','A11'):
            physical.append(v);tris.append(t+offset);offset+=len(v)
    for tag,p in r['contacts']:
        a=V(p);bench=id in ['R01','R02'];measured=[]
        # Measure contact on both saved meshes, allowing for slat joints and hollow soft goods.
        for dx,dy in [(0,0),(.008,0),(-.008,0),(0,.008),(0,-.008),(.019,0),(-.019,0),(0,.019),(0,-.019)]:
            hit,src=g.hit(a.x+dx,a.y+dy,bench)
            if bench and not src.startswith(('R17/AMENITY','木石长凳')):continue
            if abs(hit-a.z)>.08:continue
            for k,b,lo,hi in trees[id]:
                start=V((a.x+dx,a.y+dy,hit-.031))
                u=b.ray_cast(start,V((0,0,1)),.081)[0]
                if u is not None:measured.append([abs(u.z-hit),u.z-hit,src,k,list(u)])
        best=min(measured) if measured else None
        if best is None and not bench:
            # A post socket extends through grade. Confirm containment with a lateral ray at the saved top.
            h,src=g.hit(a.x,a.y)
            if abs(h-a.z)<.031:
                for k,b,*_ in trees[id]:
                    v1=b.ray_cast(V((a.x-.14,a.y,h)),V((1,0,0)),.14)[0];v2=b.ray_cast(V((a.x+.14,a.y,h)),V((-1,0,0)),.14)[0]
                    if v1 is not None and v2 is not None and v1.x<a.x<v2.x:
                        best=[0,0,src,k,[a.x,a.y,h],'embedded'];break
        foot.append(dict(id=id,tag=tag,nominal=p,best=best,count=len(measured)))
 for i,r in enumerate(items):
    a=r['item']
    if a.startswith(('G','F')):continue
    for q in items[i+1:]:
        b=q['item']
        if b.startswith(('G','F')):continue
        for k,v,l,h in trees[a]:
            for j,w,m,n in trees[b]:
                if np.any(m>h)or np.any(n<l):continue
                hits=v.overlap(w)
                if hits:cross.append([k,j,len(hits)])
 note('contacts',len(foot),[(r['id'],r['tag'],r['best'])for r in foot if not r['best']or r['best'][0]>.03],cross)
 net=BVHTree.FromPolygons(np.vstack(physical),np.vstack(tris),all_triangles=True)
 checks=[]
 for r in routes():
    p=np.array(r['pts']);rays=0;hits=[]
    for j,(a,b)in enumerate(zip(p,p[1:])):
        d=b-a;n=np.linalg.norm(d[:2])
        if n<1.e-7:continue
        side=np.array([d[1],-d[0],0])/n
        for f in np.linspace(-min(.48,r.get('clearance_m',.48)),min(.48,r.get('clearance_m',.48)),7):
            for t in range(max(1,math.ceil(n/.045))):
                point=a+d*t/max(1,math.ceil(n/.045))+side*f
                v=net.ray_cast(V(point)+V((0,0,.035)),V((0,0,1)),2.045)[0]
                if v is not None:hits.append([j,f,tuple(v)])
                rays+=1
    checks.append([r['title'],rays,len(hits),hits[:2]])
 note('routes',sum(q[1]for q in checks),[q for q in checks if q[2]])
 pavement=[]
 for patch in pads['pads']:
    errs=[]
    for x,y,z in patch['points']:
        surf,kind=g.hit(x,y)
        if kind!=patch['component']or not 0<surf-z<.04:errs.append([x,y,z,surf,kind])
    pavement.append([patch['component'],len(patch['points']),len(errs),errs[:3]])
 log197('细部实面复核',dict(sha=sig,base=basehash,contacts=foot,intersections=cross,roads=checks,objects=objects,paving=pavement,panels=cams['collections']))
 note('pads',pavement)
if __name__=='__main__':run()
