"""First Teaching Hall: registered commuter cycles and worn parking markings, optional scene layer."""
import sys,bpy,math,numpy as np,bmesh,random,hashlib
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from math import sin,cos,tau,radians
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
import edition171 as ed
from ground17 import pull
from north_io17 import get_xyz
from prop_mesh162 import Mesh,PALETTE
from prop_assets162 import make,contact_points
import surface171
G='R17.1 · 一教西廊车位与通勤车'
P='R171/000291/L25/'
PATH=PLAN/'一教停放位置.json'
D=read(PATH)
Q=np.array(D['su']);O=np.array(D['frame'])
LOT=P+'PARK/SOUTH'
ID='R171/000291/L02/APRON-PAVING'
EDGE='R171/000291/L02/APRON-BEARING'
ASSET=TEMP/'一教西廊单车及线位.blend'
CHECK=VER/'西廊停放与通行复核.json'
COVERS=PLAN/'一教车口平接.npz'
def xy(s,u):return np.array([s,u])@Q+O
def at(x,y,z):return (*xy(x,y),z)
def bvh(obj):
    me=obj.data;me.calc_loop_triangles()
    return BVHTree.FromPolygons(get_xyz(obj),pull(me.loop_triangles,'vertices','i',3),all_triangles=True)
def grade_for(obs):
    trees=[(cid(o),bvh(o))for o in obs if cid(o)in (ID,EDGE,LOT)]
    def where(xy):
        hits=[(tree.ray_cast((*xy,18.18),(0.,0.,-1.),2.)[0],name)for name,tree in trees]
        return max(((float(v.z),name)for v,name in hits if v is not None),default=(None,''))
    return where
def codes():
    for k,c in [('lime',(.31,.59,.033)),('coral',(.52,.048,.016)),('jet',(.015,.022,.029)),('sky',(.01,.27,.68)),
       ('cobalt',(.012,.114,.51)),('navy',(.019,.046,.176)),('ivory',(.66,.658,.569)),('teal',(.01,.29,.331))]:
        PALETTE['cycle'+k]=('通勤车 · '+k,c,.324,.37,(38,29,103),.00009,(.27,.27,.24))
    PALETTE['rail_worn']=('褪色低栏杆',(.242,.308,.293),.473,.57,(86,7.1,204),.00022,(.20,.092,.035))
    PALETTE['laybay']=('西侧细粒石面',(.205,.201,.196),.731,.08,(117,103,121),.00107,(.29,.271,.235))
    PALETTE['edgepaint']=('黄线褪色边',(.433,.301,.079),.759,.04,(62,91,141),.00087,(.39,.377,.296))
    PALETTE['edgepaint2']=('通勤停放浅黄漆',(.548,.404,.109),.735,.03,(180,72,71),.00076,(.304,.279,.185))
    PALETTE['rust']=('车架旧损边',(.121,.052,.023),.75,.32,(46,22,34),.00041,(.38,.28,.15))
def save_obj(col,obj,k,role):
    col.objects.link(obj)
    obj['component_id']=P+k;obj['evidence_state']='inferred';obj['part_id']='SYSU-SC-DRAFT-PART-000291'
    obj['entity_id']='SYSU-SC-DISPLAY-348-WEST';obj['geometry_revision']='L25-COURT-V1'
    obj['source_record_id']='同址一教西廊现场照片 · '+D['source'];obj['role']=role
    obj['r171_site_detail']='停放和行人流量随时间改变。照片支持场景类别，款式、车数、线位、压印和尺寸推定。'
    return obj
def mount(col,mesh,k,role,label):
    holder=np.asarray(mesh.vertices)
    center=np.round(holder.mean(0))
    mesh.vertices=(holder-center).tolist()
    ob=mesh.object(label);ob.location=center
    return save_obj(col,ob,k,role)
def shoulder(col):
    assert digest(COVERS)==D['kit']
    src=np.load(COVERS)
    f=src['f'];v=src['top'];n=len(v)
    g=Mesh()
    face=f.tolist()+(n+f[:,::-1]).tolist()
    for a,b in zip(src['edge'],np.roll(src['edge'],-1)):face.append([int(a),int(b),int(b+n),int(a+n)])
    g.add(np.r_[v,src['base']].tolist(),face,'laybay',.26)
    o=mount(col,g,'PARK/SOUTH','site','一教 · 车位侧翼承托')
    bm=bmesh.new();bm.from_mesh(o.data)
    assert all(edg.is_manifold for edg in bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
    o.data.update();return o
def bicycle(i,row,col,place):
    ss,uu,angle,size,paint,diamond,basket,side=row
    params=dict(kind='bicycle',variant='diamond'if diamond else 'step_through',stand_side=side)
    g=make(params)
    frame='cycle'+paint
    g.materials=[frame if q in ('blue_paint','cream_paint')else q for q in g.materials]
    # Stamped bell, internal cable, sidewall reflectors, mudguard stay, rear hub lock.
    bar=.924 if diamond else .987
    g.lathe([(-.015,.008),(-.006,.022),(.004,.024),(.012,.02),(.017,.011),(.019,.003)],'zinc',(.305,.16,bar+.041),26,.35)
    g.tube([(.297,.137,bar+.017),(.305,.16,bar+.039)],.007,'black',9,.31)
    g.tube([(-.25,.04,.711),(-.194,.064,.508),(-.14,.069,.316)],.0034,'black',8,.25)
    g.tube([(-.59,-.037,.589),(-.554,-.046,.602),(-.511,-.041,.596)],.009,'black',11,.22)
    g.tube([(-.59,-.037,.589),(-.59,.032,.592),(-.511,.037,.58),(-.511,-.041,.596)],.007,'black',11,.31)
    for wi,X in enumerate([-.54,.54]):
        a=.83+i*1.523+wi*.675
        st=(X+.20*cos(a),.0,(.340 if diamond else .334)+.20*sin(a))
        g.box(st,(.064,.013,.025),'ochre',.006,.27,Matrix.Rotation(-a,3,'Y'))
    if basket:
        # Tapered wire baskets on the fork, with a rolled rim and small mounting yoke.
        hull=[]
        for z,dx,dy in [(.744,.119,.121),(.921,.144,.162)]:
            ring=[]
            for j in range(24):
                a=tau*j/24
                ring.append((.55+dx*math.copysign(abs(cos(a))**.62,cos(a)),dy*math.copysign(abs(sin(a))**.62,sin(a)),z))
            hull.append(np.array(ring))
        for j,t in enumerate(np.linspace(0,1.,7)):
            w=hull[0]*(1.-t)+hull[1]*t
            g.tube(w.tolist(),.0053 if j in [0,6]else .00137,'black',9 if j in [0,6]else 5,.30,True)
        for j in range(24):
            g.tube([hull[0][j],hull[1][j]],.00176,'black',5,.28)
        for j in (-1,1):
            g.tube([(.535,j*.065,.345),(.65,j*.077,.70),(.643,j*.089,.745),(.422,j*.095,.743),(.326,j*.034,.742)],.004,'black',8,.24)
        for y in np.linspace(-.091,.091,8):
            g.tube([(.447,y,.746),(.65,y,.746)],.0017,'black',5,.31)
        if basket==2:
            g.box((.545,0.,.846),(.211,.189,.191),'blue_paint',.018,.28,None,5)
            g.box((.55,0.,.937),(.204,.20,.037),'reflector',.011,.36,None,4)
    if i in [1,3,6]:
        g.tube([(-.64,.055,.334),(-.639,.064,.427),(-.60,.058,.44),(-.523,.051,.4),(-.466,.031,.389)],.008,'rust',8,.33)
    # Set the wheels upright on the actual ground chord and tip onto a compliant stand; no floating wheel.
    yaw=radians(angle)
    axis=(-Q[0]*cos(yaw)+Q[1]*sin(yaw))
    across=np.array([-axis[1],axis[0]])
    center=xy(ss,uu)
    support_local=np.array(contact_points(params))
    contacts=center+support_local@np.stack([axis,across])*size
    heights=np.array([place(pt)[0] for pt in contacts])
    assert all(h is not None for h in heights)
    slope=(heights[1]-heights[0])/(1.08*size)
    pitch=math.atan(slope)
    roll=-side*(.044+.01*(i%4))
    basis=Matrix.Rotation(math.atan2(*axis[::-1]),3,'Z')@Matrix.Rotation(-pitch,3,'Y')@Matrix.Rotation(roll,3,'X')
    p=np.asarray(g.vertices);height=(heights[1]+heights[0])*.5-.001
    stance=(abs(p[:,0]+.362)<.09)&(p[:,1]*side>.154)&(p[:,2]<.08)
    shaped=p*size@np.asarray(basis).T+[center[0],center[1],height]
    stance_height=place(shaped[stance,:2].mean(0))[0]
    shaped[stance,2]+=(stance_height-.001-shape_min(shaped[stance,2]))
    g.vertices=shaped.tolist()
    o=mount(col,g,'BIKE/'+str(i+1).zfill(2),'commuter_bicycle','一教 · 通勤车 %02d · '%(i+1)+paint)
    q=[]
    for index,(u,v)in enumerate(support_local):
        mask=stance if index==2 else (abs(p[:,0]-u)<.12)&(p[:,2]<.041)&(abs(p[:,1])<.057)
        pick=np.flatnonzero(mask)[np.argmin(shaped[mask,2])]
        q.append(int(pick))
    o['r171_wheel_and_stand']=q;o['r171_su']=(ss,uu);o['r171_class']=frame
    return o
def shape_min(a):return float(a.min())
def mark(g,start,end,width,drape,rng,tone='edgepaint2'):
    a,b=np.array(start),np.array(end);direction=b-a;L=np.linalg.norm(direction)
    norm=np.array([-direction[1],direction[0]])/L
    count=math.ceil(L/.055);rows=[]
    for t in np.linspace(.003,.997,count+1):
        pt=a+direction*t
        points=[pt+norm*width*(-.5+rng.uniform(-.044,.044)),pt+norm*width*(.5+rng.uniform(-.044,.044))]
        points=[xy(*p)for p in points]
        h=[drape(x)[0]for x in points]
        if any(z is None for z in h):rows.append(None);continue
        rows.append([(*q,z+.0016)for q,z in zip(points,h)])
    for u,v in zip(rows,rows[1:]):
        if u is None or v is None or rng.random()<.018:continue
        pp=np.array([u[0],u[1],v[1],v[0]])
        if np.ptp(pp[:,2])>.024:continue
        g.add(np.r_[pp,pp-[.0,.0,.00235]].tolist(),[(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)],tone if rng.random()>.168 else 'edgepaint',rng.uniform(.2,.88))
def strips(col,place):
    g=Mesh();rng=random.Random(171348)
    for a,b in [(-14.74,-10.05),(-7.20,-3.76),(3.86,7.10)]:
        for c in [-2.53,-.267]:
            mark(g,(c,a),(c,b),.063,place,rng)
        for u in [a+.035,b-.035]:mark(g,(-2.498,u),(-.301,u),.059,place,rng)
    m=mount(col,g,'PARK/MARKS','layby_markings','一教 · 分段停车黄线')
    b=bmesh.new();b.from_mesh(m.data);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m.data);b.free();m.data.update()
    # Two separate, short galvanized rails. The vital central axis remains available.
    g=Mesh();stand=[]
    for start,end in [(-13.85,-10.56),(4.17,6.86)]:
        curve=[]
        for i,t in enumerate(np.linspace(start,end,4)):
            pt=xy(-.155,t);h=place(pt)[0]
            p=(*pt,h+.241);stand.append((list(pt),h))
            g.tube([(*pt,h-.008),p],.016,'rail_worn',12,.52)
            g.tube([(*pt,h-.006),(*pt,h+.01)],.042,'black',16,.33)
            g.tube([(*pt,h+.20),(*pt,h+.237)],.018,'reflector',12,.35)
            curve.append(p)
        g.tube(curve,.0165,'rail_worn',16,.47)
    o=mount(col,g,'PARK/RAILS','cycle_rails','一教 · 车位矮横栏')
    o['r171_foot_checks']=json.dumps(stand)
def install(scene):
    codes()
    with bpy.data.libraries.load(str(ed.l02_finish.ASSET),link=False) as (a,d):d.collections=[ed.l02_finish.GROUP]
    scene.collection.children.link(d.collections[0]);scene.view_layers[0].update()
    col=bpy.data.collections.new(G);scene.collection.children.link(col)
    col['r171_asset']=D['source']
    shoulder(col);scene.view_layers[0].update()
    where=grade_for(scene.objects)
    strips(col,where)
    for i,row in enumerate(D['parked']):bicycle(i,row,col,where)
    scene.view_layers[0].update()
    return col
def apply(scene):
    if not scene.collection.children.get(G):
        with bpy.data.libraries.load(str(ASSET),link=False) as (a,d):d.collections=[G]
        scene.collection.children.link(d.collections[0]);scene.view_layers[0].update()
    return review(scene)
def review(scene):
    col=scene.collection.children.get(G)
    if col is None:return dict(passed=False,reason='no cycle collection')
    controls=[];stands=[];errors=[];gaps=[]
    where=grade_for(scene.objects)
    for o in col.objects:
        verts=get_xyz(o);me=o.data
        if not len(me.polygons):errors.append([cid(o),'no faces'])
        if o.get('r171_wheel_and_stand'):
            q=[]
            for ix in o['r171_wheel_and_stand']:
                xyz=verts[ix];z,k=where(xyz[:2])
                assert z is not None
                err=float(xyz[2]-z)
                q.append(dict(point=xyz,material=k,delta_m=err,vertex=ix));gaps.append(err)
                if abs(err)>.01:errors.append((cid(o),ix,err))
            su=(verts[:,:2]-O)@Q.T
            if abs(su[:,1]).min()<3.36 or su[:,0].min()<-2.787 or su[:,0].max()>-.10:errors.append((cid(o),'overrun',su.min(0),su.max(0)))
            controls.append(dict(id=cid(o),faces=len(me.polygons),control=q))
        if o.get('r171_foot_checks'):
            for p,z in json.loads(o['r171_foot_checks']):
                zz=where(p)[0]
                stands.append(abs(zz-z))
    tally=len(controls)==8 and len(stands)==8 and max(stands)<.0002 and len(gaps)==24
    return dict(passed=bool(tally and not errors),invalid=errors,control=controls,stance_error_m=max(map(abs,gaps)),clear_width_m=6.72,markings_and_rails=True,bearing_rail_errors=stands)
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    c=install(s);p=review(s);print('early',p['passed'],p['invalid'][:3],p['stance_error_m'],flush=True)
    assert p['passed']
    bpy.data.libraries.write(str(ASSET),{c},fake_user=True,compress=True)
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    with bpy.data.libraries.load(str(ed.l02_finish.ASSET),link=False) as (a,d):d.collections=[ed.l02_finish.GROUP]
    s.collection.children.link(d.collections[0]);s.view_layers[0].update()
    a=apply(s);a['sha']=digest(ASSET);a['sources']=D;write(CHECK,a)
    print('registered',len(a['control']),a['stance_error_m'],a['invalid'][:3],flush=True)
    assert a['passed']
if __name__=='__main__':main()
