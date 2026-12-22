from module195 import *
from terrain194 import contains
from mathutils.bvhtree import BVHTree
from grove194 import tree,Geometry,leaflet,leafmat,put,UP,flat
from base19 import note
def cut(s):
    changes=[]
    for info in read(job/'field.json'):
        n=info['index'];f=np.load(W/f'grass{n}.npz')
        ob=s.objects[info['name']];m=ob.data;old=np.load(W/f'base{n}.npz')
        assert np.allclose(xyz(ob),old['v'],atol=.00005) and np.allclose(np.array(ob.matrix_world),np.eye(4))
        bm=bmesh.new();bm.from_mesh(m);bm.faces.ensure_lookup_table();faces=[bm.faces[i]for i in f['remove']]
        layers=[bm.faces.layers.float[a[0]]for a in info['attrs']if a[1:]==['FACE','FLOAT']]
        values={int(i):[bm.faces[i][q] for q in layers]for i in set(f['source'])}
        lookup={tuple(v.co):v for f0 in faces for v in f0.verts}
        for t,k in zip(f['add'],f['source']):
            verts=[]
            for point in t:
                pt=tuple(point.astype('f'))
                if pt not in lookup:lookup[pt]=bm.verts.new(pt)
                verts.append(lookup[pt])
            if len(set(verts))<3:continue
            if bm.faces.get(verts):verts=[bm.verts.new(p.co)for p in verts]
            r=bm.faces.new(verts)
            for q,val in zip(layers,values[int(k)]):r[q]=val
        bmesh.ops.delete(bm,geom=faces,context='FACES');bm.normal_update();bm.to_mesh(m);bm.free();m.update()
        changes.append([ob.name,len(f['remove']),len(f['add']),len(m.polygons)])
    raw=read(W/'plan.json');trees=[];remove=[];tally=[]
    # The lean shown on the 277 terrace replaces the former straight camera-side inference.
    rebase=frames[124].xy(25.1683,19.5597)
    herb=frames[80].xy(16.7146,17.0493)
    for ob in list(s.objects):
        if ob.type!='MESH' or ob.data.polygons or not ob.data.vertices:continue
        m=ob.data
        if 'ground_kind'not in m.attributes and 'plant_scale'not in m.attributes:continue
        v=xyz(ob)
        treepoint='plant_scale'in m.attributes and any(k in ob.name for k in ['上层林冠','broadleaf','open_canopy','small_dappled','fig_forked','林缘乔木'])
        ix=contains(v[:,:2],raw['hard']if treepoint else raw['masks'],.165 if treepoint else .102)
        if treepoint:
            ix|=np.linalg.norm(v[:,:2]-rebase,axis=1)<.11
            for p in v[ix]:trees.append(p)
        if not ix.any():continue
        tally.append((ob.name,int(ix.sum())))
        if m.users>1:ob.data=m=m.copy()
        bm=bmesh.new();bm.from_mesh(m);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.verts[i]for i in np.flatnonzero(ix)],context='VERTS')
        bm.to_mesh(m);bm.free();m.update()
        if not m.vertices:remove.append(ob)
    for o in list(s.objects):
        if o.type!='MESH'or not len(o.data.polygons)or not any(k in o.name for k in ['伏根','附干根束','根际实叶','相接的根','树下枯落','腐屑','落叶']):continue
        v=xyz(o)
        ix=contains(v[:,:2],raw['hard'],.028)
        for t in trees:ix|=np.linalg.norm(v[:,:2]-t[:2],axis=1)<.79
        if not ix.any():continue
        if o.data.users>1:o.data=o.data.copy()
        bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table()
        q=set(bm.verts[i]for i in np.flatnonzero(ix));used=set()
        while q:
            a=q.pop()
            if a in used:continue
            used.add(a);q.update(e.other_vert(a)for e in a.link_edges if e.other_vert(a)not in used)
        bmesh.ops.delete(bm,geom=list(used),context='VERTS');bm.to_mesh(o.data);bm.free();o.data.update()
        if not o.data.vertices:remove.append(o)
    if remove:bpy.data.batch_remove(ids=remove)
    s.view_layers[0].update();wr('种植面更替',dict(old=changes,removed=tally,displaced=trees))
def terrain(h,fr,x,y):
    X,Y=fr.xy(x,y);z,k,*_=h.hit(X,Y,24.,14.,only=['soil'])
    if k!='soil':raise ValueError((x,y,X,Y,z,k))
    return float(z)
def height(s,h,n):
    objs=[o for o in s.objects if key(o) in ('080-R19-Approach','north-entry-approach')]
    dg=bpy.context.evaluated_depsgraph_get()
    bvh=[(BVHTree.FromObject(o,dg),o.matrix_world.inverted_safe(),o.matrix_world.copy())for o in objs]
    fr=frames[n]
    def get(x,y):
        X,Y=fr.xy(x,y)
        hits=h.hits(X,Y,22.,16.)
        z=max(r[0] for r in hits if not ('灯'in r[2]or'凳'in r[2]))
        for t,m,a in bvh:
            v=t.ray_cast(m@Vector((X,Y,22)),m.to_3x3()@Vector((0,0,-1)),6)[0]
            if v is not None:z=max(z,(a@v).z)
        return z
    return get
def apron(P,h,n):
    g=height(P.s,h,n);cache={};P.start('入口广场' if n==124 else '门楼前院','paving',walk='support')
    codes=['concrete','weather1','weather2','primer','basalt']
    for i,t in enumerate([(.265,.27,.246),(.339,.333,.295)]):SPEC[codes[i+1]]=(t,.819,0)
    for j,tri in read(W/f'court{n}.json'):
        pts=[]
        for x,y in tri:
            k=round(x,6),round(y,6)
            if k not in cache:cache[k]=g(x,y)
            z=cache[k]+(.0139 if j==3 else .01075 if j!=4 else .0077)
            pts.append((x,y,z))
        P.panel(pts,.081 if j!=4 else .075,codes[j])
    ob=P.end();ob['surface194']='apron';return ob
def beds(P,h,n):
    fr=frames[n];g=lambda x,y:terrain(h,fr,x,y)
    rects=read(W/'plan.json')['beds'][str(n)];rng=random.Random(733+n);U=rng.uniform;pts=[]
    P.start('矮石花池与压顶','planter')
    def span(x,y,X,Y):
        dx=X-x;dy=Y-y;length=math.hypot(dx,dy)
        u,v=dx/length,dy/length;count=max(1,round(length/.564))
        for j in range(count):
            a=x+dx*j/count;b=y+dy*j/count;c=x+dx*(j+1)/count-.0024*u;d=y+dy*(j+1)/count-.0024*v
            ring=[(a+v*.069,b-u*.069),(c+v*.069,d-u*.069),(c-v*.069,d+u*.069),(a-v*.069,b+u*.069)]
            z0=.097 if n==124 else .173
            p=[(x1,y1,g(x1,y1)+z0)for x1,y1 in ring]
            P.panel(p,.257,'edge_stone')
            P.panel([(x1,y1,z1+.027)for x1,y1,z1 in p],.027,'weather2')
    for i,(x0,x1,y0,y1) in enumerate(rects):
        x=x1 if i==0 else x0
        span(x,y0,x,y1)
        span(x0+.071 if i else x0,y1,x1 if i else x1-.071,y1)
    P.end(.003)
    mats=[leafmat('绿篱暖枝'+str(j),rgb)for j,rgb in enumerate([(.036,.103,.026),(.084,.175,.041),(.162,.248,.045),(.105,.151,.028),(.032,.074,.015),(.122,.048,.037),(.224,.059,.033),(.087,.021,.021)])]
    mats.append(surface('oldwood'))
    geo=Geometry()
    for i,(x0,x1,y0,y1)in enumerate(rects):
        edge=x1 if not i else x0
        for j in range(int((y1-y0)*4.76)):
            xc=edge+(-1 if not i else 1)*U(.325,.52);yc=U(y0+.36,y1-.337)
            x,y=fr.xy(xc,yc)
            z=g(xc,yc);p=Vector((x,y,z-.053));r=U(.269,.461)
            if n==80 and i==1:r*=1.137
            red=n==80 and y0<yc<y0+2.21
            R=r*U(.883,1.13);H=r*(1.412 if n==80 else 1.126)
            pts.append([n,list(p),r])
            for j0 in range(15):
                az=j0*2.39996+U(-.395,.332);f=U(.226,1.);E=flat(az);up=H*(1.18-.47*f)+U(-.087,.065)
                q=p+E*(f*R*.795)+UP*up;mid=p+E*(.31*R)+UP*(up*.51)
                geo.tube([p,mid,q],[.0091,.0055,.0025],5,rng,8)
                for t in range(4):
                    theta=az+U(-1.483,1.483);Q=q+flat(theta)*U(.071,.143)+UP*U(.015,.128)
                    geo.tube([q,Q],[.0031,.0015],4,rng,8)
                    for k in range(7):
                        a=theta+k*2.39
                        foot=q.lerp(Q,.2+.79*k/6);leaflet(geo,foot,a,U(-.295,1.45),rng,U(.054,.125),U(.033,.058),rng.choice([5,6,7,7]if red else [0,4,0,1,2,3,1]))
        # Broad strap leaves at the foot of the clipped shrubs, with the outward side left irregular.
        for j in range(int((x1-x0)*(y1-y0)*15)):
            xc=U(x0+.152,x1-.152);yc=U(y0+.083,y1-.12)
            x,y=fr.xy(xc,yc);z=g(xc,yc)
            p=Vector((x,y,z-.024))
            for a in range(rng.randint(7,14)):
                ang=U(0,tau);leaflet(geo,p,ang,U(.5,3.3),rng,U(.131,.369),U(.02,.05),rng.choice([0,1,1,4]))
    ob=bpy.data.objects.new(f'{n} 门前木本与细叶层',geo.mesh('成枝灌木',mats));P.C.objects.link(ob);P.attach(ob,'院前分枝与地被','plant')
    return pts
def leaning(s,col,h):
    import grove194
    # Local u points toward the door, v lateral. Register a distinct new frame for the clinic.
    saved=grove194.frame_local
    def frame(n):
        if n=='277':
            f=frames[124];return f.o,-f.b,f.a
        return saved(n)
    grove194.frame_local=frame
    try:
        # Lean from the left edge of the forecourt to frame the upper inscription.
        row=tree(s,col,h,'277','门诊部 · 老树',-18.347,26.56,.367,[
         (-1,0,1,[(0,0,.461),(.136,-.185,1.21),(.442,-.538,2.08),(.791,-1.388,3.362)]),
         (0,-1,.82,[(1.237,-2.12,4.268),(1.532,-2.841,5.07),(1.966,-3.738,6.027),(2.086,-5.316,7.01)]),
         (0,14,.648,[(-.806,-.398,3.56),(-1.398,-.703,4.82),(-1.741,-1.071,6.36),(-1.772,-2.56,8.12)]),
         (1,10,.537,[(1.906,-2.553,6.44),(2.17,-2.415,7.98),(1.18,-2.346,9.213)]),
         (0,13,.64,[(.923,.917,3.19),(1.63,1.749,4.327),(2.21,2.261,5.592),(2.131,3.43,6.62)]),
         (2,7,.535,[(-2.366,.064,5.12),(-3.564,.96,5.786),(-5.23,1.18,6.91)])],'fork',195277)
    finally:grove194.frame_local=saved
    for o in col.objects:
        if o.get('part_id')=='R194-PLANT-277':
            o['source']='CLINIC-2024-DOOR';o['evidence_state']='photo_estimated';o['geometry_revision']='R19.5'
            o['component_id']=key(o).replace('R194/','R195/');o['part_id']='R195-PLANT-277'
            if o.get('r194_role')=='trunk':
                a=o.data.attributes.get('lime_line')
                if a:a.data.foreach_set('value',np.zeros(len(a.data),'f'))
                row['key']=key(o)
    row['washed']=False
    return row
def run(s):
 cut(s);h=Surface(s);points=[]
 for n in [80,124]:
    P=columns(s,n,'INF-NORTH'if n==80 else 'CLINIC-2024-DOOR')
    ob=apron(P,h,n);points+=beds(P,h,n)
    note('plaza',n,len(ob.data.polygons))
    if n==124:wr('门诊部斜干',leaning(s,P.C,h))
 wr('门前植被',points)
 s.view_layers[0].update()
