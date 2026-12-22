"""Two parked utility bicycles beside the low border. Tube sweeps end inside real sleeves."""
from module195 import *
from ground195 import terrain,Geometry
def ride(P,h,k,a0,b0,yaw,color):
    p=P.frame;g=Geometry();rng=random.Random(195010+k)
    e=np.array([cos(yaw),sin(yaw)]);n=np.array([-e[1],e[0]])
    xy=lambda x,y:np.array([a0,b0])+x*e+y*n
    def grade(x,y):return terrain(h,p,*xy(x,y))
    z0=grade(-.533,0);z1=grade(.533,0);rad=.326 if k==0 else .307
    def Q(x,y,z):return Vector((*xy(x,y),z0+(z1-z0)*(.5+x/1.066)+z))
    def tube(points,r,mt,seg=9,r1=None):
        g.tube([Q(*v)for v in points],np.linspace(r,r if r1==None else r1,len(points)),seg,rng,mt,.0)
    def sweep(center,diam,y0,r,mt,count=72):
        i0=len(g.verts)
        for j in range(count):
            theta=tau*j/count;u=sin(theta);v=cos(theta)
            for t in range(10):
                phi=tau*t/10;R=diam+r*cos(phi);g.vertex(Q(center+u*R,y0+r*sin(phi),rad+v*R))
        for j in range(count):
            for t in range(10):
                a=i0+j*10;b=i0+((j+1)%count)*10
                g.face([a+t,b+t,b+(t+1)%10,a+(t+1)%10],mt)
    for x in [-.533,.533]:
        sweep(x,rad-.019,0,.019,0);sweep(x,rad-.047,0,.012,1)
        tube([(x,-.078,rad),(x,.078,rad)],.025,1,14)
        for j in range(26):
            t=j*tau/26
            tube([(x+.013*cos(t+.13),.037*(-1 if j%2 else 1),rad+.013*sin(t+.13)),(x+(rad-.047)*cos(t),0,rad+(rad-.047)*sin(t))],.00143,1,5)
        tube([(x+rad*1.054*cos(t),0,rad+rad*1.054*sin(t))for t in np.linspace(.313,2.948,31)],.0115,4,8)
    for side in [-1,1]:
        tube([(.533,side*.059,rad),(.47,side*.057,.387),(.35,side*.025,.653)],.0151,2)
        tube([(-.533,side*.059,rad),(-.437,side*.051,.337),(-.091,side*.018,.297)],.0127,2)
        tube([(-.533,side*.056,rad),(-.217,side*.016,.746)],.013,2)
        tube([(-.533,side*.062,rad),(-.581,side*.075,.709),(-.243,side*.04,.704)],.0074,4)
    tube([(-.102,0,.282),(-.226,0,.769)],.021,2)
    tube([(-.19,0,.638),(-.267,0,.911)],.015,1)
    tube([(-.32,0,.888),(-.185,0,.899),(-.11,0,.897)],.052,3,14,.028)
    tube([(.365,0,.627),(.292,0,.852)],.021,2)
    tube([(.326,0,.784),(.265,0,1.024),(.354,0,1.043)],.015,1)
    tube([(-.102,0,.308),(.075,0,.354),(.171,0,.447),(.355,0,.686)],.024,2)
    tube([(-.202,0,.684),(.297,0,.807)]if k==0 else [(-.14,0,.453),(.105,0,.48),(.316,0,.734)],.0175,2)
    tube([(.354-.117*v*v,.302*v,1.034+.052*v*v)for v in np.linspace(-1,1,20)],.0138,1)
    for side in [-1,1]:
        tube([(.24,.305*side,1.082),(.302,.208*side,1.054)],.023,0)
        tube([(.259,.243*side,1.069),(.245,.182*side,1.021)],.009,4)
        tube([(.259-.068*sin(t*pi)+.078*t,(1-t)*.229*side,.989-.29*t+.07*cos(t*2*pi))for t in np.linspace(0,1,17)],.0036,0,6)
    tube([(-.101,-.08,.30),(-.101,.08,.30)],.064,4,18)
    for side in [-1,1]:
        x=-.101+.113*side;z=.30+.101*side
        tube([(-.101,.074*side,.30),(x,.078*side,z)],.012,1)
        tube([(x,.072*side,z),(x,.145*side,z)],.02,0)
    for sign in [-1,1]:
        tube([(-.522,-.047,rad+sign*.034),(-.1,-.057,.30+sign*.063)],.005,4,6)
    # Basket: open metal grid and rim. One handlebar clamp below the rim and two fork stays.
    if k:
        for z in [.759,.821,.882,.957]:
            tube([(.364,-.156,z),(.574,-.156,z),(.574,.156,z),(.364,.156,z),(.364,-.156,z)],.0051,4,7)
        for y in np.linspace(-.15,.15,12):tube([(.364,y,.958),(.366,y,.76),(.572,y,.76),(.573,y,.957)],.0027,4,5)
        for side in [-1,1]:
            tube([(.545,.082*side,.759),(.533,.063*side,rad)],.0055,1)
            tube([(.293,0,.861),(.366,.083*side,.881)],.0073,4)
            for x in np.linspace(.37,.57,7):tube([(x,.154*side,.759),(x,.154*side,.956)],.0027,4,5)
    foot=Q(-.226,-.222,0)
    tube([(-.105,-.018,.3),(-.166,-.149,.119),(-.226,-.222,grade(-.226,-.222)-foot.z-.004)],.009,4)
    v=[p.pos(*t)for t in g.verts]
    g.verts=v;m=g.mesh('车架、轮胎、辐条与支架',[surface(code)for code in ['tire','stainless',color,'saddle','dh']])
    ob=bpy.data.objects.new(f'279 · 院外自行车 {k+1}',m);P.C.objects.link(ob);P.attach(ob,'自行车'+str(k),'street_furniture')
    return dict(component=key(ob),feet=[p.pos(*xy(x,0),grade(x,0))for x in [-.533,.533]],stance=p.pos(*xy(-.226,-.222),grade(-.226,-.222)))
def run(s):
    P=columns(s,80,'INF-NORTH');P.start('自行车停放处','street_furniture')
    h=Surface(s);rows=[ride(P,h,0,8.253,19.319,.024,'indigo'),ride(P,h,1,8.53,20.027,-.076,'scarlet')]
    wr('护养院停放点',rows)
