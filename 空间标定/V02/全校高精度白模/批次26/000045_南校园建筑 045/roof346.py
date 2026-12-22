"""Two stepped east-west hip lines with a lower awning skirt and low roof slabs at either end of the cross wing."""
from position import *
from cad import Kit,IN,OUT
import math,random
SRC=('G20','AIR21','AIR24','NOV','DESIGN')
def plane(name,a,b,c,d,n):
    # Near edge a-b, high edge d-c. Each clipped ceramic course follows these specific lateral hips.
    k=Kit('roof.skin.'+name,'roof',refs=SRC,state='photo_estimated')
    tri=math.dist(c,d)<.01
    k.prism([a,b,c]if tri else [a,b,c,d],(0,0,-.124),'roof.bed')
    k.finish(check=[0,2])
    rng=random.Random(name)
    def tween(u,v,w):return tuple(p+(q-p)*w for p,q in zip(u,v))
    k=Kit('pan.'+name,'roof_tile',refs=SRC)
    total=0
    for i in range(n):
        u=(i+.003)/n;t=(i+.997)/n
        aa=tween(a,d,u);bb=tween(b,c,u);dd=tween(a,d,t);cc=tween(b,c,t)
        span=(math.dist(aa,bb)+math.dist(cc,dd))/2
        count=max(1,round(span/.19))
        for j in range(count):
            def pan(left,right,rise):
                seq=[]
                for m,z in [(0,0),(0,.055),(.13,.053),(.236,.024),(.48,.016),(.78,.021),(.90,.051),(1,.055),(1,0)]:
                    x,y,w=tween(left,right,(j+.006+.988*m)/count);seq.append((x,y,w+z+(rise if z else .0)))
                return seq
            k.sweep([pan(aa,bb,.011),pan(dd,cc,.0)],'roof.%d'%rng.randrange(5));total+=1
    k.finish(attrs={'individual_tile_count':total,'courses':n})
def seam(name,a,b,r=.112):
    k=Kit('crest.'+name,'roof_ridge',refs=SRC)
    u=[*a[:2],a[2]+.06];v=[*b[:2],b[2]+.06]
    k.tube(u,v,r,'jade',16)
    n=round(math.dist(u,v)/.383)
    for i in range(n):
        w=i/n
        f=lambda t:tuple(x+(y-x)*t for x,y in zip(u,v))
        k.ring(f(w),f(w+.108/n),r+.017,r-.001,'crackle',16)
    k.tube(u,[*a[:2],a[2]+.161],r*.68,'jade',14)
    k.finish()
def pans():
    k=Kit('eave.west.bear','eave',refs=SRC)
    # The continuous upper roof bears over the lower setback. The extended range falls north and seals against the east wall.
    k.box(-.034,18.85,-.034,6.725,6.94,7.405,'stone.brick.1')
    # The sloped extension bears directly on the setback wall for its full depth.
    z_end=7.394-.459*(8.25-7.30)/1.54
    k.side([(6.725,6.94),(8.25,6.94),(8.25,z_end),(7.30,7.394),(6.725,7.394)],7.52,18.85,'ochre')
    k.box(-.552,7.20,-.594,7.278,7.405,7.466,'trim')
    k.box(7.20,18.85,-.594,6.725,7.405,7.466,'trim')
    k.box(-.579,18.85,-.617,7.30,7.466,7.59,'sill')
    k.side([(6.725,7.394),(7.30,7.394),(8.84,6.935),(8.84,7.007),(7.30,7.466),(6.725,7.466)],7.20,18.85,'trim')
    k.box(7.20,18.85,8.76,8.871,6.914,7.134,'sill')
    k.box(7.542,18.81,8.246,8.572,6.946,7.011,'trim')
    k.finish()
    a=(-.57,-.61,7.59);b=(18.85,-.61,7.59);c=(18.85,7.30,7.59);d=(-.57,7.30,7.59)
    u=(3.38,3.345,9.196);v=(18.85,3.345,9.196)
    plane('west.S',a,b,v,u,15);plane('west.N',c,d,u,v,15);plane('west.W',d,a,u,u,15)
    plane('counter',(7.20,8.84,7.131),(18.85,8.84,7.131),(18.85,7.30,7.59),(7.20,7.30,7.59),7)
    seam('west.main',u,v,.129);seam('west.NW',d,u);seam('west.SW',a,u)
    k=Kit('abutment.E','flashing',refs=SRC)
    for edge in [b,c]:k.bar((edge[0]-.072,edge[1],edge[2]+.103),(v[0]-.072,v[1],v[2]+.103),.153,.185,'lead')
    k.bar((18.78,7.3,7.66),(18.78,8.84,7.196),.154,.147,'lead')
    k.bar((7.20,7.3,7.626),(7.20,8.84,7.17),.079,.12,'jade')
    k.finish()
    k=Kit('eave.east.bear','eave',refs=SRC)
    k.box(18.85,30.75,0,6.7,9.89,10.117,'stone.brick.0')
    k.box(18.355,31.245,-.546,7.246,10.117,10.198,'trim')
    k.box(18.302,31.298,-.611,7.311,10.198,10.321,'sill')
    k.finish()
    sw=(18.311,-.603,10.321);se=(31.286,-.603,10.321)
    nw=(18.311,7.302,10.321);ne=(31.286,7.302,10.321)
    u=(22.262,3.3495,11.618);v=(27.335,3.3495,11.618)
    plane('east.S',sw,se,v,u,15);plane('east.N',ne,nw,u,v,15)
    plane('east.W',nw,sw,u,u,15);plane('east.E',se,ne,v,v,15)
    seam('east.main',u,v,.127)
    for n,p,q in [('NW',nw,u),('SW',sw,u),('NE',ne,v),('SE',se,v)]:seam('east.'+n,p,q)
def lowroofs():
    for name,y,b,sgn in [('north',6.70,13.7,1),('south',0,-3.18,-1)]:
        k=Kit('roof.low.'+name,'roof',refs=SRC)
        k.box(18.812,30.787,b,y,3.62,3.673,'sheet')
        k.box(18.794,30.812,b,b-sgn*.158,3.673,3.951,'stone.brick.3')
        k.box(18.743,30.863,b+sgn*.043,b-sgn*.20,3.951,4.022,'sill')
        for x in [18.885,30.65]:
            k.box(x-.079,x+.079,y,b-sgn*.158,3.673,3.951,'stone.brick.2')
            k.box(x-.108,x+.108,y,b-sgn*.20,3.951,4.022,'sill')
        k.box(18.964,30.57,y,y+.079*sgn,3.673,3.936,'pipe')
        k.box(18.80,30.79,b,b+sgn*.091,3.337,3.579,'sill')
        k.box(18.721,30.87,b,b+sgn*.14,3.579,3.667,'trim')
        for x in [18.85,30.75]:k.box(x-.055,x+.055,b,y,3.411,3.621,'stone')
        for j in range(1,12):
            x=18.964+j*.947;k.box(x,x+.008,y+.139*sgn,b-.167*sgn,3.673,3.68,'pipe')
        for x in [19.31,30.27]:
            for j in range(8):k.box(x-.066+j*.017,x-.057+j*.017,b-.36*sgn,b-.19*sgn,3.673,3.688,'steel')
        k.finish()
def drain(wall,c,mouth,high,bottom,tag):
    k=Kit('rainpipe.'+tag,'rainpipe',refs=SRC,wall=wall)
    # Hopper through the overhang followed by a continuous offset bend and a hollow flared outlet.
    k.ring((c,mouth,high-.187),(c,mouth,high-.025),.083,.055,'pipe',16)
    k.elbow([(c,mouth,high-.177),(c,mouth,high-.258),(c,max(mouth-.068,.177),high-.334),(c,.174,high-.563),
             (c,.139,high-.658),(c,.139,bottom+.164),(c,.152,bottom+.098),(c,.217,bottom+.037),(c,.292,bottom)],.0475,'pipe',(1,0,0),16,.041)
    for z in [high-.8,(high+bottom)*.5,bottom+.402]:
        k.ring((c,.139,z),(c,.139,z+.053),.056,.047,'steel',14)
        k.box(c-.035,c+.035,.008,.102,z+.010,z+.042,'steel')
    k.finish()
def water():
    for wall,at,x0,x1,off,z,ts,base,label in [
        ('S',0.,-.53,18.849,.668,7.58,[.484,17.91],-.248,'SW'),
        ('N',6.7,-.54,7.18,.653,7.58,[.538],-.26,'NW'),
        ('N',8.25,7.28,18.804,.666,7.119,[18.328],.142,'NC'),
        ('N',6.7,18.366,31.197,.68,10.30,[19.48,30.15],4.14,'NE'),
        ('S',0,18.372,31.21,.68,10.30,[19.51,30.011],4.108,'SE'),
        ('N',13.7,18.86,30.75,.19,3.61,[19.325,30.27],-.279,'HN'),
        ('S',-3.18,18.86,30.75,.19,3.61,[19.295,30.23],-.229,'RS')]:
        k=Kit('collector.'+label,'gutter',refs=SRC,wall=(wall,at))
        shape=[(off-.085,z),(off-.085,z-.13),(off+.075,z-.13),(off+.094,z),(off+.084,z),(off+.065,z-.12),(off-.075,z-.12),(off-.075,z)]
        k.side(shape,x0,x1,'pipe')
        for j in range(1,int(x1-x0)):
            x=x0+j;k.box(x-.016,x+.016,off-.173,off+.074,z-.149,z-.13,'steel')
        k.finish()
        for i,c in enumerate(ts):
            drain((wall,at),c,off,z,base,label+'.'+str(i))
def build():
    pans();lowroofs();water()

