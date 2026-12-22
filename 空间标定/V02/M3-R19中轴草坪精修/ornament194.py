"""Survey-based library threshold and planting. Garden elements stay outside the building collections."""
import sys,bpy,math,numpy as np,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grove194 import *
from finish194 import finish
from shots194 import cameras
def lamps(s,col,h):
 # Turned collar and socket profiles overlap the central shaft. The bent arm is a single sweep.
 steel=tint('铸铁深色',(.034,.044,.039),.45,.62,.29,2.)
 opal=tint('乳白玻璃',(.794,.805,.777),.317,.0,.058,2.,.00004)
 bronze=finish(288,'bronze','灯座');gray=finish(288,'tread','基脚')
 report0=[]
 for j,(zone,u,v)in enumerate([('04',11.934,7.069),('04',11.994,-7.58),('11',-6.23,1.96)]):
    x,y=pt(zone,u,v);z,k,*_=h.hit(x,y,26.,14.)
    assert k=='soil',(zone,u,v,z,k)
    B=Vector((x,y,z));g=Geometry();rng=random.Random(2800+j)
    def lathe(p,profile,slot,n=20):
        base=len(g.verts)
        for dh,r in profile:
            for i in range(n):g.vertex(p+flat(i*tau/n)*r+UP*dh)
        g.face(list(range(base+n-1,base-1,-1)),slot,smooth=False)
        for l in range(len(profile)-1):
            t=base+l*n
            for i in range(n):
                a=t+i;b=t+(i+1)%n;g.face([a,b,b+n,a+n],slot)
        g.face([t+n+i for i in range(n)],slot,smooth=False)
    lathe(B,[(-.143,.208),(.061,.204),(.094,.178)],3,12)
    lathe(B,[(.074,.146),(.139,.147),(.168,.134),(.199,.11),(.34,.087),(.508,.082),(.61,.094),(.637,.092),(.728,.065),(.77,.061),(2.462,.042),(2.488,.074),(2.55,.071),(2.58,.062),(2.744,.061),(2.788,.093),(2.815,.09)],0)
    for r in np.arange(0,tau,.5*pi):
        lathe(B+flat(r)*.121,[(.132,.012),(.159,.012)],2,6)
    if zone=='04':
        lathe(B,[(2.767,.046),(3.13,.041)],0)
        tops=[B+UP*3.108]
        for ang in [.46,.46+pi*.5,.46+pi,.46+pi*1.5]:
            e=flat(ang)
            a=B+UP*2.633;b=a+e*.263;c=B+UP*2.671+e*.387;d=B+UP*2.842+e*.387
            path=[a*(1-v)**3+b*3*(1-v)**2*v+c*3*(1-v)*v*v+d*v**3 for v in np.linspace(0.,1.,15)]
            g.tube(path,[.031]*len(path),10,rng,0,.0);tops.append(d-UP*.017)
        for p in tops:
            lathe(p,[(-.028,.047),(.008,.068),(.056,.118),(.079,.118)],0)
            lathe(p,[(.236-.195*cos(t),.195*sin(t))for t in np.linspace(.45,pi-.045,17)],1,22)
    else:
        lathe(B,[(2.797,.048),(2.91,.148),(2.944,.154)],0,8)
        lathe(B,[(2.93,.141),(3.289,.193)],1,8)
        for t in np.arange(0,2*pi-.1,pi/4):
            g.tube([B+UP*2.922+flat(t)*.143,B+UP*3.31+flat(t)*.197],[.012,.012],6,rng,0,.0)
        lathe(B,[(3.272,.201),(3.316,.243),(3.463,.069),(3.485,.065),(3.534,.034),(3.646,.006)],0,8)
    ob=put(col,'林间灯具'+str(j+1),zone,g.mesh('灯座、套口与弯臂',[steel,opal,bronze,gray]),'lamp')
    ob['daylight_off']=True
    report0.append(dict(obj=key(ob),contact=list(B),form='five' if zone=='04' else 'lantern'))
 return report0
def plant_edges(s,col,h):
 rng=random.Random(190406);U=rng.uniform;arr=[]
 grass=Geometry()
 mats=[leafmat('草坡 · 细叶'+str(i),c) for i,c in enumerate([(.024,.092,.027),(.034,.115,.031),(.057,.175,.043),(.111,.191,.046),(.074,.143,.026),(.039,.114,.042)])]
 for zone,count in [('04',2300),('11',1490),('91',930),('89',580)]:
    before=len(arr)
    for i in range(count):
        sign=rng.choice([-1.,1.])
        if zone=='04':
            u=U(4.25,23.63)
            if 9.03<u<11.62:continue
            edge=4.38 if u<9 else 7.12 if u<16.91 else 6.19
            v=sign*(edge+abs(rng.gauss(.72,.896)))-.022*u
            p=pt(zone,u,v)
        elif zone=='11':
            u=U(-12.8,-3.594);v=sign*(1.62+abs(rng.gauss(1.274,1.042)));p=pt(zone,u,v)
        else:
            if zone=='91':
                p=np.array([157.47177,-101.92358])+np.array([[.988983,.148026],[-.148026,.988983]])@np.array([U(-11,11),sign*U(5.48,7.221)])
                if abs(p[0]-158.5)<2.96 or p[1]<-109:continue
            else:
                p=np.array([209.95572,-83.93722])+np.array([[.980517,.196433],[-.196433,.980517]])@np.array([sign*U(6.679,8.58),U(-5.781,5.854)])
                if abs(p[1]+82.45)<2.2:continue
        x,y=p
        z,k,*_=h.hit(x,y,31,10)
        if k!='soil' or z<16:continue
        if zone=='04'and (u<9.5 and abs(v)<4.31 or 11.55<u<12.78 and abs(v)<7.137):continue
        if zone=='11'and abs(v)<1.72:continue
        v0=.5+.22*cos(x*1.54-.694*y)+.216*sin(x*1.864+y*1.293)+.09*sin(x*4+y*3)
        if U(-.1,1)>.15+v0:continue
        base=Vector((x,y,z-.019));arr.append((zone,list(base)))
        sc=U(.72,1.24)*(.81+.59*v0);leafcount=rng.randint(9,18)
        if rng.random()<.16:
            for a in range(9):
                leaflet(grass,base,a*2.399,U(.19,2.),rng,U(.173,.348)*sc,U(.026,.072),rng.choice([0,1,2,5]))
        else:
            for a in range(leafcount):
                theta=a*2.3999+U(-.37,.37)
                v=flat(theta);side=flat(theta+pi*.5)
                w=U(.011,.021)*sc;L=U(.126,.341)*sc;ht=U(.119,.389)*sc
                slots=rng.choice([0,1,1,2,2,2,3,4,5]);rows=[]
                for t in [0.,.3,.65,1.]:
                    a0=base+v*(L*(.15*t+.85*t*t))+UP*ht*(2.167*t-1.64*t*t)
                    dx=w*(.072 if t==1. else .76 if t==0 else 1.)
                    rows.append([grass.vertex(a0+.49*dx*side),grass.vertex(a0-.5*dx*side)])
                for r0,r1 in zip(rows,rows[1:]):grass.face([r0[0],r0[1],r1[1],r1[0]],slots)
    note(zone,'bed',len(arr)-before)
 ob=put(col,'斜坡与红楼边 · 带状细叶和阔叶', '04',grass.mesh('沿阶草',[*mats]),'underplant')
 ob['source']='lib193_7 / chen193_7 / WGB figure 1 / 304 forum. Local coverage inferred.'
 auditlog('新植地被根位',arr)
def inscription(s):
 o=s.objects['R17_Out_000288_000'];m=o.data;v=np.empty((len(m.polygons),3),'f');m.polygons.foreach_get('center',v.ravel())
 M=np.array(o.matrix_world);v=v@M[:3,:3].T+M[:3,3];o0,u,w=axes(4);x,y=((v[:,:2]-o0)@np.array([u,w]).T).T
 idx=np.empty(len(v),'i');m.polygons.foreach_get('material_index',idx)
 valid=(x>24.4)&(x<24.8)&(abs(y)<4.3)&(v[:,2]>30.34)&(v[:,2]<31.45)&(idx==16)
 idx[valid]=len(m.materials);m.materials.append(finish(288,'bronze','题字',1.72));m.polygons.foreach_set('material_index',idx);m.update();return int(valid.sum())
def run(s):
    h=Surface(s);col=group(s,'中轴 · 西阶及院落近景')
    lights=lamps(s,col,h)
    plant_edges(s,col,h)
    letters=inscription(s)
    auditlog('门前构件',dict(letters=letters,lights=lights))
    rows=cameras()
    keep={o['r193_shot']:o for o in s.objects if o.get('r193_shot')}
    container=next(o for o in s.collection.children if '50机位' in o.name)
    for k,n,eye,aim,lens,mode in rows.values():
        if k in keep:
            keep[k].name=k+' · '+n;continue
        c=bpy.data.cameras.new('194 / '+k);c.lens=lens;c.clip_start=.06;c.clip_end=1300
        cam=bpy.data.objects.new(k+' · '+n,c);cam.location=eye;cam.rotation_euler=(Vector(aim)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        cam['r193_shot']=k;container.objects.link(cam)
    container.name=f'核对 · 14区 {len(rows)}机位'
    s['r193_review']=f'14 areas, {len(rows)} fixed views. R19.4'
    auditlog('全部相机',rows)
    s.view_layers[0].update()
if __name__=='__main__':
 from base19 import openfile,save
 state=read(report/'接入过程.json');assert sha(job/'union.blend')==state['sha']
 s=openfile(job/'union.blend');assert not bpy.data.libraries
 run(s);save(model);note('final',sha(model))
