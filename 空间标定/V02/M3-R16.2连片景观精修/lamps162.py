"""Service lights attached to actual apertures or to modelled street furniture.
The locations in the planting verge are layout proposals, not surveyed infrastructure."""
import bpy,math,numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
import duff162,weather162
from capture162 import fields
from mathutils import Vector
from site_support import world_vertices,triangles
from math import pi,tau,cos,sin
DOC=DATA/"园路灯柱落位.json"
A="R162/FIXTURE/"
NIGHT="照明 · R16.2 园路留灯"
ENTRY="照明 · R16.2 伍沾德堂门廊"
CANDIDATES=[
 ('SY-01','松园湖东径小转角',312.56,358.04,0),
 ('SY-02','同舟轩小路斜接',322.87,367.25,1),
 ('SY-03','湖东北转角',300.96,371.03,1),
 ('SY-04','松园湖北岸树下',279.91,387.24,0),
 ('SY-05','松园湖东南步带',320.18,341.80,0),
 ('SY-06','松园路北侧林缘',338.05,334.50,1),
 ('SY-07','校友之家南侧草坡',340.08,353.64,1),
 ('SY-08','湖岸西折段林缘',256.82,372.8,0),
 ('SY-09','两馆间步道',372.4,347.2,1),
 ('SY-10','新体育馆西夹道',367.2,445.5,0),
 ('LN-01','铜像厅出门右侧',105.4,459.9,0),
 ('LN-02','逸仙西路东缘',120.06,470.12,1),
 ('LN-03','逸仙西路北转角',117.11,483.26,0),
 ('LN-04','北湖南横路南缘',133.10,482.23,0),
 ('LN-05','伍沾德堂南缘',109.3,439.0,1),
 ('LN-06','丰盛堂阶侧',48.9,413.0,0),
 ('LN-07','丰盛堂北小径',62.18,461.41,1),
 ('LN-08','逸仙路校道西带',109.38,420.8,0),
 ('LN-09','伍舜德馆东缘',95.4,365.45,1),
 ('LN-10','超泉小环路东',128.9,343.2,1),
 ('LN-11','岭南堂门侧',124.6,378.7,0),
 ('NL-01','北湖西转角',126.5,515.7,0),
 ('NL-02','西岸北段',141.85,588.,1),
 ('NL-03','北湖东岸',176.53,533.7,0),
 ('NL-04','园北路与逸仙路相交处',186.,550.6,1),
 ('NL-05','北湖东岸中段',188.4,579.,0),
 ('NL-06','北门下沉广场前东',185.9,631.5,1),
 ('NL-07','北门下沉广场前西',174.,632.9,1),
 ('NL-08','北湖西岸树际',125.,550.2,0)]
def study(s):
    from mathutils.bvhtree import BVHTree
    base,hard=duff162.grounds(s);grass=[]
    for f in fields(s):
        g=world_vertices(f);grass.append(g)
    pts=np.concatenate(grass)
    origins=np.array([t["root"][:2] for t in read(WORK/"乔木索引.json")])
    banks=[]
    # All existing active structure triangles near a candidate, regardless of nominal owner.
    for o in s.objects:
        if o.type!='MESH' or o.hide_render or not o.data.polygons:continue
        if not o.get('part_id') or not str(o.get('part_id')).endswith(("000002","000011","000010","000038","000037","000049","000274","000277","000278","000287","000289")):continue
        if duff162.role(o) or o.get('role') in ('furniture','equipment','ceiling'):continue
        lo,hi=[o.matrix_world@Vector(o.bound_box[j]) for j in (0,6)]
        if min(lo.z,hi.z)>22.:continue
        if not any(min(lo.x,hi.x)-5.<x<max(lo.x,hi.x)+5. and min(lo.y,hi.y)-5.<y<max(lo.y,hi.y)+5. for _,_,x,y,_ in CANDIDATES):continue
        xyz=world_vertices(o);bank=xyz[triangles(o)]
        banks.append(bank[bank[:,:,2].min(1)<22.])
    bank=np.concatenate(banks).reshape(-1,3);build=BVHTree.FromPolygons(bank.tolist(),np.arange(len(bank)).reshape(-1,3).tolist(),all_triangles=True)
    row=[];fail=[]
    for code,label,x,y,late in CANDIDATES:
        dx=(pts[:,0]-x)**2+(pts[:,1]-y)**2
        ok=np.where(dx<4.6**2)[0];test=[]
        for i in ok[np.argsort(dx[ok])[:760:2]]:
            xx,yy,zz=map(float,pts[i])
            treefloat=float(np.min(np.linalg.norm(origins-[xx,yy],axis=1)))
            if treefloat<1.74:continue
            q=duff162.sample(base,xx,yy)
            if not q or q[1].z<.986 or abs(q[0]-zz)>.18 or duff162.sample(hard,xx,yy):continue
            z=q[0]
            if build.ray_cast((xx,yy,z-.07),(0.,0.,1.),5.5)[0]:continue
            if any(build.find_nearest((xx,yy,z+dh),.48)[0] is not None for dh in (.248,1.06,1.85,2.6,3.23)):continue
            lows=[];edges=[]
            for j in range(12):
                v=tau*j/12;ux,uy=cos(v),sin(v)
                p=duff162.sample(base,xx+ux*.164,yy+uy*.164)
                if p:lows.append(p[0])
                for r in (.37,.86,1.7,2.65,3.24):
                    b=duff162.sample(hard,xx+ux*r,yy+uy*r)
                    if b and abs(b[0]-z)<.49:edges.append(r);break
            if len(lows)<12 or max(lows)-min(lows)>.035 or not edges or min(edges)<.60:continue
            cost=abs(min(edges)-1.)+.41*dx[i]+14*(max(lows)-min(lows))
            test.append((cost,dict(id=code,name=label,xyz=[xx,yy,z],pad_slope_delta=max(lows)-min(lows),
                                    tree_m=treefloat,estimated_paving_m=min(edges),late=bool(late),target=[x,y])))
        if test:row.append(min(test,key=lambda x:x[0])[1])
        else:fail.append(code)
    write(DOC,dict(source=read(CHECK/'样板二修.json')['sha'],placements=row,omit=fail,
        evidence='AXIS-2022-01 at campus pedestrian level for post vocabulary only. Exact siting, lighting and energy artistic estimates.'))
    print("verge fixtures",len(row),fail,flush=True)
def power(s,thing,prop,zone,day,dusk,night):
    thing.driver_remove(prop)
    d=thing.driver_add(prop).driver;d.type='SCRIPTED'
    for label,asset in [('time',weather162.STAGE),('enabled',zone)]:
        b=d.variables.new();b.name=label;b.type='SINGLE_PROP';u=b.targets[0];u.id_type="SCENE";u.id=s;u.data_path=f'["{asset}"]'
    d.expression=f'enabled*({day} if time<.5 else ({dusk} if time<1.5 else {night}))'
def pbr(name,c,rough,metal):
    mat=bpy.data.materials.new('R162 · '+name);mat.use_nodes=True;mat.diffuse_color=(*c,1.)
    b=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(*c,1.);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
    return mat,b
def profile(s):
    base=pbr("园路灯 · 雨淋底座",(.082,.076,.064),.59,.33)[0]
    rim=pbr("园路灯 · 铸边",(.071,.064,.048),.44,.69)[0]
    dark=pbr("园路灯 · 深绿漆",(.018,.029,.025),.415,.445)[0]
    m=[base,rim,dark]
    for state in (0,1):
        globe,b=pbr("园路灯 · 磨砂罩 "+str(state),(.525,.579,.558),.34,.0)
        b.inputs["Emission Color"].default_value=(1.,.708,.435,1.)
        power(s,b.inputs['Emission Strength'],'default_value',NIGHT,0,4.4,3.73 if state else .0)
        m.append(globe)
    return m
def pole(mats,state):
    from tree_geometry import Geometry
    import random
    g=Geometry();v=Vector;rng=random.Random(368)
    def profile(rows,material,sides=28,tilt=0,smooth=True):
        prev=None
        for z,r in rows:
            a=[g.vertex((r*cos(tau*j/sides+tilt),r*sin(tau*j/sides+tilt),z)) for j in range(sides)]
            if prev is None:g.face(a[::-1],material)
            else:
                for j in range(sides):g.face([prev[j-1],prev[j],a[j],a[j-1]],material,smooth=smooth)
            prev=a
        g.face(prev,material)
    profile([(-.042,.141),(.017,.157),(.034,.151),(.04,.121)],0,16)
    profile([(.034,.129),(.043,.135),(.056,.131),(.061,.109),(.077,.104),(.115,.102),(.138,.092),
             (.19,.083),(.27,.077),(.34,.072),(.403,.067),(.42,.081),(.447,.074),(.468,.054),
             (.603,.043),(2.72,.033),(2.76,.046),(2.77,.048),(2.79,.042),(2.809,.051),(2.84,.05),
             (2.88,.059),(2.905,.064)],2)
    for a in np.arange(8)*pi/4:
        u=v((cos(a),sin(a),0))
        def point(h,r):return u*r+v((0,0,h))
        g.tube([point(.105,.097),point(.17,.084),point(.38,.068),point(.428,.07)],[.012,.008,.006,.009],7,rng,1)
    profile([(2.887,.048),(2.905,.075),(2.941,.099),(2.951,.133),(2.967,.132)],1,8,pi/8,False)
    profile([(2.965,.116),(3.264,.167)],3+state,8,pi/8,False)
    for a in np.arange(8)*pi/4+pi/8:
        g.tube([v((cos(a)*.118,sin(a)*.118,2.955)),v((cos(a)*.167,sin(a)*.167,3.273))],[.007,.008],7,rng,2)
    profile([(3.259,.166),(3.275,.186),(3.284,.211),(3.294,.211),(3.310,.158),(3.371,.083),(3.407,.038),
             (3.419,.031)],2,8,pi/8,False)
    profile([(3.405,.021),(3.422,.026),(3.439,.018),(3.474,.004)],1,16)
    return g.mesh('R162 · 八棱灯帽与铸铁灯脚 '+str(state),mats)
def mark(o,code,role,source):
    o['component_id']=A+code;o['entity_id']='SYSU-SC-ENV-LIGHTS';o['source_record_id']=source
    o['geometry_revision']='R162-LIGHT-01';o['evidence_state']='inferred';o['role']=role
def spot(s,col,where,id,watts,dim,zone,source,angle,rad=.14,colr=(1.,.715,.49)):
    lamp=bpy.data.lights.new('R162 · '+id,'SPOT');lamp.color=colr;lamp.spot_size=math.radians(angle)
    lamp.spot_blend=.71;lamp.shadow_soft_size=rad
    power(s,lamp,'energy',zone,0,watts,dim)
    ob=bpy.data.objects.new('R162 · '+id,lamp);ob.location=where;col.objects.link(ob);mark(ob,id,'luminaire',source)
    return ob
def place(s):
    for k in (NIGHT,ENTRY):
        s[k]=1;s.id_properties_ui(k).update(min=0,max=1,default=1,description="参与既有时段控制，不单独改变日间值")
    col=bpy.data.collections.new("R16.2 · 园路与檐下分区照明");s.collection.children.link(col)
    mats=profile(s);poles=[pole(mats,j) for j in (0,1)]
    plan=read(DOC);data=plan['placements']
    for r in data:
        x,y,z=r['xyz'];k=r['id'];o=bpy.data.objects.new('R162 · '+r['name']+'立灯',poles[int(r['late'])]);o.location=(x,y,z)
        col.objects.link(o);mark(o,k,"garden_lamp_pole","AXIS-2022-01 + inferred verge seat")
        spot(s,col,(x,y,z+2.853),k+'/DOWN',57.8,40.1 if r['late'] else 0.,NIGHT,A+k,135,.163)
    # Use the actual circular diffuser centers and their seat height in the existing soffit.
    deck=next(o for o in s.objects if key(o)=='entry-canopy-downlights')
    m=deck.data;mat=deck.material_slots[1].material.copy();mat.name='R162 · 伍沾德堂檐下磨砂灯面'
    deck.material_slots[1].link='OBJECT';deck.material_slots[1].material=mat
    b=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs["Emission Color"].default_value=(1.,.841,.617,1.)
    power(s,b.inputs['Emission Strength'],'default_value',ENTRY,0,3.2,2.31)
    tri=world_vertices(deck)[triangles(deck)]
    mix=np.array([p.material_index for p in m.loop_triangles])
    pts=tri[mix==1].reshape(-1,3);centers=[]
    while len(pts):
        mask=np.linalg.norm(pts[:,:2]-pts[0,:2],axis=1)<.25
        group=pts[mask];pts=pts[~mask];p=(group.max(0)+group.min(0))*.5;p[2]=group[:,2].min()-.012
        centers.append(p)
    for i,p in enumerate(centers):
        spot(s,col,p,'E586/%02d'%i,8.55,6.4,ENTRY,key(deck),110,.041,(1.,.797,.57))
    assert len(centers)==20,len(centers)
    s.view_layers[0].update()
    return dict(physical=len(data),avoided=plan['omit'],canopy=centers)
if __name__=='__main__':
    from compose162 import reload
    study(reload(WORK/'连片远景.blend','连片远景'))
