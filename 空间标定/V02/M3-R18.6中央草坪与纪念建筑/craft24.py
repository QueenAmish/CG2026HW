from walk24 import *
from ornament23 import kit
import math,random
from math import tau,pi,cos,sin,sqrt
class Work:
 def __init__(self,k,center,level):
    self.k=k;self.v=[];self.f=[];self.mi=[];self.p=center;self.h=level;self.ux=np.array([1.,0]);self.uy=np.array([0.,1]);self.at=np.zeros(2)
 def ref(self,theta=0,x=0,y=0):
    self.ux=np.array([cos(theta),sin(theta)]);self.uy=np.array([-sin(theta),cos(theta)]);self.at=np.array([x,y]);return self
 def put(self,k,pair):
    v,f=pair
    if not len(v):return
    n=len(self.v);v=np.asarray(v,float);v[:,:2]=v[:,0:1]*self.ux+v[:,1:2]*self.uy+self.at
    self.v.extend(v.tolist());self.f.extend([[int(i)+n for i in q]for q in f]);self.mi.extend([k]*len(f))
 def box(self,k,x,y,z,w,d,h,e=0):
    args=(x-w/2,y-d/2,x+w/2,y+d/2,z,z+h)
    self.put(k,kit.eased(*args,e)if e else kit.cube(*args))
 def rod(self,k,line,r,n=12):self.put(k,kit.rod(line,r,n))
 def cyl(self,k,x,y,prof,n=36):self.put(k,kit.revolve(x,y,prof,n))
 def ball(self,k,x,y,z,u,v,h,n=20):self.put(k,kit.oval(x,y,z,u,v,h,n))
 def board(self,k,profile,y,depth):
    self.put(k,kit.Plane((0,y),(1.,0.),(0.,-1.)).extrude(Polygon(profile),-depth/2,depth/2))
 def emit(self):
    v=np.array(self.v);v[:,:2]=v[:,:2]@axes+self.p;v[:,2]+=self.h
    print(self.k,len(v),len(self.f),flush=True)
    write(WD24/(self.k+'.json.gz'),dict(v=v,f=self.f,mi=self.mi))
def post(b,x,y,h,pav=True):
 b.box('ash',x,y,h,.272,.272,.979,.013)
 for dx,dy in [(0,.13),(0,-.13),(.13,0),(-.13,0)]:
    b.box('pearl',x+dx,y+dy,h+.124,.021 if dx else .16,.021 if dy else .16,.638,.009)
 b.box('pearl',x,y,h+.91,.297,.297,.055,.009)
 if pav:
    b.cyl('ash',x,y,[(h+.961,.145),(h+1.009,.144),(h+1.035,.117),(h+1.044,.103),(h+1.051,.123),(h+1.09,.113),(h+1.118,.073)])
    b.ball('pearl',x,y,h+1.165,.074,.074,.069)
 else:
    b.cyl('ash',x,y,[(h+.955,.139),(h+.994,.152),(h+1.064,.13),(h+1.094,.087),(h+1.104,.017)])
    for a in np.arange(10)*tau/10:b.ball('pearl',x+.115*cos(a),y+.115*sin(a),h+1.001,.042,.041,.06,10)
def panel(b,x,y,L,h,ct):
 # The open stone waist is made of separate bottle balusters and rails with recessed panels.
 b.box('ash',x,y,h,L,.158,.448,.012)
 b.box('pearl',x,y,h+.436,L,.185,.047,.007)
 b.box('pearl',x,y,h+.708,L,.178,.118,.012)
 b.box('stone',x,y,h+.688,L,.134,.03,.007)
 for i in range(ct):
    xx=x+L*((i+.5)/ct-.5)
    b.cyl('pearl',xx,y,[(h+.477,.091),(h+.506,.091),(h+.517,.07),(h+.528,.082),(h+.553,.066),(h+.57,.052),(h+.612,.055),(h+.628,.085),(h+.669,.092),(h+.674,.103),(h+.703,.102)],20)
 for sign in [-1,1]:
    yy=y+sign*.081
    b.box('pearl',x,yy,h+.033,L-.088,.024,.026,.005)
    b.box('pearl',x,yy,h+.382,L-.088,.024,.026,.005)
    for side in [-1,1]:
        u=x+side*(L/2-.049)
        b.box('pearl',u,yy,h+.05,.026,.022,.34)
        for hh,d in [(.102,-1),(.337,1)]:
            b.rod('pearl',[(u-side*(.062+.064*cos(t)),yy,h+hh+d*.051*sin(t)) for t in np.linspace(-1.9,pi,18)],.011,8)
def rails(b,a,d,h,n,pav,ends=True):
 delta=np.array(d)-a;pitch=np.linalg.norm(delta)/n;b.ref(math.atan2(delta[1],delta[0]),*a)
 for j in range(n+int(ends)):post(b,j*pitch,0,h,pav)
 for j in range(n):panel(b,(j+.5)*pitch,0,pitch-.248,h,max(1,round(pitch/.474)))
 b.ref()
def stair(b,origin,ang,W,L,height,count,lower,pav):
 b.ref(ang,*origin)
 # local Y negative goes down, matching side-wall rake
 for j in range(1,count+1):
    y=-(j-.5)*L/count;z=-(j-1)*height/count
    b.box('stone',0,y,lower,W,L/count-.001,z-lower-.047)
    b.box('pearl',0,y-.011,z-.049,W,.022+L/count,.049,.006)
    b.box('shade',0,y-L/count/2-.0003,z-.07,W-.04,.005,.015)
 for k in [-1,1]:
    b.ref(ang+pi/2,*origin);y=-k*W*.5
    b.board('ash',[(-L,lower),(.011,lower),(.011,.434),(-L,.434-height)],y,.201)
    b.board('pearl',[(-L,.419-height),(0,.419),(0,.545),(-L,.545-height)],y,.252)
    b.board('pearl',[(-L,.681-height),(0,.681),(0,.801),(-L,.801-height)],y,.165)
    for j in range(1,count):
        xx=-L*j/count;zz=-height*j/count
        b.cyl('pearl',xx,y,[(zz+.515,.07),(zz+.569,.068),(zz+.596,.041),(zz+.638,.044),(zz+.671,.073),(zz+.706,.075)],16)
    post(b,-L,y,-height,pav)
    b.box('ash',-L,y,lower,.275,.275,-height-lower+.033)
    if count>6:post(b,-L*.5,y,-height*.5,pav)
    b.ref()
def grounds():
 src=land();idx=triindex(src)
 g,h=design();pieces=[];tool=Sheet(src,pieces)
 # Trim only the overlap with already installed stone, including the uneven ends of the road.
 road=surface(solid(np.concatenate([dat(i)for i in (0,1,2,3,4,5,6,7,8,9,10,48,49,59,60)]))).buffer(.0015)
 rng=random.Random(186)
 for k,center,locshape,foot,border in [('sun',S,g,box(-2.19,-1.97,2.19,1.97),.134),('xing',P,h,Point(0,0).buffer(5.24,quad_segs=48),.151)]:
    zone=clean(locshape.difference(road).difference(world(foot,center)))
    if k=='xing':
        # Reserve two soil strips below the visible clipped hedge.
        beds=Point(0,0).buffer(6.64,quad_segs=64).difference(Point(0,0).buffer(5.565,quad_segs=64)).difference(box(-1.5,-9,1.5,9))
        zone=clean(zone.difference(world(beds,P)))
        for face in sh.get_parts(sh.constrained_delaunay_triangles(world(beds,P))):tool.put(face,.009,.04,'soil')
    # Joint bed is laid on the original terrain, shared between the cut flagstones.
    bed=zone.buffer(-border);rim=zone.difference(bed.buffer(.005))
    for face in sh.get_parts(sh.constrained_delaunay_triangles(zone)):tool.put(face,.004,.061,'joint')
    uv=sh.transform(zone,lambda a:pt(a,center))
    aa,bb,cc,dd=uv.bounds;p=.56 if k=='xing'else .45
    row=0
    for y in np.arange(math.floor(bb/p),math.ceil(dd/p))*p:
        strip=uv.intersection(box(aa-1,y,cc+1,y+p))
        if strip.is_empty:continue
        x0,_,x1,_=strip.bounds
        unit=.74 if k=='xing' else .562
        for x in np.arange(math.floor(x0/unit)-1,math.ceil(x1/unit)+1)*unit+unit*.5*(row%2):
            patch=world(box(x+.0022,y+.0022,x+unit-.0022,y+p-.0022),center)
            if not zone.intersects(patch):continue
            tool.put(bed.intersection(patch),.0115+rng.uniform(-.00068,.00068),.023,rng.choice(['path1','path2','path1','path3']))
            tool.put(rim.intersection(patch),.012,.028,'edge')
        row+=1
 write(WD24/'paving.json.gz',pieces);print('pavers',len(pieces))
if __name__=='__main__':grounds()
