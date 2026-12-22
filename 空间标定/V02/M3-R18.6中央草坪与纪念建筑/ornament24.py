"""Northern elevation and roof detail. All dimensions in Swasey Hall's original frame."""
from axis24 import *
from basis23 import *
import math,random
from math import cos,sin,pi,tau
sys.path.insert(0,str(HALL))
import kit
from kit import cube,prism,rod,Plane,ell_arch
north=Plane((0.,0.),(1.,0.),(0.,-1.))
L1=19.145;L2=23.295;L3=26.675
class Body:
 def __init__(self,name):
    self.v=[];self.f=[];self.mat=[];self.name=name
 def add(self,kind,part):
    v,f=part
    if not len(v):return
    b=len(self.v);self.v.extend(v);self.f.extend([tuple(int(a)+b for a in face)for face in f]);self.mat.extend([kind]*len(f))
 def plank(self,k,x,y,z,w,d,h):
    self.add(k,cube(x-w*.5,y-d*.5,x+w*.5,y+d*.5,z,z+h))
 def panel(self,k,shape,y,y2):
    self.add(k,north.extrude(shape,-y2,-y))
 def store(self):
    v=np.array(self.v);v[:,:2]=xy(v)
    out=dict(key=self.name,v=v.tolist(),f=self.f,mat=self.mat)
    print('shape',self.name,len(v),len(self.f),flush=True)
    write(WD24/(self.name+'.json.gz'),out)
def ring(b,k,x,z,r,th,y0,y1,n=48):
 p=Point(x,z);b.panel(k,p.buffer(r,quad_segs=n//4).difference(p.buffer(r-th,quad_segs=n//4)),y0,y1)
def rect(x,z,w,h):return box(x-w*.5,z-h*.5,x+w*.5,z+h*.5)
def diamond(x,z,w,h):return Polygon([(x-w/2,z),(x,z+h/2),(x+w/2,z),(x,z-h/2)])
def band(b,x1,z1,x2,z2,th,y0,y1,kind):
 d=np.array([x2-x1,z2-z1]);n=np.array([-d[1],d[0]])*th*.5/np.linalg.norm(d);p=np.array([x1,z1]);q=np.array([x2,z2])
 b.panel(kind,Polygon([p-n,p+n,q+n,q-n]),y0,y1)
def voussoir(b,x,z,rx,rz,d,lo,hi,count,a0=0,a1=pi):
 for j in range(count):
    a=a0+(a1-a0)*(j+.018)/count;c=a0+(a1-a0)*(j+.982)/count
    p=[(x+r*cos(t),z+h*sin(t))for r,h,t in [(rx,rz,a),(rx+d,rz+d,a),(rx+d,rz+d,c),(rx,rz,c)]]
    b.panel(['sienna','ochre','terracotta','sienna','brick'][j%5],Polygon(p),lo,hi)
def window(b,x,w,bottom,top,arched=False,metal=False):
 spr=top-.39*w if arched else top
 aperture=ell_arch(x,w/2,bottom,spr,.39*w,46) if arched else box(x-w/2,bottom,x+w/2,top)
 inside=aperture.buffer(-.094,join_style=2)
 b.panel('teak',aperture.difference(inside),-.23,-.048)
 b.panel('pane',inside,-.151,-.137)
 for step in (-1,0,1):
    cx=x+w*.225*step
    b.panel('sash',inside.intersection(box(cx-(.049 if not step else .016),bottom,cx+(.049 if not step else .016),spr)), -.145,-.068)
 for j in range(1,4):
    z=bottom+(spr-bottom)*j/4
    b.panel('teak',inside.intersection(box(x-w,z-.017,x+w,z+.017)),-.139,-.071)
 if arched:
    b.panel('sash',inside.intersection(box(x-w,spr-.064,x+w,spr+.052)),-.157,-.054)
    for f in (-.264,.264):
        b.panel('sash',inside.intersection(box(x+w*f-.026,spr+.043,x+w*f+.026,top)),-.14,-.084)
    voussoir(b,x,spr,w*.5+.012,w*.39+.008,.176,-.014,.066,23)
    voussoir(b,x,spr,w*.5+.184,w*.39+.18,.055,-.004,.052,28)
 elif not metal:
    for j in range(16):
        u=x+w*((j+.5)/16-.5)
        b.plank(['brick','sienna','terracotta'][j%3],u,.038,top+.004,w/16-.007,.106,.186)
    b.plank('slate',x,.04,top+.18,w+.13,.134,.039)
 if metal:
    for u in np.linspace(x-w*.383,x+w*.383,7):
        b.add('iron',rod([(u,-.035,bottom-.041),(u,-.035,top+.026)],.015,8))
 b.plank('ashlar',x,-.047,bottom-.119,w+.179,.413,.12)
 b.plank('buff',x,.118,bottom-.135,w+.157,.064,.044)
def fretwork(b,x,z0,z1,width,y,cols,pitch=.138,trim=True):
 n=max(1,round((z1-z0)/pitch));h=(z1-z0)/n;w=width/cols
 # Pierced diamond modules sit forward of a recessed bed. Each ring is tied to the rectangular grid.
 b.plank('recess',x,y-.039,z0,width+.018,.042,z1-z0)
 for j in range(n+1):b.plank('glazeshade',x,y+.003,z0+j*h-.006,width+.02,.046,.012)
 for j in range(cols+1):b.plank('glaze',x-width/2+j*w,y+.001,z0,.013,.045,z1-z0)
 for j in range(n):
    z=z0+(j+.5)*h
    for i in range(cols):
        cx=x-width/2+(i+.5)*w
        # Eight short folded ceramic ribs surrounding the pierced diamond.
        a=diamond(cx,z,w*.987,h*.987)
        b.panel('glaze' if (i+j)%4 else 'jade',a.difference(diamond(cx,z,w*.625,h*.625)),y-.015,y+.026)
 if trim:
    for side in [-1,1]:
        b.plank('sienna',x+side*(width/2+.032),y-.006,z0-.018,.055,.072,z1-z0+.036)
    for z in [z0-.058,z1+.009]:
        b.plank('ochre',x,y-.002,z,width+.15,.083,.05)
def tower(b,s):
 x=s*7.15
 for w,z,end,arch,metal in [(1.50,17.07,18.945,0,1),(1.99,19.555,22.265,1,0),(1.56,23.755,25.395,0,0),(1.54,27.225,28.985,0,0)]:
    window(b,x,w,z,end,arch,metal)
 window(b,s*12.061,1.16,17.10,18.795,0,1)
 window(b,s*12.061,1.46,19.355,22.395,1,0)
 for sign in [-1,1]:
    u=x+sign*2.22
    b.plank('mortar',u,.051,18.995,1.39,.154,12.94)
    for stop in (-1,1):
        wall=u+stop*.494
        for j in range(132):
            b.plank(['brick','clay','tawny','brick'][(j+sign+stop*3)%4],wall,.128,19.01+j*.0974,.385,.045,.089)
    for l,h in [(19.39,21.52),(22.04,26.51),(26.99,29.19),(29.71,30.34)]:
        fretwork(b,u,l,h,.536,.172,4)
    for z in [18.992,21.666,26.658,29.357,30.50]:
        b.plank('buff'if z>29.2 or z<19.1 else 'terracotta',u,.117,z,1.48,.184,.186)
        b.plank('ashlar'if z>29.2 or z<19.1 else 'clay',u,.186,z-.033,1.483,.063,.046)
    b.plank('ashlar',u,.103,18.756,1.42,.268,.221)
    # Distinct, shallow rusticated stone beneath each pier.
    for j in range(4):b.plank('granite',u,.066,17.41+j*.333,1.386,.183,.325)
 for z,dx,dz,bw,bh in [(23.03,.78,.518,1.86,.602),(26.245,1.35,.773,1.87,.903)]:
    # Original brick fronts project 12 mm from the bed, so cut the opening into the actual veneer.
    stone=diamond(x,z,dx,dz);slot=stone.buffer(.004,join_style=2)
    for j in range(7):
        for h in range(3):
            u=x+(j-3)*bw/7
            face=rect(u,z+(h-1)*bh/3,bw/7-.009,bh/3-.009).difference(slot)
            for part in sh.get_parts(face):
                if part.area>.000002:
                    b.panel(['ochre','terracotta','sienna','clay'][(j+3*h)%4],part,-.006,.012)
    b.panel('cream',stone,-.006,.012)
 # The roundel is inset under a ring of radial header bricks.
 c=29.77
 arc=ell_arch(x,1.388,29.34,29.39,1.356,60)
 b.panel('sienna',arc,-.01,.062)
 for k in (-1,1):
    b.panel('buff',Polygon([(x+k*.74,29.475),(x+k*1.14,29.475),(x+k*1.008,29.95)]),.062,.086)
 voussoir(b,x,29.39,1.325,1.31,.199,.035,.136,39)
 voussoir(b,x,29.39,1.522,1.507,.048,.035,.15,42)
 b.panel('ashlar',Point(x,30.004).buffer(.426,quad_segs=18),.044,.123)
 voussoir(b,x,30.004,.424,.424,.195,.06,.124,26,0,2*pi)
 ring(b,'brick',x,30.004,.697,.078,.049,.137)
 ring(b,'buff',x,30.004,.443,.023,.083,.145)
 b.panel('cream',diamond(x,31.433,1.68,.956),-.01,.097)
 for sign in (-1,1):
    # Sloping bands meet at the upper diamond below paired barge boards.
    band(b,x,32.11,x+sign*1.97,30.76,.202,.016,.116,'buff')
    for i in range(19):
        a=i/19.;c=(i+.95)/19
        band(b,x+a*2.11*sign,32.38-1.432*a,x+c*2.11*sign,32.38-1.432*c,.235,-.016,.096,['ochre','sienna','terracotta'][i%3])
    b.plank('buff',x+sign*1.906,.06,30.595,.185,.108,.22)
 # Brick under the re-formed roof bearing surface.
 for y in [0.,-9.40]:
    b.panel('brick',Polygon([(x-2.973,31.752),(x,34.11),(x+2.973,31.752),(x+2.973,32.38),(x,34.208),(x-2.973,32.38)]).buffer(0),y-.19 if y==0 else y,y if y==0 else y+.19)
def rake(b,s):
 x=s*7.15
 for side in (-1,1):
    b.plank('teak',x+side*4.09,-4.57,31.46,.162,11.58,.31)
    b.plank('barge',x+side*4.119,-4.57,31.52,.129,11.59,.242)
    for y in (1.081,-10.28):
        band(b,x,34.263,x+side*4.165,31.666,.357,y-.14,y+.14,'barge')
        band(b,x,34.097,x+side*4.165,31.50,.091,y-.105,y+.155,'buff')
        band(b,x,34.428,x+side*4.165,31.832,.064,y-.163,y+.177,'glazeshade')
    for j in range(13):
        y=.45-j*.86
        band0=Plane((x,y),(1.,0.),(0.,-1.))
        pts=Polygon([(2.82*side,32.416),(4.09*side,31.615),(4.09*side,31.51),(3.61*side,31.57),(2.82*side,31.93)])
        b.add('woodbuff',band0.extrude(pts,-.072,.072))
 for k in [-2.28,0.,2.28]:
    z=34.141-abs(k)*.625
    b.plank('woodbuff',x+k,.462,z-.277,.169,1.32,.286)
 for y in [1.003,-10.189]:
    b.plank('glazeshade',x,y,34.27,.391,.438,.178)
    b.plank('jade',x,y,34.411,.279,.361,.158)
    b.panel('glaze',Polygon([(x-.147,34.50),(x+.147,34.50),(x+.107,34.72),(x-.107,34.72)]),y-.21,y+.21)
def porch(b):
 for s in (-1,1):
    x=s*1.9
    b.plank('granite',x,-.25,L1-.007,1.095,1.014,.18)
    b.plank('buff',x,-.25,L1+.166,.983,.94,.127)
    b.plank('mortar',x,-.276,L1+.281,.849,.823,6.126)
    for j in range(63):
        a=19.438+.096*j
        for i in (-1,1):
            b.plank(['clay','brick','tawny'][(j+i)%3],x+i*.309,.147,a,.241,.062,.088)
            b.plank(['brick','clay','tawny'][(j+2*i)%3],x+i*.429,-.263,a,.044,.815,.088)
    fretwork(b,x,19.55,25.267,.272,.184,2)
    b.plank('terracotta',x,-.268,25.43,.944,.91,.15)
    b.plank('ashlar',x,-.25,25.57,1.011,1.013,.152)
    # Carved shoulder in three successive reveals, repeatedly stepped and curved on both faces.
    for i in range(3):
        a=1.113-i*.113;Y=.251+i*.045
        curve=[(.183,25.50),(.183,25.69),(.32,25.69),(.32,25.75),(.50,25.75),(.50,25.816)]
        for j in range(10):
            t=j/9;curve.append((.505+(a-.505)*sin(t*pi/2),25.818+.298*(1.-cos(t*pi/2))))
        curve.extend([(a,26.181),(0,26.181)])
        pts=curve+[(-u,h)for u,h in curve[::-1][1:]]
        b.panel(['ashlar','buff','cream'][i],Polygon([(x+u,z)for u,z in pts]),-.76+i*.165,Y)
    b.plank('woodbuff',x,-.21,26.129,2.28,1.213,.072)
    b.plank('buff',s*3.986,-.27,25.79,.405,.908,.375)
    # End support has a corbel rather than a free hanging horizontal strip.
    pts=[(4.21,25.64),(3.99,25.65),(3.93,25.8),(3.75,25.81),(3.61,25.995),(3.33,26.022),(3.33,26.159),(4.21,26.159)]
    b.panel('ashlar',Polygon([(s*u,h)for u,h in pts]),-.66,.172)
    b.add('glazeshade',rod([(s*4.117,.141,17.468),(s*4.117,.141,26.125)],.051,16))
    b.add('iron',rod([(s*4.117,.141,17.461),(s*4.117,.141,17.659)],.077,16))
    for zz in np.arange(19.11,26.10,1.12):
        b.add('jade',rod([(s*4.117,.141,zz-.028),(s*4.117,.141,zz+.032)],.069,16))
        b.plank('iron',s*4.117,.043,zz-.02,.10,.204,.04)
    # Green fret panels flanking the steps.
    start,end=2.34,4.139;mid=s*(start+end)/2
    b.plank('granite',mid,-.064,L1-.02,end-start,.451,.106)
    for h in range(2):
        for j in range(5):
            xx=s*(start+(j+.5)*(end-start)/5);zz=L1+.22+h*.275
            shell=rect(xx,zz,.356,.269)
            cut=Point(xx,zz).buffer(.087,quad_segs=6)
            for l in range(4):
                a=l*pi*.5+pi/4;cut=cut.union(Point(xx+.081*cos(a),zz+.076*sin(a)).buffer(.047,quad_segs=4))
            b.panel('glaze',shell.difference(cut),-.178,.082)
            b.panel('jade',diamond(xx,zz,.223,.217).difference(diamond(xx,zz,.174,.166)),.06,.101)
    b.plank('buff',mid,-.042,L1+.627,end-start+.072,.484,.109)
 # Actual upper balcony has a brick spandrel under simple slender iron guards.
 b.plank('mortar',0.,-.411,23.045,8.31,.38,.496)
 for j in range(5):
    for i in range(34):b.plank(['clay','brick','tawny'][(i+2*j)%3],(i-16.5)*.244,-.222,23.059+j*.092,.236,.048,.083)
 b.plank('buff',0.,-.385,23.516,8.34,.457,.083)
 for l,r in [(-4.16,-2.29),(-1.51,1.51),(2.29,4.16)]:
    b.add('iron',rod([(l,-.24,24.059),(r,-.24,24.059)],.026,12))
    for x in np.linspace(l+.086,r-.086,round((r-l)/.17)):
        b.add('iron',rod([(x,-.24,23.576),(x,-.24,24.061)],.0135,10))
 b.plank('woodbuff',0.,.356,26.085,8.38,.832,.146)
 b.plank('glaze',0.,.715,26.126,8.48,.124,.216)
 for i in range(39):
    x=(i-19)*.215
    b.panel('jade',Point(x,26.327).buffer(.073,quad_segs=6),.724,.811)
    b.plank('glazeshade',x,.78,26.102,.202,.039,.128)
 # Small plaque, entrance crest and paired wall lanterns at real returns.
 for s in [-1,1]:
    x=s*1.347
    b.plank('iron',x,-2.065,21.05,.134,.134,.27)
    b.plank('iron',x,-1.958,21.197,.039,.20,.046)
    b.plank('amber',x,-1.839,20.993,.138,.142,.271)
    for k in (-1,1):
        for a in (-1,1):b.plank('iron',x+.074*k,-1.839+a*.075,20.97,.017,.018,.314)
    b.plank('iron',x,-1.839,20.953,.207,.203,.044)
    b.add('iron',kit.loft([[(x+a*w,-1.839+c*w,z)for a,c in [(-1,-1),(1,-1),(1,1),(-1,1)]]for z,w in [(21.262,.129),(21.37,.024)]]))
    for q in (-1,1):
        b.plank('teak',s*1.179,-2.532,19.157,.076,.78,.088)
 b.plank('cobalt',1.437,-2.015,20.537,.366,.054,.25)
 b.panel('cream',Point(0.,22.294).buffer(.349,quad_segs=16),-2.11,-2.063)
 ring(b,'glaze',0.,22.294,.334,.031,-2.069,-2.044)
 ring(b,'jade',0.,22.294,.288,.009,-2.068,-2.041)
 # Stylised campus gate motif on the relief disk. No invented lettering.
 for x in [-.096,0,.096]:b.plank('glaze',x,-2.035,22.192,.016,.018,.126)
 for z,w in [(22.195,.293),(22.31,.294),(22.353,.17)]:b.plank('glaze',0.,-2.035,z,w,.017,.017)
def lower(b):
 for s in (-1,1):
    x=s*13.82
    b.plank('brick',x,.106,19.0,.352,.324,4.595)
    b.plank('clay',x,.135,23.55,.484,.384,.132)
    b.plank('terracotta',x,.183,23.642,.53,.411,.11)
    for i in range(15):
        u=s*(10.12+(i+.5)*3.87/15)
        b.plank(['brick','terracotta','sienna'][i%3],u,.051,23.022,3.87/15-.008,.156,.246)
def drainage(b):
 # A continuous round section, with both tangent bends contained within the downpipe run.
 for s in [-1,1]:
    x=10.277*s;side=11.23*s;Y=.105
    radius=.217;z0=30.63
    line=[(x,Y,17.466),(x,Y,19.42),(x,Y,27.49)]
    line.extend([(x+s*radius*(1.-cos(u)),Y,z0+radius*sin(u))for u in np.linspace(0,pi/2,12)])
    line.extend([(side-s*radius+s*radius*sin(u),Y,z0+radius+radius*(1.-cos(u)))for u in np.linspace(0,pi/2,12)])
    line.extend([(side,Y,31.3),(side,Y,31.51)])
    b.add('glazeshade',rod(line,.071,20))
    b.add('iron',kit.revolve(x,Y,[(17.454,.104),(17.52,.104),(17.591,.083),(17.65,.083)],20))
    b.add('jade',kit.revolve(side,Y,[(31.28,.08),(31.325,.111),(31.424,.161),(31.52,.161)],20))
    for i,h in enumerate(np.arange(17.88,30.58,.624)):
        b.add('glaze',kit.revolve(x,Y,[(h-.03,.07),(h,.085),(h+.031,.088),(h+.044,.070)],16))
        if i%3==0:
            b.plank('iron',10.178*s,.102,h-.013,.234,.067,.039)
            b.plank('iron',10.076*s,.044,h-.058,.057,.18,.128)
    x=14.125*s;Y=-13.91
    b.add('glazeshade',rod([(x,Y,17.46),(x,Y,23.127)],.076,16))
    b.add('iron',kit.revolve(x,Y,[(17.457,.111),(17.53,.111),(17.61,.081)],16))
    b.add('glaze',kit.revolve(x,Y,[(23.05,.083),(23.12,.118),(23.28,.152)],16))
    b.plank('iron',13.995*s,Y,23.184,.333,.144,.084)
    for h in np.arange(17.957,23.01,.57):
        b.add('glaze',kit.revolve(x,Y,[(h-.02,.073),(h+.019,.092),(h+.041,.072)],16))
        b.plank('iron',14.019*s,Y,h,.209,.053,.026)
def main():
 for prefix,side in [('west',-1),('east',1)]:
    b=Body('tower-'+prefix);tower(b,side);rake(b,side);b.store()

if __name__=='__main__':main()
