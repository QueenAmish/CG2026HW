"""Layered traces on actual public paving and verges, plus limited growth on older forks."""
from project162 import *
from earth162 import *
from duff162 import material,dry_leaf,mud_clod,palette
from tree_geometry import Geometry,leaf_material,horizontal
from site_support import world_vertices,triangles
import lamina162,herb162,random
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from math import sin,cos,tau,pi
from hashlib import sha256
Z=Vector((0,0,1))
ID='R162/SURFACE-LIFE/'
def keyseed(name):return int(sha256(name.encode()).hexdigest()[:8],16)

def mark(o,uid,source):
    o['component_id']=ID+uid;o["entity_id"]="SYSU-SC-ENV-CAMPUS"
    o['geometry_revision']='R162-MICRO-04';o['evidence_state']='inferred'
    o['role']='site_micro';o['source_record_id']=source

def slab_finish(o,handled):
    k=key(o);pavers='R16/WALK/' in k and not k.endswith('SERVICE')
    for slot in o.material_slots:
        m=slot.material
        if not m or m.name in handled or not m.use_nodes:continue
        t=m.node_tree;n=0
        for b in list(t.nodes):
            if b.type!='BSDF_PRINCIPLED' or not b.inputs['Base Color'].is_linked:continue
            color=b.inputs['Base Color'];v=color.links[0].from_socket
            p=pos(t);soil=ecology(t);shade=soil[3];edge=soil[5]
            flakes=noise(t,vector(t,'MULTIPLY',p,(1.42,.81,.98)),29.16,4.32)
            salt=noise(t,p,215.,2.6)
            damp=noise(t,p,1.338,4.)
            speckle=times(t,fade(t,flakes,.52,.762),fade(t,salt,.47,.66))
            if pavers:
                attr=create(t,'ShaderNodeAttribute','石板批次、补缝细砂');attr.attribute_name="r16_panel"
                a=attr.outputs["Fac"];var=scalar(t,'FRACT',rv(t,scalar(t,'SINE',rv(t,a,11.631,.644)),3234.,.17))
                freq=rv(t,var,.117,.946)
                v=scale(t,v,freq)
            mottled=clamp(t,plus(t,rv(t,shade,.31),plus(t,rv(t,damp,.64,-.117),rv(t,speckle,.24))))
            if 'CITY' in k:mottled=rv(t,mottled,.69)
            worn=mix(t,mottled,v,tint(t,v,(.835,.775,.691)))
            # Aggregate and mineral blotches, separate from patch moisture or road paint.
            patina=times(t,fade(t,damp,.36,.54),rv(t,flakes,.61,-.122))
            warm=mix(t,patina,worn,tint(t,worn,(1.11,1.037,.923)))
            face=scale(t,warm,rv(t,salt,.35,.826))
            assign(t,color,face);n+=1
        if n:
            handled[m.name]=n;m['r162_patina']='canopy, repair unit and physical aggregate'
def sprinkle(s,group):
    records={};pats={};count=0
    pts=np.load(WORK/'草簇.npz')
    roots=np.array(read(DATA/'乔木环境输入.json'),dtype=object)[:,:2].astype(float)
    from mathutils.kdtree import KDTree
    tree=KDTree(len(roots))
    for i,p in enumerate(roots):tree.insert((*p,0.),i)
    tree.balance()
    grass=np.concatenate([pts[x] for x in pts.files if len(x)==3 and x.startswith('p')]);gd=KDTree(len(grass))
    for i,r in enumerate(grass):gd.insert(r,i)
    gd.balance()
    mid=material("细小片岩",(.081,.066,.052),(.189,.154,.092),.78)
    colors=[material("褐叶主面",(.048,.018,.006),(.25,.144,.045),.775),
        material("退绿旧叶",(.056,.059,.017),(.212,.169,.042),.681),
        material("旧枝与残柄",(.049,.029,.014),(.122,.075,.021),.77),
        material("浅棕碎叶",(.14,.069,.024),(.33,.169,.039),.72),mid]
    patterns=('R11/PAVING/','R12/ROAD/','R16/WALK/','R15/ROAD/R09-PAVING','R15/CITY/GROUND/promenade','R15/NORTH/R07-PAVING-UNITS','R10.GARDEN.shore.north.retaining_tread')
    for o in list(s.objects):
        k=key(o)
        if o.hide_render or o.type!='MESH' or not k.startswith(patterns):continue
        slab_finish(o,pats);seed=keyseed(k);rng=random.Random(seed);ng=np.random.default_rng(seed)
        v=world_vertices(o);f=triangles(o)
        if not len(f):continue
        tri=v[f];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        # Top faces only. Re-cast from above to avoid mortar below the finished surface.
        a=np.where(n[:,2]>np.linalg.norm(n,axis=1)*.95,n[:,2]*.5,0.)
        total=a.sum()
        if total<.5:continue
        road=k.endswith('SERVICE') or k.startswith('R12/ROAD/')
        draws=min(35000,max(1,int(total*(1.11 if road else 3.2))))
        idx=ng.choice(len(tri),draws,p=a/total)
        candidate=(tri[idx]*ng.dirichlet((1,1,1),size=draws)[:,:,None]).sum(1)
        near=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
        g=Geometry();stats=[];support=[]
        for rx,ry,rz in candidate:
            q=Vector((rx,ry,rz))
            _,_,dt=tree.find((rx,ry,0))
            if dt>8.:continue
            leafiness=1-(dt/8.)**1.8
            _,_,distance=gd.find(q)
            # Repeated sweeping leaves the centre much clearer, especially a trafficked drive.
            verge=max(0.,1.-distance/.94)
            drift=(.7+.23*cos(rx*1.33-ry*2.21)+.16*sin(ry*3.3+rx*.3))
            chance=leafiness*drift*((.005 if road else .019)+.67*verge*verge)
            if rng.random()>=chance:continue
            hit,n,i,_=near.ray_cast(q+Z*.046,-Z,.115)
            if hit is None or abs(hit.z-q.z)>.025 or n.z<.936:continue
            normal=n.normalized();theta=rng.uniform(0,tau)
            d=horizontal(theta);d=(d-normal*normal.dot(d)).normalized()
            side=normal.cross(d)
            shade=rng.choices([0,1,2,3,4],[.44,.31,.095,.115,.04])[0]
            # Register the midrib to the actual bearing face; a curled tip can lift by millimetres.
            length=rng.uniform(.039,.108)
            probes=[hit+d*length*.43,hit+d*length*.98,hit+d*length*.46+side*.019,hit+d*length*.48-side*.019]
            heights=[near.ray_cast(v+Z*.03,-Z,.054)[0] for v in probes]
            if min(abs(v.z-h.z) if h is not None else 1. for v,h in zip(probes,heights))>.006:continue
            if any(h is None or abs(v.z-h.z)>.005 for v,h in zip(probes,heights)):continue
            t=hit+normal*.00017
            if shade in (0,1,3):
                w=rng.uniform(.159,.31)*length
                bend=length*rng.uniform(.013,.082);twist=rng.uniform(-.25,.31);prev=None;rib=[]
                for u,vv in ((0,.04),(.12,.57),(.32,1),(.56,.85),(.84,.42),(1.,.01)):
                    core=t+d*(u*length)+normal*(bend*(u-.28)**2+.000295)+side*(sin(pi*u)*length*rng.uniform(.028,.077))
                    r=w*vv
                    row=[g.vertex(core+side*sign*r+normal*(abs(sign)*r*(.28+sign*twist))) for sign in (-1,0,1)]
                    if prev:
                        for j in range(2):g.face((prev[j],row[j],row[j+1],prev[j+1]),shade,smooth=True)
                    prev=row;rib.append(core+normal*.000061)
                g.tube([t-d*.014+normal*.00023]+rib,[.00049,.0006,.00048,.00039,.00034,.00018,.00011],4,rng,2)
            elif shade==2:
                g.tube([t,t+d*.032+normal*.001,t+d*length+normal*.00025],[.0011,.0021,.00074],6,rng,2)
            else:
                mud_clod(g,rng,t,.005,.003,.003,4)
            stats.append(shade);count+=1
            support.append([*map(float,hit),int(i),int(shade)])
        if stats:
            me=g.mesh('R162 零落 · '+k,colors)
            ob=bpy.data.objects.new('细叶与碎砾 · '+k,me);group.objects.link(ob)
            mark(ob,'PAVEMENT/'+k,k)
            records[k]=dict(count=len(stats),kinds=np.bincount(stats,minlength=5),contacts=support)
        del near,tri,v,f
    print("Paved ground",len(pats),"actual litter",count,flush=True)
    return {"materials":pats,"layers":records,"leaves_and_sticks":count}
def epiphytes(s,col):
    material_stem=material("细蕨孢柄",(.054,.043,.014),(.124,.102,.023),.66)
    pal=[material_stem,leaf_material("树生波叶蕨",(.062,.164,.022)),leaf_material("树生波叶蕨",(.073,.157,.023),True)]
    picked={};roots=[];maps=[]
    for ob in list(s.objects):
        if not ob.parent or ob.hide_render or ob.type!='MESH' or not key(ob).upper().endswith('WOOD'):continue
        if not any(s.material and "树皮扫描" in s.material.name for s in ob.material_slots):continue
        name=key(ob.parent);seed=keyseed(name)
        if seed%5!=0 and name not in ("R16/TREES/JT-SW-ISLAND-02","R10-T-EB-09","R10-T-AH-01"):continue
        p=ob.parent.matrix_world.translation.copy();rng=random.Random(seed+479)
        near=BVHTree.FromPolygons(world_vertices(ob).tolist(),triangles(ob).tolist(),all_triangles=True)
        g=Geometry();contacts=[]
        for j in range(rng.randint(1,3)):
            direction=rng.uniform(0,tau)
            d=horizontal(direction)
            q,n,i,_=near.ray_cast(p+d*1.3+Z*rng.uniform(.93,2.79),-d,1.29)
            if q is None or (q.xy-p.xy).length<.13 or (q.xy-p.xy).length>.869:continue
            normal=(n if n.dot(d)>=0 else -n).normalized()
            base=q-p-normal*.014
            v=normal.cross(Z).normalized()
            if v.length<.99:continue
            contacts.append([list(q),int(i)])
            for k in range(rng.randint(4,11)):
                side=rng.uniform(-.67,.67)
                size=rng.uniform(.088,.25)
                grav=rng.uniform(-1.53,.4)
                f=base+v*rng.uniform(-.009,.009)
                path=[f+(d+side*v)*size*t+Z*(.42*size*sin(pi*t)+grav*size*t*t) for t in np.linspace(0,1,10)]
                g.tube(path,np.linspace(.00145,.000206,len(path)),5,rng)
                for w in range(2,len(path)-1):
                    a=path[w];slope=path[w+1]-a
                    for h in (-1.,1.):
                        orient=v*h+slope.normalized()*.58+Z*rng.uniform(-.12,.29)
                        length=size*(.073+.155*sin(w/9*pi))
                        g.blade(a,orient,length,length*rng.uniform(.16,.26),rng,rng.random(),1,2,.24)
        if contacts:
            mesh=g.mesh('R162 · 附生叶 '+name,pal,True)
            obj=bpy.data.objects.new('树缘小蕨 · '+name,mesh);col.objects.link(obj);obj.location=p
            mark(obj,'EPIPHYTE/'+name,key(ob))
            maps.append(mesh);picked[key(ob)]=contacts
    if maps:
        lamina162.apply(s,{x.name for x in maps})
        for mesh in maps:herb162.fold(mesh)
    print('mounted',len(picked),'woody groups',flush=True)
    return picked
def apply(s):
    col=bpy.data.collections.new("R16.2 · 树下与石铺微物");s.collection.children.link(col)
    first=sprinkle(s,col);second=epiphytes(s,col)
    s.view_layers[0].update()
    return {"drift":first,"frond_seats":second}
