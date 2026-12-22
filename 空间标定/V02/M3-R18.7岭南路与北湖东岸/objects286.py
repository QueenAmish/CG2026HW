"""Per-building XYZ in the 392 survey axes. Geometry operations are components, never storey presets."""
from basis286 import *
import random
from math import tau,cos,sin,pi
idkey='000286'
reg=kit.Registry(origin,axes[0],axes[1])
sources=['CAD21','AIR21','AIR24','ORTHO']
levels=[];paths=[];contacts286=[];openings=[];sections=[];stops={}
def part(code,title,role,level=None,indoor=False,walk=None,room=None,ref=None,state=None):
 group='interior' if indoor else 'exterior'
 if not state:state='inferred'if indoor or ref==['DESIGN']else 'photo_estimated'
 return reg.component(code,title,role,level,group,state,ref or (['DESIGN']if indoor else sources),walk,room)
def xyz(x,y,z):return [float(a)for a in reg.out(x,y,z)]
def path(n,l,c,clear=.21,room=None):
 paths.append(dict(id=n,level=l,points=[xyz(*a)for a in c],clearance_m=clear,room_id=room))
def mark(key,p):
 contacts286.append(dict(id=key,xyz=xyz(*p)))
def floorid(n,j):return ('LH'if n==392 else 'YP')+str(j)
def altitude(n,j):return (5.425+(j-1)*3.62)if n==392 else (4.775+(j-1)*4.32)
def addbox(add,m,x,y,z,w,d,h,bevel=0.):
 a=(x-w*.5,y-d*.5,x+w*.5,y+d*.5,z,z+h)
 add(m,kit.eased(*a,bevel) if bevel else kit.cube(*a))
def brick(add,p,k,u,z,w,h,y1,y2):
 add(k,p.block(u-w/2,z,u+w/2,z+h,y1,y2))
def plate(name,layer,p,h,thickness,kind,material,indoor=False):
 add=part(name,'楼板与楼面'if kind=='floor'else '屋面与收边',kind,layer,indoor,walk='both')
 add(material,kit.prism(p,h-thickness,h));return add
def aperture(tag,level,plane,u,zb,w,h,style,depth,ext=True):
 # Transoms, setbacks, sills, caps, operable leaves and glass planes are true-size pieces.
 door=style in ['main','exit','inner','open']
 if style=='open':return
 name=tag+('.door'if door else '.win')
 inside=not ext;featured=style in ['glass','bar','main','slot','studio','wide']
 fr=part(name,'玻璃门与上亮' if door else '实洞内框与分窗','door'if door else 'window',level,inside,walk='obstacle' if not door else None,ref=['DESIGN']if inside else None)
 y=depth*.45
 if style=='slot':y=.185
 if style=='glass':y=.046
 bw=.066 if door or style in ('glass','bar')else .047
 finish='alu'if not inside else 'oak'
 for side in [-1,1]:
    brick(fr,plane,finish,u+side*(w-bw)*.5,zb,bw,h,y-.045,y+.046)
 brick(fr,plane,finish,u,zb+h-bw,w-2*bw,bw,y-.044,y+.045)
 if not door:brick(fr,plane,finish,u,zb,w-2*bw,bw,y-.044,y+.045)
 if door:
    # Keep an actual passage between the two open leaves.
    gate=1.85 if style=='main'else 1.29 if style=='exit'else min(1.13,w-2*bw)
    w0=w-2*bw if style=='inner'and w<1.503 else min(gate,w-2*bw);clear=min(h-bw,2.455 if style=='main'else 2.18)
    if h>clear+.09:
        brick(fr,plane,finish,u,zb+clear,w-2*bw,bw,y-.052,y+.025)
        brick(fr,plane,'glass',u,zb+clear+bw,w-2*bw,h-clear-2*bw,y+.014,y+.026)
    for sign in (-1,1):
        if w>w0+4*bw+.012:
            leaf=.5*(w-w0)-bw
            x=u+sign*(w0+leaf)*.5
            brick(fr,plane,finish,u+sign*(w0+bw)/2,zb,bw,clear,y-.048,y+.051)
            brick(fr,plane,'glass',x+sign*bw*.5,zb+.16,leaf-bw,clear-.16,y+.005,y+.017)
            brick(fr,plane,finish,x,zb,leaf,.16,y-.031,y+.033)
        if style=='inner' and sign<0:continue
        x=u+sign*(w0*.5-.031)
        long=w0*(1 if style=='inner'else .495)
        for off,wide in [(.07,.13),(long-.036,.068)]:
            brick(fr,plane,finish,x,zb+.017,.05,clear-.021,y+off-wide*.5,y+off+wide*.5)
        for pos,hi in [(.02,.155),(clear-.092,.083)]:brick(fr,plane,finish,x,zb+pos,.052,hi,y+.112,y+long-.063)
        brick(fr,plane,'oak' if style=='inner'else 'glass',x,zb+.175,.022,clear-.27,y+.112,y+long-.065)
        fr('silver',kit.rod([plane.xyz(x-sign*.016,zb+d,y+long-.11) for d in [.83,1.194]],.017,10))
 else:
    c=2 if w<1.89 else 3 if w<2.7 else max(4,round(w/(.96 if style in ('bar','glass')else .871)))
    if style=='slot':c=1
    q=(w-2*bw)/c
    for i in range(c):
        a=u-w*.5+bw+i*q
        if i:brick(fr,plane,finish,a,zb+bw,.046,h-2*bw,y-.037,y+.04)
        brick(fr,plane,'lightglass'if (int(u*13)+i)%7==3 else 'glass',a+q/2,zb+bw,q-.018,h-2*bw,y+.003,y+.019)
        if c>1 and i in [0,c-1]and style not in ['glass','bar']:
            for side in [-1,1]:brick(fr,plane,'sash',a+q*.5+side*(q-.064)*.5,zb+.063,.028,h-.126,y-.014,y+.006)
    if h>1.34:brick(fr,plane,finish,u,zb+.731*h,w-2*bw,.045,y-.04,y+.045)
    if not inside:
        brick(fr,plane,'limestone',u,zb-.066,w+.094,.066,-.084,y+.032)
        brick(fr,plane,'shadowline',u,zb-.076,w+.085,.013,-.071,-.035)
        if style not in ['glass','bar']:
            brick(fr,plane,'shell',u,zb+h,w+.093,.087,-.059,.02)
def wall(tag,level,start,stop,z,H,holes,mat='shell',depth=.255,inside=False,indent=0.):
 d=np.array(stop,dtype=float)-start;L=np.linalg.norm(d);d/=L;norm=np.array([-d[1],d[0]])
 p=kit.Plane(np.array(start)+norm*indent,d,norm)
 g=box(0,z,L,z+H)
 for j,(off,base,w,h,kind)in enumerate(holes):
    assert off-w/2>=-.0001 and off+w/2<=L+.0001 and base+h<=H+.0001,(tag,L,off,base,w,h)
    opening=box(off-w/2,z+base,off+w/2,z+base+h)
    assert abs(g.intersection(opening).area-w*h)<.0001,tag
    g=g.difference(opening)
    aperture(tag+'.%02d'%j,level,p,off,z+base,w,h,kind,depth,not inside)
    openings.append(dict(id=tag+'.%02d'%j,level=level,type=kind,base=xyz(*p.xyz(off,z+base,0)),width=w,height=h))
 add=part(tag,'分隔墙'if inside else '外墙分段','wall',level,inside,walk='obstacle',ref=['DESIGN']if inside else None)
 add(mat,p.extrude(g,0,depth))
 if not inside and L>1.:
    # The weathering sill is interrupted at full-height doorways.
    for item in sh.get_parts(g.intersection(box(0,z+.038,L,z+.132))):
        if item.area>.0001:add('basecap',p.extrude(item,-.031,.005))
 return p
def seq(x,w=1.8,z=.89,h=1.78,style='normal'):
 return [(v,z,w,h,style)for v in x]
def steps(key,layer,c,normal,width,floor,free,run=.331):
 c=np.array(c,float);normal=np.array(normal,float);side=np.array([normal[1],-normal[0]])
 def across(distance):
    return max(zz(*(c+normal*distance+side*t))for t in np.linspace(-width*.5,width*.5,17))
 initial=run;n=round((floor-across(free)-.03)/.148)
 for _ in range(4):
    n=max(1,n);run=min(initial,(free-.71)/n)
    outer=c+normal*(n*run+.70)
    bottom=max(across(n*run+.70),across(n*run+.635))+.012
    if .085<=(floor-bottom)/n<=.182:break
    n=max(1,round((floor-bottom)/.15))
 rise=(floor-bottom)/n
 assert .077<rise<.2,(key,n,rise)
 p=kit.Plane(c,side,normal)
 a=part(key,'入口平接平台及外阶','stair',layer,walk='both',ref=['GROUND','DESIGN'],state='inferred')
 def pack(x,y,end,z):
    corners=[p.xyz(s,0,q)[:2] for s,q in ((-x,y),(x,y),(x,end),(-x,end))]
    verts=[(*pos,float(zz(*pos))-.162) for pos in corners]+[(*pos,z) for pos in corners]
    faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    assert max(v[2]for v in verts[:4])<z,(key,z,verts)
    a('limestone',(verts,faces))
 pack(width/2,0,.701,floor)
 pts=[p.xyz(0,floor,.31)]
 for j in range(n):
    y=.7+j*run;z=floor-j*rise
    pack(width/2,y,y+run,z)
    brick(a,p,'nose',0,z-.047,width-.035,.043,y+run-.002,y+run+.014)
    pts.append(p.xyz(0,z,y+.5*run))
 pts.append(p.xyz(0,bottom,.7+n*run+.105))
 path(key+'.approach',layer,pts[-2::-1]);mark(key+'.toe',pts[-2]);mark(key+'.sill',pts[0])
 sections.append(dict(key=key,center=c,width=width,direction=normal,length=.70+n*run,steps=n,rise=rise,toe=outer,grade=bottom))
 return pts
