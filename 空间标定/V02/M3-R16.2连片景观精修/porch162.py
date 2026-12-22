"""Specific east entrance planters and reception counter, modelled from the 586 threshold datum."""
from project162 import *
import bpy,numpy as np,math,random
from mathutils import Matrix,Vector
from math import cos,sin,pi,tau
from site_support import world_vertices,triangles
from mathutils.bvhtree import BVHTree
from tree_geometry import Geometry,horizontal,leaf_material
from duff162 import material,mud_clod
from prop_mesh162 import Mesh
from lamps162 import pbr
prefix='R162/ARRIVAL/586/'
P=Vector((95.97583065,464.80963591,0.))
U=Vector((.97558647,-.21961566,0.));V=Vector((.21961566,.97558647,0.));Z=Vector((0,0,1))
def loc(x,y,z):return P+U*x+V*y+Z*z
def pens():
    g=Mesh()
    g.lathe([(0.,.028),(.002,.032),(.083,.037),(.088,.036),(.087,.033),(.006,.028)],'book_green',sides=36)
    rng=random.Random(162089)
    for j in range(5):
        u=Vector((cos(tau*j/5),sin(tau*j/5),0.))
        p=u*.014+Z*.006
        end=u*rng.uniform(.026,.044)+Z*rng.uniform(.137,.168)
        g.tube([p,end],[.0035,.0038],('black','red','blue','wood_b','ink')[j],10)
        g.tube([end,end+Z*.0064],[.0038,.0034],'screw',10)
    return g
def notebook():
    g=Mesh()
    w=.156;h=.219
    g.box((0,0,.00086),(w,h,.00172),'book_green',.0007)
    g.box((0,0,.00832),(w-.004,h-.003,.0133),'paper_edge',.0006)
    g.box((0,0,.01564),(w,h,.0015),'book_green',.00048)
    g.box((-.077,0,.0083),(.0022,h,.0147),'book_green',.0005)
    g.box((.008,.027,.01659),(.074,.030,.00059),'label',.00024)
    for j in range(3):g.box((.007,.022+j*.005,.016925),(.033+j*.007,.001,.0001),'rule',.00004)
    g.box((.047,0,.0172),(.0068,h-.0004,.00186),'rubber',.0003)
    q=Vector((-.048,-.015,.021));d=Vector((.11,.9939,0.))
    g.tube([q-d*.072,q-d*.063,q+d*.052,q+d*.069],[.001,.0042,.0042,.0031],'black',18)
    g.tube([q+d*.018+Z*.005,q+d*.054+Z*.005,q+d*.057+Z*.002],.0012,'stainless',10)
    return g
def cup():
    m=Mesh()
    m.lathe([(0,.027),(.002,.031),(.004,.031),(.007,.034),(.083,.039),(.086,.039),
            (.087,.038),(.087,.036),(.083,.035),(.010,.031),(.007,.029)],'ceramic',sides=52)
    m.lathe([(.0064,.0344),(.0085,.0345)],'book_green',sides=48)
    m.lathe([(.065,.034),(.066,.0347)],'brown',sides=54)
    pts=[(.036+cos(t)*.024,0,.045+sin(t)*.025) for t in np.linspace(-1.72,1.74,21)]
    m.tube(pts,.0044,'ceramic',14)
    return m
def identify(o,id,source,place):
    o["component_id"]=prefix+id;o["source_record_id"]=source;o["geometry_revision"]="R162-586-ARRIVAL-01"
    o["entity_id"]="SYSU-SC-DRAFT-BLDG-000011";o["support_surface"]=place
    o["associated_part_id"]="SYSU-SC-DRAFT-PART-000011";o['evidence_state']="inferred"
def florals(j,palette):
    rng=random.Random(553216+j)
    g=Geometry()
    # Small-leaved trained shrubs at the documented entrance, no copied dome canopy.
    for k in range(160):
        d=horizontal(k*2.4);r=rng.uniform(.002,.014)
        mud_clod(g,rng,d*(rng.random()**.5*.208)+Z*.366,r,r*rng.uniform(.71,1.15),rng.uniform(.004,.012),5)
    shoots=[]
    for k in range(9):
        radial=horizontal(k*2.398+j*.86)
        foot=radial*rng.uniform(.015,.095)+Z*.343
        center=radial*rng.uniform(.055,.136)+Z*rng.uniform(.49,.595)
        head=radial*(rng.uniform(.15,.276) if k>1 else .071)+Z*rng.uniform(.69,.85)
        g.tube([foot,center,head],[.016,.010,.004],9,rng)
        for div in range(6):
            phase=k*2.4+div*1.03
            p=center.lerp(head,rng.uniform(.13,.95));v=horizontal(phase)
            tip=p+v*rng.uniform(.054,.129)+Z*rng.uniform(.081,.213)
            g.tube([p,p.lerp(tip,.39)+v*.017,tip],[.005,.0034,.0017],6,rng)
            for a in range(3):
                shoot=tip+horizontal(phase+a*2.)*rng.uniform(.053,.119)+Z*rng.uniform(.013,.12)
                g.tube([tip,shoot],[.0024,.001],5,rng)
                for l in range(rng.randint(4,8)):
                    origin=tip.lerp(shoot,(l+.6)/8.)
                    length=rng.uniform(.036,.082)
                    orient=horizontal(phase+l*2.37)+Z*rng.uniform(-.36,.85)
                    g.blade(origin,orient,length,length*rng.uniform(.22,.43),rng,rng.random(),1,2,.47)
                if rng.random()<.046:
                    for n in range(5):g.blade(shoot,horizontal(phase+tau*n/5)+Z*.34,.016,.010,rng,.7,3,3)
    return g.mesh('586东庭 · 实叶盘枝 '+str(j),palette,True)
def container(i,palette):
    g=Geometry();rng=random.Random(1662+i)
    shape=[(0.,.128),(.009,.147),(.039,.15),(.054,.146),(.295,.205),(.355,.213),(.358,.224),
           (.378,.225),(.39,.219),(.388,.202),(.358,.198),(.096,.125)]
    prev=None
    for k,(h,r) in enumerate(shape):
        ring=[g.vertex((r*cos(tau*i/64),r*sin(tau*i/64),h)) for i in range(64)]
        if prev is None:g.face(ring[::-1],4)
        else:
            for j in range(64):g.face((prev[j-1],prev[j],ring[j],ring[j-1]),4,smooth=(k not in [3,6,9]))
        prev=ring
    g.face(ring,4)
    g.tube([Vector((0.,0.,.314)),Vector((0.,0.,.367))],[.2,.205],56,rng,5,ridges=0.)
    return g.mesh('586 雨篷下陶盆 '+str(i),palette)
def placement(s):
    by={key(o):o for o in s.objects if o.type=='MESH'}
    c=bpy.data.collections.new("R16.2 · 伍沾德堂入口与接待台");s.collection.children.link(c)
    bank={}
    def check(k,p,z):
        if k not in bank:bank[k]=BVHTree.FromPolygons(world_vertices(by[k]).tolist(),triangles(by[k]).tolist(),all_triangles=True)
        hit=bank[k].ray_cast((p[0],p[1],z+.034),(0,0,-1),.08)[0]
        assert hit is not None and abs(hit.z-z)<.005,(k,p,z,hit)
        return hit.z
    r={}
    for id,x,y,theta,make in [('茶杯',-8.625,-4.205,.61,cup),('登记簿',-8.726,-3.937,.123,notebook),('笔筒',-8.588,-2.816,.0,pens)]:
        p=loc(x,y,9.199);p.z=check("lobby-fixtures",p,9.199)
        o=make().object("伍沾德堂接待台 · "+id);o.location=p;o.rotation_euler.z=theta+math.atan2(U.y,U.x)
        c.objects.link(o);identify(o,id,'586 east lobby, inferred worktop use',"lobby-fixtures")
        o['room_id']='L1-FOYER';o['level_id']='L1';o['role']='reception_detail'
        r[id]=[list(p),'lobby-fixtures']
    # The entrance planter bark is authored at twig scale.
    # Compact shoots need the fine twig finish rather than a full-sized trunk atlas.
    m0=material("盆栽枝条",(.049,.025,.012),(.11,.071,.041),.67)
    pal=[m0,leaf_material("东口盆栽",(.088,.181,.033)),leaf_material("东口盆栽",(.099,.193,.038),True),
         material("残瓣微赭",(.216,.053,.025),(.48,.23,.081),.65),
         pbr("东口灰青釉陶",(.043,.152,.13),.326,.04)[0],material("盆面细土",(.077,.030,.017),(.109,.061,.018),.89)]
    for i in range(2):
        p=loc(1.18+(.046 if i else 0.),(-1,1)[i]*3.23,8.42)
        p.z=check('entry-east-steps',p,8.42)
        for n in range(18):assert abs(check('entry-east-steps',p+horizontal(n*tau/18.)*.143,8.42)-p.z)<.003
        for what,fn in [('绿釉陶盆',container),('小叶灌木',florals)]:
            name=what+str(i+1)
            mesh=fn(i,pal);o=bpy.data.objects.new("伍沾德堂东门 · "+name,mesh)
            c.objects.link(o);o.location=p
            identify(o,name,'011_学院东面.png / placement estimated, plant habit inferred','entry-east-steps' if fn==container else '绿釉陶盆'+str(i+1))
            o["role"]="canopy_planter"
            if fn==container:r[name]=[list(p),'entry-east-steps']
    import lamina162,herb162
    update=lamina162.apply(s,{o.data.name for o in c.objects if o['role']=='canopy_planter'})
    for o in c.objects:
        if o['role']=='canopy_planter':herb162.fold(o.data)
    s.view_layers[0].update()
    return r
