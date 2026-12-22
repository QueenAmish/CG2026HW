"""Regrow fern patches on measured branch faces and shape palm skirts at the north portico."""
import sys,bpy,numpy as np,random,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from under1910 import *
from probe19 import xyz,key,Vector,BVHTree
from mathutils import Matrix
def bvh(o,dg):
 a=o.evaluated_get(dg);m=a.to_mesh()
 try:
    m.calc_loop_triangles();verts=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',verts.ravel())
    tris=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',tris.ravel())
    scale=np.array(o.matrix_world)
    return BVHTree.FromPolygons(verts@scale[:3,:3].T+scale[:3,3],tris,all_triangles=True)
 finally:a.to_mesh_clear()
def collision(s):
 dg=bpy.context.evaluated_depsgraph_get()
 check=[o for o in s.objects if o.type=='MESH'and pid(o)==91 and not o.hide_render and len(o.data.polygons)]
 canopy=[o for o in s.objects if o.type=='MESH'and (o.name.startswith('分区 35 ·')or key(o).startswith('R1910/Palm/'))]
 trees=[(o.name,bvh(o,dg))for o in canopy];out=[]
 for ob in check:
    t=bvh(ob,dg)
    for name,q in trees:
        c=len(t.overlap(q))
        if c:out.append([ob.name,name,c])
 return out
def palms(s,col):
 hit=collision(s);saved={};profiles=[]
 f=frames[91]
 for j in (1,2):
    # This transform is common to each trunk, petiole, and fan. Keep the collar fixed.
    floor=readback('分枝与棕榈定位')['palms'][j-1][1][2]
    for ob in [o for o in s.objects if o.name.startswith('分区 35 · '+str(j)+' ')]:
        m=ob.data;v=xyz(ob);saved[ob.name]=v.astype('f');p=f.inv(v);h=p[:,2]-floor;u=np.clip((h-.61)/5.62,0.,1.);u=u*u*(3-2*u)
        assert m.users==1 and np.allclose(np.array(ob.matrix_world),np.eye(4))
        if j==2:
            p[:,1]+=u*1.342;p[:,0]-=u*1.114
            # Carry the frond ends round the west corner rather than through the hip and the raised bay.
            limit=6.168+1.743*np.clip((p[:,0]+3.54)/.627,0,1)
            margin=p[:,1]-limit
            f0=np.clip((h-3.3)/1.97,0,1)
            p[:,1]+=f0*f0*(3-2*f0)*.251*np.logaddexp(0.,-margin/.251)
            p[:,2]+=.934*u
        else:
            p[:,0]-=.16*u;p[:,1]+=.218*u;p[:,2]+=.288*u
            p[:,1]+=np.where(h>3.,.22*np.logaddexp(0.,(8.446-p[:,1])/.22),0)
        p[:,:2]=p[:,:2]@f.T+f.o;p[h<.61]=v[h<.61]
        m.vertices.foreach_set('co',p.astype('f').ravel());m.update()
        profiles.append([ob.name,float(np.max(np.linalg.norm(p-v,axis=1))),float(np.max(np.linalg.norm(p[h<.61]-v[h<.61],axis=1),initial=0))])
    s.view_layers[0].update()
 np.savez_compressed(T10/'original-palms.npz',**saved)
 # Deserted petiole stubs and dry fans occur principally on the left stem in the reference.
 dry=bpy.data.materials['R199 · 腐屑与果壳'];roots=[]
 for i,(j,H) in enumerate([(1,7.698),(2,8.073)]):
    trunk=s.objects[f'分区 35 · {j} 干与托叶'];tree=bvh(trunk,bpy.context.evaluated_depsgraph_get())
    p=xyz(trunk);z0=readback('分枝与棕榈定位')['palms'][i][1][2]
    mesh=Field('dry',2);mesh.g.seed(27071+i);u=mesh.R;start=len(roots)
    for k in range(58 if j==1 else 21):
        z=z0+H*(.268+.56*k/58)if j==1 else z0+H*(.754+.106*k/21)
        q=p[np.abs(p[:,2]-z)<.062]
        if not len(q):
            q=p[np.argsort(np.abs(p[:,2]-z))[:32]]
        origin=Vector((*np.median(q[:,:2],axis=0),z));ang=k*2.396+.2;A=axis(ang);N=axis(ang+pi/2)
        v,n,_,_=tree.ray_cast(origin+A*.32,-A,.57)
        if v is None:continue
        roots.append([trunk.name,list(v)]);key0=v-A*.032;shade=np.array([.19,.099,.043])*u(.58,1.26)
        size=u(.078,.163)if j==1 else u(.049,.105)
        mesh.stem([key0,v+A*size*.33+Z*.032,v+A*size*.57+Z*size],.051 if j==1 else .029,.021,shade)
        # A folded fan grows from one short stub, the outer segments age at unequal rates.
        if j==1 and k in (21,26,32,36,42,45,47,48,51,55,57) or j==2 and k in (12,18):
            s0=v+A*(.41 if j==1 else .23)-Z*u(.16,.339)
            mesh.stem([key0,v+A*.25+Z*.061,s0],.044,.019,shade)
            for a in range(35):
                t=a/34-.5;len0=u(.81,1.412)*(1-.63*abs(t))*(1 if j==1 else .729)
                tint=np.array([.426,.242,.091])*u(.46,1.51);prev=None
                tip=u(.032,.251)
                for m in range(10):
                    l=m/9;pos=s0+A*(.254*math.sin(l*pi*.811)+tip*l)+N*(t*.856*math.sin(l*1.71)*len0)-Z*(len0*l)
                    w=.0181*(.02+math.sin(l*3.136)**.693)*(1-.62*l)
                    row=[mesh.point(pos+N*sg*w+A*(.007 if not sg else 0),tint*(.69+.21*l+.1*(sg==0)))for sg in (-1,0,1)]
                    if prev:mesh.bridge(prev,row)
                    prev=row
    if mesh.f:
        ob=bpy.data.objects.new('305 · 棕榈老叶与残柄 '+str(j),save_mesh(mesh,dry,'棕榈保留叶鞘'))
        col.objects.link(ob);mark(ob,'Palm/'+str(j),'305NW')
 s.view_layers[0].update()
 final=collision(s);note('fan collision',len(hit),len(final),final[:4])
 keep10('棕榈与檐口',dict(before=hit,after=final,profiles=profiles,anchors=roots))
def canopy(s,group):
    # A common collection of hand-shaped, crooked fronds and attached shoots, each rooted on a saved triangle.
    live=bpy.data.materials['R199 · 叶片正面和透射'];col=bpy.data.collections.new('R1910 · 附生蕨与嫩梢')
    for j in range(12):
        a=Field('tuft',j);a.g.seed(1564+33*j)
        u=a.R;shade=np.array(a.g.choice([(.042,.121,.013),(.088,.177,.023),(.112,.191,.043),(.143,.239,.032),(.174,.234,.053)]))
        if j<7:
            for i in range(16):
                az=i*2.399+u(-.29,.29);length=u(.08,.19)
                a.leaf(-Z*.005,az,length,u(.006,.016),length*u(1.41,2.35),length*u(1.92,2.33),shade*u(.684,1.23),True)
        else:
            for i in range(4):
                az=tau*i/4+u(-.45,.45)
                pp=[axis(az)*(.3*t)+axis(az+.5*pi)*(.064*math.sin(pi*t*1.271))+Z*(.26*t-.01)for t in np.linspace(0.,1.,9)]
                a.stem(pp,.006,.0019,np.array((.104,.086,.037)))
                for k,p in enumerate(pp[2:]):
                    for side in (-1,1):a.leaf(p,az+side*1.03+k*.573,u(.059,.107),u(.014,.026),u(.049,.081),.05,shade*u(.83,1.51))
        p=bpy.data.objects.new(f'{j:02d} · 附生叶梢',save_mesh(a,live,'枝际小叶'));col.objects.link(p);mark(p,'CrownSource/'+str(j),'axisN')
    gn=bpy.data.node_groups['R199 · 林下草层实体实例'].copy();gn.name='R1910 · 随枝附生'
    next(a for a in gn.nodes if a.bl_idname=='GeometryNodeCollectionInfo').inputs['Collection'].default_value=col
    data={};rng=random.Random(137374);u=rng.uniform
    from mathutils.kdtree import KDTree
    routepts=np.concatenate([np.array(q['pts']) for q in routes()[:9]])
    margin=KDTree(len(routepts))
    for j,x in enumerate(routepts):margin.insert(Vector((x[0],x[1],0)),j)
    margin.balance()
    targets0=[(r[3],r[:2])for r in temp('roots')if r[4]in (0,1,2,3,4,5,6,7,8,25,24)]
    for j,(name,orig)in enumerate(targets0):
        obj=s.objects[name];m=obj.data
        low=np.min(xyz(obj)[:,2]);bvh0=bvh(obj,bpy.context.evaluated_depsgraph_get())
        pos=[];chosen=set();ids=list(range(len(m.polygons)));rng.shuffle(ids)
        for ix in ids:
            face=m.polygons[ix];n=face.normal;p=face.center
            if p.z-low<2.17 or p.z-low>6.85 or n.z<-.223:continue
            if name.startswith('501') and (frames[81].inv(np.array(p))[1]<6.25 or p.z-low<4):continue
            zone=tuple(int(math.floor(c/.135))for c in p)
            if zone in chosen:continue
            prob=.64+.32*sin(p.x*3.3+p.z*4.5)+.19*cos(6.01*p.y+p.z*3.2)
            if rng.random()>prob*.105:continue
            w,nn,_,distance=bvh0.find_nearest(p)
            if w is None:continue
            ground,ix,dist=margin.find((w.x,w.y,0))
            if dist<1.94 and w.z<routepts[ix,2]+2.796:continue
            twig=(w.z-low)>3.814 and n.z>.23 and u(0,1)<.167
            form=rng.randint(7,11)if twig else rng.randrange(7)
            axis0=(Z*(.811 if twig else .585)+nn*.71).normalized()
            rot=(Z.rotation_difference(axis0)@Quaternion(Z,u(-pi,pi))).to_euler()
            f=u(.577,1.376)*(1.23 if twig else 1.)
            pos.append((list(w),form,list(rot),(f,f,f*u(.65,1.196)),.53*f if twig else .296*f))
            chosen.add(zone)
            if len(pos)>=(95 if name.startswith('501')else 521 if '右岸'in name else 340):break
        if pos:
            ob=host(group,gn,'Canopy','横枝附生 · '+str(j),pos,'501N' if name.startswith('501')else'axisN')
            data[ob.name]=[name,len(pos)]
    keep10('横枝附生',data);note('shoots',sum(q[1]for q in data.values()))
