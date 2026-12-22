"""Small solid drawing primitives reused for the 346 stepped envelope. All geometry is expressed in metres."""
from position import *
import bpy, mathutils, math, gzip, os
from mathutils import Vector,Matrix
from collections import Counter
OUT='R172_Out_000045'
IN='R172_In_000045'
ROOM=None
items={}
materials={}
mark=[]
context=None
scene=None
root=None
shelves={}
ground=None
furniture_ids=[]
genuine={}
source_list={r['id']for r in load('evidence.json')['records']}|set(C['frozen_source_ids'])
def new_material(code):
    if code in materials:return materials[code]
    m=materials[code]=bpy.data.materials.new('045 · '+code)
    from finishes import install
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
        obj['room_id']=fixture if isinstance(fixture,str)else ROOM
        furniture_ids.append(ident)
    shelves[group].objects.link(obj)
    return obj
def new_scene():
    global context,scene,root,ground
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='SC045_Communications'
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    scene.render.engine='CYCLES'
    scene.cycles.samples=12;scene.cycles.use_denoising=True
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_percentage=100
    scene.render.resolution_x=1350;scene.render.resolution_y=900
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB';scene.render.image_settings.compression=45
    scene.world=bpy.data.worlds.new('SC045.ambient')
    scene.world.color=(.48,.48,.48)
    scene.world.use_nodes=True
    env=scene.world.node_tree.nodes.get('Background')
    env.inputs[0].default_value=(.96,.97,1.,1.);env.inputs[1].default_value=.56
    root=bpy.data.collections.new('Campus_Model')
    scene.collection.children.link(root)
    for name in [OUT,IN]:
        group=bpy.data.collections.new(name)
        root.children.link(group)
        shelves[name]=group
        for k,v in ID.items():group[k]=v
        group['v01_metre_basis']=True
        group['readback_surface_sha256']=SURFACE
        group['placement_sha256']=load('contacts_R172.json')['placement_sha256']
    context=bpy.data.collections.new('R171_original_context')
    scene.collection.children.link(context)
    # Bring the actual signed neighbour into memory before drawing the first wall.
    from neighbour import attach
    genuine.update(attach(context))
    snap=load('R17原位测录.json')
    assert snap['surface_sha256']==SURFACE and snap['window_sha256']==sha(HERE/snap['window_file'])
    with gzip.open(HERE/snap['window_file'],'rt',encoding='utf8')as f:ground=json.load(f)
    m=bpy.data.meshes.new('Original sampled upper faces, R17.1')
    tris=ground['ground_tri'];m.from_pydata([v for t in tris for v in t],[],[(3*i,3*i+1,3*i+2) for i in range(len(tris))]);m.update()
    g=bpy.data.objects.new('R17.1 · 只读三角面 · 禁止入图',m)
    g['source_sha256']=SURFACE;g['read_only']=True
    for n in ground['materials']:
        key='source.grade' if any(t in n for t in ['草','背景','Earth','土'])else 'source.path'
        m.materials.append(new_material(key))
    m.polygons.foreach_set('material_index',ground['materials_idx'])
    context.objects.link(g)
    return scene
def clear_neighbour():
    for c in list(context.children):
        for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
        bpy.data.collections.remove(c,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
def flag(name,idx,v):
    mark.append(dict(component_id=name,vertex_index=int(idx),expected_xyz=xyz(*v)))
def orient(obj,base=(0,0,0),rot=0):
    obj.location=xyz(*base);obj.rotation_euler=(0.,0.,ALPHA+rot)
    return obj
def instance(src,ident,base,rot=0,fix=True):
    proto=items[src]
    o=bpy.data.objects.new('045.'+ident,proto.data)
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
        mesh=bpy.data.meshes.new('045.mesh.'+self.name)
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
        ob=bpy.data.objects.new('045.'+self.name,mesh)
        orient(ob,base if base is not None else origin,rotation)
        metadata(ob,self.name,self.role,self.group,self.refs,self.state,self.walk,self.fixture)
        for k,v in (attrs or {}).items():ob[k]=v
        for i in check:
            if i<0:i+=len(self.v)
            v=self.v[i]
            if base is not None:v=tuple(Matrix.Rotation(rotation,3,'Z')@Vector(v)+Vector(base))
            flag(self.name,i,v)
        return ob
def labels(name,inscriptions,wall=None,group=OUT,fixture=False):
    # Freeze only the vector outlines into geometry. Fonts remain local to the producing workstation.
    from mathutils import Vector
    font=None
    for p in ['C:/Windows/Fonts/simkai.ttf','C:/Windows/Fonts/simhei.ttf','C:/Windows/Fonts/msyh.ttc']:
        if os.path.exists(p):font=bpy.data.fonts.load(p);break
    assert font,'A CJK font is needed by the engraving pass'
    kit=Kit(name,'signage',group,fixture,refs=('DESIGN',),wall=wall)
    for text,x,y,z,w,h,depth,color,facing in inscriptions:
        c=bpy.data.curves.new('temporary strokes','FONT');c.font=font
        c.body=text;c.size=1.;c.resolution_u=3;c.extrude=.018;c.bevel_depth=0.
        tmp=bpy.data.objects.new('glyphs',c);context.objects.link(tmp)
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get();obj=tmp.evaluated_get(deps)
        mesh=obj.to_mesh();vx=[v.co[:]for v in mesh.vertices]
        lo=[min(v[i]for v in vx)for i in range(3)]
        hi=[max(v[i]for v in vx)for i in range(3)]
        sx=min(w/(hi[0]-lo[0]),h/(hi[1]-lo[1]))
        ud=-1 if kit.reverse else 1
        offset=kit.vert([(x-ud*facing*(a-(lo[0]+hi[0])*.5)*sx,y+facing*(d-lo[2])*depth/(hi[2]-lo[2]),z+(b-(lo[1]+hi[1])*.5)*sx)for a,b,d in vx])
        for poly in mesh.polygons:
            f=[offset+j for j in poly.vertices]
            kit.face(tuple(f[::-1]if kit.reverse else f),color)
        obj.to_mesh_clear()
        bpy.data.objects.remove(tmp,do_unlink=True);bpy.data.curves.remove(c)
    bpy.data.fonts.remove(font)
    obj=kit.finish()
    # Text tessellation leaves separate but coincident side and face loops. Merge those loops into each raised glyph.
    import bmesh
    bm=bmesh.new();bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000025)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(obj.data);bm.free();obj.data.update()
    return obj
