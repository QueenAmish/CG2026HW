import sys,math,gzip,bpy,bmesh,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey192 import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from finish19 import make
from paths19 import tracks as inherited
from paths19 import interp,fillet
C=37.85
def pos(u,t):return S+u*E+t*N
def crop(obj):
 m=obj.data;bm=bmesh.new();bm.from_mesh(m)
 count=len(bm.faces)
 # The donor has an independent joint bed and dressed top course. Split each at the same two cross sections.
 norm=Vector((*N,0));inv=obj.matrix_world.inverted()
 for t in [29.,47.]:
    co=inv@Vector((*pos(0,t),18))
    n=(obj.matrix_world.to_3x3().transposed()@norm).normalized()
    part=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=2.e-6,plane_co=co,plane_no=n)
    dead=[]
    for f in bm.faces:
        q=obj.matrix_world@f.calc_center_median()
        if 29.-.00002<(q.x-S[0])*N[0]+(q.y-S[1])*N[1]<47.00002 and t==47.:dead.append(f)
    if dead:bmesh.ops.delete(bm,geom=dead,context='FACES')
 for t in [29.,47.]:
    def on(v):
        q=obj.matrix_world@v.co
        return abs((q.x-S[0])*N[0]+(q.y-S[1])*N[1]-t)<.00005
    edges=[e for e in bm.edges if e.is_boundary and all(on(v)for v in e.verts)]
    if edges:bmesh.ops.holes_fill(bm,edges=edges,sides=0)
 bm.normal_update();bm.to_mesh(m);bm.free();m.update()
 note('cut',count,len(m.polygons));obj['r192_edit']='surveyed lawn island / 29.00 to 47.00'
def build(s):
 b=next(o for o in s.objects if key(o)=='R186/AXIS/paving')
 crop(b)
 palette=[m.name.split(' · ')[-1]for m in b.data.materials]
 col=next(c for c in s.collection.children if '地表与附属'in c.name)
 v=[];f=[];mi=[]
 with gzip.open(buf/'flags192.json.gz','rt',encoding='utf8')as fp:pieces=json.load(fp)
 for k,depth,ring in pieces:
    j=len(v);n=len(ring);ix=palette.index(k)
    v.extend(ring);v.extend((x,y,z-depth)for x,y,z in ring)
    f.append(list(range(j,j+n)));f.append(list(range(j+2*n-1,j+n-1,-1)))
    for i in range(n):
        a=j+i;c=j+(i+1)%n;f.append((a,a+n,c+n,c))
    mi.extend([ix]*(n+2))
 tile=make('中轴石径 · 绿篱绕行、横路与双侧亭道',v,f,list(b.data.materials),mi,col,'PAVING192')
 tile['source']='along192_2 / along192_3 / m208, R18.9 controls'
 tile['r192_station']=C
 note('tiles',len(tile.data.polygons))
 masksets={}
 for o in bpy.data.objects:
    if not str(key(o)).startswith(('R185/MASK/new/','R185/MASK/short/')):continue
    ix=int(key(o)[-1]);a=np.load(buf/f'exclusion{ix}.npz')
    if o.data not in masksets:
        bm=bmesh.new();bm.from_mesh(o.data);vv=[bm.verts.new(tuple(p))for p in a['v']]
        for face in a['f']:bm.faces.new([vv[i]for i in face])
        bm.to_mesh(o.data);bm.free();o.data.update()
        masksets[o.data]=len(a['f'])
 note('mask',len(masksets))
 a=np.load(buf/'exclusion1.npz')
 hit=BVHTree.FromPolygons(a['v'].tolist(),a['f'].tolist(),all_triangles=True)
 changes=[]
 for o in list(s.objects):
    if o.type!='MESH'or o.get('r19_borrow'):continue
    solid=key(o)=='R190/AXIS/FRINGE'
    if not solid and (o.data.polygons or 'plant_scale' not in o.data.attributes):continue
    v=xyz(o);cand=np.where((v[:,0]>32)&(v[:,0]<105)&(v[:,1]>22)&(v[:,1]<117))[0]
    if not len(cand):continue
    ids=[int(i)for i in cand if hit.ray_cast(Vector((*v[i,:2],26.)),Vector((0,0,-1)),40)[0]is not None]
    if not ids:continue
    m=o.data;bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
    gone={bm.verts[i]for i in ids}
    if solid:
        q=list(gone)
        while q:
            vtx=q.pop()
            for e in vtx.link_edges:
                other=e.other_vert(vtx)
                if other not in gone:gone.add(other);q.append(other)
    changes.append([o.name,len(gone)])
    bmesh.ops.delete(bm,geom=list(gone),context='VERTS');bm.to_mesh(m);bm.free();m.update()
 dump(proof/'种植避让.json',dict(masks=len(masksets),withdrawn=changes))
 return tile
def lane_edges(s):
 log={}
 for name,f in read(buf/'palette.json').items():
    o=s.objects[name];m=o.data;v=xyz(o);a=uv(v);t=a[:,0]
    u=a[:,1]-np.interp(t,ax[:,0],ax[:,1]);q=np.load(buf/f)['slots']
    assert len(q)==len(m.polygons)
    m.calc_loop_triangles()
    faces=np.empty((len(m.loop_triangles),3),'i');ii=np.empty(len(faces),'i')
    m.loop_triangles.foreach_get('vertices',faces.ravel());m.loop_triangles.foreach_get('polygon_index',ii)
    top=np.cross(v[faces[:,1]]-v[faces[:,0]],v[faces[:,2]]-v[faces[:,0]])[:,2]>1e-10
    band=(q[ii]>=0)&(q[ii]<3)&top
    idx=np.unique(faces[band].ravel())
    fade=np.clip((t[idx]+116.3)/3,0,1)*np.clip((-t[idx]-1.)/3,0,1)
    amt=fade*np.where(u[idx]<0,.022,.017)
    inv=o.matrix_world.inverted()
    for i,dz in zip(idx,amt):
        if dz>0:m.vertices[int(i)].co=inv@Vector(v[i]+[0,0,dz])
    m.update()
    attr=m.attributes.new('r192_course','INT','FACE')
    attr.data.foreach_set('value',q.astype('i'))
    o['r192_source']='lane192_1, track192_8. Infer material breaks within original surveyed width'
    log[name]=dict(nodes=len(idx),delta=float(amt.max()),faces=int((q>=0).sum()))
 dump(proof/'路缘收口.json',log)
def walkways():
 a=[]
 for i,(k,p,w,b)in enumerate(inherited()):
    if i<2:
        y=(p-S)@N
        sign=1 if not i else -1
        def xy(x,y):return pos(x*sign,y)
        q=[*p[y<30.5],xy(0,31.8),*fillet(xy(0,31.3),xy(0,34.6),xy(4,34.6),.71),xy(4.86,34.6),xy(5.67,35.12),xy(6.15,35.86),xy(6.18,39.82),xy(5.56,40.65),xy(4.84,41.12),*fillet(xy(3.3,41.11),xy(0,41.11),xy(0,44),.72),xy(0,44.5),*p[y>45.]]
        p=interp(q,.082 if i==0 else .12);w=.43
        k=k.replace('至惺亭','绕花坛至惺亭').replace('石径 · 穿','石径 · 绕东侧穿')
    a.append((k,p,w,b))
 for name,st in [('史达理堂东侧至马丁堂林径',[(-21.3,52.63),(-10,53),(13.7,53.47),(17.8,52.96),(22.65,51.24),(25.35,51.83)]),('西侧林下至惺亭环道',[(-20.5,79.55),(-16.5,79.88),(-12.1,82.5),(-9.6,82.75),(-7.27,82.75)]),('惺亭环道向东侧校道',[(7.32,82.75),(9.45,82.75),(25.65,80.3)])]:
    a.append((name,interp([pos(*q)for q in st],.116),.39,False))
 return a
def check(s,tag):
 surf=Surface(s);data=[];details={};counts=collections.Counter()
 for name,path,w,b in walkways():
    norm=np.gradient(path,axis=0);norm/=np.linalg.norm(norm,axis=1)[:,None]
    norm=np.c_[norm[:,1],-norm[:,0]];tracks=[]
    for offst in (0,w,-w):
        last=18.12;trace=[]
        for x,y in path+offst*norm:
            z,k,n,idx,slot=surf.hit(x,y,last+1.45)
            if k!='missing':last=z
            trace.append((x,y,z,k,n,slot))
        q=np.array([r[:3]for r in trace]);dz=abs(np.diff(q[:,2]));ix=int(dz.argmax())
        if offst==0:
            length=np.r_[0.,np.linalg.norm(np.diff(q,axis=0),axis=1).cumsum()]
            data.append(dict(title=name,pts=q.round(5),cum=length.round(6),step=.1,inside=b,way='000005'if b else 'axis'))
        errors=[r for r in trace if r[3]in ('soil','missing')or('绿篱绕行'in r[4]and r[5]==5)]
        tracks.append(dict(n=len(q),offset=offst,gaps=len(errors),peak=dz[ix],worst=trace[ix:ix+2],examples=errors[:4]))
    note(name,[(t['gaps'],round(t['peak'],3))for t in tracks]);details[name]=tracks
 dump(proof/(tag+'-三线.json'),details)
 dump(buf/'routes192.json',data)
 return details
if __name__=='__main__':
 s=openfile(updated)
 build(s);lane_edges(s);s.view_layers[0].update()
 save(buf/'轴线白审.blend')
 s=openfile(buf/'轴线白审.blend')
 check(s,'white')
