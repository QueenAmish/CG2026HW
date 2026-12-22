"""Real low ground detail: runners, clover-like rosettes, damp strap leaves and fallen debris."""
from project162 import *
import bpy,math,random
from mathutils import Vector,Euler,Matrix
from math import sin,cos,pi,tau
from mathutils.bvhtree import BVHTree
from tree_geometry import Geometry,horizontal,leaf_material,shoots_on_points
from site_support import world_vertices,triangles
from hedge_369 import group_tree,material_wood
from capture162 import role
import numpy as np
from earth162 import ecology,create,assign,rv,noise,fade,plus,mix,tint,bsdf,tidy,scalar,vector
Z=Vector((0,0,1))
def material(name,a,b,rough):
    m=bpy.data.materials.new("R162 · "+name);m.diffuse_color=(*a,1);m.use_nodes=True
    t=m.node_tree;t.nodes.clear()
    p=create(t,"ShaderNodeNewGeometry").outputs["Position"]
    grain=noise(t,p,112.,2.3)
    col=mix(t,grain,(*a,1.),(*b,1.))
    bump=create(t,"ShaderNodeBump");bump.inputs["Strength"].default_value=.26;bump.inputs["Distance"].default_value=.001
    assign(t,bump.inputs["Height"],grain)
    s=bsdf(t,col,rv(t,grain,.10,rough-.048),bump.outputs[0])
    t.links.new(s.outputs[0],create(t,"ShaderNodeOutputMaterial").inputs[0]);tidy(t);return m
def mud_clod(g,rng,center,r,width,h,mat):
    turn=rng.uniform(0,tau)
    forward=horizontal(turn);side=Z.cross(forward)
    n=rng.randint(5,8)
    prev=None
    for z,size in ((-.002,1.),(.38*h,.88),(.9*h,.51),(h,.18)):
        loop=[]
        for j in range(n):
            a=j*tau/n+rng.uniform(-.19,.19)
            q=center+forward*(cos(a)*r*size)+side*(sin(a)*width*size)+Z*z
            loop.append(g.vertex(q+horizontal(a)*rng.uniform(-.12,.12)*r))
        if prev is None:g.face(loop[::-1],mat,smooth=False)
        else:
            for j in range(n):g.face([prev[j-1],prev[j],loop[j],loop[j-1]],mat,smooth=False)
        prev=loop
    g.face(prev,mat,smooth=False)
def dry_leaf(g,rng,o,d,mat):
    side=Z.cross(d);size=rng.uniform(.028,.10)
    span=size*rng.uniform(.15,.325)
    rings=[];rot=rng.uniform(-.34,.34)
    bend=rng.uniform(.0011,.010)
    for t,r in ((0,.01),(.19,.65),(.39,1.),(.68,.84),(.85,.48),(1.,.012)):
        q=o+t*size*d+Z*(bend*(cos(pi*t)**2)+.0013)
        k=r*span
        rings.append([g.vertex(q+side*k*flip+Z*(rot*k*flip+.0028*abs(flip)*t+.0021*(1.-abs(flip)))) for flip in (-1.,0.,1.)])
    for a,b in zip(rings,rings[1:]):
        for j in range(2):g.face([a[j],b[j],b[j+1],a[j+1]],mat,smooth=True)
    g.tube([o-d*.012,o+d*.017+Z*.002],[.00054,.00072],4,rng,mat)
def pieces(kind,rng,mats):
    g=Geometry()
    if kind==3:
        for i in range(rng.randint(9,24)):
            p=horizontal(rng.uniform(0,tau))*rng.betavariate(1.,1.8)*.125
            r=rng.uniform(.002,.012)
            mud_clod(g,rng,p,r,r*rng.uniform(.42,1.1),r*rng.uniform(.41,.87),rng.choice((3,3,3,4)))
        for i in range(rng.choice([0,1,1,1,2,3])):
            dry_leaf(g,rng,horizontal(rng.random()*tau)*rng.uniform(.0,.060),horizontal(rng.random()*tau),rng.choice([5,5,6]))
        if rng.random()<.67:
            d=horizontal(rng.uniform(0,tau));v=Z.cross(d)
            p=[d*((j-2.1)*rng.uniform(.017,.032))+Z*rng.uniform(-.001,.004)+v*(sin(j)*.007) for j in range(5)]
            g.tube(p,[.0025,.0023,.0021,.0014,.0007],5,rng,7)
            g.tube([p[2],p[2]+d*.019+v*.018+Z*.003],[.0012,.0005],4,rng,7)
    elif kind==2:
        for i in range(rng.randint(9,20)):
            d=horizontal(i*2.4+rng.uniform(-.3,.3));side=Z.cross(d)
            p=horizontal(rng.uniform(0,tau))*rng.uniform(.0,.022)-Z*.004
            L=rng.uniform(.075,.225)
            k=rng.uniform(.3,.82);w=rng.uniform(.0021,.0051)
            rows=[]
            for t in np.linspace(0,1,8):
                c=p+d*(t**1.8*k*L)+Z*(L*(1.42*t-(.3+.68*k)*t*t)) + side*(.008*sin(4*t))
                rows.append([g.vertex(c+side*a*w*(1-.96*t**3)+Z*(.0014*(1.-abs(a)))) for a in (-1.,0.,1.)])
            for u,v in zip(rows,rows[1:]):
                for a in (0,1):g.face([u[a],v[a],v[a+1],u[a+1]],1,rng.uniform(.23,.68))
    else:
        for i in range(rng.randint(3,6)):
            d=horizontal(tau*rng.random());v=Z.cross(d)
            o=Vector((0,0,-.003));extent=rng.uniform(.039,.119) if kind else rng.uniform(.014,.067)
            line=[o+d*(t*extent)+v*(.006*sin(7*t))+Z*(.003+.003*t) for t in np.linspace(0.,1.,6)]
            g.tube(line,[.0013,.0012,.0011,.0011,.001,.0006],5,rng,0)
            for j,q in enumerate(line[1:]):
                tip=q+Z*rng.uniform(.005,.035)+v*((-1)**j*rng.uniform(.003,.013))
                g.tube([q,tip],[.0009,.00045],4,rng,0)
                for ix in range(3 if kind==0 else 2):
                    side=horizontal(ix*(tau/3 if kind==0 else pi)+i*2.4+j*.27)
                    l=rng.uniform(.008,.022) if not kind else rng.uniform(.021,.051)
                    g.blade(tip,(side+Z*rng.uniform(.07,.61)).normalized(),l,l*rng.uniform(.64,.87) if not kind else l*.45,rng,rng.uniform(.16,.84))
                if not kind and rng.random()<.022:
                    stem=tip+Z*.034;g.tube([q,stem],[.001,.0006],4,rng)
                    for a in np.arange(5)*tau/5:g.blade(stem,horizontal(a)+Z*.18,.005,.0037,rng,.45,8,8)
    return g
def palette():
    return [material_wood(),leaf_material("R162 林下草本",(.095,.218,.025)),leaf_material("R162 林下草本",(.096,.200,.038),True),
            material("赤褐团粒",(.067,.029,.013),(.153,.088,.041),.85),material("透砂与石英",(.145,.096,.061),(.298,.262,.195),.72),
            material("湿叶蜷边",(.073,.028,.008),(.182,.077,.028),.70),material("枯黄断叶",(.149,.081,.023),(.31,.17,.05),.73),
            material("折落枝",(.044,.020,.008),(.163,.072,.026),.82),material("细白花冠",(.52,.48,.34),(.79,.80,.63),.49)]
def grounds(scene):
    supports=[];decks=[]
    for o in scene.objects:
        r=role(o)
        if r not in ("soil","paving","edge","water","city"):continue
        p=world_vertices(o);f=triangles(o);tri=p[f]
        if r=="water":
            good=(tri[:,:,2].min(1)>p[:,2].max()-.005)
        else:
            n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]
            good=abs(n)>1.e-7 if r=="soil" else n>1.e-7
        if not good.any():continue
        if r in ("paving","edge","water") or key(o) in ("R15/CITY/GROUND/carriageway","R15/CITY/GROUND/slow_grade_black"):
            decks.append(tri[good])
        elif r=="soil":supports.append(tri[good])
    def build(data):
        v=np.concatenate(data).reshape(-1,3)
        return BVHTree.FromPolygons(v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),all_triangles=True)
    return build(supports),build(decks)
def sample(t,x,y):
    p,n,_,_=t.ray_cast((x,y,45.),(0.,0.,-1.),90.)
    return (p.z,n if n.z>=0 else -n) if p else None
def apply(scene,floor,hard):
    data=np.load(DATA/"草地分组.npz")["extra"]
    p=palette()
    group=bpy.data.collections.new("R16.2 · 近地叶丛和腐殖质");scene.collection.children.link(group)
    stats={};labels=["草间散花","细茎匍匐","喜湿长叶","土砾碎叶"]
    for kind in range(4):
        name=labels[kind]
        lib=bpy.data.collections.new("R162 · "+name+" · 六组原型")
        for v in range(6):
            g=pieces(kind,random.Random(162566+kind*81+v*212),p)
            m=g.mesh(name+"_%d"%v,p,True);lib.objects.link(bpy.data.objects.new("R162_%d_%d"%(kind,v),m))
        nodes=group_tree(name,lib);nodes.name="R162 · "+name+" · 地面实例"
        # View-dependent cutoff only for genuine micro-objects; there is no billboard fallback.
        inp=next(n for n in nodes.nodes if n.type=="INSTANCE_ON_POINTS")
        camera=create(nodes,"GeometryNodeInputActiveCamera")
        wh=create(nodes,"GeometryNodeObjectInfo");assign(nodes,wh.inputs[0],camera.outputs[0])
        dist=vector(nodes,"DISTANCE",create(nodes,"GeometryNodeInputPosition").outputs[0],wh.outputs['Location'])
        assign(nodes,inp.inputs["Selection"],scalar(nodes,"LESS_THAN",dist,(20.,27.,36.,17.)[kind]))
        tidy(nodes)
        params=[];reject=0;largest=0.
        for x,y,_,variant,sz,angle in data[data[:,2]==kind]:
            q=sample(floor,x,y)
            if not q or q[1].z<.80 or sample(hard,x,y):reject+=1;continue
            z,n=q;radius=(.081,.14,.16,.145)[kind]*sz
            allowed=True
            for u,v in ((radius,0.),(-radius,0.),(0.,radius),(0.,-radius)):
                a=sample(floor,x+u,y+v)
                if not a or sample(hard,x+u,y+v) or abs(a[0]-z+(u*n.x+v*n.y)/n.z)>.007:
                    allowed=False;break
            if not allowed:reject+=1;continue
            rot=n.to_track_quat("Z","Y")@Euler((0,0,angle)).to_quaternion()
            params.append(((x,y,z-(.0007 if kind==3 else .0012)),int(variant),(sz,sz,sz),rot.to_euler()))
        obj=shoots_on_points("R162 · "+name,params,nodes);group.objects.link(obj)
        obj["component_id"]="R162/SOIL/"+str(kind);obj["entity_id"]="SYSU-SC-GROUNDCOVER"
        obj["geometry_revision"]="R162-DUFF-01";obj["evidence_state"]="inferred"
        obj["source_record_id"]="H371-ACT, AXIS-2022, spatial ground and canopy"
        obj["role"]="ground_micro"
        stats[name]={"count":len(params),"excluded":reject}
    return stats
