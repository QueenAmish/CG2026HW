"""小构件与坐标工具。各栋的平面、开间和翼体在各自独立脚本定义。"""
import bpy,json,sys,math,random,numpy as np
from math import sin,cos,pi,atan2,sqrt
from mathutils import Vector
from pathlib import Path
def read(f):return json.loads(f.read_text('utf8'))
def write(f,q):f.write_text(json.dumps(q,ensure_ascii=False,indent=1,default=lambda v:v.tolist()),'utf8')
class Part:
 def __init__(self,folder,scene):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.name=scene;s.unit_settings.system='METRIC'
    self.s=s;self.path=folder;self.r=read(folder/'campus_input.json')
    self.code=self.r['part_id'][-3:]
    self.C=bpy.data.collections.new('Campus_Model');s.collection.children.link(self.C)
    p=np.array(self.r['frozen_plan']['coordinates'][0][:-1]);self.o=p.mean(0)
    e=p[1]-p[0];e/=np.linalg.norm(e);self.m=np.array([e,[-e[1],e[0]]])
    self.mode='';self.groups={};self.start('基座','site','support')
    self.mat={};self.ids={};self.meta={k:self.r[k]for k in ['part_id','entity_id','geometry_revision']}
    self.meta.update(scene=scene,collection='Campus_Model',levels=[],rooms=[],control_points=[],paths=[],site_contacts=[])
    self.F=np.load(folder/'地表.npz')
    t=self.F['tri'].copy();t[:,:,:2]=(t[:,:,:2]-self.o)@self.m.T
    self.org=t[:,0];self.a=t[:,1]-t[:,0];self.b=t[:,2]-t[:,0]
    self.det=self.a[:,0]*self.b[:,1]-self.a[:,1]*self.b[:,0]
 def ground(self,x,y):
    u=x-self.org[:,0];v=y-self.org[:,1]
    a,b=self.a,self.b;r=(u*b[:,1]-v*b[:,0])/self.det;t=(v*a[:,0]-u*a[:,1])/self.det
    use=(r>=-1e-6)&(t>=-1e-6)&(r+t<=1.000001)
    z=(self.org[:,2]+a[:,2]*r+b[:,2]*t)[use]
    if not len(z):raise ValueError((x,y))
    return float(z.max())
 def pos(self,x,y,z):return [float(x*self.m[0,i]+y*self.m[1,i]+self.o[i]) for i in (0,1)]+[float(z)]
 def start(self,name,role='wall',walk='obstacle',room='',basis='Plan'):
    self.name=name;self.role=role;self.walk=walk;self.room=room;self.basis=basis
    self.v=[];self.f=[];self.slt=[];self.tones=[]
 def poly(self,p,fs,mat):
    n=len(self.v);self.v.extend(p);self.f.extend([tuple(i+n for i in f)for f in fs]);self.slt.extend([mat]*len(fs))
 def solid(self,P,Q,m):
    n=len(P);self.poly(P+Q,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n)],m)
 def box(self,x,y,z,w,d,h,m='brick',a=0):
    if min(w,d,h)<.0001:return
    X,Y=cos(a)*w*.5,sin(a)*w*.5;U,V=-sin(a)*d*.5,cos(a)*d*.5
    p=[(x+i*X+j*U,y+i*Y+j*V,z-h*.5) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    self.solid(p,[(x,y,z+h)for x,y,z in p],m)
 def rod(self,p,q,r,m='wood',r2=None,n=12):
    a=Vector(p);b=Vector(q);t=(b-a).normalized()
    if (a-b).length<.0001:return
    u=t.orthogonal().normalized();v=t.cross(u)
    def ring(o,d):return [tuple(o+u*(d*cos(pi*2*i/n))+v*(d*sin(pi*2*i/n)))for i in range(n)]
    self.solid(ring(a,r),ring(b,r if r2 is None else r2),m)
 def panel(self,p,t,m):
    self.solid([tuple(np.array(v)-[0,0,t])for v in p],p,m)
 def end(self,bev=0):
    assert self.f,self.name
    cid='R194/'+self.code+'/'+self.name
    assert cid not in self.ids,cid
    m=bpy.data.meshes.new(cid)
    m.from_pydata([self.pos(*v)for v in self.v],[],self.f)
    o=bpy.data.objects.new(cid,m);self.C.objects.link(o)
    o['part_id']=self.r['part_id'];o['component_id']=cid;o['entity_id']=self.r['entity_id'];o['geometry_revision']=self.r['geometry_revision']
    o['role']=self.role;o['walk_role']=self.walk;o['source_ids_json']=json.dumps([self.basis]);o['evidence_state']='photo_estimated' if self.basis=='Photo'else 'inferred'
    o['unit_name']=self.name
    if self.room:o['room_id']=self.room
    names=list(dict.fromkeys(self.slt))
    for k in names:
        if k not in self.mat:
            q=bpy.data.materials.new(self.code+' · '+k)
            v={'glass':.33,'wood':.48,'metal':.31,'tile':.51,'brick':.67,'fabric':.49,'joint':.36,'white':.89,'screen':.15,'bronze':.28,'soil':.34,'stone':.55,'slate':.38,'roof':.47,'paint':.81,'wood_light':.65}.get(k,.71)
            q.diffuse_color=(v*.94,v*.97,v,1)if k=='glass'else(v,v,v,1);q['finish194']=k;self.mat[k]=q
        m.materials.append(self.mat[k])
    m.polygons.foreach_set('material_index',np.array([names.index(k)for k in self.slt],'i'));m.update()
    if bev:
        mod=o.modifiers.new('边口','BEVEL');mod.width=bev;mod.segments=2;mod.limit_method='ANGLE';mod.angle_limit=.54
    self.ids[cid]=o
    if self.role in ('floor','wall','roof','stair')and len(self.meta['control_points'])<15:
        j=len(self.v)//3
        self.meta['control_points'].append(dict(component_id=cid,vertex_index=j,expected_xyz=self.pos(*self.v[j])))
    return cid
 def level(self,k,z):self.meta['levels'].append(dict(id=k,floor_z_m=z,state='inferred'))
 def route(self,id,level,pts):
    self.meta['paths'].append(dict(id=id,level=level,points=[self.pos(*p)for p in pts],clearance_m=.215))
 def contact(self,name,x,y,z):
    self.meta['site_contacts'].append(dict(id=name,xyz=self.pos(x,y,z)))
 def furniture(self,lv,r,use,name):
    self.start(lv+'-'+r,'furniture','obstacle',lv+'/'+r);self.info=(lv,r,use,name)
 def done(self):
    lv,r,u,n=self.info;cid=self.end(.003)
    self.meta['rooms'].append(dict(id=lv+'/'+r,level=lv,name=n,use=u,state='inferred',fixture_ids=[cid]))
 def save(self):
    self.s['part_id']=self.r['part_id'];self.s.view_layers[0].update()
    write(self.path/'model.json',self.meta);bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(self.path/'model.blend'),compress=True)
 def chair(self,x,y,z,a=0):
    def t(i,j):return x+i*cos(a)-j*sin(a),y+i*sin(a)+j*cos(a)
    self.box(x,y,z+.442,.46,.45,.064,'fabric',a)
    for i in (-.184,.184):
        for j in (-.17,.17):self.box(*t(i,j),z+(.405 if j>0 else .21),.038,.038,.81 if j>0 else .42,'wood',a)
    for d in (.638,.745,.82):self.box(*t(0,.176),z+d,.449,.048,.064,'wood',a)
 def desk(self,x,y,z,a=0,screen=True,w=1.44,d=.72):
    def t(i,j):return x+i*cos(a)-j*sin(a),y+i*sin(a)+j*cos(a)
    self.box(x,y,z+.738,w,d,.055,'wood_light',a)
    for s in (-1,1):self.box(*t(s*(w*.5-.09),0),z+.362,.066,d-.1,.724,'wood',a)
    if screen:
        self.box(*t(.03,-.095),z+.787,.24,.18,.04,'metal',a);self.box(*t(.03,-.15),z+.9,.044,.05,.258,'metal',a)
        self.box(*t(.03,-.125),z+1.112,.54,.048,.336,'metal',a);self.box(*t(.03,-.099),z+1.112,.513,.008,.308,'screen',a)
        self.box(*t(0,.139),z+.78,.393,.127,.026,'metal',a);self.box(*t(.326,.146),z+.78,.065,.103,.031,'metal',a)
 def shelf(self,x,y,z,a=0,w=1.34,h=1.89,books=True):
    def t(i,j):return x+i*cos(a)-j*sin(a),y+i*sin(a)+j*cos(a)
    for i in (-1,1):self.box(*t(i*(w*.5-.023),0),z+h/2,.046,.405,h,'wood',a)
    self.box(*t(0,.194),z+h/2,w-.092,.025,h,'wood',a)
    rng=random.Random(round(x*71+y*117+z*21))
    for j in range(6):
        top=.09+(h-.12)*j/5;self.box(x,y,z+top,w-.092,.374,.035,'wood_light',a)
        if j<5 and books:
            p=-w/2+.053
            for i in range(25):
                ww=rng.uniform(.038,.091);hh=rng.uniform(.197,min(.31,(h-.12)/5-.042))
                if p+ww>w*.5-.09:break
                self.box(*t(p+ww/2,-.028),z+top+.0175+hh/2,ww-.004,.243,hh,rng.choice(['book','fabric','paper','slate','wood']),a);p+=ww
 def wall(self,X,Y,theta,span,z,H,openings=(),D=.276,mat='brick'):
    # Each tuple is an actual opening in the wall, with optional segmental arch rise.
    A=cos(theta);B=sin(theta)
    def block(l,r,a,b):
        t=(l+r)*.5
        self.box(X+A*t,Y+B*t,(a+b)/2,r-l,D,b-a,mat,theta)
    left=-span*.5
    for t,w,lo,hi,rise in sorted(openings):
        assert t-w/2>=left-1.e-4 and t+w/2<=span/2+.001,(self.name,t,w,left,span)
        block(left,t-w/2,z,z+H);block(t-w/2,t+w/2,z,z+lo)
        if not rise:block(t-w/2,t+w/2,z+hi,z+H)
        else:
            def arch(i):return t-w/2*cos(i*pi/32),z+hi+rise*sin(i*pi/32)
            def p(a,b,c):return (X+A*a-B*c,Y+B*a+A*c,b)
            for i in range(32):
                a,b=arch(i);c,d=arch(i+1)
                self.solid(*[[p(a,b,e),p(a,z+H,e),p(c,z+H,e),p(c,d,e)]for e in (-D/2,D/2)],mat)
        left=t+w/2
    block(left,span/2,z,z+H)
 def trim(self,X,Y,theta,z,op,frame='wood',kind='window',bars=3,panes=3):
    # Local exterior at negative perpendicular.
    t,w,lo,hi,rise=op;A=cos(theta);B=sin(theta)
    def p(x,y,h):return (X+A*(x+t)-B*y,Y+B*(x+t)+A*y,z+h)
    def b(x,y,h,w,d,l,k):self.box(*p(x,y,h),w,d,l,k,theta)
    win=kind=='window';door=kind=='entry'
    for s in (-1,1):b(s*(w*.5-.034),0,(lo+hi)/2,.068,.148,hi-lo,frame)
    b(0,0,hi-.038,w-.132,.14,.076,frame)
    if win:
        b(0,0,lo+.035,w-.136,.141,.07,frame);b(0,-.075,lo-.046,w+.19,.31,.092,'stone')
        b(0,.019,(lo+hi)/2,w-.132,.024,hi-lo-.13,'glass')
        for i in range(1,bars):b((w-.13)*(i/bars-.5),-.039,(lo+hi)/2,.038,.056,hi-lo-.122,frame)
        for j in range(1,panes):b(0,-.061,lo+.068+(hi-lo-.13)*j/panes,w-.125,.038,.037,frame)
    else:
        for s in [-1,1]if door else [1]:
            length=(w-.14)*(.5 if door else .93)
            x=(w/2-.096)*s
            b(x,.065+length*.5,(hi+lo)*.5,.055,length,hi-lo-.055,frame)
            for h in [.42,1.21,1.83]:
                b(x-s*.032,.065+length*.5,lo+h,.014,length*.78,.48,'wood_light')
            b(x-s*.062,length-.034,lo+1.04,.083,.032,.133,'bronze')
    if rise:
        wid=.145 if door else .107
        for j in range(32):
            def rim(i,dr,d):return p(-(w*.5+dr)*cos(pi*i/32),d,hi+(rise+dr)*sin(pi*i/32))
            self.solid(*[[rim(j,0,e),rim(j,wid,e),rim(j+1,wid,e),rim(j+1,0,e)]for e in [-.186,-.127]],'stone'if door else'brick_trim')
            self.solid(*[[rim(j,-.044,e),rim(j,0,e),rim(j+1,0,e),rim(j+1,-.044,e)]for e in [-.046,.043]],frame)
        self.solid(*[[p(-w*.5*cos(pi*i/32),d,hi+rise*sin(pi*i/32))for i in range(33)]for d in (0,.017)],'glass')
        for j in [1,2,3]:
            a=pi*j/4;self.rod(p(0,-.018,hi),p(-.5*w*cos(a),-.018,hi+rise*sin(a)),.016,frame)
    elif win:b(0,-.126,hi+.049,w+.21,.138,.098,'brick_trim')
 def post(self,x,y,z,h,r=.16,c='white'):
    for l,u,r0,r1 in [(0,.08,1.44,1.44),(.08,.16,1.27,1.08),(.16,.22,1.1,1.1),(.22,h-.24,1,.87),(h-.24,h-.177,.99,.99),(h-.177,h-.08,.94,1.36)]:
        self.rod((x,y,z+l),(x,y,z+u),r*r0,c,r*r1,24)
    self.box(x,y,z+h-.04,2.79*r,2.79*r,.08,c)
 def hip(self,x,y,L,W,z,rise,ridge):
    assert L>ridge>0
    def a(i,j):return (x+i*L*.5,y+j*W*.5,z)
    def top(i):return(x+i*ridge*.5,y,z+rise)
    for s in [-1,1]:
        q=[a(-1,s),a(1,s),top(1),top(-1)];r=[a(s,-1),a(s,1),top(s)]
        self.panel(q if s<0 else q[::-1],.151,'roof');self.panel(r if s>0 else r[::-1],.151,'roof')
        for j in [-1,1]:
            self.rod(a(j,s),top(j),.093,'ridge',.116,14)
        self.box(x,y+s*W/2,z-.157,L,.111,.181,'wood');self.box(x+s*L/2,y,z-.153,.108,W,.178,'wood')
        for u in np.linspace(-L*.5+.09,L*.5-.09,int(L/.175)):
            t=min(1.,(L-2*abs(u))/(L-ridge))
            self.rod((x+u,y+s*(W*.5+.059),z-.006),(x+u,y+s*W*.5*(1-t),z+rise*t),.046,'roof',n=8)
        for u in np.linspace(-W*.5+.092,W*.5-.092,int(W/.177)):
            t=1-2*abs(u)/W
            self.rod((x+s*(L*.5+.06),y+u,z-.005),(x+s*(L*.5-(L-ridge)*.5*t),y+u,z+rise*t),.045,'roof',n=8)
    self.rod(top(-1),top(1),.131,'ridge',n=16)
 def site_strip(self,name,x,y,z,w,d,mat='stone'):
    self.start(name,'site','support',basis='Site');self.box(x,y,z-.084,w,d,.168,mat);self.end()
 def path_paving(self,name,rect,nx,ny):
    self.start(name,'site','support',basis='Site')
    a,b,c,d=rect
    for x in np.linspace(a,b,nx+1)[:-1]:
        for y in np.linspace(c,d,ny+1)[:-1]:
            p=[(i,j,self.ground(i,j)+.012)for i,j in [(x,y),(x+(b-a)/nx-.003,y),(x+(b-a)/nx-.003,y+(d-c)/ny-.003),(x,y+(d-c)/ny-.003)]]
            self.panel(p,.116,'stone')
    self.end(.001)
