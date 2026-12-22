"""Editable solid primitives and per-object provenance. No scene or architectural layout in this module."""
from align536 import *
import bpy, mathutils, math, gzip
from mathutils import Vector,Matrix
OUT='R172_Out_000005'
IN='R172_In_000005'
items={};materials={};mark=[];shelves={}
source_list={r['id']for r in load('evidence.json')['records']}|set(C['frozen_source_ids'])
def new_material(code):
    if code in materials:return materials[code]
    m=materials[code]=bpy.data.materials.new('005 · '+code)
    from surface536 import install
    install(m,code,False)
    return m
def metadata(obj,ident,role,group,refs,state,walk,fixture=False):
    assert ident not in items,ident
    items[ident]=obj
    obj['component_id']=ident
    for k,v in ID.items():obj[k]=v
    obj['display_revision']=REV
    obj['evidence_state']=state
    obj['source_ids_json']=json.dumps(refs,ensure_ascii=False)
    obj['role']=role
    assert set(refs)<=source_list and refs,(ident,refs)
    obj['walk_role']=walk
    obj['lot']='interior' if group==IN else 'exterior'
    if fixture:
        obj['room_id']=fixture
    shelves[group].objects.link(obj)
    return obj
def flag(name,idx,v):
    mark.append(dict(component_id=name,vertex_index=int(idx),expected_xyz=xyz(*v)))
def orient(obj,base=(0,0,0),rot=0):
    obj.location=xyz(*base);obj.rotation_euler=(0.,0.,ALPHA+rot)
    return obj
def instance(src,ident,base,rot=0,fix=True):
    proto=items[src]
    o=bpy.data.objects.new('005.'+ident,proto.data)
    metadata(o,ident,proto['role'],IN if proto['lot']=='interior'else OUT,json.loads(proto['source_ids_json']),proto['evidence_state'],proto['walk_role'],fix)
    return orient(o,base,rot)
class Kit:
    def __init__(self,name,role,group=OUT,fixture=False,walk='obstacle',state='inferred',refs=('DESIGN',),wall=None):
        self.name=name;self.role=role;self.group=group;self.fixture=fixture;self.walk=walk
        self.refs=refs;self.state=state;self.wall=wall
        self.v=[];self.polys=[];self.m=[];self.smooth=[]
        self.revface=wall[0]if wall else None
        self.reverse=self.revface in ('E','S')
    def p(self,t):
        x,y,z=t
        if self.wall:
            side,u=self.wall
            if side=='W':return (u-y,x,z)
            if side=='E':return (u+y,x,z)
            if side=='S':return (x,u-y,z)
            if side=='N':return (x,u+y,z)
        return x,y,z
    def face(self,idx,m,smooth=False):
        if self.reverse:idx=tuple(reversed(idx))
        self.polys.append(idx);self.m.append(m)
        if smooth:self.smooth.append(len(self.polys)-1)
    def vert(self,v):
        n=len(self.v);self.v.extend(self.p(a)for a in v);return n
    def patch(self,v,m,flip=False):
        i=self.vert(v);f=tuple(range(i,i+len(v)))
        self.face(f[::-1]if flip else f,m)
    def box(self,x,u,y,v,z,w,m):
        x,u=sorted((x,u));y,v=sorted((y,v));z,w=sorted((z,w))
        assert min(u-x,v-y,w-z)>1.e-6,(self.name,x,u,y,v,z,w)
        a=self.vert([(x,y,z),(u,y,z),(u,v,z),(x,v,z),(x,y,w),(u,y,w),(u,v,w),(x,v,w)])
        for q in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.face(tuple(a+j for j in q),m)
    def cub(self,x,y,z,w,d,h,m):self.box(x-w/2,x+w/2,y-d/2,y+d/2,z-h/2,z+h/2,m)
    def sweep(self,rings,m,smooth=False):
        assert len(rings)>1 and len(rings[0])>=3
        n=len(rings[0]);a=self.vert([x for ring in rings for x in ring])
        norm=mathutils.geometry.normal([Vector(p)for p in rings[0]])
        rev=norm.dot(sum((Vector(b)-Vector(a)for a,b in zip(rings[0],rings[1])),Vector()))<0.
        def side(f,sh=False):self.face(tuple(reversed(f))if rev else f,m,sh)
        side(tuple(reversed(range(a,a+n))))
        for j in range(1,len(rings)):
            b=a+n*j
            for k in range(n):
                l=(k+1)%n;side((b-n+k,b-n+l,b+l,b+k),smooth)
        side(tuple(range(b,b+n)))
    def prism(self,ring,delta,m):self.sweep([ring,[tuple(a+b for a,b in zip(x,delta)) for x in ring]],m)
    def plan(self,ring,z,w,m):self.prism([(a,b,z)for a,b in ring],(0.,0.,w-z),m)
    def side(self,ring,x,u,m):self.prism([(x,a,b)for a,b in ring],(u-x,0.,0.),m)
    def front(self,ring,y,v,m):self.prism([(a,y,b)for a,b in ring],(0.,v-y,0.),m)
    def bar(self,p,q,w,h,m,up=(0,0,1)):
        p=Vector(p);q=Vector(q)
        n=(q-p).normalized();u=n.cross(Vector(up))
        if u.length<.001:u=n.cross(Vector((1,0,0)))
        u.normalize();v=n.cross(u)
        ring=[tuple(p+u*(a*w*.5)+v*(b*h*.5))for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.prism(ring,q-p,m)
    def tube(self,p,q,r,m,n=12,r2=None,smooth=True):
        p=Vector(p);q=Vector(q);axis=q-p
        assert axis.length>1e-5 and r>0,(self.name,p,q,r)
        axis.normalize();u=axis.orthogonal().normalized();v=axis.cross(u)
        pts=[u*math.cos(2*math.pi*i/n)+v*math.sin(2*math.pi*i/n) for i in range(n)]
        self.sweep([[tuple(p+t*r)for t in pts],[tuple(q+t*(r if r2 is None else r2))for t in pts]],m,smooth)
    def ring(self,p,q,r,ir,m,n=24):
        p=Vector(p);q=Vector(q);axis=(q-p).normalized()
        u=axis.orthogonal().normalized();v=axis.cross(u)
        pts=[u*math.cos(2*math.pi*i/n)+v*math.sin(2*math.pi*i/n)for i in range(n)]
        a=self.vert([c+t*rr for c,rr in [(p,r),(q,r),(q,ir),(p,ir)]for t in pts])
        for k in range(4):
            j=(k+1)%4
            for i in range(n):
                l=(i+1)%n
                self.face((a+k*n+i,a+k*n+l,a+j*n+l,a+j*n+i),m,k%2==0)
    def rod(self,points,r,m,n=10):
        for p,q in zip(points,points[1:]):self.tube(p,q,r,m,n)
    def elbow(self,points,r,m,binormal,n=18,bore=0.):
        # One mitered skin. The cut at each tangent change is shared, including the exposed underside.
        b=Vector(binormal).normalized();rings=[]
        p=[Vector(v)for v in points]
        edges=[(q-v).normalized()for v,q in zip(p,p[1:])]
        for j,q in enumerate(p):
            t=edges[max(j-1,0)];a=edges[min(j,len(edges)-1)]
            bis=(t+a).normalized()
            assert abs(bis.dot(b))<.0001
            v=bis.cross(b)/bis.dot(t)
            rings.append([tuple(q+b*(r*math.cos(math.tau*k/n))+v*(r*math.sin(math.tau*k/n)))for k in range(n)])
        if not bore:self.sweep(rings,m,True);return
        inner=[[tuple(q+(Vector(v)-q)*(bore/r))for v in ring]for ring,q in zip(rings,p)]
        loops=rings+inner[::-1];start=self.vert([t for ring in loops for t in ring])
        for h in range(len(loops)):
            u=start+h*n;v=start+((h+1)%len(loops))*n
            for i in range(n):
                j=(i+1)%n
                self.face((u+i,u+j,v+j,v+i),m,h not in (len(rings)-1,len(loops)-1))
    def finish(self,base=None,check=(),rotation=0.,attrs=None):
        if not self.polys:raise ValueError(self.name)
        if base is None:origin=[sum(v[i]for v in self.v)/len(self.v)for i in range(3)]
        else:origin=(0.,0.,0.)
        mesh=bpy.data.meshes.new('005.mesh.'+self.name)
        if base is not None:verts=self.v
        else:verts=[(x-origin[0],y-origin[1],z-origin[2])for x,y,z in self.v]
        mesh.from_pydata(verts,[],self.polys)
        if mesh.validate(verbose=False,clean_customdata=False):
            raise ValueError('invalid solid '+self.name)
        mesh.update()
        mats={m:i for i,m in enumerate(dict.fromkeys(self.m))}
        for m in mats:mesh.materials.append(new_material(m))
        mesh.polygons.foreach_set('material_index',[mats[m]for m in self.m])
        for idx in self.smooth:mesh.polygons[idx].use_smooth=True
        ob=bpy.data.objects.new('005.'+self.name,mesh)
        orient(ob,base if base is not None else origin,rotation)
        metadata(ob,self.name,self.role,self.group,self.refs,self.state,self.walk,self.fixture)
        for k,v in (attrs or {}).items():ob[k]=v
        for i in check:
            if i<0:i+=len(self.v)
            v=self.v[i]
            if base is not None:v=tuple(Matrix.Rotation(rotation,3,'Z')@Vector(v)+Vector(base))
            flag(self.name,i,v)
        return ob
